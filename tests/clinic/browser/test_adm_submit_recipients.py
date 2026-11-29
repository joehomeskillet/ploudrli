"""PAR-ADM-007 through the real recording mount, recipient resolver and send receipt."""

import io
import os
import re
import wave
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

import v8_browser_support as support


SEED = r'''
    from src.clinic import recipient_defaults as rd
    typist.name = "Mira Schreib"
    lead.name = "Noah Schreib"
    second = pools.create_staff_pool("Schreibteam Nord", actor_id=admin.id)
    pools.link_staff_pool(pool.id, second.id, actor_id=admin.id)
    db.session.add(GroupMembership(group_id=second.group_id, user_id=typist.id, role="member"))
    own_pool = pools.create_author_pool("Aufnahmeteam ohne Schreibdienst", actor_id=admin.id)
    for mode, settings in {
        "person": ("person", [str(typist.id)], rd.CHOICE_DEFAULT_ONLY),
        "team": ("staff_pool", [staff.id], rd.CHOICE_STAFF_POOLS),
        "all": ("all_eligible", [], rd.CHOICE_OPEN),
        "own": ("self_correction", [], rd.CHOICE_OPEN),
        "retry": ("staff_pool", [staff.id], rd.CHOICE_OPEN),
    }.items():
        actor = user("author-" + mode, mode + "@local.test")
        actor.name = "Eva Diktat"
        db.session.commit()
        pools.add_author_member(own_pool.id if mode == "own" else pool.id, actor.id, actor_id=admin.id)
        if mode == "retry":
            pools.allow(actor.id, "own", actor_id=admin.id, actions=("rename", "priority"))
        target_mode, target_ids, policy = settings
        rd.set_default(actor.id, target_mode, target_ids=target_ids, actor_id=actor.id, expected_version=0)
        db.session.add(rd.ClinicRecipientChoiceGrant(user_id=actor.id, choice=policy))
        db.session.commit()
'''


@pytest.fixture(scope="module")
def recipient_server(tmp_path_factory):
    source = support.SERVER.replace('server = make_server', SEED + '\nserver = make_server')
    source = ("import os\nos.environ['SPEAKR_SKIP_BACKGROUND_TASKS'] = 'true'\n"
              "os.environ['TRANSCRIPTION_BASE_URL'] = 'http://127.0.0.1:9/v1'\n" + source)
    with support.serve_app(tmp_path_factory.mktemp("adm-submit"), source) as base:
        yield base


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
            args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"],
        )
        yield browser
        browser.close()


@pytest.fixture
def audio(size, theme):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        # The real upload deduplicates identical audio for an author.
        frames = 8000 + support.RECORDER_VIEWPORTS[size][0] + (1 if theme == "dark" else 0)
        wav.writeframes(bytes(frames * 2))
    return {"name": "synthetisch.wav", "mimeType": "audio/wav", "buffer": buffer.getvalue()}


