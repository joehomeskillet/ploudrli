"""TPL-08: card «Word-Dokument» from the recording-type template, end to end in the browser.

Owner Q-VIEW-CARDS (2026-11-30): the tabs «Diktat»/«Aufnahme» / «Dokument» became one page of cards.

Synthetic accounts and data only (the V8 seed plus one private «Sitzung» and one synthetic
Word letterhead); no patient data, no local text model. Covers PLAN-templates TPL-08:
the admin saves «Bericht» as version 2 with a letterhead, the author fills the document
by hand, saves it, sees it rendered and downloads Word with the letterhead; the owner of a
private «Sitzung» downloads Markdown and Word; the Sekretariat does not see the private
recording; at 390 px the dictation views show the desktop hint.
"""

from __future__ import annotations

import io
import re

import pytest
from docx import Document
from playwright.sync_api import expect

import v8_browser_support as support

PRIVATE_ID = "00000000-0000-4000-8000-0000000a0801"
LETTERHEAD = "Briefkopf Synthetisch TPL-08"
HEADER = "Klinik Kopfzeile (synthetisch TPL-08)"
FOOTER = "Klinik Fusszeile (synthetisch TPL-08)"
MARK = "DOKUMENT_TEXT"
HINT = "Diese Seite ist nur am Computer verfügbar."
DOCUMENTS = "/api/clinic/v1/dictations/{}/document"

TEMPLATE_V2 = "## Anlass\n\n## Befund\n\n## Beurteilung\n\n## Weiteres Vorgehen\n\n## Nachkontrolle\n"
REPORT_TEXT = (
    "## Anlass\nKontrolle nach **Entzug**.\n\n## Befund\n- Puls ruhig\n- Schlaf *besser*\n\n"
    "## Beurteilung\nStabil.\n\n## Weiteres Vorgehen\nGruppe weiter besuchen.\n\n"
    "## Nachkontrolle\nIn zwei Wochen.\n"
)
SESSION_TEXT = "## Thema\nRückfallprophylaxe in der Gruppe.\n\n## Vereinbarungen\n- Tagebuch führen\n"

SEED = f"""
    import hashlib
    from docx import Document as _Document
    from io import BytesIO as _BytesIO
    from src.clinic.presets import ClinicTemplate
    from src.clinic.models import ClinicDictationSummary
    _letter = _Document()
    _letter.sections[0].header.paragraphs[0].text = {HEADER!r}
    _letter.sections[0].footer.paragraphs[0].text = {FOOTER!r}
    _letter.add_paragraph("Klinik Südhang (synthetisch)")
    _letter.add_paragraph({MARK!r})
    _buffer = _BytesIO()
    _letter.save(_buffer)
    _bytes = _buffer.getvalue()
    db.session.add(ClinicTemplate(scope="system", name={LETTERHEAD!r}, insertion_mark={MARK!r},
                                  content_bytes=_bytes, content_hash=hashlib.sha256(_bytes).hexdigest()))
    private_rec = Recording(user_id=author.id, title="Synthetische Sitzung", status="COMPLETED",
                            original_filename="p.wav")
    db.session.add(private_rec)
    db.session.flush()
    private = ClinicDictation(id={PRIVATE_ID!r}, recording_id=private_rec.id, author_user_id=author.id,
                              configured_recording_type="sitzung", version_counter=0)
    db.session.add(private)
    db.session.flush()
    private_original = ClinicOriginal(dictation_id=private.id, content_hash="p" * 64, size_bytes=1000,
                                      storage_key="orig/" + uuid.uuid4().hex, receipt="stored",
                                      origin_ref="device:synthetic")
    db.session.add(private_original)
    db.session.flush()
    revision = add_asr_revision(private, private_original, "Gruppensitzung zur Rückfallprophylaxe.", "model:synthetic")
    db.session.add(ClinicDictationSummary(dictation_id=private.id, revision_id=revision.id,
                                          body="Die Gruppe besprach die nächsten Schritte."))
    init_audio_revision(private, private_original, 4000)
"""


@pytest.fixture(scope="module")
def document_base(tmp_path_factory):
    source = support.SERVER.replace("server = make_server", SEED + "    db.session.commit()\nserver = make_server")
    assert source != support.SERVER
    with support.serve_app(tmp_path_factory.mktemp("tpl08"), source) as base:
        yield base


