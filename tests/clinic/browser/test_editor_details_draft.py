"""LY-17 browser checks against the synthetic clinic app."""

import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

import v8_browser_support as support
from test_editor_resize_draft import BASE_TEXT, HINT, POINTER, _open_editor

DRAFT = "  Synthetischer Entwurf.\nZweite Zeile mit Umlaut: ä.  "


def test_details_return_and_reload_draft(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["author"], viewport={"width": 1280, "height": 720}) as context:
        context.add_init_script(POINTER)
        page = context.new_page()
        support._show_recordings(page, app_base)
        dictation = _open_editor(page)
        editor = page.get_by_test_id("clinic-correction-mount")
        text = editor.get_by_test_id("text")
        trigger = editor.get_by_test_id("clinic-dictation-link-detail")
        details = page.get_by_test_id("clinic-dictation-mount")
        back = details.get_by_role("button", name="Zurück zum Editor", exact=True)
        writes = []
        page.on("request", lambda req: writes.append(req.url) if req.method != "GET"
                and f"/dictations/{dictation}/" in req.url
                and any(part in req.url for part in ("/correction/save", "/leases"))
                and not req.url.endswith("/leases/renew") else None)

        text.fill(DRAFT)
        trigger.click()
        expect(back).to_be_focused()
        expect(editor).to_have_attribute("inert", "")
        expect(details.get_by_test_id("full-dictation-id")).to_have_count(0)
        author_page, author_details = page, details
        with browser.new_context(storage_state=role_states["admin"], viewport={"width": 1280, "height": 720}) as admin:
            page = admin.new_page()
            support._show_recordings(page, app_base)
            page.locator(f'[data-testid="open-link"][data-id="{dictation}"]').click()
            page.get_by_test_id("clinic-dictation-link-detail").click()
            details = page.get_by_test_id("clinic-dictation-mount")
            expect(details.get_by_test_id("full-dictation-id")).to_have_text(dictation)
        page, details = author_page, author_details
        expect(text).to_have_value(DRAFT)
        back.click()
        expect(trigger).to_be_focused()
        expect(text).to_have_value(DRAFT)
        page.evaluate("history.forward()")
        expect(back).to_be_focused()
        page.keyboard.press("Escape")
        expect(trigger).to_be_focused()
        expect(text).to_have_value(DRAFT)
        trigger.click()
        page.set_viewport_size({"width": 390, "height": 844})
        expect(page.get_by_role("heading", name=HINT)).to_be_visible()
        expect(details).to_be_hidden()
        page.set_viewport_size({"width": 1280, "height": 720})
        expect(text).to_be_editable()
        expect(text).to_have_value(DRAFT)
        assert writes == []

        reload = editor.get_by_test_id("reload")
        prompt = page.get_by_role("dialog", name="Text neu laden?")
        keep = prompt.get_by_role("button", name="Weiter bearbeiten")
        discard = prompt.get_by_role("button", name="Änderungen verwerfen und neu laden")
        for keyboard in (False, True):
            reload.click()
            expect(keep).to_be_focused()
            if keyboard:
                page.keyboard.press("Escape")
            else:
                keep.click()
            expect(reload).to_be_focused()
            expect(text).to_have_value(DRAFT)
        path = f"**/dictations/{dictation}/correction"
        page.route(path, lambda route: route.fulfill(status=500, json={"message": "Synthetischer Fehler"}))
        reload.click()
        discard.click()
        expect(editor.get_by_test_id("reload-status")).to_contain_text("Ihr Text bleibt erhalten")
        expect(reload).to_be_focused()
        expect(text).to_be_editable()
        expect(text).to_have_value(DRAFT)
        text.fill(DRAFT + "Weiter.")
        page.unroute(path)
        reload.click()
        discard.click()
        expect(text).to_have_value(BASE_TEXT)
        expect(reload).to_be_focused()
        expect(editor.get_by_test_id("reload-status")).to_have_text("Aktueller Text geladen.")
        reload.click()
        expect(prompt).to_be_hidden()
        expect(text).to_have_value(BASE_TEXT)
        assert writes == []