def capture(page, view, stem, state):
    support._wait_loading_overlay_gone(page)
    assert not support.horizontal_overflow(page)["document"]
    for control in view.locator("button:visible, a:visible, select:visible, input:visible, summary:visible").all():
        box = control.bounding_box()
        assert box and box["height"] >= 48 and box["width"] >= 48
        assert box["x"] >= 0 and box["x"] + box["width"] <= page.viewport_size["width"]
    ly12 = os.environ.get("LY12_BROWSER_OUT")
    out = ly12 or os.environ.get("P123_BROWSER_OUT")
    if out:
        path = Path(out) / f"{'ly12' if ly12 else 'p123'}-{stem}-{state}"
        path.parent.mkdir(parents=True, exist_ok=True)
        if state.startswith("detail-"):
            view.scroll_into_view_if_needed()
            expect(view).to_be_in_viewport(timeout=support.SHOW_TIMEOUT_MS)
        elif state in ("preview", "default-saved", "review"):
            action = "rec-cancel" if state == "review" else "open-created"
            last_action = view.get_by_test_id(action)
            if state == "preview" and not last_action.count():
                last_action = view.get_by_test_id("confirm-send")
            last_action.evaluate("element => element.scrollIntoView({block: 'center', behavior: 'instant'})")
            expect(last_action).to_be_in_viewport(ratio=1)
        page.screenshot(path=path.with_suffix(".png"), full_page=True, animations="disabled")
        static_root = os.path.relpath(support.ROOT / "static", path.parent)
        html = page.evaluate(r"""staticRoot => {
            const snapshot = document.documentElement.cloneNode(true);
            snapshot.querySelectorAll('script, meta[name="csrf-token"], input[name="csrf_token"], link[rel="preload"], link[rel="preconnect"]')
                .forEach(node => node.remove());
            for (const attr of ['href', 'src']) {
                snapshot.querySelectorAll(`[${attr}^="/static/"]`).forEach(node => {
                    const url = node.getAttribute(attr).split('?')[0];
                    node.setAttribute(attr, staticRoot + url.slice('/static'.length));
                });
            }
            const selects = document.querySelectorAll('select');
            snapshot.querySelectorAll('select').forEach((select, index) => {
                for (const [i, option] of Array.from(select.options).entries()) {
                    option.toggleAttribute('selected', selects[index].options[i].selected);
                }
            });
            return '<!DOCTYPE html>\n' + snapshot.outerHTML;
        }""", static_root)
        path.with_suffix(".html").write_text(html, encoding="utf-8")


def open_details(page, did):
    page.locator(f'[data-row][data-id="{did}"]').click()
    page.get_by_test_id("clinic-dictation-link-detail").click()
    return page.get_by_test_id("routing-target")


def expand_audience(view):
    details = view.get_by_test_id("recipient-audience")
    summary = details.locator("summary")
    expect(summary).to_have_text("Wer sieht Ton und Text?")
    expect(details).not_to_have_attribute("open", "")
    summary.focus()
    summary.press("Enter")
    expect(details).to_have_attribute("open", "")
    return details


def check_audience_rows(details, facts):
    rows = []
    for row in facts:
        teams = f" ({', '.join(row['teams'])})" if row['teams'] else ''
        access = 'Ton und Text' if row['audio'] and row['text'] else 'Ton' if row['audio'] else 'Text'
        rows.append(f"{row['name']}{teams} · {access}")
    expect(details.locator("li")).to_have_text(rows)