@pytest.fixture(scope="module")
def states(browser, document_base):
    return {role: support.login(browser, document_base, email) for role, email in support.ROLES.items()}


def _desktop(browser, state):
    return browser.new_context(storage_state=state, accept_downloads=True, viewport={"width": 1440, "height": 900},
                               **support.theme_context_options("light"))


def _shot(page, name: str) -> None:
    support.OUT_DIR.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=support.OUT_DIR / f"{support.build_commit()}__tpl08-{name}-1440x900-light.png",
                    full_page=True, animations="disabled", caret="hide")


def _docx(download) -> Document:
    return Document(io.BytesIO(download.path().read_bytes()))


def _body_text(document) -> str:
    return "\n".join(p.text for p in document.paragraphs)


def _fill_and_save(page, text: str, version: int) -> None:
    doc = page.get_by_test_id("dictation-document")
    fill = doc.get_by_test_id("document-fill")
    expect(fill).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    fill.click()
    area = doc.get_by_test_id("document-textarea")
    expect(area).to_be_visible()
    area.fill(text)
    expect(doc.get_by_test_id("document-preview").get_by_role("heading").first).to_be_visible()
    _shot(page, f"edit-v{version}")
    with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/document")) as saved:
        doc.get_by_role("button", name="Speichern", exact=True).click()
    assert saved.value.status == 201, saved.value.text()
    expect(doc.get_by_test_id("document-notice")).to_have_text("Das Dokument wurde gespeichert.")
    expect(doc.get_by_test_id("document-basis")).to_contain_text(f"Vorlage Version {version}")


def _open_report_detail(page, base):
    support._open_shell_view(page, base, "#/aufnahmen")
    view = page.get_by_test_id("clinic-recordings-view")
    row = view.locator(f'[data-testid=open-link]:not([data-id="{PRIVATE_ID}"])')
    expect(row).to_have_count(1, timeout=support.SHOW_TIMEOUT_MS)
    row.click()
    expect(page.get_by_test_id("clinic-correction-view")).to_have_attribute(
        "aria-busy", "false", timeout=support.SHOW_TIMEOUT_MS)
    page.get_by_test_id("clinic-dictation-link-detail").filter(visible=True).click()
    detail = page.get_by_test_id("clinic-detail-view")
    expect(detail).to_have_attribute("aria-busy", "false", timeout=support.SHOW_TIMEOUT_MS)
    return detail


def test_admin_template_v2_then_author_fills_saves_views_and_downloads_word(browser, document_base, states):
    base = document_base
    with _desktop(browser, states["admin"]) as context:
        page = context.new_page()
        page.goto(base + "/admin#/system/diktatvorlagen")
        section = page.get_by_test_id("clinic-recording-templates")
        expect(section.get_by_role("heading", name="Diktatvorlagen", exact=True)).to_be_visible(
            timeout=support.SHOW_TIMEOUT_MS)
        section.get_by_test_id("rt-type-bericht").click()
        editor = section.get_by_test_id("rt-editor")
        expect(editor.get_by_role("heading", name="Vorlage «Bericht»")).to_be_visible()
        expect(editor).to_contain_text("Aktuell Version 1")
        editor.get_by_test_id("rt-markdown").fill(TEMPLATE_V2)
        editor.get_by_test_id("rt-letterhead").select_option(label=LETTERHEAD + " (Version 1)")
        expect(editor.get_by_test_id("rt-issue")).to_have_count(0)
        with page.expect_response(lambda r: r.request.method == "PUT" and r.url.endswith("/recording-templates/bericht")) as put:
            editor.get_by_test_id("rt-save").click()
        assert put.value.status == 200, put.value.text()
        expect(editor.get_by_test_id("rt-saved")).to_have_text("Gespeichert als Version 2.")
        expect(section.get_by_test_id("rt-type-bericht")).to_contain_text("Version 2")
        _shot(page, "admin-template-v2")

    with _desktop(browser, states["author"]) as context:
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        detail = _open_report_detail(page, base)
        # Owner Q-VIEW-CARDS: no tabs; the Word-Dokument card is on the page next to the dictation details.
        expect(detail.get_by_role("tablist")).to_have_count(0)
        expect(detail.get_by_test_id("detail-playback")).to_be_visible()
        doc = detail.get_by_test_id("dictation-document")
        expect(doc.get_by_role("heading", name="Word-Dokument «Bericht»", exact=True)).to_be_visible()
        expect(doc.get_by_test_id("document-template")).to_contain_text("Nachkontrolle",
                                                                         timeout=support.SHOW_TIMEOUT_MS)
        _shot(page, "report-empty")
        _fill_and_save(page, REPORT_TEXT, 2)
        view = doc.get_by_test_id("document-view")
        for heading in ("Anlass", "Befund", "Beurteilung", "Weiteres Vorgehen", "Nachkontrolle"):
            expect(view.get_by_role("heading", name=heading, exact=True)).to_be_visible()
        expect(view.locator("strong", has_text="Entzug")).to_be_visible()
        expect(view.get_by_role("listitem")).to_have_count(2)
        expect(view).not_to_contain_text("##")
        _shot(page, "report-ready")

        word = doc.get_by_test_id("document-word")
        expect(word).to_have_text("Word herunterladen")
        with page.expect_download() as download:
            word.click()
        assert download.value.suggested_filename.startswith("Bericht ")
        assert download.value.suggested_filename.endswith(".docx")
        document = _docx(download.value)
        assert document.sections[0].header.paragraphs[0].text == HEADER
        assert document.sections[0].footer.paragraphs[0].text == FOOTER
        body = _body_text(document)
        assert "Klinik Südhang (synthetisch)" in body
        assert MARK not in body
        for heading in ("Anlass", "Befund", "Beurteilung", "Weiteres Vorgehen", "Nachkontrolle"):
            assert heading in body
        assert "In zwei Wochen." in body
        assert "ENTWURF" in body  # the bound transcript revision is not released
        assert errors == []


