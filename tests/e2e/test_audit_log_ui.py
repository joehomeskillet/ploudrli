"""Browser test of the system audit log on the admin page.

The server tests (tests/test_audit_log_routes.py) cover the routes; this test
covers the page. ``/admin`` still contains ``[data-audit-tab]``, hidden on the
default subsection. The navigable view is ``/admin#/system/audit``
(Systemprotokoll): ``[data-audit-log]``, ``[data-audit-table]``, the CSV and
JSONL exports, and ``GET /admin/audit-log``. Event names in the table are the
clinic labels from the admin template; ``t()`` strings follow the German UI.
A theme the registry does not offer is read as a refusal that leaves the
supported default in place. Offered themes still get the contrast, paging and
phone-width checks.

The events it reads are made by the test itself through the app: the admin's
own sign-in, one refused sign-in, and a series of setting changes. The steps
run in file order. Afterwards the settings it touched are restored.

Each step fails on a JavaScript error, a same-origin response of 400 or
higher that the step does not expect, and template text left in the page
(tests/e2e/browser_checks.py, shared with test_browser_smoke.py).

It runs only with SPEAKR_BROWSER_SMOKE=1 against a running Speakr at
SPEAKR_BASE_URL, the instance of the browser smoke test. With
SPEAKR_E2E_SHOTS set, screenshots are saved in that directory.
"""

import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

pytestmark = pytest.mark.skipif(os.environ.get("SPEAKR_BROWSER_SMOKE") != "1",
                                reason="browser test; set SPEAKR_BROWSER_SMOKE=1 with Speakr running")

playwright_api = pytest.importorskip("playwright.sync_api") if os.environ.get("SPEAKR_BROWSER_SMOKE") == "1" else None

from browser_checks import PageProblems, check_common, login  # noqa: E402
from smoke_env import read_example  # noqa: E402

if playwright_api is not None:
    sys.path.insert(0, str(Path(HERE).parent / "clinic"))
    from test_wp_mount_admin import (  # noqa: F401
        ADMIN_EMAIL as CLINIC_ADMIN_EMAIL,
        PASSWORD as CLINIC_PASSWORD,
        live_server,
    )

BASE = os.environ.get("SPEAKR_BASE_URL", "http://127.0.0.1:8899").rstrip("/")
_example = read_example()
ADMIN_EMAIL = os.environ.get("SPEAKR_SMOKE_USER", _example.get("ADMIN_EMAIL", "admin@example.com"))
ADMIN_PASSWORD = os.environ.get("SPEAKR_SMOKE_PASSWORD", _example.get("ADMIN_PASSWORD", "changeme"))
SHOTS = os.environ.get("SPEAKR_E2E_SHOTS")

