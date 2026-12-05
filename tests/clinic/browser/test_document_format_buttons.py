"""Markdown toolbar of the Word-document editor (owner order 2026-12-04 «Integrierter Markdown-Editor»).

The toolbar replaces the written buttons «Überschrift», «Aufzählung», «Fett» and their hint text (owner
decision of the same morning). It runs on the private page /#/diktat/privat that the order names and on
the dictation detail page, which mounts the same component. Synthetic seed only: the V8 seed plus the
private «Sitzung» of test_tpl_document_tab. The shortcuts are local to the text field; the recorder
bindings in src/clinic/key_bindings.py are Alt+Shift. Toolbar edits go through execCommand("insertText"),
so Strg+Z, Strg+Y and the buttons «Rückgängig»/«Wiederholen» use the field's own undo history.
"""

from __future__ import annotations

import io
from pathlib import Path
import zipfile

from docx import Document
import pytest
from playwright.sync_api import expect

import v8_browser_support as support
from test_tpl_document_tab import PRIVATE_ID, SEED

ROOT = Path(__file__).resolve().parents[3]
SHOTS = ROOT / ".wp" / "shots" / "md-toolbar"
FORMER_HINT = "Die Knöpfe setzen"
TOOLS = (
    ("h1", "Überschrift 1"), ("h2", "Überschrift 2"), ("h3", "Überschrift 3"),
    ("bold", "Fett"), ("italic", "Kursiv"), ("strike", "Durchgestrichen"),
    ("bullet", "Aufzählung"), ("number", "Nummerierte Liste"), ("task", "Checkliste"), ("quote", "Zitat"),
    ("rule", "Trennlinie"), ("undo", "Rückgängig"), ("redo", "Wiederholen"),
)
DOCUMENT = (
    "# Bericht\n## Plan\n### Details\n\n"
    "Puls **ruhig**, Schlaf *besser*, Dosis ~~5 mg~~ 4 mg.\n\n"
    "- Gruppe\n- Tagebuch\n\n"
    "1. Termin\n2. Kontrolle\n\n"
    "- [ ] Bericht senden\n- [x] Rezept\n\n"
    "> Synthetischer Hinweis\n\n"
    "---\n"
    "Ende."
)


@pytest.fixture(scope="module")
def toolbar_base(tmp_path_factory):
    source = support.SERVER.replace("server = make_server", SEED + "    db.session.commit()\nserver = make_server")
    assert source != support.SERVER
    with support.serve_app(tmp_path_factory.mktemp("md-toolbar"), source) as base:
        yield base


@pytest.fixture(scope="module")
def author(browser, toolbar_base):
    return support.login(browser, toolbar_base, support.ROLES["author"])


def _context(browser, state, width: int = 1440, theme: str = "light"):
    context = browser.new_context(storage_state=state, accept_downloads=True, viewport={"width": width, "height": 900},
                                  **support.theme_context_options(theme))
    context.add_init_script(support.theme_init_script(theme))
    return context


def _private_document(page, base):
    support._open_shell_view(page, base, "#/aufnahmen")
    row = page.get_by_test_id("clinic-recordings-view").locator(f'[data-testid=open-link][data-id="{PRIVATE_ID}"]')
    expect(row).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    row.click()
    view = page.get_by_test_id("clinic-private-recording")
    expect(view).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    assert "#/diktat/privat" in page.url
    return view.get_by_test_id("dictation-document")


def _detail_document(page, base):
    support._open_shell_view(page, base, "#/aufnahmen")
    row = page.get_by_test_id("clinic-recordings-view").locator(f'[data-testid=open-link]:not([data-id="{PRIVATE_ID}"])')
    expect(row).to_have_count(1, timeout=support.SHOW_TIMEOUT_MS)
    row.click()
    expect(page.get_by_test_id("clinic-correction-view")).to_have_attribute(
        "aria-busy", "false", timeout=support.SHOW_TIMEOUT_MS)
    page.get_by_test_id("clinic-dictation-link-detail").filter(visible=True).click()
    detail = page.get_by_test_id("clinic-detail-view")
    expect(detail).to_have_attribute("aria-busy", "false", timeout=support.SHOW_TIMEOUT_MS)
    return detail.get_by_test_id("dictation-document")


