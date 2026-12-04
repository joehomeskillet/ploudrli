"""Browser verification for CC-06 round 2 findings 1, 3, 4 and 5."""

from __future__ import annotations

import pytest
from playwright.sync_api import expect

import v8_browser_support as support
from v8_browser_support import _wait_loading_overlay_gone, theme_init_script


@pytest.fixture(scope="module")
def app_base(tmp_path_factory):
    with support.serve_app(tmp_path_factory.mktemp("cc06-r2"), support.SERVER) as base:
        yield base


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_befund1_and_3_dictation_header_secondary_and_flat_actions(browser, app_base, role_states, theme):
    with browser.new_context(
        storage_state=role_states["author"],
        color_scheme=theme,
        viewport={"width": 1440, "height": 900},
    ) as context:
        context.add_init_script(theme_init_script(theme))
        page = context.new_page()

        # In Aufnahmen / Arbeitsliste (author), "Neue Aufnahme" is primary; in #/live it is in the header.
        page.goto(app_base + "/#/live")
        _wait_loading_overlay_gone(page)
        expect(page.get_by_test_id("clinic-live-picker")).to_be_visible()
        header_new = page.get_by_test_id("nav-clinic-new")
        expect(header_new).to_be_visible()
        assert "top-action--secondary" not in (header_new.get_attribute("class") or "")
        primary_header_bg = header_new.evaluate("el => getComputedStyle(el).backgroundColor")

        page.goto(app_base + "/#/aufnahmen")
        _wait_loading_overlay_gone(page)
        expect(page.get_by_test_id("clinic-recordings-view")).to_be_visible()
        assert page.get_by_test_id("start-recording").evaluate(
            "el => getComputedStyle(el).backgroundColor"
        ) == primary_header_bg

        # Open dictation -> correction view, then detail, review, output, jobs, activity.
        page.locator("[data-row]").first.click()
        expect(page.get_by_test_id("clinic-correction-view")).to_be_visible()
        for tab_testid, view_selector in (
            (None, "[data-testid=clinic-correction-view]"),
            ("clinic-dictation-link-detail", "[data-testid=clinic-detail-view]"),
            ("clinic-dictation-link-review", "[data-testid=clinic-review-view]"),
            ("clinic-dictation-link-output", "[data-testid=output-view]"),
            ("clinic-dictation-link-jobs", "[data-testid=clinic-jobs-view]"),
            ("clinic-dictation-link-activity", "h1:has-text('Diktatverlauf')"),
        ):
            if tab_testid:
                page.get_by_test_id(tab_testid).click()
            expect(page.locator(view_selector)).to_be_visible()
            expect(header_new).to_be_visible()
            assert "top-action--secondary" in (header_new.get_attribute("class") or ""), view_selector
            bg = header_new.evaluate("el => getComputedStyle(el).backgroundColor")
            assert bg != primary_header_bg, (theme, view_selector, bg, primary_header_bg)

        # Back to Diktatdetails to verify DM-07 (no card-in-card in actions) and primary document action.
        page.get_by_test_id("clinic-dictation-link-detail").click()
        detail = page.get_by_test_id("clinic-detail-view")
        expect(detail).to_be_visible()
        actions = detail.get_by_test_id("actions")
        expect(actions).to_be_visible()
        assert actions.evaluate(
            """el => !el.classList.contains('panel')
                && parseFloat(getComputedStyle(el).borderTopWidth) === 0
                && !el.parentElement.closest('.panel')"""
        )
        doc_fill = detail.get_by_test_id("document-fill")
        expect(doc_fill).to_be_visible()
        assert doc_fill.evaluate(
            "el => getComputedStyle(el).backgroundColor"
        ) == primary_header_bg


