"""OC-15 browser behaviour on the real document card. Only OpenCloud replies are simulated."""
import re
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect

import v8_browser_support as support
from test_tpl_document_tab import PRIVATE_ID, SESSION_TEXT, _desktop, document_base, states


def test_save_dialog_from_saved_document_on_desktop_and_mobile(browser, document_base, states):
    posts = []
    journal = []

    def reply(route):
        request = route.request
        url = urlsplit(request.url)
        journal.append(request.method)
        root = {"id": "test-root", "label": "Klinik", "kind": "project", "canWrite": False}
        child = {"id": "test-child", "label": "00142", "canWrite": True}
        if url.path.endswith("/connection"):
            data = {"enabled": True, "connected": True}
        elif url.path.endswith("/targets"):
            data = {"items": [root], "cursor": None}
        elif url.path.endswith("/folders"):
            at_root = parse_qs(url.query)["parent"] == ["test-root"]
            data = {"here": root if at_root else child, "trail": [root] if at_root else [root, child],
                    "items": [child] if at_root else [], "cursor": None}
        else:
            assert request.method == "POST" and url.path.endswith("/opencloud")
            body = request.post_data_json
            posts.append(body)
            data = {"state": "saved", "filename": body["filename"], "open_url": "https://example.test/f/123"}
        route.fulfill(json=data)

    def exercise(page, mobile):
        page.route(re.compile(r"/api/clinic/v1/.*opencloud"), reply)
        card = page.get_by_test_id("dictation-document")
        button = card.get_by_test_id("document-opencloud")
        expect(button).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        button.click()
        dlg = page.get_by_role("dialog", name="In OpenCloud speichern")
        expect(dlg).to_be_visible()
        dlg.get_by_role("button", name=re.compile("Klinik")).click()
        expect(dlg.get_by_test_id("opencloud-save")).to_be_disabled()
        expect(dlg.get_by_text("Sie können diesen Ordner ansehen.", exact=False)).to_be_visible()
        dlg.get_by_role("button", name=re.compile("00142")).click()
        expect(dlg.get_by_test_id("opencloud-path")).to_have_text("Klinik / 00142")
        assert all(method == "GET" for method in journal)
        if not mobile:
            dlg.get_by_role("button", name="Abbrechen").click()
            expect(button).to_be_focused()
            assert not posts
            return
        dlg.get_by_label("Dateiformat").select_option("docx")
        dlg.get_by_label("Dateiname").fill("Sitzung 00142.docx")
        dlg.get_by_test_id("opencloud-save").click()
        expect(page.get_by_role("dialog").get_by_role("link", name="In OpenCloud öffnen")).to_have_attribute(
            "href", "https://example.test/f/123")
        assert len(posts) == 1
        assert {k: posts[0][k] for k in ("folder_id", "format", "filename")} == {
            "folder_id": "test-child", "format": "docx", "filename": "Sitzung 00142.docx"}
        assert dlg.count() == 0  # accessible title changed to the receipt
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

    with _desktop(browser, states["author"]) as context:
        page = context.new_page()
        support._open_shell_view(page, document_base, "#/aufnahmen")
        page.locator(f'[data-testid=open-link][data-id="{PRIVATE_ID}"]').click()
        card = page.get_by_test_id("dictation-document")
        card.get_by_test_id("document-fill").click()
        card.get_by_test_id("document-textarea").fill(SESSION_TEXT)
        card.get_by_role("button", name="Speichern", exact=True).click()
        expect(card.get_by_test_id("document-basis")).to_be_visible()
        exercise(page, False)

    with browser.new_context(storage_state=states["author"], **support.recorder_context_options("390x844")) as context:
        page = context.new_page()
        page.goto(document_base + "/#/aufnahme")
        page.get_by_role("button", name="Gespeichertes Dokument öffnen").click()
        page.locator(f'[data-document-for="{PRIVATE_ID}"]').click()
        expect(page.get_by_test_id("dictation-document").get_by_role("button", name="Bearbeiten")).to_have_count(0)
        exercise(page, True)
