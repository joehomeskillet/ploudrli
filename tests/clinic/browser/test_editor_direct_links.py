"""Desktop editor routes use the URL ID and preserve a refused history target."""

from pathlib import Path

import pytest
from playwright.sync_api import expect

import v8_browser_support as support


SECOND_ID = "b4a908a7-3a30-4d40-a87e-dd6fd21fb180"
UNKNOWN_ID = "00000000-0000-4000-8000-000000000001"
FIRST_TEXT = "Anamnese Husten seit drei Tagen."
SECOND_TEXT = "<img src=x onerror=alert(1)> Synthetischer zweiter Text."
DRAFT = "Ein ungespeicherter synthetischer Text."
OUTSIDER = "outsider-ly14@local.test"
ARTIFACTS = Path(".wp/artifacts")
SEED = f"""
with app.app_context():
    first = ClinicDictation.query.one()
    user("outsider-ly14", {OUTSIDER!r})
    typist = User.query.filter_by(username="typist-v860").one()
    rec = Recording(user_id=first.author_user_id, title="Zweite synthetische Aufnahme",
                    status="COMPLETED", original_filename="second.wav")
    db.session.add(rec)
    db.session.flush()
    second = ClinicDictation(id={SECOND_ID!r}, recording_id=rec.id, author_user_id=first.author_user_id,
                             pool_id=first.pool_id, version_counter=0)
    db.session.add(second)
    db.session.flush()
    original = ClinicOriginal(dictation_id=second.id, content_hash="p" * 64, size_bytes=1000,
                              storage_key="orig/" + uuid.uuid4().hex, receipt="stored", origin_ref="device:synthetic")
    db.session.add(original)
    db.session.flush()
    add_asr_revision(second, original, {SECOND_TEXT!r}, "model:synthetic")
    init_audio_revision(second, original, 4000)
    db.session.add(workflow.ClinicWorkflowDictation(
        id=second.id, author_user_id=first.author_user_id, pool_id=first.pool_id,
        assignee_user_id=typist.id, status=workflow.TO_CORRECT, audio_seconds=4))
    db.session.commit()
"""


@pytest.fixture(scope="session")
def app_base(tmp_path_factory):
    source = support.SERVER.replace("server = make_server", SEED + "\nserver = make_server")
    with support.serve_app(tmp_path_factory.mktemp("ly14"), source) as base:
        yield base


def editor_url(base, dictation_id):
    return f"{base}/#/diktat/{dictation_id}"


def assert_editor(page, url, text):
    expect(page).to_have_url(url)
    field = page.get_by_test_id("text")
    expect(field).to_be_visible(timeout=20000)
    expect(field).to_have_value(text)
    return field


def open_first_row(page):
    row = page.get_by_test_id("clinic-recordings-view").locator(
        f'[data-testid="open-link"][data-id]:not([data-id="{SECOND_ID}"])'
    )
    expect(row).to_have_count(1)
    dictation_id = row.get_attribute("data-id")
    row.click()
    return dictation_id


def test_copied_url_uses_its_own_id_even_with_stale_state(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["typist"]) as context:
        context.add_init_script(f"history.replaceState({{dictationId: '{UNKNOWN_ID}'}}, '')")
        page = context.new_page()
        url = editor_url(app_base, SECOND_ID)
        page.goto(app_base + f"/?open=clinic-dictation&dictation={UNKNOWN_ID}#/diktat/{SECOND_ID}")
        field = assert_editor(page, url, SECOND_TEXT)
        expect(field).to_be_editable()
        expect(page.locator("img[src='x']")).to_have_count(0)
        page.get_by_test_id("clinic-correction-back").click()
        expect(page.get_by_test_id("clinic-recordings-view")).to_be_visible()


@pytest.mark.parametrize("suffix", ["", "/", "/%E0%A4%A", f"/{SECOND_ID}/details", f"/{UNKNOWN_ID}"])
def test_invalid_routes_do_not_show_another_dictation(browser, app_base, role_states, suffix):
    with browser.new_context(storage_state=role_states["typist"]) as context:
        page = context.new_page()
        url = f"{app_base}/#/diktat{suffix}"
        page.goto(url)
        support._wait_loading_overlay_gone(page)
        error = page.get_by_test_id("load-error" if suffix == f"/{UNKNOWN_ID}" else "clinic-editor-route-error")
        expect(error).to_be_visible(timeout=20000)
        expect(page).to_have_url(url)
        expect(page.get_by_test_id("text")).to_have_count(0)