def test_word_dialog_suspends_with_editor(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["author"], viewport={"width": 1280, "height": 720}) as context:
        context.add_init_script(POINTER)
        page = context.new_page()
        support._show_recordings(page, app_base)
        _open_editor(page)
        text = page.get_by_test_id("text")
        original = text.input_value()
        text.select_text()
        text.press("Control+Alt+p")
        dialog = page.get_by_role("dialog", name="Wort hinzufügen")
        expect(dialog).to_be_visible()
        written = dialog.get_by_label("Schreibweise")
        written.fill("Synthetisches Wort")
        page.set_viewport_size({"width": 390, "height": 844})
        expect(dialog).to_be_hidden()
        expect(page.get_by_role("link", name="Zur Aufnahme")).to_be_enabled()
        page.set_viewport_size({"width": 1280, "height": 720})
        expect(dialog).to_be_visible()
        expect(written).to_have_value("Synthetisches Wort")
        page.keyboard.press("Escape")
        expect(dialog).to_be_hidden()
        expect(text).to_be_focused()
        expect(text).to_have_value(original)


def test_details_explicit_edit_waits_for_save(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["author"], viewport={"width": 1280, "height": 720}) as context:
        page = context.new_page()
        support._show_recordings(page, app_base)
        dictation = _open_editor(page)
        text = page.get_by_test_id("text")
        trigger = page.get_by_test_id("clinic-dictation-link-detail")
        details = page.get_by_test_id("clinic-dictation-mount")
        edit = details.locator('.clinic-lease').get_by_role('button', name='Übernehmen und bearbeiten', exact=True)
        writes = []
        api = f"/dictations/{dictation}"
        page.on("request", lambda req: writes.append(req.url.split(api)[1]) if req.method == "POST"
                and api in req.url and req.url.endswith(("/correction/save", "/leases/release", "/leases")) else None)
        original = text.input_value()
        draft = original + "\n" + DRAFT
        text.fill(draft)
        trigger.click()
        page.route(f"**{api}/correction/save", lambda route: route.fulfill(status=422, json={}), times=1)
        edit.click()
        expect(details.get_by_role("alert")).to_contain_text("Kehren Sie zum Editor zurück")
        assert writes == ["/correction/save"]
        page.keyboard.press("Escape")
        expect(trigger).to_be_focused()
        expect(text).to_have_value(draft)
        trigger.click()
        with page.expect_response(lambda res: res.request.method == "POST" and res.url.endswith(api + "/leases")) as acquired:
            edit.click()
        assert acquired.value.ok
        assert writes == ["/correction/save", "/correction/save", "/leases/release", "/leases"]
        expect(text).to_have_count(0)
        details.get_by_test_id("clinic-dictation-back").click()
        expect(page.get_by_test_id("open-link")).to_have_count(1)


def test_details_metadata_waits_for_editor_departure(browser, tmp_path):
    server = support.SERVER.replace(
        "server = make_server(",
        '    pools.allow(author.id, "own", actor_id=admin.id, actions=("rename",))\n'
        "server = make_server(",
        1,
    )
    with support.serve_app(tmp_path, server) as base, browser.new_context(
        storage_state=support.login(browser, base, support.ROLES["author"]),
        viewport={"width": 1280, "height": 720},
    ) as context:
        page = context.new_page()
        support._show_recordings(page, base)
        dictation = _open_editor(page)
        text = page.get_by_test_id("text")
        trigger = page.get_by_test_id("clinic-dictation-link-detail")
        details = page.get_by_test_id("clinic-dictation-mount")
        edit = details.get_by_role("button", name="Angaben bearbeiten")
        dialog = details.get_by_role("dialog", name="Diktatangaben bearbeiten")
        api = f"/dictations/{dictation}"
        draft = text.input_value() + "\n" + DRAFT
        text.fill(draft)
        trigger.click()
        page.route(f"**{api}/correction/save", lambda route: route.fulfill(status=422, json={}), times=1)
        edit.click()
        expect(details.get_by_role("alert")).to_contain_text("Kehren Sie zum Editor zurück")
        expect(dialog).to_be_hidden()
        page.keyboard.press("Escape")
        expect(trigger).to_be_focused()
        expect(text).to_have_value(draft)

        trigger.click()
        edit.click()
        expect(dialog).to_be_visible()
        expect(text).to_have_count(0)
        dialog.get_by_label("Titel").fill("Synthetischer neuer Titel")
        with page.expect_response(lambda res: res.request.method == "POST" and res.url.endswith(api + "/metadata")) as saved:
            dialog.get_by_role("button", name="Speichern", exact=True).click()
        assert saved.value.ok, saved.value.text()
        expect(details.get_by_text("Diktatangaben gespeichert.", exact=True)).to_be_visible()
        assert page.request.get(base + "/api/clinic/v1" + api + "/correction").json()["text"] == draft