def test_private_owner_downloads_markdown_and_word(browser, document_base, states):
    base = document_base
    with _desktop(browser, states["author"]) as context:
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        support._open_shell_view(page, base, "#/aufnahmen")
        row = page.get_by_test_id("clinic-recordings-view").locator(f'[data-testid=open-link][data-id="{PRIVATE_ID}"]')
        expect(row).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        row.click()
        view = page.get_by_test_id("clinic-private-recording")
        expect(view).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        # Owner Q-VIEW-CARDS: no tabs; player, card «Text», summary and card «Word-Dokument» on one page.
        expect(view.get_by_role("tablist")).to_have_count(0)
        expect(view.get_by_role("heading", name="Text", exact=True)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        text_download = view.get_by_test_id("private-text-download")
        doc = view.get_by_test_id("dictation-document")
        expect(doc.get_by_role("heading", name="Word-Dokument «Sitzung»", exact=True)).to_be_visible()
        # ICON-02 (DM-06): before a document exists, only the document card carries the filled action.
        expect(text_download).not_to_have_class(re.compile(r"\bprimary\b"))
        expect(view.locator("button.primary:visible")).to_have_count(1)
        expect(doc.locator("button.primary:visible")).to_have_count(1)
        _fill_and_save(page, SESSION_TEXT, 1)
        # DD-11: editing the saved document is primary, while downloads remain secondary.
        expect(text_download).not_to_have_class(re.compile(r"\bprimary\b"))
        expect(doc.get_by_role("button", name="Dokument bearbeiten", exact=True)).to_have_class(
            re.compile(r"\bprimary\b"))
        expect(doc.get_by_test_id("document-word")).not_to_have_class(re.compile(r"\bprimary\b"))
        expect(doc.get_by_test_id("document-view").get_by_role("heading", name="Vereinbarungen")).to_be_visible()
        expect(doc.get_by_role("button", name="Senden")).to_have_count(0)
        _shot(page, "private-ready")

        # Persona f1-08: Word stays visible; Text and Markdown are under «Weitere Formate».
        more = doc.get_by_test_id("document-more-formats")
        expect(doc.get_by_test_id("document-word")).to_be_visible()
        expect(more.get_by_test_id("private-text-download")).to_have_count(1)
        expect(view.get_by_test_id("private-text-download")).to_have_count(1)
        formats = doc.get_by_role("button", name="Weitere Formate", exact=True)
        formats.focus()
        word_position = doc.get_by_test_id("document-word").bounding_box()
        formats.press("Enter")
        expect(more.and_(page.locator("dialog.clinic-dialog:modal"))).to_be_visible()
        expect(more.get_by_role("button", name="Schliessen")).to_be_focused()
        assert doc.get_by_test_id("document-word").bounding_box() == word_position
        expect(more.get_by_test_id("private-text-download")).to_be_visible()
        with page.expect_download() as markdown:
            doc.get_by_role("button", name="Markdown herunterladen", exact=True).click()
        assert markdown.value.suggested_filename.startswith("Sitzung ")
        assert markdown.value.suggested_filename.endswith(".md")
        assert markdown.value.path().read_text(encoding="utf-8") == SESSION_TEXT
        page.keyboard.press("Escape")
        expect(formats).to_be_focused()

        with page.expect_download() as word:
            doc.get_by_test_id("document-word").click()
        assert word.value.suggested_filename.startswith("Sitzung ")
        assert word.value.suggested_filename.endswith(".docx")
        body = _body_text(_docx(word.value))
        assert "Rückfallprophylaxe in der Gruppe." in body
        assert "Tagebuch führen" in body
        assert "ENTWURF" not in body  # private types never carry the draft mark
        assert errors == []


@pytest.mark.parametrize("width", (820, 1280, 1440))
def test_private_result_uses_the_available_width(browser, document_base, states, width):
    with _desktop(browser, states["author"]) as context:
        page = context.new_page()
        page.set_viewport_size({"width": width, "height": 900})
        support._open_shell_view(page, document_base, "#/aufnahmen")
        page.locator(f'[data-testid=open-link][data-id="{PRIVATE_ID}"]').click()
        result = page.get_by_test_id("clinic-private-recording")
        text = result.get_by_role("region", name="Text", exact=True)
        summary = result.locator("details", has=page.get_by_text("Zusammenfassung", exact=True))
        document = result.get_by_test_id("dictation-document")
        for card in (text, summary, document):
            expect(card).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        expect(summary).to_contain_text("Die Gruppe besprach die nächsten Schritte.")

        frame = result.bounding_box()
        transcript, overview, word = [card.bounding_box() for card in (text, summary, document)]
        assert frame["width"] >= width * 0.9
        assert result.evaluate("el => el.scrollWidth <= el.clientWidth")
        if width >= 1024:
            assert abs(word["y"] - transcript["y"]) <= 1
            assert word["x"] >= transcript["x"] + transcript["width"]
            assert abs(overview["x"] - transcript["x"]) <= 1
            assert overview["y"] >= transcript["y"] + transcript["height"]
        else:
            assert word["y"] >= overview["y"] + overview["height"]
            assert word["width"] >= frame["width"] * 0.95


def test_sekretariat_does_not_see_the_private_recording(browser, document_base, states):
    base = document_base
    with _desktop(browser, states["typist"]) as context:
        page = context.new_page()
        support._open_shell_view(page, base, "#/aufnahmen")
        view = page.get_by_test_id("clinic-recordings-view")
        expect(view.get_by_test_id("total-count")).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        expect(view.locator(f'[data-id="{PRIVATE_ID}"]')).to_have_count(0)
        expect(view).not_to_contain_text("Synthetische Sitzung")
        support._open_shell_view(page, base, "#/arbeitsliste")
        worklist = page.get_by_test_id("clinic-worklist-view")
        expect(worklist.locator("[data-row]")).to_have_count(1, timeout=support.SHOW_TIMEOUT_MS)
        expect(worklist.locator(f'[data-id="{PRIVATE_ID}"]')).to_have_count(0)
        listed = page.request.get(base + "/api/clinic/v1/recordings")
        assert listed.ok
        assert PRIVATE_ID not in {row.get("dictation_id") for row in listed.json()["items"]}
        assert page.request.get(base + DOCUMENTS.format(PRIVATE_ID)).status == 404


@pytest.mark.parametrize("route", ("#/diktat/details", "#/diktat/privat"))
def test_phone_width_shows_the_desktop_hint(browser, document_base, states, route):
    with browser.new_context(storage_state=states["author"], **support.recorder_context_options("390x844"),
                             **support.theme_context_options("light")) as context:
        page = context.new_page()
        page.goto(document_base + "/" + route)
        expect(page.get_by_role("heading", name=HINT, exact=True)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        expect(page.get_by_test_id("dictation-document")).to_have_count(0)
        expect(page.get_by_role("tab", name="Dokument")).to_have_count(0)
