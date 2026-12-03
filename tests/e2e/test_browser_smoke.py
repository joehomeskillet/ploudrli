"""Browser smoke test: every page loads and its header works, in a real browser.

The API-level tests never render a page, so two header regressions reached a
release: a Vue template error (an element with both v-text and fallback text)
that left the header blank, and a request for vendor/js/vue.global.prod.js, a
file the image does not contain, which left the settings-page headers empty.
This test logs in through the login form, opens each page in headless
Chromium, and fails on:

- any same-origin response with status 400 or higher;
- any JavaScript error (uncaught exception or console error);
- template text left in the page (``${`` or ``{{``);
- a header that is not mounted, or a user menu that does not open with its
  entries;
- the Tailwind Play CDN build (vendor/js/tailwind.min.js or
  cdn.tailwindcss.com) requested, or its "should not be used in production"
  console warning; the stylesheet is compiled at build time instead;
- Tailwind utilities from static/css/tailwind.css not applied;
- translation keys (for example ``nav.account``) shown as text in the header.

It runs only with SPEAKR_BROWSER_SMOKE=1. Page smoke tests use a running
Speakr at SPEAKR_BASE_URL (see tests/e2e/run_speakr.py), with credentials from
SPEAKR_SMOKE_USER / SPEAKR_SMOKE_PASSWORD or config/env.whisperx.example.
The admin account flows use a separate local server seeded with synthetic accounts.

The response, JavaScript and template checks, with their console allowlist,
are in browser_checks.py, shared with test_group_permission_ui.py.
"""

import os
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

pytestmark = pytest.mark.skipif(os.environ.get("SPEAKR_BROWSER_SMOKE") != "1",
                                reason="browser smoke test; set SPEAKR_BROWSER_SMOKE=1 with Speakr running")

playwright_api = pytest.importorskip("playwright.sync_api") if os.environ.get("SPEAKR_BROWSER_SMOKE") == "1" else None

from browser_checks import PageProblems, check_common, login, open_page  # noqa: E402
from smoke_env import read_example  # noqa: E402

if playwright_api is not None:
    sys.path.insert(0, str(Path(HERE).parent / "clinic"))
    from test_wp_mount_admin import (  # noqa: F401
        ADMIN_EMAIL, AUTHOR_EMAIL, PASSWORD as CLINIC_PASSWORD, live_server,
    )

BASE = os.environ.get("SPEAKR_BASE_URL", "http://127.0.0.1:8899").rstrip("/")
_example = read_example()
USER = os.environ.get("SPEAKR_SMOKE_USER", _example.get("ADMIN_EMAIL", "admin@example.com"))
PASSWORD = os.environ.get("SPEAKR_SMOKE_PASSWORD", _example.get("ADMIN_PASSWORD", "changeme"))

MENU_ENTRIES = ("Notifications", "Settings", "Sign out")
# A translation key: two or more dot-separated identifiers, the first one
# lower case (nav.account, tokenBudget.percentage).
TRANSLATION_KEY = re.compile(r"\b[a-z][a-zA-Z]*(?:\.[a-zA-Z]+)+\b")


@pytest.fixture(scope="module")
def smoke_browser():
    with playwright_api.sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE") or None)
        try:
            yield browser
        finally:
            browser.close()


@pytest.fixture(scope="module")
def browser_page(smoke_browser):
    with smoke_browser.new_context(viewport={"width": 1400, "height": 900}, locale="en-US") as context:
        page = context.new_page()
        problems = PageProblems(page, BASE)
        login(page, BASE, USER, PASSWORD)
        problems.reset()
        yield page, problems


def _open(page, problems, path):
    return open_page(page, problems, BASE, path)


def _check_common(page, problems, path):
    check_common(page, problems, path)


def _check_header_translated(page, path, selector):
    header = page.locator(selector).first
    assert header.count() == 1, f"{path}: no header ({selector})"
    keys = TRANSLATION_KEY.findall(header.inner_text())
    assert not keys, f"{path}: translation keys shown in the header: {keys}"


def _open_admin_menu(page, path):
    toggle = page.locator("[data-user-menu-toggle]:visible").first
    assert toggle.count() == 1, f"{path}: no user menu button in the header"
    toggle.click()
    menu = page.locator("[data-user-menu-dropdown]:visible").first
    menu.wait_for(state="visible", timeout=5000)
    assert "Shared recordings" not in menu.inner_text(), f"{path}: removed sharing entry in user menu"
    assert menu.locator('a[href="/account"]').is_visible()
    assert menu.locator('a[href="/admin"]').is_visible()  # The smoke user is an admin.
    return menu


