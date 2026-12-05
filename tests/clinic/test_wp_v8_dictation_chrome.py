"""Dictation metadata and shared navigation in the mounted clinic shell."""

import pytest
from playwright.sync_api import expect, sync_playwright

from test_wp_mount_correction import TYPIST, _launch, _login, _open_from_worklist, live_server
from test_wp_v8_shell_mount_dictation import VIEWS


def test_template_picker_loads_only_when_opened_for_assigned_typist(live_server):
    base, dictation = live_server
    templates_url = f"{base}/api/clinic/v1/templates?dictation_id={dictation}"
    with sync_playwright() as playwright:
        browser = _launch(playwright)
        try:
            page = _login(browser, base, TYPIST)
            requests = []
            page.on("request", lambda req: requests.append(req.url) if "/api/clinic/v1/templates" in req.url else None)
            _open_from_worklist(page, base)
            page.locator("[data-action=acquire]").click()
            picker = page.get_by_role("button", name="Vorlage einfügen", exact=True)
            expect(picker).to_be_enabled()
            assert not requests, requests
            with page.expect_response(templates_url) as loaded:
                picker.click()
            assert loaded.value.ok, loaded.value.text()
            expect(page.get_by_test_id("template-menu")).to_contain_text("Für dieses Diktat sind keine Vorlagen verfügbar.")
            assert requests == [templates_url]
        finally:
            browser.close()


@pytest.mark.parametrize("unavailable", [False, True], ids=["seeded-staff", "detail-503"])
def test_worklist_opens_correction_with_staff_and_navigation(live_server, unavailable):
    base, dictation = live_server
    detail = f"{base}/api/clinic/v1/dictations/{dictation}/detail"
    with sync_playwright() as playwright:
        browser = _launch(playwright)
        try:
            page = _login(browser, base, TYPIST)
            if unavailable:
                page.route(detail, lambda route: route.fulfill(status=503, json={}))
            page.goto(base + "/")
            page.get_by_test_id("nav-clinic-worklist").click()
            worklist = page.get_by_test_id("clinic-worklist-view")
            worklist.get_by_test_id("worklist-table-toggle").click()
            row = worklist.locator(f'[data-row][data-id="{dictation}"]')
            with page.expect_response(detail) as read:
                row.get_by_test_id("preview-row").click()
            assert read.value.status == (503 if unavailable else 200)
            worklist.get_by_role("button", name="Öffnen", exact=True).click()
            view = page.locator(".clinic-correction-view")
            expect(view.locator("dd[data-dictator-name]")).to_have_text("Nicht verfügbar" if unavailable else "u213")
            expect(view.locator("dd[data-pool-name]")).to_have_text("Nicht verfügbar" if unavailable else "Schreibdienst 213")
            head = view.locator(".pagehead")
            expect(head.get_by_test_id("clinic-correction-back")).to_be_visible()
            expect(head.get_by_test_id("clinic-dictation-nav")).to_be_visible()
        finally:
            browser.close()


@pytest.mark.parametrize("width,height", [(1440, 900)])
def test_navigation_stays_in_place_across_dictation_views(live_server, width, height):
    base, _ = live_server
    with sync_playwright() as playwright:
        browser = _launch(playwright)
        try:
            page = _login(browser, base, TYPIST)
            template_requests = []
            page.on("request", lambda req: template_requests.append(req.url)
                    if "/api/clinic/v1/templates?dictation_id=" in req.url else None)
            _open_from_worklist(page, base)
            page.set_viewport_size({"width": width, "height": height})
            nav = page.get_by_role("navigation", name="Diktat", exact=True)
            back_to_worklist = page.get_by_role("button", name="Zurück zur Arbeitsliste", exact=True)
            editor = page.get_by_test_id("clinic-correction-view")
            expect(editor.locator("dd[data-dictator-name]")).to_have_text("u213")
            expect(editor.locator("dd[data-pool-name]")).to_have_text("Schreibdienst 213")
            head = editor.locator(".pagehead")
            expect(head.get_by_test_id("clinic-correction-back")).to_be_visible()
            expect(head.get_by_test_id("clinic-dictation-nav")).to_be_visible()
            start = [el.bounding_box() for el in (back_to_worklist, nav)]
            for view in ["correction", *(view[0] for view in VIEWS)]:
                if view != "correction":
                    tab = nav.get_by_test_id(f"clinic-dictation-link-{view}")
                    tab.click()
                    expect(tab).to_have_attribute("aria-current", "page")
                if view == "review":
                    expect(page.get_by_test_id("clinic-review-view")).to_have_attribute("aria-busy", "false")
                back = (
                    page.get_by_role("button", name="Zurück zum Editor", exact=True)
                    if view == "detail" else back_to_worklist
                )
                expect(back.locator("[data-clinic-icon=back][aria-hidden=true]")).to_be_visible()
                for el, initial in zip((back, nav), start):
                    rect = el.bounding_box()
                    for axis in ("x", "y"):
                        assert rect[axis] == pytest.approx(initial[axis], abs=1), (view, axis)
                tabs = nav.get_by_role("button")
                expect(tabs).to_have_count(5)
                assert len({tab.bounding_box()["y"] for tab in tabs.all()}) == 1
            back_to_worklist.click()
            expect(page.get_by_test_id("clinic-worklist-view")).to_be_visible()
            assert not template_requests, template_requests
        finally:
            browser.close()
