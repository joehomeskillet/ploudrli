"""Format buttons above the document field insert markdown marks the preview already renders.

Synthetic seed only. Ctrl+B is local to this field: the recorder bindings in
src/clinic/key_bindings.py do not use it. setRangeText does not add an undo
entry in this Chromium; a later keystroke can still be undone.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

import v8_browser_support as support
import v8_page_navigation as navigation

ROOT = Path(__file__).resolve().parents[3]
SHOTS = ROOT / ".wp" / "shots"
HELP = "Die Knöpfe setzen eine Überschrift, eine Aufzählung oder fetten Text an die gewählte Stelle."


@pytest.fixture(scope="module")
def editor_page(app_base):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None,
            args=["--no-sandbox"],
        )
        state = support.login(browser, app_base, support.ROLES["author"])
        context = browser.new_context(
            storage_state=state, viewport={"width": 1440, "height": 900}, **support.theme_context_options("light"),
        )
        context.add_init_script(support.theme_init_script("light"))
        page = context.new_page()
        page.v8_notes = []
        navigation.show_detail(page, app_base)
        doc = page.get_by_test_id("dictation-document")
        fill = doc.get_by_test_id("document-fill")
        expect(fill).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        fill.click()
        expect(doc.get_by_test_id("document-format-heading")).to_be_visible()
        try:
            yield page, doc, app_base, browser
        finally:
            context.close()
            browser.close()


def _area(doc):
    return doc.get_by_test_id("document-textarea")


def _select(area, start: int, end: int) -> None:
    area.evaluate("(el, range) => { el.focus(); el.setSelectionRange(range[0], range[1]); }", [start, end])


def _shot(page, doc, name: str) -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    doc.scroll_into_view_if_needed()
    doc.screenshot(path=str(SHOTS / name), animations="disabled", caret="hide")


def test_buttons_insert_marks_and_the_preview_shows_them(editor_page):
    page, doc, _base, _browser = editor_page
    area = _area(doc)
    preview = doc.get_by_test_id("document-preview")
    expect(doc.locator("#cdoc-help")).to_have_text(HELP)
    expect(doc).not_to_contain_text("## Überschrift, - Aufzählung")

    area.fill("Puls ruhig")
    _select(area, 5, 10)
    doc.get_by_test_id("document-format-bold").click()
    expect(area).to_have_value("Puls **ruhig**")
    expect(preview.locator("strong")).to_have_text("ruhig")

    area.fill("Befund heute")
    _select(area, 3, 3)
    doc.get_by_test_id("document-format-heading").click()
    expect(area).to_have_value("## Befund heute")
    expect(preview.get_by_role("heading", name="Befund heute", exact=True)).to_be_visible()

    area.fill("Schlaf\nAppetit")
    _select(area, 0, len("Schlaf\nAppetit"))
    doc.get_by_test_id("document-format-list").click()
    expect(area).to_have_value("- Schlaf\n- Appetit")
    expect(preview.get_by_role("listitem")).to_have_count(2)

    area.fill("wichtig")
    area.focus()
    area.press("Control+a")
    area.press("Control+b")
    expect(area).to_have_value("**wichtig**")
    expect(preview.locator("strong")).to_have_text("wichtig")

    area.press("End")
    area.press("x")
    expect(area).to_have_value("**wichtig**x")
    area.press("Control+z")
    expect(area).to_have_value("**wichtig**")

    for test_id in ("document-format-heading", "document-format-list", "document-format-bold"):
        box = doc.get_by_test_id(test_id).bounding_box()
        assert box is not None and box["height"] >= 44
    field = area.bounding_box()
    buttons = doc.get_by_test_id("document-format-heading").bounding_box()
    assert field is not None and buttons is not None
    assert buttons["y"] + buttons["height"] <= field["y"] + 1

    page.keyboard.press("Shift")
    doc.get_by_test_id("document-format-bold").focus()
    assert doc.get_by_test_id("document-format-bold").evaluate("el => el.matches(':focus-visible')")


def _page_overflow(page) -> bool:
    return page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")


def test_format_editor_screenshots(editor_page):
    page, doc, base, browser = editor_page
    _area(doc).fill("## Befund heute\n\n- Schlaf\n- Appetit\n\nPuls **ruhig**")
    # Below 768 px the existing Schreibplatz gate replaces the editor. Those shots show that gate.
    cases = (
        (1440, 900, "100%", "format-1440x900-light.png", True),
        (390, 844, "100%", "format-390x844-100.png", False),
        (390, 844, "200%", "format-390x844-200.png", False),
        (320, 640, "100%", "format-320x640.png", False),
    )
    for width, height, font, name, editor in cases:
        page.set_viewport_size({"width": width, "height": height})
        page.evaluate("(size) => { document.documentElement.style.fontSize = size; }", font)
        if editor:
            card = page.get_by_test_id("dictation-document")
            expect(card.get_by_test_id("document-textarea")).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            assert card.evaluate("el => el.scrollWidth > el.clientWidth + 1") is False, name
            for test_id in ("document-format-heading", "document-format-list", "document-format-bold"):
                box = card.get_by_test_id(test_id).bounding_box()
                assert box is not None and box["height"] >= 44, (name, test_id, box)
                assert box["x"] >= -1 and box["x"] + box["width"] <= width + 1, (name, test_id, box)
            _shot(page, card, name)
        else:
            hint = page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.", exact=True)
            expect(hint).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
            assert _page_overflow(page) is False, name
            SHOTS.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(SHOTS / name), animations="disabled", caret="hide")

    state = page.context.storage_state()
    dark = browser.new_context(
        storage_state=state, viewport={"width": 1440, "height": 900}, **support.theme_context_options("dark"),
    )
    dark.add_init_script(support.theme_init_script("dark"))
    dark_page = dark.new_page()
    dark_page.v8_notes = []
    try:
        navigation.show_detail(dark_page, base)
        dark_doc = dark_page.get_by_test_id("dictation-document")
        dark_fill = dark_doc.get_by_test_id("document-fill")
        expect(dark_fill).to_be_visible(timeout=support.SHOW_TIMEOUT_MS)
        dark_fill.click()
        expect(dark_doc.get_by_test_id("document-format-heading")).to_be_visible()
        _area(dark_doc).fill("## Befund heute\n\n- Schlaf\n\nPuls **ruhig**")
        assert dark_page.evaluate("() => document.documentElement.classList.contains('dark')")
        _shot(dark_page, dark_doc, "format-1440x900-dark.png")
    finally:
        dark.close()
