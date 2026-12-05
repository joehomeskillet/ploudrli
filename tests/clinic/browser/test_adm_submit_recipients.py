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
    second = pools.create_staff_pool("Sekretariat Nord", actor_id=admin.id)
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
            last_action = (view.get_by_test_id("rec-cancel") if state == "review"
                           else view.get_by_test_id("open-created").or_(
                               view.get_by_test_id("confirm-send")).filter(visible=True).last)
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
    opener = view.get_by_role("button", name="Wer sieht Ton und Text?", exact=True)
    expect(opener).to_be_visible()
    opener.press("Enter")
    details = view.locator('dialog[data-testid="recipient-audience"]:modal')
    expect(details).to_have_accessible_name("Wer sieht Ton und Text?")
    expect(details.get_by_role("button", name="Schliessen")).to_be_focused()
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
])
def test_send_and_reload_routing_target(browser, recipient_server, audio, size, theme, scenario):
    base = recipient_server
    width, height = support.RECORDER_VIEWPORTS[size]
    state = support.login(browser, base, scenario + "@local.test")
    context = browser.new_context(storage_state=state, viewport={"width": width, "height": height},
                                  **support.theme_context_options(theme))
    context.add_init_script(support.theme_init_script(theme))
    stem = f"{size}-{theme}"
    try:
        page = context.new_page()
        support._open_shell_view(page, base, "#/neu")
        view = page.get_by_test_id("clinic-recording-view")
        expect(view.get_by_test_id("rec-begin")).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
        if theme == "dark":
            expect(page.locator("html")).to_have_class(re.compile(r"\bdark\b"))
        else:
            expect(page.locator("html")).not_to_have_class(re.compile(r"\bdark\b"))
        capture(page, view, stem, "empty")
        if width < 768:
            expect(view.get_by_test_id("mode-file")).to_have_count(0)
            page = context.new_page()
            page.set_viewport_size({"width": 1280, "height": 720})
            support._open_shell_view(page, base, "#/aufnahme")
            view = page.get_by_test_id("clinic-recording-view")
        view.get_by_test_id("mode-file").click()
        view.get_by_test_id("file-type-bericht").click()
        view.locator("#crv-file").set_input_files(audio)
        with page.expect_response(base + "/upload") as upload:
            view.get_by_test_id("file-upload").click()
        assert upload.value.ok, upload.value.text()
        did = upload.value.json()["dictation_id"]
        path = f"{base}/api/clinic/v1/dictations/{did}"
        if os.environ.get("P123_BROWSER_OUT"):
            draft_page = context.new_page()
            if width < 768:
                draft_page.set_viewport_size({"width": 1280, "height": 720})
            support._show_recordings(draft_page, base)
            target = open_details(draft_page, did)
            expect(target).to_have_text("Kein Versandziel", timeout=support.SHOW_TIMEOUT_MS)
            capture(draft_page, target, stem, "detail-empty")
            draft_page.close()
        stage = view.get_by_test_id("submit-draft")
        expect(view.get_by_test_id("draft-metadata")).to_be_visible()
        metadata_etag = None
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
        draft = expand_audience(view)
        expect(view.get_by_test_id("status")).to_contain_text("Gespeichert. Noch nicht eingereicht.")
        expect(draft).to_contain_text("konnte nicht bestätigt werden")
        capture(page, view, stem, "draft")
        page.keyboard.press("Escape")
        stage.focus()
        position = view.get_by_test_id("draft-metadata").bounding_box()
        stage.press("Enter")
        preview = view.get_by_test_id("send-preview")
        default_label, label, mode = {
            "person": ("Mira Schreib", "Mira Schreib", "person"),
            "team": ("Schreibdienst V860", "Sekretariat Nord", "staff_pool"),
            "all": ("Alle berechtigten Schreibkräfte (Mira Schreib, Noah Schreib)",
                    "Alle berechtigten Schreibkräfte (Mira Schreib, Noah Schreib)", "all_eligible"),
            "own": ("Selbst korrigieren (Eva Diktat)", "Selbst korrigieren (Eva Diktat)", "self_correction"),
            "retry": ("Schreibdienst V860", "Noah Schreib", "person"),
        }[scenario]
        expect(preview.get_by_test_id("send-default")).to_have_text(default_label)
        expect(preview.get_by_role("button", name="Abbrechen")).to_be_focused()
        assert preview.evaluate("d => d.matches(':modal')")
        assert view.get_by_test_id("draft-metadata").bounding_box() == position
        choice = preview.get_by_label("Anderes Ziel wählen")
        if scenario == "person":
            expect(choice).to_have_count(0)
        elif scenario == "team":
            expect(choice.locator("option")).to_have_text(["Vorgabe verwenden", "Sekretariat Nord"])
            choice.select_option(label=label)
        elif scenario == "own":
            expect(choice).to_have_count(0)
        elif scenario == "retry":
            choice.select_option(label=label)
        before = expand_audience(view)
        if scenario == "team":
            expect(before).to_contain_text("Mira Schreib (Sekretariat Nord) · Ton und Text")
        if scenario == "person":
            expect(before).to_contain_text("Mira Schreib")
        assert workflow_posts == []
        capture(page, view, stem, "preview")
        page.keyboard.press("Escape")
        expect(preview).to_be_visible()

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
        after = expand_audience(view)
        check_audience_rows(after, submitted["audience"])
        expect(after).not_to_contain_text("angekommen")
        assert workflow_posts == [path + "/send"] * (2 if scenario == "retry" else 1)
        capture(page, view, stem, "receipt")
        page.keyboard.press("Escape")
        if width < 768:
            phone = context.new_page()
            support._open_shell_view(phone, base, "#/diktat/details")
            expect(phone.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.")).to_be_visible()
            expect(phone.get_by_test_id("open-created")).to_have_count(0)
            phone.close()
        detail_label = "Schreibdienst V860, Sekretariat Nord" if scenario == "all" else label
        view.get_by_test_id("open-created").click()
        page.get_by_test_id("clinic-dictation-link-detail").click()
        expect(page.get_by_test_id("routing-target")).to_have_text(detail_label, timeout=support.SHOW_TIMEOUT_MS)
        page.reload()
        expect(page).to_have_url(base + "/#/diktat/details")
        restored_target = page.get_by_test_id("clinic-dictation-mount").get_by_test_id("routing-target")
        expect(restored_target).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        expect(restored_target).to_have_text(detail_label)
        page.get_by_test_id("clinic-dictation-mount").get_by_role("button", name="Zurück zu Aufnahmen", exact=True).click()
        expect(page.get_by_test_id("clinic-recordings-view")).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        target = open_details(page, did)
        expect(target).to_have_text(detail_label, timeout=support.SHOW_TIMEOUT_MS)
        if os.environ.get("P123_BROWSER_OUT"):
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
        preview.get_by_label("Anderes Ziel wählen").select_option(label="Sekretariat Nord")
        writes = []
        page.on("request", lambda req: writes.append((req.method, req.url)) if req.method in ("PUT", "POST") else None)
        details = expand_audience(view)
        expect(details).to_contain_text("Sekretariat Nord")
        page.keyboard.press("Escape")
        preference = base + "/api/clinic/v1/preferences/recipient-default"
        with page.expect_response(preference) as saved:
            preview.get_by_role("button", name="Als Standard speichern").click()
        assert saved.value.ok, saved.value.text()
        expect(view.get_by_test_id("default-notice")).to_have_text("Standard gespeichert.")
        expect(preview.get_by_test_id("send-default")).to_have_text("Sekretariat Nord")
        expect(preview.get_by_role("button", name="Jetzt einreichen")).to_be_enabled()
        expand_audience(view)
        capture(page, view, "1280x720-light", "default-saved")
        detail = page.request.get(f"{base}/api/clinic/v1/dictations/{did}/detail").json()
        assert detail["status_axes"]["workflow"] == "neu_angelegt"
        assert writes == [("PUT", preference)]
    finally:
        context.close()


@pytest.mark.parametrize(("size", "theme", "touch"), [
    (size, theme, size in support.MOBILE_VIEWPORTS) for size in support.RECORDER_VIEWPORTS for theme in support.THEMES
] + [("1280x720", "light", True), ("900x480", "light", True)])
def test_review_audience_can_be_opened_without_sending(browser, recipient_server, size, theme, touch):
    base = recipient_server
    width, height = (900, 480) if size == "900x480" else support.RECORDER_VIEWPORTS[size]
    recorder_only = width < 768 or size == "900x480"
    context = browser.new_context(storage_state=support.login(browser, base, support.ROLES["author"]),
                                  viewport={"width": width, "height": height}, has_touch=touch,
                                  **support.theme_context_options(theme))
    context.add_init_script(support.theme_init_script(theme))
    try:
        page = context.new_page()
        support._open_shell_view(page, base, "#/neu")
        view = page.get_by_test_id("clinic-recording-view")
        view.get_by_test_id("rec-begin").click()
        page.wait_for_function("document.querySelector('#app').__vue_app__._instance.proxy.recordingTime >= 1")
        writes = []
        page.on("request", lambda req: writes.append(req.url) if req.method in ("PUT", "POST") else None)
        with page.expect_response(base + "/upload") as saved:
            view.get_by_test_id("rec-stop").click()
        assert saved.value.status == 202, saved.value.text()
        dictation_id = saved.value.json()["dictation_id"]
        if touch:
            assert page.evaluate("matchMedia('(pointer: coarse)').matches")
        if recorder_only or touch:
            expect(view.get_by_role("heading", name="Aufnahme gespeichert", exact=True)).to_be_visible()
            expect(view.get_by_test_id("saved-routing")).to_have_text("Versand ans Sekretariat ausstehend")
            expect(view.get_by_test_id("recipient-audience")).to_have_count(0)
            expect(view.get_by_role("button", name="Als Standard speichern")).to_have_count(0)
            expect(view.get_by_test_id("open-created")).to_have_count(0)
            expect(view.get_by_test_id("mode-file")).to_have_count(0)
        else:
            # C8-M38, owner Q-PC-AUTOSEND: without a stored Sekretariat the desktop keeps the draft on the
            # result view like the phone (was: automatic jump to the editor); «Aufnahme öffnen» leads there.
            expect(view.get_by_test_id("saved-routing")).to_have_text("Versand ans Sekretariat ausstehend")
            view.get_by_test_id("open-created").click()
            expect(page).to_have_url(base + f"/#/diktat/{dictation_id}")
            view = page.get_by_role("region", name="Versand ans Sekretariat", exact=True)
            details = view.get_by_test_id("recipient-audience")
            expect(details).to_be_visible()
            expect(details.get_by_text("Mira Schreib", exact=True)).to_be_visible()
            expect(details.get_by_text("Noah Schreib", exact=True)).to_be_visible()
            expect(details.get_by_role("listitem")).to_have_count(2)
            expect(view.get_by_test_id("confirm-send")).to_be_enabled()
        stem = f"{size}-{theme}" + ("-coarse" if touch and width >= 768 else "")
        capture(page, view, stem, "review")
        assert writes == [base + "/upload"]
    finally:
        context.close()
