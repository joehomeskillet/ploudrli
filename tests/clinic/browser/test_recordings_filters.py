"""P01 desktop recordings, recording entry, and recorder-only routing in the local app."""

import json
from urllib.parse import parse_qs, urlparse

import pytest
from playwright.sync_api import expect

from v8_browser_support import OUT_DIR, _wait_loading_overlay_gone, theme_init_script


FILTERS = {
    "search": "Suche",
    "status": "Status",
    "period": "Zeitraum",
    "pool": "Gruppe",
    "author": "Diktiert von",
}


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


def open_recordings(page, app_base):
    page.goto(app_base + "/#/aufnahmen")
    _wait_loading_overlay_gone(page)
    listing = page.get_by_test_id("clinic-recordings-view")
    expect(listing.locator("[data-row]").first).to_be_visible()
    return listing


@pytest.mark.parametrize("color_scheme", ["light", "dark"])
def test_filter_grid_at_desktop_breakpoints(browser, app_base, role_states, color_scheme):
    with browser.new_context(storage_state=role_states["author"], color_scheme=color_scheme,
                             viewport={"width": 1440, "height": 900}) as context:
        context.add_init_script(theme_init_script(color_scheme))
        page = context.new_page()
        listing = open_recordings(page, app_base)
        filters = listing.get_by_test_id("filters")
        expect(filters).to_be_visible()
        expect(listing.get_by_test_id("apply")).to_have_count(0)
        expect(listing.get_by_test_id("reset")).to_have_count(0)
        for name in ("filters-toggle", "filter-scope", "sort-select", "result-count"):
            expect(listing.get_by_test_id(name)).to_have_count(0)
        expect(listing.get_by_role("heading", name="Aufnahmen", exact=True)).to_have_count(1)
        expect(listing.get_by_test_id("total-count")).to_have_text("1 Aufnahme")
        expect(page.get_by_test_id("nav-clinic-new")).to_be_hidden()
        expect(page.get_by_role("link", name="Aufnahme starten", exact=True)).to_have_count(1)
        sizes = [(1440, 900), (1280, 720), (768, 900), (939, 900), (940, 900),
                 (1199, 900), (1200, 900), (1799, 900), (1800, 900), (1920, 900), (1440, 900)]
        for step, (width, height) in enumerate(sizes):
            page.set_viewport_size({"width": width, "height": height})
            boxes = []
            for name, label in FILTERS.items():
                control = filters.get_by_test_id("filter-" + name)
                expect(control.and_(filters.get_by_role("searchbox" if name == "search" else "combobox",
                                                        name=label, exact=True))).to_be_visible()
                boxes.append(control.bounding_box())
            assert all(box["height"] >= 48 for box in boxes), (width, boxes)
            assert max(box["width"] for box in boxes) - min(box["width"] for box in boxes) < 1, (width, boxes)
            ys = [box["y"] for box in boxes]
            if width >= 1200:
                assert ys == [ys[0]] * 5, (width, boxes)
            else:
                assert ys[:3] == [ys[0]] * 3 and ys[3] == ys[4] > ys[0], (width, boxes)
            if (width, height) in ((1440, 900), (1280, 720)):
                result = measure(page, listing, f"p01-start-{color_scheme}-step-{step}-{width}")
                assert result["filters_visible"] and not result["horizontal_overflow"], result
                expect(listing.get_by_test_id("apply")).to_have_count(0)
                expect(listing.get_by_test_id("reset")).to_have_count(0)
                expect(listing.get_by_test_id("filters-toggle")).to_have_count(0)
                row = result["first_row"]
            else:
                row = listing.locator("[data-row]").first.bounding_box()
            assert 0 <= row["y"] and row["y"] + row["height"] <= height, (width, row)
            assert not page.evaluate("""() => {
                const host = document.querySelector('[data-testid=clinic-recordings-view]').closest('.content');
                return document.documentElement.scrollWidth > innerWidth || document.body.scrollWidth > innerWidth
                    || host.scrollWidth > host.clientWidth;
            }"""), width
            assert abs(listing.bounding_box()["x"] - (36 if width >= 1800 else 32 if width >= 1200 else 24)) < 1