def test_existing_id_obeys_server_read_permissions(browser, app_base, role_states):
    path = f"{app_base}/api/clinic/v1/dictations/{SECOND_ID}/correction"
    url = editor_url(app_base, SECOND_ID)
    with browser.new_context(storage_state=support.login(browser, app_base, OUTSIDER)) as denied:
        assert denied.request.get(path).status == 404
        page = denied.new_page()
        page.goto(url)
        support._wait_loading_overlay_gone(page)
        expect(page.get_by_test_id("load-error")).to_be_visible(timeout=20000)
        expect(page.get_by_test_id("text")).to_have_count(0)
        expect(page).to_have_url(url)
    with browser.new_context(storage_state=role_states["lead"]) as read_only:
        assert read_only.request.get(path).ok
        page = read_only.new_page()
        page.goto(url)
        expect(assert_editor(page, url, SECOND_TEXT)).not_to_be_editable()


def test_two_editor_entries_refused_back_then_exact_retry(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["typist"]) as context:
        page = context.new_page()
        support._show_recordings(page, app_base)
        first = open_first_row(page)
        first_url = editor_url(app_base, first)
        assert_editor(page, first_url, FIRST_TEXT)
        second_url = editor_url(app_base, SECOND_ID)
        page.evaluate("(hash) => { location.hash = hash }", f"#/diktat/{SECOND_ID}")
        field = assert_editor(page, second_url, SECOND_TEXT)
        expect(field).to_be_editable()
        length = page.evaluate("history.length")
        page.evaluate("history.back()")
        assert_editor(page, first_url, FIRST_TEXT)
        page.evaluate("history.forward()")
        field = assert_editor(page, second_url, SECOND_TEXT)
        expect(field).to_be_editable()

        field.fill(DRAFT)
        page.evaluate("history.back()")
        guard = page.get_by_role("dialog", name="Schreibplatz verlassen?")
        expect(guard).to_be_visible()
        page.evaluate("history.back(); history.back()")
        expect(page).to_have_url(second_url)
        guard.get_by_role("button", name="Weiter bearbeiten").click()
        expect(field).to_have_value(DRAFT)
        expect(field).to_be_focused()
        assert page.evaluate("history.length") == length

        save_path = f"**/dictations/{SECOND_ID}/correction/save"
        page.route(save_path, lambda route: route.fulfill(status=422))
        page.evaluate("history.back()")
        guard.get_by_role("button", name="Speichern und verlassen").click()
        expect(page.get_by_role("alert").filter(has_text="gespeichert").first).to_be_visible()
        expect(field).to_have_value(DRAFT)
        expect(page).to_have_url(second_url)
        assert page.evaluate("history.length") == length
        page.unroute(save_path)

        page.evaluate("history.back()")
        guard.get_by_role("button", name="Änderungen verwerfen").click()
        assert_editor(page, first_url, FIRST_TEXT)
        page.evaluate("history.forward()")
        assert_editor(page, second_url, SECOND_TEXT)
        assert page.evaluate("history.length") == length


def test_release_failure_and_app_navigation_keep_the_current_editor(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["typist"]) as context:
        page = context.new_page()
        support._show_recordings(page, app_base)
        second = page.get_by_test_id("open-link").and_(page.locator(f'[data-id="{SECOND_ID}"]'))
        second.click()
        url = editor_url(app_base, SECOND_ID)
        expect(page.get_by_test_id("text")).to_be_visible()
        if not page.get_by_test_id("text").is_editable():
            page.get_by_test_id("lease-bar").locator('[data-action="acquire"]').click()
        field = assert_editor(page, url, SECOND_TEXT)
        expect(field).to_be_editable()
        length = page.evaluate("history.length")
        page.route(f"**/dictations/{SECOND_ID}/leases/release", lambda route: route.abort(), times=1)
        page.evaluate("history.back()")
        expect(page.get_by_role("alert").filter(has_text="Bearbeitung")).to_be_visible()
        expect(field).to_have_value(SECOND_TEXT)
        expect(page).to_have_url(url)
        assert page.evaluate("history.length") == length
        page.evaluate("history.back()")
        expect(page.get_by_test_id("clinic-recordings-view")).to_be_visible()
        page.evaluate("history.forward()")
        field = assert_editor(page, url, SECOND_TEXT)
        if not field.is_editable():
            page.get_by_test_id("lease-bar").locator('[data-action="acquire"]').click()
        expect(field).to_be_editable()

        field.fill(DRAFT)
        review = page.get_by_test_id("clinic-dictation-link-review")
        review.click()
        guard = page.get_by_role("dialog", name="Schreibplatz verlassen?")
        guard.get_by_role("button", name="Weiter bearbeiten").click()
        expect(field).to_have_value(DRAFT)
        expect(page).to_have_url(url)
        review.click()
        guard.get_by_role("button", name="Speichern und verlassen").click()
        expect(page).to_have_url(f"{app_base}/#/diktat/pruefen")
        expect(page.get_by_test_id("clinic-review-view")).to_be_visible()
        page.evaluate("history.back()")
        field = assert_editor(page, url, DRAFT)
        if not field.is_editable():
            page.get_by_test_id("lease-bar").locator('[data-action="acquire"]').click()
        expect(field).to_be_editable()
        page.get_by_test_id("nav-recordings").click()
        expect(page.get_by_test_id("clinic-recordings-view")).to_be_visible()


