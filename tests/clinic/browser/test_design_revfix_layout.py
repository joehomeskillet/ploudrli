"""Narrow desktop windows: no horizontal overflow in the dictation chrome, the worklist table and its filter editor."""

import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

import v8_browser_support as support

WIDTHS = (1440, 1024, 900)
OUT_ENV = "REVFIX_SHOTS"

# Elements inside `selector` that stick out of it horizontally, plus a scrollable overflow of the box itself.
OVERFLOW_JS = """root => {
    const box = root.getBoundingClientRect();
    const out = [...root.querySelectorAll('button, a[href], input, select, label')]
        .filter(el => { const r = el.getBoundingClientRect(); return r.width > 0 && (r.left < box.left - 1 || r.right > box.right + 1); })
        .map(el => el.dataset.testid || el.id || el.tagName);
    if (root.scrollWidth > root.clientWidth + 1) out.push('scrollWidth ' + root.scrollWidth + ' > ' + root.clientWidth);
    return out;
}"""


def assert_fits(page, locator, name):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
    assert locator.evaluate(OVERFLOW_JS) == [], name


def shot(page, stem):
    if directory := os.environ.get(OUT_ENV):
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=out / f"{stem}.png", animations="disabled")


def open_context(browser, state, width):
    context = browser.new_context(storage_state=state, viewport={"width": width, "height": 900}, color_scheme="light")
    context.add_init_script(support.theme_init_script("light"))
    return context


@pytest.mark.parametrize("width", WIDTHS)
def test_dictation_chrome_wraps(browser, app_base, role_states, width):
    with open_context(browser, role_states["author"], width) as context:
        page = context.new_page()
        support._show_recordings(page, app_base)
        recordings = page.get_by_test_id("clinic-recordings-view")
        rows = page.request.get(app_base + "/api/clinic/v1/recordings").json()["items"]
        target = next(row["dictation_id"] for row in rows if row.get("own_title") == "Synthetisch")
        recordings.locator(f'[data-recording-id="{target}"]').get_by_test_id("open-link").press("Enter")
        tab = page.get_by_test_id("clinic-dictation-link-detail").filter(visible=True)
        tab.press("Enter")
        mount = page.get_by_test_id("clinic-dictation-mount")
        expect(mount.get_by_test_id("clinic-detail-view")).to_have_attribute("aria-busy", "false")
        link = mount.get_by_test_id("clinic-dictation-worklist-link")
        expect(link).to_be_visible()
        chrome = page.locator(".dictation-chrome").filter(visible=True)
        shot(page, f"diktat-detail-{width}-light")
        assert_fits(page, chrome, "dictation chrome")
        back = chrome.get_by_test_id("clinic-dictation-back")
        for target_element in (back, link, tab):
            assert target_element.bounding_box()["height"] >= 44
            target_element.focus()
            page.keyboard.press("Shift")
            assert target_element.evaluate("el => getComputedStyle(el).outlineStyle !== 'none'")
        # Navigation stays flat (DM-06).
        for flat in (back, link):
            assert flat.evaluate("el => getComputedStyle(el).borderTopWidth") == "0px"


@pytest.mark.parametrize("width", WIDTHS)
def test_worklist_table_and_filter_editor_fit(browser, app_base, role_states, width):
    with open_context(browser, role_states["typist"], width) as context:
        page = context.new_page()
        support._open_shell_view(page, app_base, "#/arbeitsliste")
        view = page.get_by_test_id("clinic-worklist-view")
        view.get_by_test_id("worklist-table-toggle").click()
        row = view.locator("tr[data-row]").first
        expect(row).to_be_visible()
        shot(page, f"arbeitsliste-tabelle-{width}-light")
        assert_fits(page, view.locator(".table-container"), "worklist table")
        # The checkbox column is at least as wide as the control it holds.
        cell = row.locator("td.check")
        box, control = cell.bounding_box(), cell.locator("input").bounding_box()
        assert control["width"] >= 44
        assert control["x"] >= box["x"] - 0.5 and control["x"] + control["width"] <= box["x"] + box["width"] + 0.5, (box, control)

        view.get_by_test_id("filter-toggle").click()
        editor = view.get_by_test_id("filter-editor")
        expect(editor).to_be_visible()
        assert editor.locator(".cl-grow").evaluate("el => getComputedStyle(el).minWidth") == "0px"
        shot(page, f"arbeitsliste-filter-{width}-light")
        assert_fits(page, editor, "filter editor")