def test_befund4_recordings_search_width_and_more_filters(browser, app_base, role_states):
    with browser.new_context(
        storage_state=role_states["author"],
        viewport={"width": 1440, "height": 900},
    ) as context:
        page = context.new_page()
        page.goto(app_base + "/#/aufnahmen")
        _wait_loading_overlay_gone(page)
        listing = page.get_by_test_id("clinic-recordings-view")
        expect(listing.locator("[data-row]").first).to_be_visible()

        search_box = listing.get_by_test_id("filter-search").bounding_box()
        status_box = listing.get_by_test_id("filter-status").bounding_box()
        assert search_box["width"] > status_box["width"] * 1.4

        more_btn = listing.get_by_test_id("more-filters-toggle")
        expect(more_btn).to_be_visible()
        modal = listing.locator("dialog.clinic-dialog:modal")
        expect(modal).to_have_count(0)
        for secondary in ("filter-period", "filter-type", "filter-pool", "filter-author"):
            expect(listing.get_by_test_id(secondary)).not_to_be_visible()

        more_btn.click()
        expect(modal).to_have_accessible_name("Weitere Filter")
        for secondary in ("filter-period", "filter-type", "filter-pool", "filter-author"):
            ctrl = listing.get_by_test_id(secondary)
            expect(ctrl).to_be_visible()
            assert ctrl.bounding_box()["height"] >= 48

        with page.expect_response(lambda res: "/api/clinic/v1/recordings" in res.url):
            listing.get_by_test_id("filter-type").select_option("bericht")
        expect(listing.get_by_test_id("more-filters-count")).to_have_text("Aktive Kriterien: 1")
        expect(listing.get_by_test_id("remove-filter")).to_have_count(1)

        # User can still close "Weitere Filter" while a secondary filter is active (not locked).
        page.keyboard.press("Escape")
        expect(modal).to_have_count(0)
        expect(more_btn).to_be_focused()
        expect(listing.get_by_test_id("more-filters-count")).to_be_visible()
        expect(listing.get_by_test_id("remove-filter")).to_be_visible()

        # Removing the chip clears the active criterion and count badge.
        with page.expect_response(lambda res: "/api/clinic/v1/recordings" in res.url):
            listing.get_by_test_id("remove-filter").click()
        expect(listing.get_by_test_id("more-filters-count")).to_have_count(0)


def test_befund5_worklist_table_alignment_and_duration(browser, app_base, role_states):
    with browser.new_context(
        storage_state=role_states["typist"],
        viewport={"width": 1440, "height": 900},
    ) as context:
        page = context.new_page()
        page.goto(app_base + "/#/arbeitsliste")
        _wait_loading_overlay_gone(page)
        worklist = page.get_by_test_id("clinic-worklist-view")
        worklist.get_by_test_id("worklist-table-toggle").click()
        expect(worklist.locator(".cl-open-title").first).to_be_visible()

        metrics = worklist.evaluate(
            """root => {
                const lineCount = node => {
                    const range = document.createRange();
                    range.selectNodeContents(node);
                    return range.getClientRects().length;
                };
                const title = root.querySelector('.cl-open-title strong').getBoundingClientRect();
                const ref = root.querySelector('.cl-row-reference').getBoundingClientRect();
                const durTh = root.querySelector('th.timecol');
                const durTd = root.querySelector('td[data-label="Dauer"]');
                const dictSpan = root.querySelector('td[data-label="Diktiert von"] .entity-name');
                const dateTd = root.querySelector('td[data-label="Erstellt"]');
                const statusChip = root.querySelector('.cl-workflow-status');
                const durStyle = getComputedStyle(durTd);
                const durThStyle = getComputedStyle(durTh);
                const statusStyle = getComputedStyle(statusChip);
                return {
                    titleLeft: title.x,
                    refLeft: ref.x,
                    durAlign: durStyle.textAlign,
                    durThAlign: durThStyle.textAlign,
                    durTabular: durStyle.fontVariantNumeric,
                    dictLines: lineCount(dictSpan),
                    dateLines: lineCount(dateTd),
                    statusWordBreak: statusStyle.wordBreak,
                    statusOverflowWrap: statusStyle.overflowWrap,
                    docOverflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
                };
            }"""
        )
        assert abs(metrics["titleLeft"] - metrics["refLeft"]) <= 1.0, metrics
        assert metrics["durAlign"] in ("right", "end"), metrics
        assert metrics["durThAlign"] in ("right", "end"), metrics
        assert "tabular-nums" in metrics["durTabular"], metrics
        assert metrics["dictLines"] == 1, metrics
        assert metrics["dateLines"] == 1, metrics
        assert metrics["statusWordBreak"] == "normal", metrics
        assert metrics["statusOverflowWrap"] == "break-word", metrics
        assert not metrics["docOverflow"], metrics
