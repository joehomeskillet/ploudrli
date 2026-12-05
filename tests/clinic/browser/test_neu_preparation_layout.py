"""#/neu before recording: settings stay stacked, the title stays on top, large type keeps room for the choices."""

from __future__ import annotations

import pytest
from playwright.sync_api import expect

import v8_browser_support as support

BOXES = """() => Object.fromEntries(Object.entries({
    title: '.recorder-preparation #crv-title', choices: '.recorder-purpose-grid',
    main: '.recorder-setup-main', settings: '.recorder-setup-settings',
    popup: '.recorder-setup-settings > .recorder-popup-trigger', upload: '.recorder-setup-settings > .recorder-upload',
}).map(([name, selector]) => {
    const el = document.querySelector(selector);
    if (!el) return [name, null];
    const r = el.getBoundingClientRect();
    return [name, {left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width}];
}))"""


@pytest.fixture(scope="module")
def app_base(tmp_path_factory):
    with support.serve_app(tmp_path_factory.mktemp("neu-preparation"), support.SERVER) as base:
        yield base


def _boxes(browser, base, state, width, height, root_px=16):
    with browser.new_context(
        storage_state=state, viewport={"width": width, "height": height},
        has_touch=width < 768, is_mobile=width < 768, **support.theme_context_options("light"),
    ) as context:
        page = context.new_page()
        page.goto(base + "/#/neu")
        support._wait_loading_overlay_gone(page)
        page.add_style_tag(content=f"html{{font-size:{root_px}px !important}}")
        expect(page.locator(".recorder-purpose-grid")).to_be_visible()
        page.evaluate("document.fonts.ready")
        return page.evaluate(BOXES)


def test_settings_actions_are_stacked_and_equally_wide(browser, app_base, role_states):
    boxes = _boxes(browser, app_base, role_states["author"], 1440, 900)
    popup, upload = boxes["popup"], boxes["upload"]
    assert upload["top"] >= popup["bottom"], boxes
    assert abs(upload["left"] - popup["left"]) < 1 and abs(upload["width"] - popup["width"]) < 1, boxes


def test_phone_title_stays_above_the_choices(browser, app_base, role_states):
    boxes = _boxes(browser, app_base, role_states["author"], 390, 844)
    assert boxes["title"]["bottom"] <= boxes["choices"]["top"], boxes


def test_large_type_keeps_the_choices_wider_than_the_settings(browser, app_base, role_states):
    boxes = _boxes(browser, app_base, role_states["author"], 1024, 768, root_px=32)
    assert boxes["main"]["width"] > 1.5 * boxes["settings"]["width"], boxes