def test_discard_navigates_to_account_without_a_second_confirmation(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["typist"]) as context:
        page = context.new_page()
        page.goto(editor_url(app_base, SECOND_ID))
        field = page.get_by_test_id("text")
        expect(field).to_be_editable(timeout=20000)
        field.fill(DRAFT + " Verwerfen.")
        dialogs = []

        def dismiss(dialog):
            dialogs.append(dialog.type)
            dialog.dismiss()

        page.on("dialog", dismiss)
        page.get_by_label("Benutzermenü", exact=True).click()
        page.get_by_role("menuitem", name="Konto", exact=True).click()
        page.get_by_role("button", name="Änderungen verwerfen").click()
        expect(page).to_have_url(f"{app_base}/account")
        assert dialogs == []


def capture(page, stem):
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=ARTIFACTS / f"ly14-{stem}.png", animations="disabled")
    html = page.evaluate(r"""() => {
        const copy = document.documentElement.cloneNode(true);
        copy.querySelectorAll('script, meta[name*=csrf], input[name*=csrf]').forEach(el => el.remove());
        copy.querySelectorAll('link[href^="/static/"], [src^="/static/"]').forEach(el => {
            const attr = el.tagName === 'LINK' ? 'href' : 'src';
            el.setAttribute(attr, '../..' + el.getAttribute(attr));
        });
        const fields = document.querySelectorAll('textarea');
        copy.querySelectorAll('textarea').forEach((el, i) => { el.textContent = fields[i].value; });
        return '<!doctype html>\n' + copy.outerHTML;
    }""")
    (ARTIFACTS / f"ly14-{stem}.html").write_text(html, encoding="utf-8")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


@pytest.mark.parametrize("size", ("1440x900", "1280x720", "390x844"))
@pytest.mark.parametrize("theme", support.THEMES)
def test_editor_route_renderings(browser, app_base, role_states, size, theme):
    with browser.new_context(storage_state=role_states["typist"], **support.recorder_context_options(size),
                             **support.theme_context_options(theme)) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        page.goto(editor_url(app_base, SECOND_ID))
        support._wait_loading_overlay_gone(page)
        if size == "390x844":
            hint = page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.")
            expect(hint).to_be_visible()
            expect(page.get_by_test_id("clinic-correction-mount")).to_have_count(0)
            capture(page, f"recorder-only-{size}-{theme}")
            page.goto(f"{app_base}/#/diktat")
            expect(hint).to_be_visible()
            capture(page, f"recorder-only-invalid-{size}-{theme}")
            return
        field = page.get_by_test_id("text")
        expect(field).to_be_editable(timeout=20000)
        assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == "dark")
        capture(page, f"editor-{size}-{theme}")
        field.fill("Synthetischer Entwurf für die Ansicht.")
        page.get_by_test_id("nav-recordings").click()
        guard = page.get_by_role("dialog", name="Schreibplatz verlassen?")
        expect(guard.get_by_role("button", name="Weiter bearbeiten")).to_be_focused()
        for button in guard.get_by_role("button").all():
            assert button.bounding_box()["height"] >= 48
        capture(page, f"departure-{size}-{theme}")
        guard.get_by_role("button", name="Änderungen verwerfen").click()
        expect(page.get_by_test_id("open-link")).to_have_count(2)
        capture(page, f"rows-{size}-{theme}")
        page.get_by_test_id("filter-search").fill("Kein passendes synthetisches Diktat")
        empty = page.get_by_test_id("empty-state")
        expect(empty).to_be_visible()
        reset = page.get_by_test_id("reset")
        expect(reset).to_be_visible()
        reset.scroll_into_view_if_needed()
        capture(page, f"empty-{size}-{theme}")
        reset.click()
        expect(page.get_by_test_id("open-link")).to_have_count(2)
        page.goto(f"{app_base}/#/diktat")
        expect(page.get_by_test_id("clinic-editor-route-error")).to_be_visible()
        capture(page, f"invalid-{size}-{theme}")