def _open_editor(doc):
    fill = doc.get_by_test_id("document-fill")
    change = doc.get_by_role("button", name="Dokument bearbeiten", exact=True)
    expect(fill.or_(change)).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
    (fill if fill.is_visible() else change).click()
    expect(doc.get_by_test_id("document-toolbar")).to_be_visible()
    return doc.get_by_test_id("document-textarea")


def _select(area, start: int, end: int) -> None:
    area.evaluate("(el, range) => { el.focus(); el.setSelectionRange(range[0], range[1]); }", [start, end])


def _select_text(area, text: str) -> None:
    start = area.input_value().rindex(text)
    _select(area, start, start + len(text))


def _caret_to_end(area) -> None:
    area.evaluate("el => { el.focus(); el.setSelectionRange(el.value.length, el.value.length); }")


def _selection(area) -> list[int]:
    return area.evaluate("el => [el.selectionStart, el.selectionEnd]")


def _box(locator) -> dict:
    box = locator.bounding_box()
    assert box is not None
    return box


def _tool(doc, kind: str):
    return doc.get_by_test_id("document-format-" + kind)


def _shot(locator, name: str) -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    locator.scroll_into_view_if_needed()
    locator.screenshot(path=str(SHOTS / name), animations="disabled", caret="hide")


@pytest.mark.parametrize("where,width,one_row", [
    ("private", 1920, True), ("private", 1440, True), ("private", 1366, True), ("private", 1280, True),
    ("private", 1024, False), ("detail", 1440, True), ("detail", 1280, True), ("detail", 1024, True),
])
def test_toolbar_and_field_are_one_frame_with_the_preview_on_the_right(browser, toolbar_base, author, where, width,
                                                                       one_row):
    with _context(browser, author, width) as context:
        page = context.new_page()
        doc = (_private_document if where == "private" else _detail_document)(page, toolbar_base)
        area = _open_editor(doc)
        expect(doc).not_to_contain_text(FORMER_HINT)
        expect(doc.locator("#cdoc-help")).to_have_count(0)
        expect(area).not_to_have_attribute("aria-describedby", "cdoc-help")

        frame, toolbar = doc.get_by_test_id("document-editor"), doc.get_by_test_id("document-toolbar")
        buttons = toolbar.get_by_role("button")
        expect(buttons).to_have_count(len(TOOLS))
        # All boxes from one layout pass, so a late scroll or image load cannot shift one against another.
        boxes = doc.evaluate("""el => { const box = (n) => { const r = n.getBoundingClientRect();
                return { x: r.x, y: r.y, width: r.width, height: r.height }; };
            const q = (id) => el.querySelector('[data-testid=' + id + ']');
            return { frame: box(q('document-editor')), toolbar: box(q('document-toolbar')), field: box(q('document-textarea')),
                     preview: box(q('document-preview')),
                     buttons: [...q('document-toolbar').querySelectorAll('button')].map(box) }; }""")
        frame_box, bar, field, preview = boxes["frame"], boxes["toolbar"], boxes["field"], boxes["preview"]
        print(where, width, {"frame": frame_box, "toolbar": bar, "field": field, "preview": preview})
        # One frame: the toolbar sits on the frame's top edge, the field right below it, both inside the frame.
        # A 1 px shadow under the toolbar is the quiet line between them. Only a private page narrower than about 1200 px
        # leaves the field less than one row (the preview keeps 160 px); there the row wraps inside the frame.
        assert bar["height"] <= (36 if one_row else 72), (where, width, bar)
        assert abs(bar["y"] - frame_box["y"] - 1) <= 1 and abs(bar["x"] - frame_box["x"] - 1) <= 1
        assert abs(bar["width"] - (frame_box["width"] - 2)) <= 1
        assert abs(field["y"] - (bar["y"] + bar["height"])) <= 1
        assert field["y"] + field["height"] <= frame_box["y"] + frame_box["height"]
        assert preview["x"] >= frame_box["x"] + frame_box["width"], "the preview stays on the right"
        styles = frame.evaluate("""el => { const s = (n) => getComputedStyle(n); const bar = el.firstElementChild;
            const field = el.querySelector('textarea');
            return [s(el).borderTopWidth, s(el).borderTopStyle, s(bar).borderBottomWidth, s(bar).boxShadow,
                    s(field).borderTopWidth, s(field).borderLeftWidth]; }""")
        assert styles[:3] == ["1px", "solid", "0px"] and styles[3].endswith("0px 1px 0px 0px"), styles
        assert styles[4:] == ["0px", "0px"], styles

        for index, (kind, label) in enumerate(TOOLS):
            button = buttons.nth(index)
            expect(button).to_have_attribute("data-testid", "document-format-" + kind)
            expect(button).to_have_accessible_name(label)
            expect(button).to_have_text("")
            expect(button.locator("svg")).to_have_count(1)
            box = boxes["buttons"][index]
            assert 24 <= box["width"] <= 32 and 24 <= box["height"] <= 32, (kind, box)
            assert bar["x"] <= box["x"] and box["x"] + box["width"] <= bar["x"] + bar["width"], (kind, box)
            assert bar["y"] <= box["y"] and box["y"] + box["height"] <= bar["y"] + bar["height"], (kind, box)
        assert doc.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        if where == "private" and width in (1440, 1280, 1024):
            _shot(doc, f"private-{width}x900-light.png")