@pytest.mark.parametrize(("size", "theme", "scenario"), [
    ("1440x900", "light", "person"),
    ("1440x900", "dark", "team"),
    ("1280x720", "light", "all"),
    ("1280x720", "dark", "retry"),
    ("390x844", "light", "own"),
    ("390x844", "dark", "team"),
    ("820x1180", "light", "own"),
    ("820x1180", "dark", "team"),
])
def test_send_and_reload_routing_target(browser, recipient_server, audio, size, theme, scenario):
    base = recipient_server
    mobile = size in support.MOBILE_VIEWPORTS
    state = support.login(browser, base, scenario + "@local.test")
    context = browser.new_context(storage_state=state, **support.recorder_context_options(size),
                                  **support.theme_context_options(theme))
    context.add_init_script(support.theme_init_script(theme))
    stem = f"{size}-{theme}"
    try:
        page = context.new_page()
        support._open_shell_view(page, base, "#/neu" if mobile else "#/aufnahme")
        view = page.get_by_test_id("clinic-recording-view")
        expect(view.get_by_test_id("rec-start")).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        if theme == "dark":
            expect(page.locator("html")).to_have_class(re.compile(r"\bdark\b"))
        else:
            expect(page.locator("html")).not_to_have_class(re.compile(r"\bdark\b"))
        capture(page, view, stem, "empty")
        if mobile:
            expect(view.get_by_test_id("mode-file")).to_have_count(0)
            csrf = page.request.get(base + "/api/csrf-token").json()["csrf_token"]
            uploaded = page.request.post(base + "/upload", headers={"X-CSRFToken": csrf}, multipart={"file": audio})
        else:
            view.get_by_test_id("mode-file").click()
            view.get_by_test_id("file-type-bericht").click()
            view.locator("#crv-file").set_input_files(audio)
            with page.expect_response(base + "/upload") as upload:
                view.get_by_test_id("file-upload").click()
            uploaded = upload.value
        assert uploaded.ok, uploaded.text()
        did = uploaded.json()["dictation_id"]
        if mobile:
            page.get_by_role("button", name="Zu meinen offenen Aufnahmen").click()
            page.locator(f'[data-draft-id="{did}"]').get_by_role("button", name="Senden").click()
        path = f"{base}/api/clinic/v1/dictations/{did}"
        if os.environ.get("P123_BROWSER_OUT") and not mobile:
            draft_page = context.new_page()
            support._show_recordings(draft_page, base)
            target = open_details(draft_page, did)
            expect(target).to_have_text("Kein Versandziel", timeout=support.SHOW_TIMEOUT_MS)
            capture(draft_page, target, stem, "detail-empty")
            draft_page.close()
        stage = view.get_by_test_id("submit-draft")
        expect(view.get_by_test_id("draft-metadata")).to_be_visible()
        metadata_etag = None
        if mobile:
            expect(view.get_by_label("Titel", exact=True)).to_be_disabled()
        if scenario == "retry":
            expect(stage).to_be_disabled()
            view.get_by_label("Anmerkung").fill("Synthetische Versandnotiz")
            with page.expect_response(path + "/metadata") as saved:
                view.get_by_test_id("save-draft").click()
            assert saved.value.ok, saved.value.text()
            metadata_etag = saved.value.json()["etag"]
        expect(stage).to_be_enabled()
        stage.evaluate("button => button.scrollIntoView({block: 'center', behavior: 'instant'})")
        expect(stage).to_be_in_viewport(ratio=1)
        workflow_posts = []
        page.on("request", lambda req: workflow_posts.append(req.url)
                if req.method == "POST" and req.url in (base + "/upload", path + "/send") else None)
        if not mobile:
            draft = expand_audience(view)
            expect(view.get_by_test_id("status")).to_contain_text("Gespeichert. Noch nicht eingereicht.")
            expect(draft).to_contain_text("konnte nicht bestätigt werden")
        capture(page, view, stem, "draft")
        stage.click()
        preview = view.get_by_test_id("send-preview")
        default_label, label, mode = {
            "person": ("Mira Schreib", "Mira Schreib", "person"),
            "team": ("Schreibdienst V860", "Schreibteam Nord", "staff_pool"),
            "all": ("Alle berechtigten Schreibkräfte (Mira Schreib, Noah Schreib)",
                    "Alle berechtigten Schreibkräfte (Mira Schreib, Noah Schreib)", "all_eligible"),
            "own": ("Selbst korrigieren (Eva Diktat)", "Selbst korrigieren (Eva Diktat)", "self_correction"),
            "retry": ("Schreibdienst V860", "Noah Schreib", "person"),
        }[scenario]
        expect(preview.get_by_test_id("send-default")).to_have_text(default_label)
        expect(preview.get_by_role("heading", name="Diktat einreichen")).to_be_focused()
        choice = preview.get_by_label("Anderes Ziel wählen")
        if scenario == "person":
            expect(choice).to_have_count(0)
        elif scenario == "team":
            expect(choice.locator("option")).to_have_text(["Vorgabe verwenden", "Schreibteam Nord"])
            choice.select_option(label=label)
        elif scenario == "own":
            expect(choice).to_have_count(0)
        elif scenario == "retry":
            choice.select_option(label=label)
        if not mobile:
            before = expand_audience(view)
            if scenario == "team":
                expect(before).to_contain_text("Mira Schreib (Schreibteam Nord) · Ton und Text")
            if scenario == "person":
                expect(before).to_contain_text("Mira Schreib")
        else:
            expect(view.get_by_test_id("recipient-audience")).to_have_count(0)
            expect(view.get_by_role("button", name="Als Standard speichern")).to_have_count(0)
        assert workflow_posts == []
        capture(page, view, stem, "preview")

        confirm = preview.get_by_role("button", name="Jetzt einreichen")
        if scenario == "retry":
            sent = []

            def lost_receipt(route):
                request = route.request
                sent.append((request.post_data_json, request.header_value("if-match"),
                             request.header_value("idempotency-key")))
                response = route.fetch()
                assert response.ok
                if len(sent) == 1:
                    route.fulfill(status=503)
                else:
                    route.fulfill(response=response)

            page.route(path + "/send", lost_receipt)
            confirm.click()
            expect(view.get_by_test_id("status")).to_contain_text("nicht bestätigt")
            expect(choice).to_be_disabled()
            confirm = preview.get_by_role("button", name="Erneut einreichen")

        with page.expect_response(path + "/send") as command:
            confirm.click()
        assert command.value.ok, command.value.text()
        submitted = command.value.json()
        receipt = submitted["routing_target"]
        assert receipt["mode"] == mode and receipt["label"] == label
        posted = command.value.request.post_data_json
        assert posted == {
            "expected_version": 1,
            **({"override": {"mode": mode, "target_ids": receipt["target_ids"]}}
               if scenario in ("team", "retry") else {}),
        }
        if scenario == "retry":
            assert len(sent) == 2 and sent[0] == sent[1]
            assert sent[0][1] == metadata_etag
        expect(view.get_by_test_id("send-receipt")).to_have_text("Ziel: " + label)
        if not mobile:
            after = expand_audience(view)
            check_audience_rows(after, submitted["audience"])
            expect(after).not_to_contain_text("angekommen")
        assert workflow_posts == [path + "/send"] * (2 if scenario == "retry" else 1)
        capture(page, view, stem, "receipt")
        if mobile:
            expect(view.get_by_test_id("open-created")).to_have_count(0)
            support._open_shell_view(page, base, "#/diktat")
            expect(page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.")).to_be_visible()
            with browser.new_context(storage_state=state, **support.recorder_context_options("1280x720"),
                                     **support.theme_context_options(theme)) as desktop:
                desktop.add_init_script(support.theme_init_script(theme))
                desktop_page = desktop.new_page()
                support._show_recordings(desktop_page, base)
                expect(open_details(desktop_page, did)).to_have_text(label, timeout=support.SHOW_TIMEOUT_MS)
                detail = desktop_page.request.get(path + "/detail").json()
        else:
            view.get_by_test_id("open-created").click()
            page.get_by_test_id("clinic-dictation-link-detail").click()
            expect(page.get_by_test_id("routing-target")).to_have_text(label, timeout=support.SHOW_TIMEOUT_MS)
            page.reload()
            target = open_details(page, did)
            expect(target).to_have_text(label, timeout=support.SHOW_TIMEOUT_MS)
            capture(page, target, stem, "detail-filled")
            detail = page.request.get(path + "/detail").json()
        assert detail["routing_target"] == receipt
        assert detail["audience"] == submitted["audience"]
        if scenario == "all":
            for role, name in (("typist", "Mira Schreib"), ("lead", "Noah Schreib")):
                facts = next(row for row in detail["audience"] if row['name'] == name)
                reader = browser.new_context(storage_state=support.login(browser, base, support.ROLES[role]))
                try:
                    assert reader.request.get(path + "/audio/derived").ok is facts["audio"]
                    assert reader.request.get(path + "/correction").ok is facts["text"]
                finally:
                    reader.close()
    finally:
        context.close()


def test_selecting_and_saving_an_audience_default_never_submits(browser, recipient_server):
    base = recipient_server
    context = browser.new_context(storage_state=support.login(browser, base, "team@local.test"))
    try:
        page = context.new_page()
        support._open_shell_view(page, base, "#/aufnahme")
        view = page.get_by_test_id("clinic-recording-view")
        view.get_by_test_id("mode-file").click()
        view.get_by_test_id("file-type-bericht").click()
        content = io.BytesIO()
        with wave.open(content, "wb") as wav:
            wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
            wav.writeframes(bytes(19202))
        view.locator("#crv-file").set_input_files({"name": "standard.wav", "mimeType": "audio/wav", "buffer": content.getvalue()})
        with page.expect_response(base + "/upload") as upload:
            view.get_by_test_id("file-upload").click()
        did = upload.value.json()["dictation_id"]
        view.get_by_test_id("submit-draft").click()
        preview = view.get_by_test_id("send-preview")
        preview.get_by_label("Anderes Ziel wählen").select_option(label="Schreibteam Nord")
        writes = []
        page.on("request", lambda req: writes.append((req.method, req.url)) if req.method in ("PUT", "POST") else None)
        details = expand_audience(view)
        expect(details).to_contain_text("Schreibteam Nord")
        preference = base + "/api/clinic/v1/preferences/recipient-default"
        default_group = preview.get_by_role("group", name="Standard für künftige Diktate")
        with page.expect_response(preference) as saved:
            default_group.get_by_role("button", name="Als Standard speichern").click()
        assert saved.value.ok, saved.value.text()
        expect(view.get_by_test_id("default-notice")).to_have_text("Standard gespeichert.")
        expect(preview.get_by_test_id("send-default")).to_have_text("Schreibteam Nord")
        expect(preview.get_by_role("button", name="Jetzt einreichen")).to_be_enabled()
        expand_audience(view)
        capture(page, view, "1280x720-light", "default-saved")
        detail = page.request.get(f"{base}/api/clinic/v1/dictations/{did}/detail").json()
        assert detail["status_axes"]["workflow"] == "neu_angelegt"
        assert writes == [("PUT", preference)]
    finally:
        context.close()


@pytest.mark.parametrize(("size", "theme", "touch"), [
    (size, theme, size == "390x844") for size in support.VIEWPORTS for theme in support.THEMES
] + [("1280x720", "light", True)])
def test_review_audience_can_be_opened_without_saving(browser, recipient_server, size, theme, touch):
    base = recipient_server
    width, height = support.VIEWPORTS[size]
    recorder_only = width < 768 or touch
    context = browser.new_context(storage_state=support.login(browser, base, support.ROLES["author"]),
                                  viewport={"width": width, "height": height}, has_touch=touch,
                                  **support.theme_context_options(theme))
    context.add_init_script(support.theme_init_script(theme))
    try:
        page = context.new_page()
        support._open_shell_view(page, base, "#/neu" if recorder_only else "#/aufnahme")
        view = page.get_by_test_id("clinic-recording-view")
        view.get_by_test_id("rec-start").click()
        view.get_by_test_id("rec-begin").click()
        page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 1")
        view.get_by_test_id("rec-stop").click()
        expect(view.get_by_test_id("rec-send")).to_be_enabled()
        expect(view.get_by_test_id("local-visibility")).to_contain_text("nur auf diesem Gerät")
        writes = []
        page.on("request", lambda req: writes.append(req.url) if req.method in ("PUT", "POST") else None)
        if touch:
            assert page.evaluate("matchMedia('(pointer: coarse)').matches")
        if recorder_only:
            expect(view.get_by_test_id("recipient-audience")).to_have_count(0)
            expect(view.get_by_test_id("mode-file")).to_have_count(0)
        else:
            details = expand_audience(view)
            expect(details).to_contain_text("konnte nicht bestätigt werden")
            expect(view.get_by_test_id("rec-send")).to_be_in_viewport(ratio=1)
        stem = f"{size}-{theme}" + ("-coarse" if touch and width >= 768 else "")
        capture(page, view, stem, "review")
        assert writes == []
    finally:
        context.close()