def _check_user_menu(page, path):
    menu = _open_admin_menu(page, path)
    text = menu.inner_text()
    missing = [entry for entry in MENU_ENTRIES if entry not in text]
    assert not missing, f"{path}: user menu is missing {missing}"
    assert menu.locator('form[action="/logout"] button').is_visible()
    page.keyboard.press("Escape")
    page.mouse.click(5, 400)


def _clinic_menu(page, path):
    menu = _open_admin_menu(page, path)
    notifications = menu.locator("[data-notifications-toggle]")
    notifications.click()
    playwright_api.expect(menu.locator("[data-notifications-panel]")).to_be_visible()
    notifications.click()
    playwright_api.expect(menu.locator("[data-notifications-panel]")).to_be_hidden()
    settings = menu.get_by_role("menuitem", name="Einstellungen", exact=True)
    playwright_api.expect(settings).to_have_attribute("href", "/#/einstellungen")
    return menu


def test_signed_in_smoke_administrator(browser_page):
    page, _ = browser_page
    response = page.request.get(f"{BASE}/api/v1/users/me", max_redirects=0)
    assert response.status == 200
    profile = response.json()
    expected_admin = profile["is_admin"] and USER.casefold() in (profile["email"].casefold(), profile["username"].casefold())
    assert expected_admin, "the session belongs to a different account or lacks admin rights"


def test_main_view(browser_page):
    page, problems = browser_page
    _open(page, problems, "/")
    assert page.locator("[data-v-app]").count() >= 1, "/: the app did not mount"
    _check_header_translated(page, "/", "header")
    nav = page.get_by_role("navigation", name="Klinik", exact=True)
    for label, view in (("Arbeitsliste", "clinic-worklist-view"), ("Aufnahmen", "clinic-recordings-view")):
        nav.get_by_role("button", name=label, exact=True).click()
        playwright_api.expect(page.get_by_test_id(view)).to_be_visible()
    menu = _clinic_menu(page, "/")
    menu.get_by_role("menuitem", name="Benutzer wechseln", exact=True).click()
    dialog = page.get_by_role("dialog", name="Benutzer wechseln", exact=True)
    cancel = dialog.get_by_role("button", name="Abbrechen", exact=True)
    playwright_api.expect(cancel).to_be_focused()
    cancel.click()
    playwright_api.expect(dialog).to_be_hidden()
    _check_common(page, problems, "/")
    _open_admin_menu(page, "/").get_by_role("menuitem", name="Einstellungen", exact=True).click()
    playwright_api.expect(page).to_have_url(BASE + "/#/einstellungen")
    playwright_api.expect(page.get_by_role("heading", name="Einstellungen", exact=True)).to_be_visible()
    _check_common(page, problems, "/#/einstellungen")
    # The removed upstream sharing capability must stay unavailable to a signed-in admin.
    for endpoint in ("/api/permissions/can-share-publicly", "/api/recordings/shared-with-me"):
        assert page.request.get(BASE + endpoint, max_redirects=0).status == 404, endpoint


@pytest.mark.parametrize("path", ["/account", "/admin"])
def test_settings_pages(browser_page, path):
    page, problems = browser_page
    _open(page, problems, "/")
    menu = _open_admin_menu(page, "/")
    if path == "/admin":
        # This fixture has no statistics grant or access to staging collection.
        problems.expect(403, "/api/clinic/v1/statistics/aggregates")
        problems.expect(404, "/api/clinic/v1/statistics/collection")
    with page.expect_response(lambda r: r.url == BASE + path and r.request.is_navigation_request()) as target:
        menu.locator(f'a[href="{path}"]').click()
    response = target.value
    assert response is not None and response.status == 200, f"{path}: HTTP {response and response.status}"
    header = page.locator("#global-header")
    playwright_api.expect(header, f"{path}: no shared page header").to_have_count(1)
    playwright_api.expect(header, f"{path}: the page header did not mount").to_have_attribute("data-v-app", "")
    nav = header.get_by_role("navigation", name="Klinik", exact=True)
    for name, href in (("Aufnahmen", "/#/aufnahmen"), ("Arbeitsliste", "/#/arbeitsliste")):
        link = nav.get_by_role("link", name=name, exact=True)
        playwright_api.expect(link).to_be_visible()
        playwright_api.expect(link).to_have_attribute("href", href)
    _check_header_translated(page, path, "#global-header")
    if path == "/account":
        playwright_api.expect(page.get_by_role("heading", name="Mein Konto", exact=True)).to_be_visible()
        tabs = page.locator(".tabs button:visible, .tabs a:visible")
        assert tabs.count() >= 3, "/account: the tab strip did not render"
        page.locator("#tab-preferences").click()
        playwright_api.expect(page.locator("#content-preferences")).to_be_visible()
    else:
        playwright_api.expect(page.get_by_role("heading", name="Benutzer und Rollen", exact=True)).to_be_visible()
        playwright_api.expect(_admin_users_table(page)).to_be_visible()
    menu = _clinic_menu(page, path)
    logout = menu.locator('form[action="/logout"]').get_by_role("menuitem", name="Abmelden", exact=True)
    _check_common(page, problems, path)
    with page.expect_response(lambda r: r.url == BASE + "/logout" and r.request.method == "POST"):
        logout.click()
    playwright_api.expect(page.locator('input[name="password"]')).to_be_visible()
    login(page, BASE, USER, PASSWORD)