CASES = (
    # kind, text, selection, expected text, expected selection, what the preview shows
    ("h1", "Befund", (3, 3), "# Befund", (5, 5), "h3"),
    ("h2", "# Befund", (5, 5), "## Befund", (6, 6), "h3"),
    ("h3", "Befund", (6, 6), "### Befund", (10, 10), "h3"),
    ("bold", "Puls ruhig", (5, 10), "Puls **ruhig**", (7, 12), "strong"),
    ("italic", "Puls ruhig", (5, 10), "Puls *ruhig*", (6, 11), "em"),
    ("strike", "Puls ruhig", (5, 10), "Puls ~~ruhig~~", (7, 12), "del"),
    ("bullet", "Schlaf\nAppetit", (0, 14), "- Schlaf\n- Appetit", (0, 18), "ul > li"),
    ("number", "Schlaf\nAppetit", (0, 14), "1. Schlaf\n2. Appetit", (0, 20), "ol > li"),
    ("task", "Schlaf\nAppetit", (0, 14), "- [ ] Schlaf\n- [ ] Appetit", (0, 26), "li.task [aria-label=offen]"),
    ("quote", "Hinweis", (2, 2), "> Hinweis", (4, 4), "blockquote"),
    ("rule", "Text", (4, 4), "Text\n\n---\n", (10, 10), "hr"),
)


def test_each_tool_writes_markdown_keeps_the_selection_and_updates_the_preview(browser, toolbar_base, author):
    with _context(browser, author) as context:
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        doc = _private_document(page, toolbar_base)
        area = _open_editor(doc)
        preview = doc.get_by_test_id("document-preview")
        for kind, text, (start, end), expected, selection, shown in CASES:
            area.fill(text)
            if not text.startswith("#"):
                expect(preview.locator(shown)).to_have_count(0)
            _select(area, start, end)
            _tool(doc, kind).click()
            expect(area).to_have_value(expected)
            assert _selection(area) == list(selection), kind
            assert area.evaluate("el => document.activeElement === el"), kind
            expect(preview.locator(shown).first).to_be_visible()
        expect(preview.locator("li.task [aria-label=offen]")).to_have_count(0)
        expect(preview.locator("hr")).to_have_count(1)

        # The usual shortcuts, in the field only: Strg+B, Strg+I, Strg+Umschalt+X, Strg+Umschalt+7/8/9.
        for keys, text, expected, shown in (
            ("Control+b", "wichtig", "**wichtig**", "strong"),
            ("Control+i", "wichtig", "*wichtig*", "em"),
            ("Control+Shift+X", "wichtig", "~~wichtig~~", "del"),
            ("Control+Shift+Digit7", "eins\nzwei", "1. eins\n2. zwei", "ol > li"),
            ("Control+Shift+Digit8", "eins\nzwei", "- eins\n- zwei", "ul > li"),
            ("Control+Shift+Digit9", "eins\nzwei", "- [ ] eins\n- [ ] zwei", "li.task"),
        ):
            area.fill(text)
            _select(area, 0, len(text))
            area.press(keys)
            expect(area).to_have_value(expected)
            expect(preview.locator(shown).first).to_be_visible()
        assert errors == []


