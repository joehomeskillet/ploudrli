"""P01 desktop filters and recorder-only routing against the real local app."""

import json

import pytest
from playwright.sync_api import expect

from v8_browser_support import OUT_DIR, _wait_loading_overlay_gone


def measure(page, listing, name):
    """Keep viewport evidence before any interaction can scroll the first row."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    row = listing.locator("[data-row]").first
    expect(row).to_be_visible()
    result = {
        "viewport": page.viewport_size,
        "first_row": row.bounding_box(),
        "filters_visible": listing.get_by_test_id("filters").is_visible(),
        "horizontal_overflow": page.evaluate("document.documentElement.scrollWidth > innerWidth"),
        "scroll_y": page.evaluate("window.scrollY"),
    }
    page.screenshot(path=str(OUT_DIR / f"{name}.png"), animations="disabled")
    (OUT_DIR / f"{name}.json").write_text(json.dumps(result, indent=2))
    return result


@pytest.mark.parametrize("width,height", [(1440, 900)])
def test_filters_first_load_and_adaptive_resize(browser, app_base, role_states, width, height):
    context = browser.new_context(storage_state=role_states["author"], viewport={"width": width, "height": height})
    try:
        page = context.new_page()
        page.goto(app_base + "/#/aufnahmen")
        _wait_loading_overlay_gone(page)
        listing = page.get_by_test_id("clinic-recordings-view")
        # Both desktop sizes, then return to the starting viewport.
        for step, (size, view_height) in enumerate([(width, height), (1280, 720), (width, height)]):
            page.set_viewport_size({"width": size, "height": view_height})
            toggle = listing.get_by_test_id("filters-toggle")
            filters = listing.get_by_test_id("filters")
            result = measure(page, listing, f"p01-start-{width}-step-{step}-{size}")
            assert not result["horizontal_overflow"]
            expect(filters).to_be_visible()
            for control in ["filter-search", "filter-status", "filter-period", "filter-pool", "filter-author"]:
                expect(listing.get_by_test_id(control)).to_be_visible()
            expect(listing.get_by_test_id("apply")).to_have_count(0)
            expect(listing.get_by_test_id("reset")).to_have_count(0)
            toolbar = listing.locator(".record-toolbar").bounding_box()
            roles = listing.locator("#crv-role-filters").bounding_box()
            assert roles["y"] >= toolbar["y"] + toolbar["height"]
            first = result["first_row"]
            assert first["y"] >= 0 and first["y"] + first["height"] <= page.viewport_size["height"]
            expect(toggle).to_have_count(0)
    finally:
        context.close()


def test_filters_stay_visible_at_desktop_sizes(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["author"]) as context:
        page = context.new_page()
        page.goto(app_base + "/#/aufnahmen")
        _wait_loading_overlay_gone(page)
        listing = page.get_by_test_id("clinic-recordings-view")
        for width, height in ((1440, 900), (1280, 720)):
            page.set_viewport_size({"width": width, "height": height})
            expect(listing.locator("#crv-role-filters")).to_be_visible()
            expect(listing.get_by_test_id("filters-toggle")).to_have_count(0)
        page.set_viewport_size({"width": 390, "height": 844})
        expect(page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.")).to_be_visible()
        expect(listing).to_have_count(0)
        page.set_viewport_size({"width": 1280, "height": 720})
        expect(listing.locator("#crv-role-filters")).to_be_visible()