USER_SORT_KEYS = ("id", "username", "email", "is_admin", "recordings_count", "storage_used", "last_active")


def _admin_users_table(page):
    table = page.get_by_test_id("clinic-users-view").get_by_role("table", name="Konten", exact=True)
    table.locator("tbody tr").first.wait_for(state="visible", timeout=15000)
    return table


@pytest.fixture
def clinic_account_page(live_server, smoke_browser):
    base, _ = live_server
    with smoke_browser.new_context(viewport={"width": 1400, "height": 900}, locale="en-US",
                             service_workers="block") as context:
        # This fixture exercises only the loopback server, not third-party assets.
        context.route(re.compile(r"^https?://"), lambda route: (
            route.continue_() if route.request.url.startswith(f"{base}/") else route.abort()
        ))
        page = context.new_page()
        problems = PageProblems(page, base)
        login(page, base, ADMIN_EMAIL, CLINIC_PASSWORD)
        page.goto("about:blank")
        problems.reset()
        yield base, page, problems


def _open_clinic_accounts(base, page, problems):
    # The activity tile is withheld without a statistics grant or staging collection.
    problems.expect(403, "/api/clinic/v1/statistics/aggregates")
    problems.expect(404, "/api/clinic/v1/statistics/collection")
    assert page.goto(f"{base}/admin").status == 200
    return _admin_users_table(page)


@pytest.mark.parametrize("live_server", ["paged_accounts"], indirect=True)
def test_admin_account_editor_shows_last_active(clinic_account_page):
    base, page, problems = clinic_account_page
    table = _open_clinic_accounts(base, page, problems)
    view = page.get_by_test_id("clinic-users-view")
    for email in (ADMIN_EMAIL, AUTHOR_EMAIL):
        response = page.request.get(f"{base}/admin/users?search={quote(email)}")
        assert response.ok
        account = next(row for row in response.json()["users"] if row["email"] == email)
        stamp = account["last_seen_at"]
        if email == ADMIN_EMAIL:
            assert stamp and stamp.endswith("Z")
            shown = page.evaluate("stamp => new Date(stamp).toLocaleString('de-CH')", stamp)
        else:
            assert stamp is None
            shown = "Noch nie"
        view.get_by_role("searchbox", name="Suche", exact=True).fill(email)
        playwright_api.expect(table.locator("tbody td[id$='-email']")).to_have_text([email])
        table.get_by_role("button", name=f"Bearbeiten: {account['username']}", exact=True).click()
        view.get_by_text("Weitere Einstellungen", exact=True).click()
        playwright_api.expect(view.get_by_text(f"Zuletzt aktiv: {shown} ·", exact=False)).to_be_visible()
        view.get_by_role("button", name="Abbrechen", exact=True).click()
    _check_common(page, problems, "/admin")