def test_undo_and_redo_cover_toolbar_steps_and_typing(browser, toolbar_base, author):
    with _context(browser, author) as context:
        page = context.new_page()
        doc = _private_document(page, toolbar_base)
        area = _open_editor(doc)
        preview = doc.get_by_test_id("document-preview")
        area.fill("Puls ruhig")
        _select(area, 5, 10)
        _tool(doc, "bold").click()
        expect(area).to_have_value("Puls **ruhig**")
        area.press("Control+z")
        expect(area).to_have_value("Puls ruhig")
        expect(preview.locator("strong")).to_have_count(0)
        area.press("Control+y")
        expect(area).to_have_value("Puls **ruhig**")
        expect(preview.locator("strong")).to_have_text("ruhig")

        _tool(doc, "undo").click()
        expect(area).to_have_value("Puls ruhig")
        _tool(doc, "redo").click()
        expect(area).to_have_value("Puls **ruhig**")
        _caret_to_end(area)
        area.press("x")
        expect(area).to_have_value("Puls **ruhig**x")
        _tool(doc, "undo").click()
        expect(area).to_have_value("Puls **ruhig**")
        _tool(doc, "h1").click()
        _tool(doc, "rule").click()
        expect(area).to_have_value("# Puls **ruhig**\n\n---\n")
        area.press("Control+z")
        area.press("Control+z")
        expect(area).to_have_value("Puls **ruhig**")


def test_toolbar_keyboard_focus_and_tooltips(browser, toolbar_base, author):
    with _context(browser, author) as context:
        page = context.new_page()
        doc = _private_document(page, toolbar_base)
        _open_editor(doc)
        bold = _tool(doc, "bold")
        page.keyboard.press("Shift")
        bold.focus()
        assert bold.evaluate("el => el.matches(':focus-visible')")
        outline = bold.evaluate("el => [getComputedStyle(el).outlineStyle, getComputedStyle(el).outlineWidth]")
        assert outline[0] != "none" and outline[1] != "0px", outline
        tip = bold.locator("xpath=..").locator(".tooltip")
        expect(tip).to_have_attribute("data-visible", "true")
        expect(tip).to_contain_text("Fett")
        expect(tip).to_contain_text("Strg/Cmd+B")
        page.keyboard.press("ArrowRight")
        expect(_tool(doc, "italic")).to_be_focused()
        page.keyboard.press("End")
        expect(_tool(doc, "redo")).to_be_focused()
        page.keyboard.press("Home")
        expect(_tool(doc, "h1")).to_be_focused()
        page.keyboard.press("Escape")
        _tool(doc, "strike").hover()
        strike_tip = _tool(doc, "strike").locator("xpath=..").locator(".tooltip")
        expect(strike_tip).to_have_attribute("data-visible", "true")
        expect(strike_tip).to_contain_text("Durchgestrichen")
        bar = _box(doc.get_by_test_id("document-toolbar"))
        SHOTS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SHOTS / "tooltip-1440x900-light.png"), animations="disabled", caret="hide",
                        clip={"x": bar["x"] - 24, "y": bar["y"] - 64, "width": bar["width"] + 48, "height": 160})


def _compose_with_the_toolbar(doc, area) -> None:
    """Writes DOCUMENT from an empty field with toolbar buttons, shortcuts and typing only."""
    area.fill("")
    area.press_sequentially("Bericht")
    _tool(doc, "h1").click()
    area.press("Enter")
    area.press_sequentially("Plan")
    _tool(doc, "h2").click()
    area.press("Enter")
    area.press_sequentially("Details")
    _tool(doc, "h3").click()
    area.press("Enter")
    area.press("Enter")
    area.press_sequentially("Puls ruhig, Schlaf besser, Dosis 5 mg 4 mg.")
    _select_text(area, "ruhig")
    _tool(doc, "bold").click()
    _select_text(area, "besser")
    area.press("Control+i")
    _select_text(area, "5 mg")
    _tool(doc, "strike").click()
    for lines, action in ((("Gruppe", "Tagebuch"), "bullet"), (("Termin", "Kontrolle"), "Control+Shift+Digit7"),
                          (("Bericht senden", "Rezept"), "task")):
        _caret_to_end(area)
        area.press("Enter")
        area.press("Enter")
        area.press_sequentially(lines[0])
        area.press("Enter")
        area.press_sequentially(lines[1])
        _select_text(area, "\n".join(lines))
        if action.startswith("Control"):
            area.press(action)
        else:
            _tool(doc, action).click()
    # Ticking an item is typing an x into its box.
    box = area.input_value().rindex("[ ] Rezept") + 1
    _select(area, box, box + 1)
    area.press_sequentially("x")
    _caret_to_end(area)
    area.press("Enter")
    area.press("Enter")
    area.press_sequentially("Synthetischer Hinweis")
    _tool(doc, "quote").click()
    _caret_to_end(area)
    _tool(doc, "rule").click()
    area.press_sequentially("Ende.")


