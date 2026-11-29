"""Desktop recordings, recorder-only routing and recording entry in the mounted clinic app."""

import json
import os
import re
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import expect

import v8_browser_support as support
from v8_browser_support import OUT_DIR, _wait_loading_overlay_gone, theme_init_script


@pytest.fixture(scope="module")
def app_base(tmp_path_factory):
    # The filter checks must start without leases left by other recordings modules.
    with support.serve_app(tmp_path_factory.mktemp("recordings-filters"), support.SERVER) as base:
        yield base


FILTERS = {
    "search": "Suche",
    "status": "Status",
    "period": "Zeitraum",
    "pool": "Schreibdienst",
    "author": "Diktiert von",
    "type": "Art",
}


def measure(page, listing, name):
    """Keep viewport evidence before any interaction can scroll the first row."""
    row = listing.locator("[data-row]").first
    expect(row).to_be_visible()
    result = {
        "viewport": page.viewport_size,
        "first_row": row.bounding_box(),
        "filters_visible": listing.get_by_test_id("filters").is_visible(),
        "horizontal_overflow": page.evaluate("document.documentElement.scrollWidth > innerWidth"),
        "scroll_y": page.evaluate("window.scrollY"),
    }
    if os.environ.get("V8_BROWSER_OUT"):
        OUT_DIR.mkdir(parents=True, exist_ok=True)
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
        count = listing.get_by_test_id("total-count")
        expect(count).to_have_text("1")
        expect(count).to_have_accessible_name("1 Aufnahme")
        expect(page.get_by_test_id("nav-clinic-new")).to_be_hidden()
        expect(page.get_by_role("link", name="Aufnahme starten", exact=True)).to_have_count(1)
        sizes = [(1440, 900), (1280, 720), (768, 900), (939, 900), (940, 900), (1199, 900),
                 (1200, 900), (1799, 900), (1800, 900), (1920, 900), (1440, 900)]
        for step, (width, height) in enumerate(sizes):
            page.set_viewport_size({"width": width, "height": height})
            result = measure(page, listing, f"p01-{color_scheme}-step-{step}-{width}")
            assert result["filters_visible"]
            expect(listing.get_by_test_id("filters-toggle")).to_have_count(0)
            boxes = []
            for name, label in FILTERS.items():
                control = filters.get_by_test_id("filter-" + name)
                expect(control.and_(filters.get_by_role("searchbox" if name == "search" else "combobox",
                                                        name=label, exact=True))).to_be_visible()
                boxes.append(control.bounding_box())
            assert all(box["height"] >= 48 for box in boxes), (width, boxes)
            assert max(box["width"] for box in boxes) - min(box["width"] for box in boxes) < 1, (width, boxes)
            assert len({box["y"] for box in boxes}) == (1 if width >= 1200 else 2), (width, boxes)
            row = result["first_row"]
            assert 0 <= row["y"] and row["y"] + row["height"] <= height, (width, row)
            assert not result["horizontal_overflow"]
            assert not page.evaluate("""() => {
                const host = document.querySelector('[data-testid=clinic-recordings-view]').closest('.content');
                return document.documentElement.scrollWidth > innerWidth || document.body.scrollWidth > innerWidth
                    || host.scrollWidth > host.clientWidth;
            }"""), width
            assert abs(listing.bounding_box()["x"] - (36 if width >= 1800 else 32 if width >= 1200 else 24)) < 1