THEMES = ("default", "cards", "classic", "desk", "focus", "workspace")
AUDIT_PATH = "/admin#/system/audit"
TAB = "[data-audit-log]"
ROWS = f"{TAB} [data-audit-row]"
REFRESH = f"{TAB} [data-audit-refresh]"
PAGE_REQUEST = re.compile(r"/admin/audit-log\?")
PHONE = {"width": 390, "height": 844}
DESKTOP = {"width": 1400, "height": 900}
NOTICE_SETTING = "audit_log_notice_dismissed"
# Enough setting changes for a second page (the page holds 50 rows).
CHANGES = 55
# Visible event names hardcoded in templates/admin.html (clinic_audit_events).
CLINIC_EVENT_LABEL = {
    "auth.login.succeeded": "Angemeldet",
    "auth.login.failed": "Anmeldung fehlgeschlagen",
    "auth.login.locked": "Anmeldung gesperrt",
    "auth.logout": "Abgemeldet",
    "auth.password.changed": "Passwort geändert",
    "auth.sso.linked": "Externe Anmeldung verknüpft",
    "auth.sso.unlinked": "Externe Anmeldung gelöst",
    "auth.sso.link_requested": "Verknüpfung beantragt",
    "token.created": "Zugangsschlüssel erstellt",
    "token.changed": "Zugangsschlüssel geändert",
    "token.revoked": "Zugangsschlüssel widerrufen",
    "token.first_used": "Zugangsschlüssel erstmals verwendet",
    "recording.viewed": "Aufnahme geöffnet",
    "recording.content.read": "Aufnahmeinhalt gelesen",
    "clinic.kis.case_handoff": "Fall im Kliniksystem geöffnet",
    "recording.media.played": "Aufnahme abgespielt",
    "recording.media.downloaded": "Audio heruntergeladen",
    "recording.downloaded": "Aufnahme heruntergeladen",
    "recording.exported": "Aufnahme exportiert",
    "recording.edited": "Aufnahme bearbeitet",
    "recording.deleted": "Aufnahme gelöscht",
    "recording.audio.deleted": "Audio gelöscht",
    "recording.archived": "Aufnahme archiviert",
    "recording.unarchived": "Aufnahme aus Archiv geholt",
    "recording.reprocessed": "Verarbeitung erneut gestartet",
    "recording.job.canceled": "Verarbeitung abgebrochen",
    "admin.user.created": "Konto angelegt",
    "admin.user.changed": "Konto geändert",
    "admin.user.password_set": "Passwort gesetzt",
    "admin.user.unlocked": "Konto entsperrt",
    "admin.user.role_changed": "Rolle geändert",
    "admin.user.deleted": "Konto gelöscht",
    "admin.setting.changed": "Einstellung geändert",
    "admin.retention.run": "Archivierung ausgeführt",
    "admin.inquire.processed": "Aufnahmen für die Suche verarbeitet",
    "group.created": "Gruppe angelegt",
    "group.changed": "Gruppe geändert",
    "group.deleted": "Gruppe gelöscht",
    "group.member.added": "Gruppenmitglied hinzugefügt",
    "group.member.role_changed": "Gruppenrolle geändert",
    "group.member.removed": "Gruppenmitglied entfernt",
    "audit.viewed": "Protokoll geöffnet",
    "audit.exported": "Protokoll exportiert",
    "audit.pruned": "Alte Protokolleinträge entfernt",
    "audit.write_failed": "Protokollierung fehlgeschlagen",
}
_de = None


def de(key):
    """The German interface string. The clinic admin page uses this language."""
    global _de
    if _de is None:
        root = os.path.dirname(os.path.dirname(HERE))
        with open(os.path.join(root, "static", "locales", "de.json"), encoding="utf-8") as handle:
            _de = json.load(handle)
    value = _de
    for part in key.split("."):
        value = value[part]
    return value


