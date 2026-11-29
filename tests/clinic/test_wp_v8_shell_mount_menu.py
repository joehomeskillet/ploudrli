"""Menu-level V8 views mounted in the clinic shell (v8-71; V8 P04, P05, P08, P09, P19, P21, DESIGN_SYSTEM section 1).

The real application runs in a child process (the synthetic server of the w213 mount test).
Headless Chromium checks that each of the six views is reachable through its entry and its hash route and that
its module root renders (1280x720), that desktop entries are reachable at 768x844 and 820x844, that icon-only entries have
accessible names and a tooltip, and that the Archiv hands a dictation over to the existing correction view.
The rendered page also carries the clinic markup with legacy boot settings.

The browser cases need Playwright, its Chromium, the gitignored static/vendor and a built static/css/tailwind.css.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from clinic_support import ALLOW_NARROW_DESKTOP_COMPONENTS
from test_audit_live_draft_picker_browser import AUTHOR, _create, draft_app as _draft_app
from test_wp_mount_correction import _login as _login_author

ROOT = Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("clinic_shell_nav_fixtures", ROOT / "tests/clinic/test_wp_v8_shell_nav.py")
_nav = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_nav)
live_server = _nav.live_server
draft_app = _draft_app
_render = _nav._render
_launch = _nav._launch
_login = _nav._login

# hash route, module root selector, entry (how a user reaches it)
VIEWS = [
    ("#/neu", "[data-testid=clinic-recording-view]", "menu-new-recording"),
    ("#/live", "[data-testid=clinic-live-view]", "menu-live"),
    ("#/archiv", "[data-testid=clinic-archive-view]", "menu-archive"),
    ("#/import", "[data-testid=clinic-import-view]", "menu-file"),
    ("#/einstellungen", ".clinic-settings-view", "user-menu:nav-clinic-settings"),
    ("#/offline", ".clinic-offline", "user-menu:nav-clinic-offline"),
]
NEW_MARKUP = ("clinic-menu-actions", "clinic-menu-view", "nav-clinic-new", "nav-clinic-offline", "nav-clinic-settings",
              "clinic-recording-view", "clinic-live-draft-picker", "clinic-archive-view", "clinic-import-view", "clinic-settings-view",
              "clinic-offline-view", "V8 menu views")


def _stub(page, dictation):
    item = {"dictation_id": dictation, "workflow_status": "zu_archivieren", "day": "2026-11-19", "time_source": "recorded",
            "sort_time": "2026-11-19T08:00:00Z", "duration_ms": 4000, "dictated_by": {"display_name": "Synthetisch"},
            "staff_pools": [], "lease_holder": None}
    page.route("**/api/clinic/v1/recordings*", lambda route: route.fulfill(
        status=200, content_type="application/json", body=json.dumps({"items": [item], "next_cursor": None})))


def _mounted(page):
    # Before Vue has mounted, the page still holds the raw template with every v-if branch; wait for the app.
    page.locator(".app-loading-overlay").first.wait_for(state="detached", timeout=30000)


def _open_entry(page, entry):
    if entry.startswith("user-menu:"):
        page.locator("[data-user-menu-toggle]").first.click()
        page.locator(f"[data-testid={entry.split(':', 1)[1]}]").click()
    else:
        page.locator(f"[data-testid={entry}]").first.click()


def _hash(page):
    return page.evaluate("window.location.hash")


def _start(browser, base, dictation, width, height):
    page = _login(browser, base, width, height)
    if width == 390:
        page.add_init_script(ALLOW_NARROW_DESKTOP_COMPONENTS)
    _stub(page, dictation)
    page.goto(base + "/?dictation=" + dictation + "#/aufnahmen")
    _mounted(page)
    page.locator("[data-testid=clinic-recordings-view]").wait_for(state="visible", timeout=30000)
    return page


@pytest.mark.parametrize("hash_route,root,entry", VIEWS)
def test_view_reachable_by_entry_and_by_hash_route(live_server, hash_route, root, entry):
    from playwright.sync_api import sync_playwright

    base, dictation = live_server
    with sync_playwright() as p:
        browser = _launch(p)
        try:
            page = _start(browser, base, dictation, 1280, 720)
            # By its entry.
            _open_entry(page, entry)
            page.locator(root).wait_for(state="visible", timeout=30000)
            assert page.locator(root).count() == 1
            assert _hash(page) == hash_route
            # Back to Aufnahmen, then by the direct hash route.
            page.locator("[data-testid=nav-recordings]").click()
            page.locator("[data-testid=clinic-recordings-view]").wait_for(state="visible", timeout=30000)
            page.goto(base + "/?dictation=" + dictation + hash_route)
            page.reload()
            _mounted(page)
            page.locator(root).wait_for(state="visible", timeout=30000)
            assert page.locator(root).count() == 1  # the mounted view, not the raw template branches
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()


@pytest.mark.parametrize("width,height", [(1440, 900), (820, 844), (390, 844)])
def test_recording_entry_matches_the_current_view(live_server, width: int, height: int) -> None:
    from playwright.sync_api import expect, sync_playwright

    base, dictation = live_server
    with sync_playwright() as p:
        browser = _launch(p)
        try:
            page = _login(browser, base, width, height)
            _stub(page, dictation)
            page.route("**/api/clinic/v1/recording-takes/preflight", lambda route: route.fulfill(json={"routable": True}))
            mobile = width < 768
            page.goto(base if mobile else base + "/#/aufnahmen")
            _mounted(page)
            new = page.get_by_role("link", name="Neue Aufnahme", exact=True).and_(page.get_by_test_id("nav-clinic-new"))
            expect(new).to_be_hidden()
            start = (page.get_by_role("button", name="Neue Aufnahme", exact=True) if mobile
                     else page.get_by_role("link", name="Aufnahme starten", exact=True))
            expect(start).to_have_count(1)
            if width == 820:
                page.get_by_test_id("nav-clinic-worklist").click()
                expect(new).to_be_hidden()
                start = page.get_by_test_id("clinic-worklist-view").get_by_role("link", name="Aufnahme starten", exact=True)
            start.click()
            _mounted(page)
            recorder_start = page.get_by_role("button").and_(page.get_by_test_id("rec-begin"))
            expect(recorder_start).to_be_visible()
            expect(recorder_start).to_be_enabled()
            # RX-152: four recording purposes in the recorder setup.
            purposes = page.get_by_test_id("clinic-recording-view").get_by_role(
                "group", name="Was möchten Sie aufnehmen?", exact=True,
            )
            session = purposes.get_by_role("radio", name="Sitzung", exact=True)
            expect(session).to_be_visible()
            expect(session).to_be_enabled()
            expect(purposes.get_by_role("radio")).to_have_count(4)
            expect(purposes.get_by_role("radio", name="Bericht", exact=True)).to_be_checked()
            expect(purposes.get_by_test_id("rec-start").get_by_role("radio")).to_be_checked()
            expect(new).to_be_hidden()
            page.reload()
            _mounted(page)
            expect(recorder_start).to_be_visible()
            expect(recorder_start).to_be_enabled()
            expect(new).to_be_hidden()
            if mobile:
                page.get_by_role("button", name="Aufnahmen – Zu meinen offenen Aufnahmen", exact=True).click()
                expect(start).to_be_visible()
            else:
                page.get_by_test_id("nav-recordings").click()
                recordings = page.get_by_test_id("clinic-recordings-view")
                expect(recordings.get_by_role("link", name="Aufnahme starten", exact=True)).to_be_visible()
                page.get_by_test_id("nav-clinic-worklist").click()
                worklist = page.get_by_test_id("clinic-worklist-view")
                expect(worklist.get_by_role("link", name="Aufnahme starten", exact=True)).to_be_visible()
                expect(new).to_be_hidden()
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()


def test_live_picker_creates_a_named_draft_for_an_owned_dictation(draft_app):
    from playwright.sync_api import expect, sync_playwright

    base, originals = draft_app
    with sync_playwright() as p:
        browser = _launch(p)
        try:
            page = _login_author(browser, base, AUTHOR)
            page.goto(base + "/#/live")
            _mounted(page)
            picker = page.locator("[data-testid=clinic-live-picker]")
            picker.wait_for(state="visible", timeout=30000)
            expect(picker.get_by_test_id("clinic-live-open")).to_be_disabled()
            _create(page, next(iter(originals)), "Synthetischer Entwurf")
            expect(page.get_by_test_id("clinic-live-view")).to_be_visible()
            expect(picker).to_be_visible()
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()


def test_toolbar_is_not_a_primary_tab_and_archive_opens_the_correction_view(live_server):
    from playwright.sync_api import sync_playwright

    base, dictation = live_server
    with sync_playwright() as p:
        browser = _launch(p)
        try:
            page = _start(browser, base, dictation, 1280, 720)
            tabs = page.locator("[data-testid=clinic-primary-nav] button")
            assert [t.strip() for t in tabs.all_inner_texts()] == ["Aufnahmen", "Arbeitsliste"]
            assert [t.strip() for t in page.locator("[data-testid=clinic-menu-actions] button").all_inner_texts()] == [
                "Neue Aufnahme", "Datei", "Live-Diktat", "Archiv"]
            assert page.get_by_test_id("start-recording").count() == 1
            assert page.locator("header button[aria-label='Neue Aufnahme']:visible, header [data-testid=nav-clinic-new]:visible").count() == 0
            page.locator("[data-testid=menu-archive]").click()
            page.locator("[data-testid=clinic-archive-view]").wait_for(state="visible", timeout=30000)
            assert page.locator("[data-testid=menu-archive]").get_attribute("aria-current") == "page"
            page.locator("[data-testid=archive-open]").first.click()
            page.locator("[data-testid=clinic-correction-view]").wait_for(state="visible", timeout=30000)
            assert dictation in page.locator("[data-testid=clinic-correction-view]").inner_text()
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()


def test_archive_back_returns_to_aufnahmen(live_server):
    from playwright.sync_api import sync_playwright

    base, dictation = live_server
    with sync_playwright() as p:
        browser = _launch(p)
        try:
            page = _start(browser, base, dictation, 1280, 720)
            page.locator("[data-testid=menu-archive]").click()
            page.locator("[data-testid=archive-back]").wait_for(state="visible", timeout=30000)
            page.locator("[data-testid=archive-back]").click()
            page.locator("[data-testid=clinic-recordings-view]").wait_for(state="visible", timeout=30000)
            assert _hash(page) == "#/aufnahmen"
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()


def test_recordings_reachable_while_live_drafts_load(live_server):
    from playwright.sync_api import expect, sync_playwright

    base, dictation = live_server
    with sync_playwright() as p:
        browser = _launch(p)
        try:
            # Phones only record (MB-01); the FX-a165ab regression runs on the desktop shell.
            page = _login(browser, base, 1280, 720)
            _stub(page, dictation)
            page.goto(base + "/#/aufnahmen")
            page.reload()
            _mounted(page)
            held = []
            drafts_url = "**/api/clinic/v1/live/drafts"
            page.route(drafts_url, lambda route: held.append(route))
            with page.expect_request(drafts_url):
                _open_entry(page, "menu-live")
            try:
                expect(page.get_by_text("Entwürfe werden geladen …", exact=True)).to_be_visible()
                page.locator("[data-testid=nav-recordings]").click()
                expect(page.get_by_test_id("clinic-recordings-view")).to_be_visible()
                assert _hash(page) == "#/aufnahmen"
            finally:
                for route in held:
                    route.fulfill(json={"drafts": []})
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()


@pytest.mark.parametrize("width", [768, 820])
def test_narrow_desktop_entries_reachable_with_accessible_names(live_server, width: int):
    from playwright.sync_api import sync_playwright

    base, dictation = live_server
    with sync_playwright() as p:
        browser = _launch(p)
        try:
            page = _start(browser, base, dictation, width, 844)
            new = page.get_by_role("link", name="Aufnahme starten", exact=True).and_(page.get_by_test_id("start-recording"))
            page.get_by_test_id("nav-clinic-worklist").click()
            worklist_start = page.get_by_test_id("clinic-worklist-view").get_by_test_id("start-recording")
            worklist_start.wait_for(state="visible")
            assert worklist_start.get_attribute("href") == "/#/neu"
            page.goto(base + "/#/live")
            header_new = page.get_by_test_id("nav-clinic-new")
            header_new.wait_for(state="visible")
            assert header_new.get_attribute("aria-label") == "Neue Aufnahme"
            page.get_by_test_id("nav-recordings").click()
            new.wait_for(state="visible")
            assert new.is_visible()
            # The connection entry is a text link of the profile menu (LY-01).
            page.locator("[data-user-menu-toggle]").first.click()
            offline = page.locator("[data-testid=nav-clinic-offline]")
            assert offline.is_visible()
            assert offline.inner_text().strip() == "Verbindungsstatus / Entwürfe"
            page.keyboard.press("Escape")
            for view_root, entry in (("[data-testid=clinic-recording-view]", "start-recording"),
                                     (".clinic-offline", "user-menu:nav-clinic-offline"),
                                     ("[data-testid=clinic-live-picker]", "menu-live"),  # no ?dictation after a header-link reload
                                     ("[data-testid=clinic-archive-view]", "menu-archive"),
                                     ("[data-testid=clinic-import-view]", "menu-file"),
                                     (".clinic-settings-view", "user-menu:nav-clinic-settings")):
                page.locator("[data-testid=nav-recordings]").click()
                page.locator("[data-testid=clinic-recordings-view]").wait_for(state="visible", timeout=30000)
                _open_entry(page, entry)
                page.locator(view_root).wait_for(state="visible", timeout=30000)
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()


def test_icon_only_entries_have_a_tooltip(live_server):
    from playwright.sync_api import sync_playwright

    base, dictation = live_server
    with sync_playwright() as p:
        browser = _launch(p)
        try:
            page = _start(browser, base, dictation, 1280, 720)
            page.goto(base + "/#/live")
            _mounted(page)
            new = page.locator("[data-testid=nav-clinic-new]")
            new.wait_for(state="visible")
            assert new.get_attribute("aria-label") == "Neue Aufnahme"
            new.focus()
            tip = page.locator("[role=tooltip]")
            tip.wait_for(state="visible", timeout=10000)
            assert tip.inner_text() == "Neue Aufnahme"
            assert new.get_attribute("aria-describedby") == tip.get_attribute("id")
            page.keyboard.press("Escape")
            tip.wait_for(state="detached", timeout=10000)
        finally:
            browser.close()


def test_clinic_page_renders_the_menu_entries(tmp_path):
    out = _render(tmp_path, True)
    for needle in ("clinic-menu-actions", "clinic-menu-view", "nav-clinic-new", "nav-clinic-offline", "nav-clinic-settings",
                   "<clinic-recording-view", "<clinic-live-draft-picker", "<clinic-archive-view", "<clinic-import-view",
                   "<clinic-settings-view", "<clinic-offline-view"):
        assert needle in out, needle
    assert 'aria-label="Neue Aufnahme"' in out and "Verbindungsstatus / Entwürfe" in out and "fa-wifi" not in out
    assert "switchToUploadView" not in out.split('data-testid="nav-clinic-new"', 1)[0].rsplit("New Recording Button", 1)[-1]


def test_legacy_boot_config_still_renders_the_clinic_menu(tmp_path):
    out = _render(tmp_path, False)
    assert 'data-clinic-mode="True"' in out
    for needle in NEW_MARKUP:
        assert needle in out, needle
    assert "switchToUploadView" not in out.split('data-testid="nav-clinic-new"', 1)[0].rsplit("New Recording Button", 1)[-1]