def test_filters_stay_visible_at_desktop_sizes(browser, app_base, role_states):
    with browser.new_context(storage_state=role_states["author"]) as context:
        page = context.new_page()
        listing = open_recordings(page, app_base)
        filters = listing.get_by_test_id("filters")
        for width, height in ((1440, 900), (1280, 720)):
            page.set_viewport_size({"width": width, "height": height})
            expect(listing.get_by_test_id("filters")).to_be_visible()
            expect(listing.get_by_test_id("filters-toggle")).to_be_hidden()
            for name in FILTERS:
                expect(filters.get_by_test_id(f"filter-{name}")).to_be_visible()
            expect(listing.get_by_test_id("filters-toggle")).to_have_count(0)
        page.set_viewport_size({"width": 390, "height": 844})
        expect(page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.")).to_be_visible()
        expect(listing).to_have_count(0)
        page.set_viewport_size({"width": 1280, "height": 720})
        for name in FILTERS:
            expect(filters.get_by_test_id(f"filter-{name}")).to_be_visible()
        expect(listing.get_by_test_id("filters-toggle")).to_have_count(0)
        expect(listing.locator("[data-row]").first).to_be_visible()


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
        count = listing.get_by_test_id("total-count")
        first = page.request.get(app_base + "/api/clinic/v1/recordings").json()["items"][0]
        period = listing.get_by_test_id("filter-period")
        period.select_option("custom")
        with page.expect_response(
            lambda res: urlsplit(res.url).path == "/api/clinic/v1/recordings"
            and parse_qs(urlsplit(res.url).query).get("status") == [first["workflow_status"]]
        ) as status:
            listing.get_by_test_id("filter-status").select_option(first["workflow_status"])
        assert status.value.ok
        expect(period).to_have_value("custom")
        pool = first["staff_pools"][0]
        author = first["dictated_by"]
        expect(listing.locator("#crv-pools option[value='" + pool["name"] + "']")).to_have_count(1)
        expect(listing.locator("#crv-authors option[value='" + author["display_name"] + "']")).to_have_count(1)
        listing.get_by_label("Schreibdienst", exact=True).fill(pool["name"])
        listing.get_by_label("Diktiert von", exact=True).fill(author["display_name"])
        for label in ("Von", "Bis"):
            date = listing.get_by_label(label, exact=True)
            date.fill(first["day"])
            assert date.bounding_box()["height"] >= 48
        search = listing.get_by_label(FILTERS["search"], exact=True)
        search.fill(first["own_title"] + " " + author["display_name"])
        with page.expect_response(lambda res: urlsplit(res.url).path == "/api/clinic/v1/recordings") as filtered:
            listing.get_by_test_id("apply").click()
        assert filtered.value.ok
        params = parse_qs(urlsplit(filtered.value.url).query)
        assert params == {
            "limit": ["50"], "pending_first": ["1"], "status": [first["workflow_status"]],
            "pool_id": [str(pool["id"])], "author_id": [str(author["id"])],
            "from": [first["day"]], "to": [first["day"]],
        }
        expect(count).to_be_visible()
        expect(count).to_have_text("1")
        expect(count).to_have_accessible_name("1 Aufnahme")
        expect(listing.get_by_test_id("own-title")).to_contain_text(first["own_title"])
        search.fill("kein passender Titel")
        expect(count).to_have_text("0")
        expect(count).to_have_accessible_name("0 von 1 Aufnahmen")
        expect(listing.get_by_test_id("empty-state")).to_be_visible()
        with page.expect_response(lambda res: urlsplit(res.url).path == "/api/clinic/v1/recordings") as reset:
            listing.get_by_test_id("empty-state").get_by_test_id("reset").click()
        assert reset.value.ok
        assert parse_qs(urlsplit(reset.value.url).query) == {"limit": ["50"], "pending_first": ["1"]}
        expect(search).to_have_value("")
        expect(period).to_have_value("all")
        expect(count).to_have_text("1")
        expect(count).to_have_accessible_name("1 Aufnahme")

        listing.get_by_role("link", name="Aufnahme starten").click()
        for navigate in (None, page.reload, lambda: page.goto(app_base + "/#/neu")):
            if navigate:
                navigate()
            view = page.get_by_test_id("clinic-recording-view")
            purposes = view.get_by_role("group", name="Was möchten Sie aufnehmen?", exact=True)
            expect(purposes).to_be_visible()
            expect(purposes.get_by_role("radio")).to_have_count(4)
            for name in ("Sitzung", "Patientengespräch", "Bericht", "Persönliche Notizen"):
                purpose = purposes.get_by_role("radio", name=name, exact=True)
                expect(purpose).to_be_enabled()
                expect(purpose).to_have_accessible_description(
                    "Ans Sekretariat" if name == "Bericht" else "Nur für mich · wird nicht gesendet"
                )
            expect(purposes.get_by_role("radio", name="Bericht", exact=True)).to_be_checked()
            expect(view.get_by_test_id("rec-begin")).to_be_enabled()
            expect(view.get_by_test_id("rec-stop")).to_have_count(0)
            assert page.evaluate("window.captureRequests") == 0


RT04_TYPES = {
    "sitzung": "Sitzung",
    "patientengespraech": "Patientengespräch",
    "bericht": "Bericht",
    "notiz": "Persönliche Notizen",
}
RT04_SEED = """
    empty = user("rt04-empty", "rt04-empty@local.test")
    pools.add_author_member(pool.id, empty.id, actor_id=admin.id)
    report = db.session.get(workflow.ClinicWorkflowDictation, dic.id)
    report.status = workflow.DRAFT
    report.assignee_user_id = None
    for kind in ("sitzung", "patientengespraech", "notiz"):
        take = Recording(user_id=author.id, title=f"RT04 {kind}", status="COMPLETED",
                         original_filename="synthetic.wav")
        db.session.add(take)
        db.session.flush()
        private = ClinicDictation(recording_id=take.id, author_user_id=author.id, pool_id=pool.id,
                                  configured_recording_type=kind)
        db.session.add(private)
        db.session.flush()
        db.session.add(workflow.ClinicWorkflowDictation(
            id=private.id, author_user_id=author.id, pool_id=pool.id,
            status=workflow.DRAFT, audio_seconds=4))
    db.session.commit()
"""


@pytest.fixture(scope="module")
def rt04_base(tmp_path_factory):
    # Keep the original report (including its legacy type default) and add three private drafts.
    source = support.SERVER.replace("server = make_server", RT04_SEED + "\nserver = make_server", 1)
    with support.serve_app(tmp_path_factory.mktemp("rt04"), source) as base:
        yield base


@pytest.fixture(scope="module")
def rt04_states(browser, rt04_base):
    return {
        "rows": support.login(browser, rt04_base, support.ROLES["author"]),
        "empty": support.login(browser, rt04_base, "rt04-empty@local.test"),
    }


def _expect_rt04_rows(listing, kinds, items):
    assert sorted(item["recording_type"] for item in items) == sorted(kinds)
    rows = listing.locator("[data-row]")
    expect(rows).to_have_count(len(kinds))
    for item in items:
        kind = item["recording_type"]
        row = listing.locator(f'[data-row][data-id="{item["dictation_id"]}"]')
        expect(row).to_be_visible()
        type_label = row.get_by_test_id("recording-type")
        expect(type_label).to_be_visible()
        expect(type_label).to_have_text(RT04_TYPES[kind])
        expect(type_label.locator("svg")).to_have_css("display", "inline-block")
        expect(row).to_have_accessible_description(re.compile(RT04_TYPES[kind]))
        routing = row.get_by_test_id("recording-routing")
        expect(routing).to_be_visible()
        expect(routing).to_have_text("Sekretariat" if kind == "bericht" else "Nur für mich")
        status = row.get_by_test_id("recording-status")
        expect(status).to_be_visible()
        if kind == "bericht":
            expect(status).not_to_contain_text("Nur für Sie")
        else:
            expect(status).to_have_text("Arbeitsstand: Nur für Sie")
            expect(row).to_have_accessible_description(re.compile("Nur für Sie"))
            assert item["in_worklist"] is False
    for marker in ("pending-heading", "pending-shortcut"):
        if "bericht" in kinds:
            expect(listing.get_by_test_id(marker)).to_be_visible()
        else:
            expect(listing.get_by_test_id(marker)).to_have_count(0)


def _expect_rt04_mobile_layout(page, type_filter):
    overflow = support.horizontal_overflow(page)
    assert not (overflow["document"] or overflow["body"]), overflow
    target = type_filter.bounding_box()
    assert target is not None and min(target["width"], target["height"]) >= 48, target
    assert 0 <= target["x"] <= page.viewport_size["width"] - target["width"], target


@pytest.mark.parametrize("scenario", ["rows", "empty"])
@pytest.mark.parametrize("size,narrow_component", [*((size, False) for size in support.VIEWPORTS),
                                                     ("390x844", False), ("390x844", True)])
@pytest.mark.parametrize("theme", support.THEMES)
def test_recording_type_filter(browser, rt04_base, rt04_states, scenario, size, narrow_component, theme):
    width, height = support.RECORDER_VIEWPORTS[size]
    with browser.new_context(
        storage_state=rt04_states[scenario], viewport={"width": width, "height": height},
        has_touch=width == 390 and not narrow_component, is_mobile=width == 390 and not narrow_component,
        **support.theme_context_options(theme),
    ) as context:
        context.add_init_script(support.theme_init_script(theme))
        if narrow_component:
            # Exercise the list at this width separately from the real recorder-only gate.
            context.add_init_script("""(() => {
                const match = window.matchMedia.bind(window);
                window.matchMedia = query => match(['(width < 768px)', '(max-width: 767px)'].includes(query)
                    ? '(width: 0px)' : query);
            })()""")
        page = context.new_page()
        support._open_shell_view(page, rt04_base, "#/aufnahmen")
        listing = page.get_by_test_id("clinic-recordings-view")
        if width == 390 and not narrow_component:
            expect(page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.")).to_be_visible()
            expect(listing).to_have_count(0)
            if os.environ.get("V8_BROWSER_OUT"):
                OUT_DIR.mkdir(parents=True, exist_ok=True)
                stem = OUT_DIR / f"ly13-p01-phone-{scenario}-{theme}"
                page.screenshot(path=str(stem.with_suffix(".png")), animations="disabled")
                support.save_rendered_dom(page, stem.with_suffix(".html"))
            return
        control = listing.locator('select[data-testid="filter-type"]')
        expect(control).to_be_visible()
        expect(control).to_have_value("")
        expect(control.locator('option[value=""]')).to_have_text("Alle")
        assert set(control.locator("option").evaluate_all("options => options.map(option => option.value)")) == {
            "", *RT04_TYPES,
        }
        expect(control.locator("option")).to_have_count(5)
        initial = page.request.get(rt04_base + "/api/clinic/v1/recordings")
        assert initial.ok
        items = initial.json()["items"]
        if scenario == "rows":
            _expect_rt04_rows(listing, RT04_TYPES, items)
        else:
            expect(listing.get_by_test_id("empty-state")).to_be_visible()
            _expect_rt04_rows(listing, (), items)
        assert page.evaluate("document.documentElement.classList.contains('dark')") == (theme == "dark")
        if width <= 390:
            _expect_rt04_mobile_layout(page, control)
        if os.environ.get("V8_BROWSER_OUT"):
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            stem = OUT_DIR / f"rt04-p01-{scenario}-{size}-{theme}"
            page.screenshot(path=str(stem.with_suffix(".png")), full_page=True, animations="disabled")
            support.save_rendered_dom(page, stem.with_suffix(".html"))
            if scenario == "rows" and width <= 390:
                last = listing.locator("[data-row]").last
                last.scroll_into_view_if_needed()
                page.screenshot(path=str(stem.with_name(stem.name + "-list").with_suffix(".png")), animations="disabled")
        if scenario == "rows":
            for kind in (*RT04_TYPES, ""):
                with page.expect_response(
                    lambda response: urlsplit(response.url).path == "/api/clinic/v1/recordings"
                ) as response:
                    control.select_option(kind)
                assert response.value.ok
                params = parse_qs(urlsplit(response.value.url).query, keep_blank_values=True)
                assert params.get("recording_type") == ([kind] if kind else None)
                expect(control).to_have_value(kind)
                _expect_rt04_rows(listing, (kind,) if kind else RT04_TYPES, response.value.json()["items"])
                if width <= 390:
                    _expect_rt04_mobile_layout(page, control)