def test_combined_filters_reset_and_open_template_step(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["author"], viewport={"width": 1280, "height": 720}) as context:
        context.add_init_script("""(() => {
            window.captureRequests = 0;
            const capture = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
            navigator.mediaDevices.getUserMedia = (...args) => {
                window.captureRequests++;
                return capture(...args);
            };
        })()""")
        page = context.new_page()
        listing = open_recordings(page, app_base)
        first = page.request.get(app_base + "/api/clinic/v1/recordings").json()["items"][0]
        period = listing.get_by_test_id("filter-period")
        period.select_option("custom")
        listing.get_by_test_id("filter-status").select_option(first["workflow_status"])
        expect(period).to_have_value("custom")
        pool = first["staff_pools"][0]
        author = first["dictated_by"]
        expect(listing.locator("#crv-pools option[value='" + pool["name"] + "']")).to_have_count(1)
        expect(listing.locator("#crv-authors option[value='" + author["display_name"] + "']")).to_have_count(1)
        listing.get_by_label("Gruppe", exact=True).fill(pool["name"])
        listing.get_by_label("Diktiert von", exact=True).fill(author["display_name"])
        for label in ("Von", "Bis"):
            date = listing.get_by_label(label, exact=True)
            date.fill(first["day"])
            assert date.bounding_box()["height"] >= 48
        search = listing.get_by_label("Suche", exact=True)
        search.fill(first["own_title"] + " " + author["display_name"])
        with page.expect_response(lambda res: urlparse(res.url).path == "/api/clinic/v1/recordings") as filtered:
            listing.get_by_test_id("apply").click()
        assert filtered.value.ok
        params = parse_qs(urlparse(filtered.value.url).query)
        assert params == {
            "limit": ["50"], "status": [first["workflow_status"]],
            "pool_id": [str(pool["id"])], "author_id": [str(author["id"])],
            "from": [first["day"]], "to": [first["day"]],
        }
        expect(listing.get_by_test_id("total-count")).to_have_text("1 Aufnahme")
        expect(listing.get_by_test_id("own-title")).to_contain_text(first["own_title"])
        search.fill("kein passender Titel")
        expect(listing.get_by_test_id("total-count")).to_have_text("0 von 1 Aufnahmen")
        expect(listing.get_by_test_id("empty-state")).to_be_visible()
        with page.expect_response(lambda res: urlparse(res.url).path == "/api/clinic/v1/recordings") as reset:
            listing.get_by_test_id("reset").click()
        assert reset.value.ok
        assert parse_qs(urlparse(reset.value.url).query) == {"limit": ["50"]}
        expect(search).to_have_value("")
        expect(period).to_have_value("all")
        expect(listing.get_by_test_id("total-count")).to_have_text("1 Aufnahme")

        listing.get_by_role("link", name="Aufnahme starten").click()
        for navigate in (None, page.reload, lambda: page.goto(app_base + "/#/neu")):
            if navigate:
                navigate()
            view = page.get_by_test_id("clinic-recording-view")
            expect(view.get_by_role("heading", name="Was möchten Sie aufnehmen?")).to_be_visible()
            for name in ("Sitzung", "Patientengespräch", "Bericht", "Persönliche Notizen"):
                expect(view.get_by_role("button", name=name)).to_be_enabled()
            expect(view.get_by_test_id("rec-stop")).to_have_count(0)
            assert page.evaluate("window.captureRequests") == 0


def test_filters_stay_visible_at_desktop_sizes(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["author"], viewport={"width": 1440, "height": 900}) as context:
        page = context.new_page()
        listing = open_recordings(page, app_base)
        for width, height in ((1440, 900), (1280, 720), (390, 844), (1280, 720)):
            page.set_viewport_size({"width": width, "height": height})
            hint = page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.")
            if width == 390:
                expect(hint).to_be_visible()
                expect(listing).to_have_count(0)
            else:
                expect(hint).to_have_count(0)
                filters = listing.get_by_test_id("filters")
                expect(filters).to_be_visible()
                for name in FILTERS:
                    expect(filters.get_by_test_id("filter-" + name)).to_be_visible()
                expect(listing.get_by_test_id("filters-toggle")).to_have_count(0)