@pytest.mark.parametrize("live_server", ["paged_accounts"], indirect=True)
def test_admin_account_sorting(clinic_account_page):
    """The clinic sort control sends both directions to the paged list."""
    base, page, problems = clinic_account_page
    table = _open_clinic_accounts(base, page, problems)
    view = page.get_by_test_id("clinic-users-view")
    sort = view.get_by_label("Sortierung", exact=True)

    def list_request(response, key, order, page_number=1, search=""):
        url = urlsplit(response.url)
        params = parse_qs(url.query)
        return (url.path == "/admin/users" and response.request.method == "GET"
                and params.get("per_page") == ["15"] and params.get("page", ["1"]) == [str(page_number)]
                and params.get("sort", ["id"]) == [key] and params.get("order", ["asc"]) == [order]
                and params.get("search", [""]) == [search])

    def assert_rows(body):
        expected = [row["email"] for row in body["users"]]
        cells = table.locator("tbody td[id$='-email']")
        playwright_api.expect(cells).to_have_text(expected)

    assert sort.input_value() == "username:asc"
    for key in USER_SORT_KEYS:
        for order in ("desc", "asc"):
            with page.expect_response(lambda r: list_request(r, key, order)) as received:
                sort.select_option(f"{key}:{order}")
            body = received.value.json()
            assert (body["sort"], body["order"]) == (key, order)
            assert_rows(body)

    total_pages = body["pagination"]["total_pages"]
    assert total_pages > 1, "the synthetic fixture must span more than one account page"
    first_page_ids = {row["id"] for row in body["users"]}
    assert len(first_page_ids) == 15
    pagination = view.get_by_role("navigation", name="Kontenseiten")
    with page.expect_response(lambda r: list_request(r, "last_active", "asc", page_number=2)) as received:
        pagination.get_by_role("button", name="Weiter", exact=True).click()
    second_page = received.value.json()
    assert second_page["pagination"]["page"] == 2
    assert second_page["users"] and first_page_ids.isdisjoint(row["id"] for row in second_page["users"])
    assert_rows(second_page)
    playwright_api.expect(pagination).to_contain_text(f"Seite 2 von {total_pages}")

    # Hold an older sort while a newer search is rendered, then return a stale
    # empty page. The latest results must remain visible.
    held = []
    stale_pattern = re.compile(r"/admin/users\?per_page=15&sort=email$")
    cells = table.locator("tbody td[id$='-email']")
    before = cells.all_text_contents()
    assert before
    page.route(stale_pattern, lambda route: held.append(route))
    try:
        with page.expect_request(stale_pattern):
            sort.select_option("email:asc")
        assert cells.all_text_contents() == before
        with page.expect_response(lambda r: list_request(r, "email", "asc", search=ADMIN_EMAIL)) as received:
            view.get_by_role("searchbox", name="Suche", exact=True).fill(ADMIN_EMAIL)
        current = received.value.json()
        assert current["users"]
        assert_rows(current)
        with page.expect_response(lambda r: list_request(r, "email", "asc")) as stale:
            held[0].fulfill(json={**current, "users": []})
        stale.value.finished()
        page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        assert_rows(current)
    finally:
        page.unroute(stale_pattern)

    page.set_viewport_size({"width": 820, "height": 800})  # Narrow desktop, fine pointer.
    playwright_api.expect(sort).to_be_visible()
    with page.expect_response(lambda r: list_request(r, "storage_used", "desc", search=ADMIN_EMAIL)) as received:
        sort.select_option("storage_used:desc")
    assert_rows(received.value.json())
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    _check_common(page, problems, "/admin")
    page.set_viewport_size({"width": 390, "height": 800})
    hint = page.get_by_role("heading", name="Diese Seite ist nur am Computer verfügbar.", exact=True)
    playwright_api.expect(hint).to_be_visible()
    playwright_api.expect(page.get_by_role("link", name="Zur Aufnahme", exact=True)).to_be_visible()
    playwright_api.expect(view).to_be_hidden()
    _check_common(page, problems, "/admin")


def test_a_recording_detail_view(browser_page):
    """The synthetic clinic dictation opens on its own deep link, with the clinic menu."""
    from seed_recordings import OFFLINE_DICTATION_ID, OFFLINE_REPORT_TITLE, OFFLINE_TEXT

    page, problems = browser_page
    path = f"/#/diktat/{OFFLINE_DICTATION_ID}"
    alignment_path = f"/api/clinic/v1/dictations/{OFFLINE_DICTATION_ID}/alignment"
    # The synthetic human revision has no server-generated word alignment.
    page.goto("about:blank")
    problems.reset()
    problems.expect(404, alignment_path)
    with page.expect_response(lambda response: urlsplit(response.url).path == alignment_path) as aligned:
        assert page.goto(f"{BASE}{path}").ok
    assert aligned.value.status == 404
    assert aligned.value.json()["code"] == "ALIGNMENT_NOT_FOUND"
    editor = page.get_by_test_id("clinic-correction-view")
    playwright_api.expect(editor).to_have_attribute("data-dictation-id", OFFLINE_DICTATION_ID)
    text = editor.get_by_test_id("text")
    playwright_api.expect(text).to_be_visible()
    playwright_api.expect(text).to_have_value(OFFLINE_TEXT, timeout=15000)
    assert OFFLINE_REPORT_TITLE in text.input_value()
    _check_common(page, problems, path)
    _clinic_menu(page, path)
