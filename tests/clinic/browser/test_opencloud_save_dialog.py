"""OC-15 browser behaviour on the real document card. Only OpenCloud replies are simulated."""
import re
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import expect

import v8_browser_support as support
from test_tpl_document_tab import _desktop


@pytest.fixture(scope="module")
def document_base(tmp_path_factory):
    seed = """
    from src.clinic import dictation_documents, recording_templates, revisions

    pools.allow(author.id, "pool", pool_id=pool.id, actions=("export",), actor_id=admin.id)
    template = recording_templates.current(dic.recording_type)
    dictation_documents.append(dic.id, None, kind="HUMAN",
        body_markdown="## Synthetische Verlaufsnotiz: 00142",
        transcript_revision_id=revisions.current_revision(dic).id,
        template_id=template.id, author_user_id=author.id)
    db.session.commit()
"""
    source = support.SERVER.replace("server = make_server", seed + "\nserver = make_server")
    assert source != support.SERVER
    with support.serve_app(tmp_path_factory.mktemp("oc-save-dialog"), source) as base:
        yield base


def test_save_dialog_from_saved_document_on_desktop_and_mobile(browser, document_base):
    author = support.login(browser, document_base, support.ROLES["author"])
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
        expect(dlg.get_by_test_id("opencloud-save")).to_be_disabled()
        filename = dlg.get_by_label("Dateiname")
        expect(dlg.get_by_label("Dateiformat")).to_have_value("docx")
        expect(filename).to_have_value(re.compile(r"\.docx$"))
        # The seeded report is not released: hint and suggested addition, saving stays possible.
        expect(dlg.get_by_test_id("opencloud-unreleased")).to_contain_text("Diese Fassung ist noch nicht freigegeben.")
        expect(filename).to_have_value(re.compile(r" \(nicht freigegeben\)\.docx$"))
        filename.fill("Sitzung 00142.docx")
        dlg.get_by_label("Dateiformat").select_option("md")
        expect(filename).to_have_value("Sitzung 00142.md")
        expect(dlg.get_by_role("button", name="Zurück", exact=True)).to_have_count(0)
        dlg.get_by_role("button", name=re.compile("Klinik")).press("Enter")
        expect(dlg.get_by_test_id("opencloud-save")).to_be_disabled()
        expect(dlg.get_by_text("Sie können diesen Ordner ansehen.", exact=False)).to_be_visible()
        expect(dlg.get_by_role("navigation")).to_have_count(0)
        dlg.get_by_role("button", name=re.compile("00142")).click()
        expect(dlg.get_by_test_id("opencloud-path")).to_have_text("Klinik / 00142")
        dlg.get_by_role("button", name="Zurück", exact=True).click()
        expect(dlg.get_by_test_id("opencloud-path")).to_have_text("Klinik")
        dlg.get_by_role("button", name=re.compile("00142")).click()
        expect(filename).to_have_value("Sitzung 00142.md")
        expect(dlg.get_by_test_id("opencloud-save")).to_be_enabled()
        assert all(method == "GET" for method in journal)
        if not mobile:
            dlg.get_by_role("button", name="Abbrechen").click()
            expect(button).to_be_focused()
            assert not posts
            return
        dlg.get_by_label("Dateiformat").select_option("docx")
        expect(filename).to_have_value("Sitzung 00142.docx")
        expect(dlg.get_by_label("Dateiformat")).to_have_value("docx")
        dlg.get_by_test_id("opencloud-save").click()
        expect(page.get_by_role("dialog").get_by_role("link", name="In OpenCloud öffnen")).to_have_attribute(
            "href", "https://example.test/f/123")
        assert len(posts) == 1
        assert {k: posts[0][k] for k in ("folder_id", "format", "filename")} == {
            "folder_id": "test-child", "format": "docx", "filename": "Sitzung 00142.docx"}
        assert dlg.count() == 0  # accessible title changed to the receipt
        receipt = page.get_by_role("dialog", name="Kopie gespeichert")
        expect(receipt.get_by_text("Sitzung 00142.docx", exact=True)).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

    with _desktop(browser, author) as context:
        page = context.new_page()
        support._open_shell_view(page, document_base, "#/aufnahmen")
        listing = page.get_by_test_id("clinic-recordings-view").get_by_test_id("open-link")
        expect(listing).to_have_count(1)
        document_id = listing.get_attribute("data-id")
        assert document_id
        listing.click()
        page.get_by_test_id("clinic-dictation-link-detail").filter(visible=True).click()
        saved = page.request.get(document_base + f"/api/clinic/v1/dictations/{document_id}/document")
        assert saved.ok and saved.json()["may_export"] is True
        exercise(page, False)

    with browser.new_context(storage_state=author, **support.recorder_context_options("390x844")) as context:
        page = context.new_page()
        page.goto(document_base + "/#/aufnahme")
        page.get_by_role("button", name="Gespeichertes Dokument öffnen").click()
        page.locator(f'[data-document-for="{document_id}"]').click()
        expect(page.get_by_test_id("dictation-document").get_by_role("button", name="Bearbeiten")).to_have_count(0)
        exercise(page, True)