class Admin:
    """The seeded admin in one browser context."""

    def __init__(self, browser, *, base=BASE, email=ADMIN_EMAIL, password=ADMIN_PASSWORD, context=None):
        self.base = base
        self.context = context if context is not None else browser.new_context(
            viewport=DESKTOP, locale="en-US", service_workers="block"
        )
        self.page = self.context.new_page()
        self.problems = PageProblems(self.page, base)
        login(self.page, base, email, password)
        # The account bootstrap populates this fresh browser's storage from the
        # server. Keep the original choices across all parametrized theme visits.
        theme, dark = self.page.evaluate("() => [localStorage.getItem('uiTheme'), localStorage.getItem('darkMode')]")
        self.original_theme = {"ui_theme": theme}
        if dark is not None:
            self.original_theme["dark_mode"] = dark == "true"
        self.problems.reset()

    def csrf(self):
        return self.page.locator("meta[name=csrf-token]").get_attribute("content")

    def api(self, method, path, data=None):
        headers = {"X-CSRFToken": self.csrf(), "Content-Type": "application/json"}
        return self.page.request.fetch(f"{self.base}{path}", method=method, headers=headers,
                                       data=json.dumps(data) if data is not None else None)

    def setting(self, key, value, setting_type="string"):
        response = self.api("POST", "/admin/settings", {"key": key, "value": value, "setting_type": setting_type})
        assert response.ok, f"could not save {key}: HTTP {response.status}"

    def open_admin(self):
        self.open_path("/admin")

    def open_path(self, path):
        """Open an admin path. Statistics probes are refused for this fixture."""
        page = self.page
        page.goto("about:blank")
        page.wait_for_timeout(300)
        self.problems.reset()
        self.problems.expect(403, "/api/clinic/v1/statistics/aggregates")
        self.problems.expect(404, "/api/clinic/v1/statistics/collection")
        response = page.goto(f"{self.base}{path}")
        page.wait_for_load_state("load")
        page.wait_for_timeout(2500)
        return response

    def open_tab(self):
        """The default /admin subsection hides the audit link. The hash route shows the log."""
        page = self.page
        self.open_path(AUDIT_PATH)
        page.locator(f"{TAB} [data-audit-table]").wait_for(state="visible", timeout=10000)
        heading = page.get_by_role("heading", name="Systemprotokoll", exact=True)
        heading.wait_for(state="visible", timeout=10000)
        self.loaded()

    def loaded(self):
        """The request of the last filter change or page turn was answered."""
        page = self.page
        page.wait_for_timeout(450)  # the filters wait 300 ms after the last change
        page.wait_for_function(
            "() => !document.querySelector('[data-audit-log] .fa-spinner')", timeout=10000)

    def rows(self):
        """The rows on the page as (user, event, result)."""
        return self.page.evaluate(
            """(selector) => [...document.querySelectorAll(selector)].map(tr => {
                const cells = [...tr.querySelectorAll('td')].map(td => td.innerText.trim());
                return {time: cells[0], user: cells[1], event: cells[2], recording: cells[3],
                        address: cells[4], result: cells[5]};
            })""", ROWS)

    def filter(self, name, value):
        if name in ("outcome", "recording_id", "actor_kind"):
            control = self.page.locator(f'{TAB} [data-audit-filter="{name}"]')
            if not control.is_visible():
                self.page.locator(TAB).get_by_text("Weitere Filter", exact=True).click()
                control.wait_for(state="visible", timeout=5000)
        control = self.page.locator(f'{TAB} [data-audit-filter="{name}"]')

        def apply():
            if control.evaluate("el => el.tagName") == "SELECT":
                control.select_option(value)
            else:
                control.fill(value)

        self.follow(apply)

    def follow(self, action):
        """Run an action that reloads the log and keep the server page."""
        with self.page.expect_response(lambda response: PAGE_REQUEST.search(response.url)
                                       and response.request.method == "GET") as answered:
            action()
        response = answered.value
        assert response.ok, f"HTTP {response.status} for {response.url}"
        self.events = response.json()["events"]
        self.loaded()
        return response.url

    def assert_visible_matches_server(self):
        rows = self.rows()
        assert len(rows) == len(self.events)
        for event, row in zip(self.events, rows):
            code = event["event"]
            assert row["event"] == CLINIC_EVENT_LABEL[code], (code, row["event"])
            assert row["result"] == de(f"auditLog.outcomes.{event['outcome']}")

    def check(self, step, utilities=True):
        """No failed request, script error or template text. The probe of the
        compiled utilities in check_common measures pixels, which differ in
        a theme with another root font size, so it is left out there."""
        path = f"/admin ({step})"
        if utilities:
            check_common(self.page, self.problems, path)
            return
        body = self.page.inner_text("body")
        leftovers = [m for m in ("${", "{{") if m in body]
        assert not leftovers, f"{path}: template text left in the page: {leftovers}"
        assert not self.problems.failed, f"{path}: failed requests: {self.problems.failed}"
        assert not self.problems.errors, f"{path}: JavaScript errors: {self.problems.errors}"

    def turn(self, control):
        """Click a control that reads a page; the ids of the rows of the answer."""
        with self.page.expect_response(lambda r: PAGE_REQUEST.search(r.url)) as answered:
            control.click()
        response = answered.value
        assert response.ok, f"HTTP {response.status} for {response.url}"
        ids = [row["id"] for row in response.json()["events"]]
        self.loaded()
        return response.url, ids

    def no_sideways_scroll(self, step):
        wide = self.page.evaluate(
            "() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert wide <= 1, f"{step}: the page scrolls sideways by {wide}px"

    def shot(self, name):
        if SHOTS:
            os.makedirs(SHOTS, exist_ok=True)
            self.page.wait_for_timeout(400)
            self.page.screenshot(path=os.path.join(SHOTS, f"{name}.png"), full_page=True)


@pytest.fixture(scope="module")
def browser():
    with playwright_api.sync_playwright() as playwright:
        instance = playwright.chromium.launch()
        yield instance
        instance.close()


@pytest.fixture(scope="module")
def admin(browser):
    session = Admin(browser)
    session.open_admin()
    session.setting(NOTICE_SETTING, "false", "boolean")
    # A refused sign-in from another browser, for the Result filter.
    other = browser.new_context(locale="en-US", service_workers="block")
    try:
        page = other.new_page()
        page.goto(f"{BASE}/login")
        page.fill("input[name=email]", ADMIN_EMAIL)
        page.fill("input[name=password]", "not-the-password")
        page.locator("form:has(input[name=password]) [type=submit]:visible").first.click()
        page.wait_for_load_state("load")
    finally:
        other.close()
    # Setting changes, one audit row each: the label is cleared every time.
    for _ in range(CHANGES):
        session.setting("help_center_label", "")
    # Rows of the queue are written within a second.
    session.page.wait_for_timeout(2500)
    session.open_admin()
    yield session
    session.setting(NOTICE_SETTING, "false", "boolean")
    session.context.close()


@pytest.fixture(autouse=True)
def open_current_audit_page(request):
    if "admin" in request.fixturenames:
        request.getfixturevalue("admin").open_tab()


def test_the_tab_lists_events_newest_first(admin):
    page = admin.page
    admin.open_admin()
    tab = page.locator("[data-audit-tab]")
    assert tab.count() == 1
    assert not tab.is_visible(), "/admin leaves the audit link hidden on the default subsection"
    admin.open_tab()
    assert tab.is_visible() and tab.inner_text().strip() == "Systemprotokoll"
    heads = [text.strip().lower() for text in page.locator(f"{TAB} [data-audit-table] thead th").all_inner_texts()]
    assert heads == [de(f"auditLog.{key}").lower() for key in ("time", "user", "event", "recording", "address", "result")]
    rows = admin.rows()
    assert len(rows) == 50, f"{len(rows)} rows on the first page"
    # The setting changes of the fixture fill most of the page. A sign-in or
    # a read of the log can lie between them: such an event is written by
    # the background writer up to a second after it happened.
    changes = [row for row in rows if row["event"] == CLINIC_EVENT_LABEL["admin.setting.changed"]]
    assert len(changes) >= 40, [row["event"] for row in rows]
    assert all(row["result"] == de("auditLog.outcomes.success") for row in changes)
    assert all(row["user"] and row["time"] and row["address"] for row in rows), rows[:3]
    # The time is relative, with the full date and time on hover.
    time = page.locator(f"{ROWS} time").first
    assert time.get_attribute("datetime") and time.get_attribute("title")
    assert page.locator(f"{TAB} [data-audit-older]").is_enabled()
    assert page.locator(f"{TAB} [data-audit-newer]").is_disabled()
    admin.check("audit tab")
    admin.no_sideways_scroll("audit tab")
    admin.shot("audit-log-01-tab")


def test_the_notice_names_what_is_recorded(admin):
    notice = admin.page.locator(f"{TAB} [data-audit-notice]")
    assert notice.is_visible()
    text = notice.locator("p").inner_text()
    assert de("auditLog.notice") in text and de("auditLog.noticeAddress") in text
    assert de("auditLog.noticeDays").replace("{{days}}", "365") in text
    assert admin.page.locator(f"{TAB} [data-audit-off]").count() == 0


def test_a_row_opens_to_its_details(admin):
    page = admin.page
    # A setting change of the fixture; a sign-in written a moment later by
    # the background writer can be the newest row.
    first = page.locator(ROWS, has_text=CLINIC_EVENT_LABEL["admin.setting.changed"]).first
    assert first.get_attribute("aria-expanded") == "false"
    first.click()
    details = page.locator(f"{TAB} [data-audit-details]")
    details.wait_for(state="visible", timeout=5000)
    assert first.get_attribute("aria-expanded") == "true"
    text = details.inner_text()
    assert de("auditLog.accessBy") in text and de("auditLog.actors.session") in text
    assert "key" in text and "help_center_label" in text
    assert "admin.setting.changed" in text
    # The detail label is fixed in the template, not the locale string "User-Agent".
    assert "Browserkennung" in text
    admin.shot("audit-log-02-details")
    first.click()
    details.wait_for(state="detached", timeout=5000)
    admin.check("details")


def test_filters_are_applied_on_the_server(admin):
    page = admin.page
    admin.filter("group", "auth")
    assert admin.events and all(event["event"].split(".")[0] in ("auth", "token") for event in admin.events)
    assert any(event["event"] == "auth.login.succeeded" for event in admin.events)
    admin.assert_visible_matches_server()

    admin.filter("outcome", "failed")
    assert admin.events and all(event["event"] == "auth.login.failed" for event in admin.events)
    admin.assert_visible_matches_server()
    assert admin.rows()[0]["user"] == de("auditLog.actors.anonymous")
    admin.shot("audit-log-03-filtered")

    admin.filter("recording_id", "987654321")
    assert admin.events == [] and admin.rows() == []
    assert page.locator(f"{TAB} [data-audit-empty]").inner_text().strip() == de("auditLog.empty")

    clear = page.locator(f"{TAB} [data-audit-clear]")
    assert clear.is_visible()
    clear.click()
    admin.loaded()
    assert len(admin.rows()) == 50 and clear.count() == 0
    # A day in the future has no events; today has.
    admin.filter("from", "2099-01-01")
    assert admin.rows() == []
    admin.filter("from", "")
    admin.filter("actor_kind", "anonymous")
    assert admin.events and all(event["actor_kind"] == "anonymous" for event in admin.events)
    assert all(row["user"] == de("auditLog.actors.anonymous") for row in admin.rows())
    page.locator(f"{TAB} [data-audit-clear]").click()
    admin.loaded()
    admin.check("filters")


def test_older_and_newer_page_through_the_log(admin):
    page = admin.page
    admin.filter("group", "admin")
    first = admin.rows()
    assert len(first) == 50
    older = page.locator(f"{TAB} [data-audit-older]")
    newer = page.locator(f"{TAB} [data-audit-newer]")
    assert older.is_enabled() and newer.is_disabled()
    older.click()
    admin.loaded()
    second = admin.rows()
    assert 1 <= len(second) <= 50 and newer.is_enabled()
    assert len(first) + len(second) >= CHANGES
    newer.click()
    admin.loaded()
    assert admin.rows() == first and newer.is_disabled()
    page.locator(f"{TAB} [data-audit-clear]").click()
    admin.loaded()
    admin.check("paging")


def test_refresh_reads_the_page_on_screen_again(admin):
    page = admin.page
    refresh = page.locator(REFRESH)
    older = page.locator(f"{TAB} [data-audit-older]")
    newer = page.locator(f"{TAB} [data-audit-newer]")
    assert refresh.inner_text().strip() == de("buttons.refresh")
    assert refresh.is_enabled()
    admin.filter("group", "admin")

    # The newest page: an event written since the last read is listed first.
    url, first = admin.turn(refresh)
    assert "group=admin" in url and "before_id" not in url and "after_id" not in url
    admin.setting("help_center_label", "")
    url, again = admin.turn(refresh)
    assert len(again) == 50 and again[0] > first[0] and again[1:] == first[:-1]
    assert newer.is_disabled()

    # An older page stays the same page, whatever was written since.
    _, second = admin.turn(older)
    admin.setting("help_center_label", "")
    url, same = admin.turn(refresh)
    assert same == second and "group=admin" in url and f"before_id={second[0] + 1}" in url
    assert newer.is_enabled() and len(admin.rows()) == len(second)

    # While the answer is awaited the button is disabled, keeps its size,
    # and the rows stay in the table.
    table = page.locator(f"{TAB} [data-audit-table]")

    def state():
        return {"disabled": refresh.is_disabled(), "label": refresh.inner_text(),
                "button": refresh.bounding_box(), "table": table.bounding_box(), "rows": len(admin.rows())}

    before, waiting = state(), []

    def measure(route):
        # The request is held here, so the page is in its loading state.
        waiting.append(state())
        route.continue_()

    page.route(PAGE_REQUEST, measure)
    try:
        admin.turn(refresh)
    finally:
        page.unroute(PAGE_REQUEST)
    assert before["disabled"] is False and before["label"] == de("buttons.refresh") and before["rows"] == len(second)
    assert waiting == [dict(before, disabled=True)]
    assert state() == before

    admin.turn(newer)
    page.locator(f"{TAB} [data-audit-clear]").click()
    admin.loaded()
    admin.check("refresh")


def test_export_links_carry_the_filters(admin):
    page = admin.page
    admin.filter("group", "admin")
    admin.filter("outcome", "success")
    links = {kind: page.locator(f'{TAB} [data-audit-export="{kind}"]') for kind in ("csv", "jsonl")}
    assert links["csv"].inner_text().strip() == de("auditLog.exportCsv")
    assert links["jsonl"].inner_text().strip() == de("auditLog.exportJsonl")
    for kind, link in links.items():
        href = link.get_attribute("href")
        assert href.startswith("/admin/audit-log/export?") and f"format={kind}" in href
        assert "group=admin" in href and "outcome=success" in href
        response = page.request.get(f"{BASE}{href}")
        assert response.ok, f"{kind}: HTTP {response.status}"
        assert "attachment" in response.headers.get("content-disposition", "")
        body = response.text()
        lines = body.strip().splitlines()
        if kind == "csv":
            assert lines[0].startswith("id,created_at,event,event_group,actor_kind")
            assert len(lines) - 1 >= CHANGES
        else:
            rows = [json.loads(line) for line in lines]
            assert len(rows) >= CHANGES and all(row["event_group"] == "admin" for row in rows)
            assert all(row["outcome"] == "success" for row in rows)
    page.locator(f"{TAB} [data-audit-clear]").click()
    admin.loaded()
    admin.check("export")


@pytest.fixture
def activity_admin(live_server, browser):
    base, _ = live_server
    with browser.new_context(viewport=DESKTOP, locale="en-US", service_workers="block") as context:
        context.route(re.compile(r"^https?://"), lambda route: (
            route.continue_() if route.request.url.startswith(f"{base}/") else route.abort()
        ))
        refused = context.new_page()
        refused.goto(f"{base}/login")
        refused.fill("input[name=email]", CLINIC_ADMIN_EMAIL)
        refused.fill("input[name=password]", "not-the-password")
        refused.locator("form:has(input[name=password]) [type=submit]:visible").first.click()
        refused.wait_for_load_state("load")
        assert refused.url.startswith(f"{base}/login")
        refused.close()
        yield Admin(browser, base=base, email=CLINIC_ADMIN_EMAIL, password=CLINIC_PASSWORD, context=context)


@pytest.mark.parametrize("live_server", ["paged_accounts"], indirect=True)
def test_view_activity_opens_the_tab_for_one_user(activity_admin):
    admin = activity_admin
    page = admin.page
    # This synthetic admin has no statistics grant or staging collection.
    admin.problems.expect(403, "/api/clinic/v1/statistics/aggregates")
    admin.problems.expect(404, "/api/clinic/v1/statistics/collection")
    assert page.goto(f"{admin.base}/admin").status == 200
    response = admin.api("GET", "/admin/users?search=" + quote(CLINIC_ADMIN_EMAIL))
    assert response.ok
    user = next(row for row in response.json()["users"] if row["email"] == CLINIC_ADMIN_EMAIL)
    user_id, username = str(user["id"]), user["username"]
    accounts = page.get_by_test_id("clinic-users-view")
    accounts.locator("#usr-login-account").select_option(user_id)
    accounts.get_by_role("button", name="Anmelderichtlinie öffnen").click()
    activity = accounts.get_by_role("link", name="Systemaktivität dieses Kontos")
    assert activity.get_attribute("href") == f"/admin#/system/audit?konto={user_id}"
    activity.click()
    page.locator(f"{TAB} [data-audit-table]").wait_for(state="visible", timeout=10000)
    admin.loaded()
    assert page.locator(f'{TAB} [data-audit-filter="user"]').input_value() == user_id
    rows = admin.rows()
    # The account as actor, or as the target of an event without an account
    # (the refused sign-in).
    assert rows and all(row["user"] in (username, "Nicht angemeldet") for row in rows), rows[:3]
    failed_label = "Anmeldung fehlgeschlagen"
    anonymous = [row for row in rows if row["user"] == "Nicht angemeldet"]
    assert anonymous and all(row["event"] == failed_label for row in anonymous)
    page.locator(TAB).get_by_text("Weitere Filter", exact=True).click()
    with page.expect_response(PAGE_REQUEST) as filtered:
        admin.filter("outcome", "failed")
    assert filtered.value.ok
    events = filtered.value.json()["events"]
    assert events and all(event["event"] == "auth.login.failed" for event in events)
    for event, row in zip(events, admin.rows(), strict=True):
        assert event["actor_kind"] == "anonymous" and event["actor_user_id"] is None
        assert event["target_user_id"] == user["id"]
        assert (row["user"], row["event"]) == ("Nicht angemeldet", failed_label)
    admin.shot("audit-log-04-user-activity")
    page.locator(f"{TAB} [data-audit-clear]").click()
    admin.loaded()
    admin.check("view activity")


@pytest.mark.parametrize("theme", THEMES)
def test_the_tab_in_every_theme_light_and_dark(admin, theme):
    from src.config.ui_themes import DEFAULT_THEME, is_available

    page = admin.page
    response = admin.api("POST", "/api/user/preferences", {"ui_theme": theme})
    if not is_available(theme):
        assert response.status == 400, f"unsupported theme {theme} was stored: HTTP {response.status}"
        admin.open_tab()
        applied = page.locator("html").get_attribute("data-ui-theme") or DEFAULT_THEME
        assert applied == DEFAULT_THEME
        assert len(admin.rows()) == 50, theme
        admin.check(f"{theme} unsupported", utilities=False)
        return
    assert response.ok, f"could not save the theme {theme}: HTTP {response.status}"
    try:
        for mode in ("light", "dark"):
            # For an account without a stored mode, the real page follows the
            # browser preference. Leave its nullable account setting untouched.
            if "dark_mode" in admin.original_theme:
                response = admin.api("POST", "/api/user/preferences", {"dark_mode": mode == "dark"})
                assert response.ok, f"could not save the {mode} mode: HTTP {response.status}"
            page.evaluate("(dark) => localStorage.setItem('darkMode', dark)", "true" if mode == "dark" else "false")
            admin.open_admin()
            assert page.locator("html").get_attribute("data-ui-theme") == theme
            assert ("dark" in (page.locator("html").get_attribute("class") or "").split()) == (mode == "dark")
            admin.open_tab()
            assert len(admin.rows()) == 50, f"{theme} {mode}"
            page.locator(ROWS).first.click()
            page.locator(f"{TAB} [data-audit-details]").wait_for(state="visible", timeout=5000)
            # The text of a row is readable against its background.
            contrast = page.evaluate(
                """(selector) => {
                    // Any CSS color (rgb, oklch, color-mix) as sRGB, through a canvas.
                    const canvas = document.createElement('canvas');
                    canvas.width = canvas.height = 1;
                    const ctx = canvas.getContext('2d', {willReadFrequently: true});
                    const rgba = (color) => {
                        ctx.clearRect(0, 0, 1, 1);
                        ctx.fillStyle = color;
                        ctx.fillRect(0, 0, 1, 1);
                        return [...ctx.getImageData(0, 0, 1, 1).data];
                    };
                    const lum = ([r, g, b]) => {
                        const [x, y, z] = [r, g, b].map(v => {
                            v /= 255;
                            return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
                        });
                        return 0.2126 * x + 0.7152 * y + 0.0722 * z;
                    };
                    // The second row: the first one is open and under the pointer.
                    const cell = document.querySelectorAll(selector)[1].querySelectorAll('td')[1];
                    let el = cell, bg = [0, 0, 0, 0];
                    while (el && bg[3] < 255) { bg = rgba(getComputedStyle(el).backgroundColor); el = el.parentElement; }
                    const a = lum(rgba(getComputedStyle(cell).color)), b = lum(bg);
                    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
                }""", ROWS)
            assert contrast >= 4.5, f"{theme} {mode}: contrast of a row {contrast:.2f}"
            admin.check(f"{theme} {mode}", utilities=False)
            admin.no_sideways_scroll(f"{theme} {mode}")
            admin.shot(f"audit-log-theme-{theme}-{mode}")
            # Phone access to system administration uses the clinic desktop-only notice.
            page.set_viewport_size(PHONE)
            try:
                admin.open_path(AUDIT_PATH)
                hint = page.locator("[data-recorder-only-hint]")
                playwright_api.expect(hint).to_be_visible()
                playwright_api.expect(hint.get_by_role("link", name="Zur Aufnahme")).to_be_visible()
                playwright_api.expect(page.locator(f"{TAB} [data-audit-table]")).to_be_hidden()
                playwright_api.expect(page.locator(f'{TAB} [data-audit-export="csv"]')).to_be_hidden()
                admin.no_sideways_scroll(f"{theme} {mode} phone")
                admin.check(f"{theme} {mode} phone", utilities=False)
                admin.shot(f"audit-log-theme-{theme}-{mode}-phone")
            finally:
                page.set_viewport_size(DESKTOP)
    finally:
        restored = admin.api("POST", "/api/user/preferences", admin.original_theme)
        assert restored.ok, f"could not restore the account theme: HTTP {restored.status}"
        page.evaluate("() => { localStorage.removeItem('uiTheme'); localStorage.removeItem('darkMode'); }")


def test_the_notice_is_dismissed_once(admin):
    page = admin.page
    admin.open_admin()
    admin.open_tab()
    notice = page.locator(f"{TAB} [data-audit-notice]")
    assert notice.is_visible()
    dismiss = notice.locator("button")
    assert dismiss.inner_text().strip() == "Schliessen"
    with page.expect_response(lambda r: r.url.endswith("/admin/settings") and r.request.method == "POST") as saved:
        dismiss.click()
    assert saved.value.ok
    assert notice.count() == 0
    admin.open_admin()
    admin.open_tab()
    assert page.locator(f"{TAB} [data-audit-notice]").count() == 0
    admin.check("notice dismissed")
    admin.shot("audit-log-05-no-notice")