def _expect_rendered(view) -> None:
    for heading in ("Bericht", "Plan", "Details"):
        expect(view.get_by_role("heading", name=heading, exact=True)).to_be_visible()
    expect(view.locator("strong")).to_have_text("ruhig")
    expect(view.locator("em")).to_have_text("besser")
    expect(view.locator("del")).to_have_text("5 mg")
    expect(view.locator("ul > li:not(.task)")).to_have_text(["Gruppe", "Tagebuch"])
    expect(view.locator("ol > li")).to_have_text(["Termin", "Kontrolle"])
    expect(view.locator("li.task")).to_have_count(2)
    expect(view.locator("li.task [role=img][aria-label=offen]")).to_have_count(1)
    expect(view.locator("li.task [aria-label=erledigt]")).to_have_count(1)
    expect(view.locator("blockquote")).to_have_text("Synthetischer Hinweis")
    expect(view.locator("hr")).to_have_count(1)
    for raw in ("**", "~~", "[ ]", "[x]", "---", "> "):
        expect(view).not_to_contain_text(raw)


def test_toolbar_document_saves_reopens_cancels_and_exports(browser, toolbar_base, author):
    with _context(browser, author) as context:
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        doc = _private_document(page, toolbar_base)
        area = _open_editor(doc)
        _compose_with_the_toolbar(doc, area)
        expect(area).to_have_value(DOCUMENT)
        preview = doc.get_by_test_id("document-preview")
        expect(preview.locator("li.task [aria-label=erledigt]")).to_have_count(1)
        _expect_rendered(preview)
        _shot(doc, "compose-1440x900-light.png")

        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/document")) as saved:
            doc.get_by_role("button", name="Speichern", exact=True).click()
        assert saved.value.status == 201, saved.value.text()
        expect(doc.get_by_test_id("document-notice")).to_have_text("Das Dokument wurde gespeichert.")
        _expect_rendered(doc.get_by_test_id("document-view"))

        # Reopen: the field holds the saved Markdown unchanged; cancel without changes closes the editor.
        doc.get_by_role("button", name="Dokument bearbeiten", exact=True).click()
        expect(area).to_have_value(DOCUMENT)
        expect(doc.get_by_test_id("document-toolbar")).to_be_visible()
        doc.get_by_role("button", name="Abbrechen", exact=True).click()
        expect(doc.get_by_test_id("document-toolbar")).to_have_count(0)
        _expect_rendered(doc.get_by_test_id("document-view"))

        with page.expect_download() as word:
            doc.get_by_test_id("document-word").click()
        payload = word.value.path().read_bytes()
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            xml = archive.read("word/document.xml").decode("utf-8")
        assert "<w:strike/>" in xml and '<w:bottom w:val="single"' in xml
        paragraphs = [paragraph.text for paragraph in Document(io.BytesIO(payload)).paragraphs]
        assert "\u2610 Bericht senden" in paragraphs and "\u2611 Rezept" in paragraphs
        assert "Synthetischer Hinweis" in paragraphs and "Puls ruhig, Schlaf besser, Dosis 5 mg 4 mg." in paragraphs
        for raw in ("~~", "[ ]", "[x]", "---", "**"):
            assert raw not in xml, raw

        more = doc.get_by_test_id("document-more-formats")
        doc.get_by_role("button", name="Weitere Formate", exact=True).click()
        expect(more).to_be_visible()
        with page.expect_download() as markdown:
            doc.get_by_role("button", name="Markdown herunterladen", exact=True).click()
        assert markdown.value.path().read_text(encoding="utf-8") == DOCUMENT
        assert errors == []


