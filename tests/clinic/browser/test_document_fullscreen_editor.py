"""Document edit as fullscreen editor (owner 2026-12-06), not a popup card.

«Dokument bearbeiten» / «Ausfüllen» on /#/diktat/privat and the dictation detail page opens
dialog.clinic-dialog--fullscreen that covers the viewport. Escape with unsaved changes asks
via confirmLeave. Synthetic V8 seed plus the private «Sitzung» of test_tpl_document_tab.
"""

from __future__ import annotations

import pytest
from playwright.sync_api import expect

import v8_browser_support as support
from test_document_format_buttons import _context, _detail_document, _open_editor, _private_document
from test_tpl_document_tab import SEED


@pytest.fixture(scope="module")
def fullscreen_base(tmp_path_factory):
    source = support.SERVER.replace("server = make_server", SEED + "    db.session.commit()\nserver = make_server")
    assert source != support.SERVER
    with support.serve_app(tmp_path_factory.mktemp("doc-fullscreen"), source) as base:
        yield base


@pytest.fixture(scope="module")
def author(browser, fullscreen_base):
    return support.login(browser, fullscreen_base, support.ROLES["author"])


def _dialog(doc):
    return doc.get_by_test_id("document-edit-dialog")


def _cover(page, dialog) -> dict:
    return page.evaluate(
        """(dialog) => {
            const box = dialog.getBoundingClientRect();
            return {
                width: box.width, height: box.height,
                left: box.left, top: box.top,
                right: innerWidth - box.right, bottom: innerHeight - box.bottom,
                vw: innerWidth, vh: innerHeight,
                fullscreen: dialog.classList.contains('clinic-dialog--fullscreen'),
                radius: getComputedStyle(dialog).borderTopLeftRadius,
            };
        }""",
        dialog.element_handle(),
    )


@pytest.mark.parametrize("where,width,height", [
    ("private", 1440, 900),
    ("private", 1280, 720),
    ("detail", 1440, 900),
])
def test_document_edit_covers_the_viewport(browser, fullscreen_base, author, where, width, height):
    with _context(browser, author, width) as context:
        page = context.new_page()
        page.set_viewport_size({"width": width, "height": height})
        doc = (_private_document if where == "private" else _detail_document)(page, fullscreen_base)
        _open_editor(doc)
        dialog = _dialog(doc)
        expect(dialog).to_be_visible()
        expect(dialog).to_have_class("clinic-dialog clinic-dialog--fullscreen")
        seen = _cover(page, dialog)
        assert seen["fullscreen"], seen
        assert abs(seen["width"] - width) <= 2 and abs(seen["height"] - height) <= 2, seen
        assert seen["left"] <= 2 and seen["top"] <= 2 and seen["right"] <= 2 and seen["bottom"] <= 2, seen
        assert seen["radius"] in ("0px", "0"), seen
        # Header keeps Speichern as the only primary action; the field fills the remaining height.
        expect(dialog.get_by_role("heading", name="Ausfüllen").or_(
            dialog.get_by_role("heading", name="Dokument bearbeiten"))).to_be_visible()
        save = dialog.get_by_role("button", name="Speichern", exact=True)
        expect(save).to_be_visible()
        assert "accent" in (save.get_attribute("class") or "")
        area = doc.get_by_test_id("document-textarea")
        preview = doc.get_by_test_id("document-preview")
        boxes = page.evaluate(
            """() => {
                const box = (n) => { const r = n.getBoundingClientRect();
                    return { y: r.y, height: r.height, bottom: r.bottom }; };
                return {
                    area: box(document.querySelector('[data-testid=document-textarea]')),
                    preview: box(document.querySelector('[data-testid=document-preview]')),
                    head: box(document.querySelector('[data-testid=document-edit-dialog] .clinic-dialog__head')),
                    vh: innerHeight,
                };
            }"""
        )
        assert boxes["area"]["height"] >= 120, boxes
        assert boxes["preview"]["height"] >= 80, boxes
        assert boxes["area"]["y"] > boxes["head"]["y"] + boxes["head"]["height"] - 1, boxes
        assert boxes["area"]["bottom"] <= boxes["vh"] + 2, boxes


def test_escape_with_unsaved_changes_asks_before_leaving(browser, fullscreen_base, author):
    with _context(browser, author) as context:
        page = context.new_page()
        doc = _private_document(page, fullscreen_base)
        area = _open_editor(doc)
        dialog = _dialog(doc)
        expect(dialog).to_be_visible()
        area.fill("## Synthetisch\nUngespeicherter Entwurf.")
        page.keyboard.press("Escape")
        question = page.locator("dialog[data-app-dialog]")
        expect(question).to_be_visible()
        expect(question).to_contain_text("ungespeicherte Änderungen")
        expect(dialog).to_be_visible()
        question.get_by_role("button", name="Weiter bearbeiten", exact=True).click()
        expect(question).to_have_count(0)
        expect(dialog).to_be_visible()
        expect(area).to_have_value("## Synthetisch\nUngespeicherter Entwurf.")
        page.keyboard.press("Escape")
        expect(question).to_be_visible()
        question.get_by_role("button", name="Verwerfen", exact=True).click()
        expect(question).to_have_count(0)
        expect(dialog).not_to_be_visible()


_TIP_BOX = """(tip) => {
    const r = tip.getBoundingClientRect();
    const cs = getComputedStyle(tip);
    const cx = Math.min(Math.max(r.x + r.width / 2, 0), innerWidth - 1);
    const cy = Math.min(Math.max(r.y + r.height / 2, 0), innerHeight - 1);
    const top = document.elementFromPoint(cx, cy);
    return {
        x: r.x, y: r.y, right: r.right, bottom: r.bottom, w: r.width, h: r.height,
        vw: innerWidth, vh: innerHeight,
        shown: cs.display !== 'none' && cs.visibility !== 'hidden' && Number(cs.opacity) > 0,
        covered: !(top && (tip === top || tip.contains(top))),
    };
}"""


def _assert_tooltip_whole(page, tip, label):
    expect(tip).to_be_visible()
    box = page.evaluate(_TIP_BOX, tip.element_handle())
    assert box["shown"] and box["w"] > 8 and box["h"] > 8, (label, box)
    assert box["x"] >= 0 and box["y"] >= 0, (label, box)
    assert box["right"] <= box["vw"] and box["bottom"] <= box["vh"], (label, box)
    assert not box["covered"], (label, box)


@pytest.mark.parametrize("name", ["bold", "undo"])
def test_toolbar_tooltip_is_fully_visible_on_hover_and_focus(browser, fullscreen_base, author, name):
    with _context(browser, author) as context:
        page = context.new_page()
        page.set_viewport_size({"width": 1440, "height": 900})
        doc = _private_document(page, fullscreen_base)
        _open_editor(doc)
        button = doc.get_by_test_id(f"document-format-{name}")
        tip = button.locator("xpath=..").locator(".tooltip")
        button.hover()
        _assert_tooltip_whole(page, tip, f"hover-{name}")
        page.mouse.move(700, 600)
        button.focus()
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Tab")
        _assert_tooltip_whole(page, tip, f"focus-{name}")