def capture(page, stem):
    folder = os.environ.get("LY17_ARTIFACTS")
    if not folder:
        return
    path = Path(folder) / stem
    page.screenshot(path=path.with_suffix(".png"), animations="disabled")
    html = page.evaluate(r"""() => {
        const copy = document.documentElement.cloneNode(true);
        copy.querySelectorAll('script, [name*=csrf]').forEach(el => el.remove());
        copy.querySelectorAll('link[href^="/static/"], [src^="/static/"]').forEach(el => {
            const attr = el.tagName === 'LINK' ? 'href' : 'src';
            el.setAttribute(attr, '../..' + el.getAttribute(attr));
        });
        const fields = document.querySelectorAll('textarea');
        copy.querySelectorAll('textarea').forEach((el, i) => { el.textContent = fields[i].value; });
        if (document.querySelector('dialog:modal')) {
            copy.querySelectorAll('dialog[open]').forEach(el => { el.style.position = 'fixed'; });
        }
        return '<!doctype html>\n' + copy.outerHTML;
    }""")
    path.with_suffix(".html").write_text(html, encoding="utf-8")


@pytest.mark.parametrize("size", ("1440x900", "1280x720", "390x844"))
@pytest.mark.parametrize("theme", support.THEMES)
def test_details_reload_visual_states(browser, app_base, role_states, size, theme):
    with browser.new_context(storage_state=role_states["author"], **support.recorder_context_options(size),
                             **support.theme_context_options(theme)) as context:
        context.add_init_script(support.theme_init_script(theme))
        page = context.new_page()
        support._open_shell_view(page, app_base, "#/aufnahmen")
        suffix = f"{size}-{theme}"
        assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == "dark")
        if size == "390x844":
            expect(page.get_by_role("heading", name=HINT)).to_be_visible()
            expect(page.get_by_test_id("clinic-correction-mount")).to_have_count(0)
            capture(page, f"recorder-only-{suffix}")
            return
        rows = page.get_by_test_id("open-link")
        expect(rows).to_have_count(1)
        capture(page, f"rows-{suffix}")
        search = page.get_by_test_id("filter-search")
        search.fill("Kein passendes synthetisches Diktat")
        empty = page.get_by_test_id("empty-state")
        expect(empty).to_be_visible()
        empty.get_by_role("button").scroll_into_view_if_needed()
        capture(page, f"empty-{suffix}")
        empty.get_by_role("button").click()
        _open_editor(page)
        editor = page.get_by_test_id("clinic-correction-mount")
        trigger = editor.get_by_test_id("clinic-dictation-link-detail")
        trigger.click()
        details = page.get_by_test_id("clinic-dictation-mount")
        expect(details.get_by_test_id("detail-header")).to_be_visible()
        capture(page, f"details-{suffix}")
        details.get_by_test_id("clinic-dictation-back").click()
        expect(trigger).to_be_focused()
        text = editor.get_by_test_id("text")
        stored = text.input_value()
        text.fill(DRAFT)
        editor.get_by_test_id("reload").click()
        prompt = page.get_by_role("dialog", name="Text neu laden?")
        expect(prompt.get_by_role("button", name="Weiter bearbeiten")).to_be_focused()
        for button in prompt.get_by_role("button").all():
            assert button.bounding_box()["height"] >= 48
        capture(page, f"reload-{suffix}")
        prompt.get_by_role("button", name="Änderungen verwerfen und neu laden").click()
        expect(text).to_have_value(stored)
        expect(editor.get_by_test_id("reload-status")).to_have_text("Aktueller Text geladen.")
        page.get_by_test_id("clinic-correction-back").click()
        expect(rows).to_have_count(1)