@pytest.mark.parametrize("theme", ("light", "dark"))
def test_editor_screenshots(browser, toolbar_base, author, theme):
    with _context(browser, author, theme=theme) as context:
        page = context.new_page()
        doc = _private_document(page, toolbar_base)
        area = _open_editor(doc)
        assert page.evaluate("() => document.documentElement.classList.contains('dark')") is (theme == "dark")
        area.fill(DOCUMENT)
        _select_text(area, "ruhig")
        expect(doc.get_by_test_id("document-preview").locator("hr")).to_have_count(1)
        look = area.evaluate("""el => { const s = getComputedStyle(el);
            const frame = getComputedStyle(el.parentElement);
            return [el.matches(':focus-visible'), s.boxShadow, s.borderRadius, s.outlineStyle,
                frame.outlineStyle, frame.outlineWidth]; }""")
        assert look == [True, "none", "0px", "none", "solid", "3px"], look
        _shot(doc, f"editor-1440x900-{theme}.png")
        page.screenshot(path=str(SHOTS / f"page-1440x900-{theme}.png"), full_page=True, animations="disabled",
                        caret="hide")


@pytest.mark.parametrize("kind,expected", [
    ("h1", "# Eins\n\n---\n\n# Zwei"),
    ("h2", "## Eins\n\n---\n\n## Zwei"),
    ("h3", "### Eins\n\n---\n\n### Zwei"),
    ("bold", "**Eins**\n\n---\n\n**Zwei**"),
    ("italic", "*Eins*\n\n---\n\n*Zwei*"),
    ("strike", "~~Eins~~\n\n---\n\n~~Zwei~~"),
    ("bullet", "- Eins\n\n---\n\n- Zwei"),
    ("number", "1. Eins\n\n---\n\n1. Zwei"),
    ("task", "- [ ] Eins\n\n---\n\n- [ ] Zwei"),
    ("quote", "> Eins\n\n---\n\n> Zwei"),
    ("rule", "Eins\n\n---\n\nZwei\n\n---\n"),
    ("undo", "Eins\n\n---\n\nZwei"),
    ("redo", "**Eins**\n\n---\n\n**Zwei**"),
])
def test_select_all_preserves_the_rule_and_saves(browser, toolbar_base, author, kind, expected):
    with _context(browser, author) as context:
        page = context.new_page()
        doc = _private_document(page, toolbar_base)
        area = _open_editor(doc)
        preview = doc.get_by_test_id("document-preview")
        area.fill("Eins\n\n---\n\nZwei")
        if kind in {"undo", "redo"}:
            area.press("Control+a")
            _tool(doc, "bold").click()
            expect(preview.locator("strong")).to_have_count(2)
        if kind == "redo":
            _tool(doc, "undo").click()
            expect(preview.locator("strong")).to_have_count(0)
        area.press("Control+a")
        _tool(doc, kind).click()
        expect(area).to_have_value(expected)
        rules = 2 if kind == "rule" else 1
        expect(preview.locator("hr")).to_have_count(rules)

        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/document")) as saved:
            doc.get_by_role("button", name="Speichern", exact=True).click()
        assert saved.value.status == 201, saved.value.text()
        expect(doc.get_by_test_id("document-notice")).to_have_text("Das Dokument wurde gespeichert.")
        expect(doc.get_by_test_id("document-view").locator("hr")).to_have_count(rules)


@pytest.mark.parametrize("kind,mark,tag", [("bold", "**", "strong"), ("italic", "*", "em"), ("strike", "~~", "del")])
def test_select_all_merges_marked_parts_and_saves(browser, toolbar_base, author, kind, mark, tag):
    with _context(browser, author) as context:
        page = context.new_page()
        doc = _private_document(page, toolbar_base)
        area = _open_editor(doc)
        area.fill(f"{mark}a{mark} b {mark}c{mark}")
        area.press("Control+a")
        _tool(doc, kind).click()
        expect(area).to_have_value(f"{mark}a b c{mark}")
        expect(doc.get_by_test_id("document-preview").locator(tag)).to_have_text("a b c")

        with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/document")) as saved:
            doc.get_by_role("button", name="Speichern", exact=True).click()
        assert saved.value.status == 201, saved.value.text()
        expect(doc.get_by_test_id("document-view").locator(tag)).to_have_text("a b c")
