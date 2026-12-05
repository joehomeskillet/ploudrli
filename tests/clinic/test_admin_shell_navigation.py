"""Admin-Shell und Bereichsnavigation (AWP-03, ABP-00, ADM-01/02/07) im echten Browser.

Reale Flask-App mit Wegwerf-SQLite und synthetischen Konten aus test_wp_mount_admin. Geprüft werden Direktaufruf
jeder registrierten Route, Reload, Zurück/Vor, der Alias #/aktivitaet, der Konto-Filter des Systemprotokolls, die
Suche über Admin-Ziele, Rollenunterschiede (Site-Admin mit und ohne Statistikfreigabe, Teamleitung) sowie die
Erreichbarkeit bei 1024 und 768 px. Die Navigation ist keine Berechtigungsquelle: verweigerte Ziele fehlen im Menü
und in der Suche, der Server antwortet weiter mit 403.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from playwright.sync_api import expect

from test_wp_mount_admin import ADMIN_EMAIL, LEAD_EMAIL, _login, browser, live_server  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = json.loads((ROOT / "docs" / "design" / "admin" / "ADMIN_REGISTRY.json").read_text(encoding="utf-8"))
GROUPS = {g["id"]: g["label"] for g in REGISTRY["groups"]}
PAGES = sorted(REGISTRY["pages"], key=lambda p: ([g["order"] for g in REGISTRY["groups"] if g["id"] == p["groupId"]][0], p["order"]))
NAV = "[data-testid=clinic-v8-nav]"


def _hash(page_entry: dict) -> str:
    return page_entry["route"].removeprefix("/admin")


def _load(page, base: str, path: str) -> None:
    """Voller Seitenaufruf (kein reiner Hash-Wechsel), wie ein Direktlink aus einer anderen Anwendung."""
    page.goto("about:blank")
    page.goto(base + path)
    page.locator("[data-testid=clinic-admin]").wait_for(state="visible", timeout=20000)
    page.get_by_text("Berechtigungen werden geprüft").wait_for(state="hidden", timeout=20000)


def _current(page):
    return page.locator(NAV + " [aria-current=page]")


def _open_groups(page) -> list[str]:
    return page.locator(NAV + " details[open] .cadm-nav__label").all_inner_texts()


def _visible_h1(page) -> list[str]:
    return page.locator(".cadm-main h1:visible").all_inner_texts()


@pytest.mark.parametrize("live_server", ["statistics_grant"], indirect=True, scope="module")
def test_direct_call_of_every_route_opens_its_area_and_marks_one_page(live_server, browser):
    base, _ids = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.set_viewport_size({"width": 1440, "height": 900})
    assert len(PAGES) == 22
    for entry in PAGES:
        _load(page, base, "/admin" + _hash(entry))
        current = _current(page)
        expect(current).to_have_count(1)
        expect(current).to_have_text(entry["label"])
        expect(current).to_be_visible()
        group = GROUPS[entry["groupId"]]
        assert _open_groups(page) == [group], (entry["id"], _open_groups(page))
        expect(page.get_by_test_id("clinic-admin-crumb")).to_have_text("Administration › " + group)
        expect(page.locator(".cadm-main h1:visible")).to_have_count(1)
        assert page.evaluate("location.hash") == _hash(entry), entry["id"]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), entry["id"]
    assert not errors, errors


@pytest.mark.parametrize("live_server", ["statistics_grant"], indirect=True, scope="module")
def test_reload_back_forward_alias_and_account_filter_keep_the_target(live_server, browser):
    base, ids = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.set_viewport_size({"width": 1440, "height": 900})
    _load(page, base, "/admin#/wortschatz")
    nav = page.locator(NAV)

    # Bewusst geöffnete Bereiche bleiben offen; der Wechsel in einen anderen Bereich ist ein History-Eintrag.
    nav.locator("summary", has_text="System & Verarbeitung").click()
    nav.get_by_role("link", name="Modellwahl", exact=True).click()
    expect(_current(page)).to_have_text("Modellwahl")
    assert page.evaluate("location.hash") == "#/system/modelle"
    nav.locator("summary", has_text="Personen & Zugriff").click()
    nav.get_by_role("button", name="Sekretariate", exact=True).click()
    expect(_current(page)).to_have_text("Sekretariate")
    assert _open_groups(page) == ["Personen & Zugriff", "Sprache & Vorlagen", "System & Verarbeitung"]

    page.go_back()
    expect(_current(page)).to_have_text("Modellwahl")
    page.go_back()
    expect(_current(page)).to_have_text("Wortschatz")
    page.go_forward()
    expect(_current(page)).to_have_text("Modellwahl")
    page.reload()
    page.get_by_text("Berechtigungen werden geprüft").wait_for(state="hidden", timeout=20000)
    expect(_current(page)).to_have_text("Modellwahl")
    assert _open_groups(page) == ["System & Verarbeitung"]

    # Alias und Queryparameter bleiben erhalten.
    _load(page, base, "/admin#/aktivitaet?ansicht=synthetisch")
    expect(_current(page)).to_have_text("Diktatverlauf")
    assert page.evaluate("location.hash") == "#/diktatverlauf?ansicht=synthetisch"
    _load(page, base, f"/admin#/system/audit?konto={ids['typist']}")
    audit = page.locator("[data-audit-log]")
    audit.wait_for(state="visible", timeout=20000)
    expect(audit.locator('[data-audit-filter="user"]')).to_have_value(str(ids["typist"]))
    expect(_current(page)).to_have_text("Systemprotokoll")
    assert _open_groups(page) == ["Protokolle & Auswertungen"]
    assert not errors, errors


@pytest.mark.parametrize("live_server", ["statistics_grant"], indirect=True, scope="module")
def test_search_filters_admin_targets_with_keyboard_zero_results_and_reset(live_server, browser):
    base, _ids = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.set_viewport_size({"width": 1440, "height": 900})
    _load(page, base, "/admin")
    nav = page.locator(NAV)
    search = page.get_by_role("searchbox", name="Seite suchen")
    search.focus()
    search.press_sequentially("Abnahme")
    expect(nav.locator(".cadm-nav__item:visible")).to_have_text(["Abnahme je Diktat"])
    expect(page.locator("#clinic-admin-nav-search-result")).to_have_text("1 passende Seite.")
    search.press("Enter")
    expect(_current(page)).to_have_text("Abnahme je Diktat")
    assert page.evaluate("location.hash") == "#/abnahme"
    expect(search).to_have_value("")

    search.fill("Integrationen")
    expect(nav.locator(".cadm-nav__item:visible")).to_have_text(["Import", "Diktiergeräte", "Andere Dienste"])
    search.press("Escape")
    expect(search).to_have_value("")
    expect(search).to_be_focused()

    search.fill("Patientin Muster")
    expect(nav.locator(".cadm-nav__item:visible")).to_have_count(0)
    empty = page.get_by_test_id("clinic-admin-nav-empty")
    expect(empty).to_contain_text("Keine passende Seite.")
    reset = empty.get_by_role("button", name="Suche zurücksetzen")
    assert reset.bounding_box()["height"] >= 44
    reset.click()
    expect(search).to_have_value("")
    expect(search).to_be_focused()
    expect(_current(page)).to_have_text("Abnahme je Diktat")
    # Die Suche ändert keine Daten und ruft keine klinischen Daten ab.
    requests: list[str] = []
    page.on("request", lambda request: requests.append(request.url))
    search.fill("Wortschatz")
    page.wait_for_timeout(300)
    assert not [url for url in requests if "/api/" in url], requests
    search.press("Enter")
    expect(_current(page)).to_have_text("Wortschatz")
    assert not errors, errors


def test_site_admin_without_statistics_grant_neither_sees_nor_finds_the_refused_page(live_server, browser):
    base, _ids = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.set_viewport_size({"width": 1440, "height": 900})
    _load(page, base, "/admin")
    nav = page.locator(NAV)
    expect(nav.get_by_test_id("clinic-v8-panel-activity")).to_have_count(0)
    expect(page.get_by_test_id("clinic-admin-withheld")).to_contain_text("Diktatverlauf")
    page.get_by_role("searchbox", name="Seite suchen").fill("Diktatverlauf")
    expect(page.get_by_test_id("clinic-admin-nav-empty")).to_be_visible()

    # Direktaufruf: eigener Verweigerungszustand im richtigen Bereich, kein Ersatzinhalt, URL bleibt.
    _load(page, base, "/admin#/diktatverlauf")
    denied = page.get_by_test_id("clinic-admin-denied")
    expect(denied).to_contain_text("ist für dieses Konto nicht freigegeben")
    expect(_current(page)).to_have_count(0)
    assert _open_groups(page) == ["Protokolle & Auswertungen"]
    assert page.evaluate("location.hash") == "#/diktatverlauf"
    assert page.request.get(base + "/api/clinic/v1/statistics/aggregates").status == 403
    assert not errors, errors


def test_network_error_of_a_probe_keeps_the_page_in_the_navigation(live_server, browser):
    base, _ids = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.route("**/api/clinic/v1/categories", lambda route: route.abort())
    _load(page, base, "/admin#/kategorien")
    expect(_current(page)).to_have_text("Kategorien")
    expect(page.get_by_test_id("clinic-admin-denied")).to_have_count(0)
    assert "Kategorien" not in page.get_by_test_id("clinic-admin-withheld").inner_text()
    assert errors == [] or all("categories" in e.lower() for e in errors), errors


def test_team_lead_reaches_no_admin_target_through_the_shell(live_server, browser):
    base, _ids = live_server
    page, _errors = _login(browser, base, LEAD_EMAIL)
    for path in ("/admin", "/admin#/system/modelle", "/admin#/benutzer"):
        page.goto("about:blank")
        assert page.goto(base + path).status == 403, path
    assert page.locator(NAV).count() == 0
    assert page.request.get(base + "/api/clinic/v1/admin/task-models").status == 403


def test_team_lead_uses_the_shared_shell_without_forbidden_requests(live_server, browser):
    base, _ids = live_server
    page, errors = _login(browser, base, LEAD_EMAIL)
    page.set_viewport_size({"width": 1440, "height": 900})
    forbidden = []
    console_errors = []
    page.on("response", lambda response: forbidden.append(response.url) if response.status == 403 else None)
    page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)

    _load(page, base, "/group-management")
    nav = page.locator(NAV)
    expect(nav).to_be_visible()
    expect(page.get_by_test_id("nav-admin")).to_have_attribute("href", "/group-management")
    expect(page.get_by_test_id("nav-admin")).to_have_attribute("aria-current", "page")
    expect(_current(page)).to_have_text("Meine Teams")
    expect(page.get_by_role("heading", level=1, name="Meine Teams", exact=True)).to_be_visible()
    expect(page.get_by_test_id("clinic-admin-crumb")).to_have_text("Administration › Personen & Zugriff")
    assert nav.get_by_text("Konten", exact=True).count() == 0
    assert nav.get_by_text("Verzeichnisabgleich", exact=True).count() == 0
    search = page.get_by_role("searchbox", name="Seite suchen")
    expect(search).to_have_attribute("placeholder", "z. B. Meine Teams")
    search.fill("Fachrechte")
    search.press("Enter")
    expect(_current(page)).to_have_text("Fachrechte")
    expect(page.get_by_role("heading", level=1, name="Fachrechte", exact=True)).to_be_visible()

    _load(page, base, "/#/verwaltung/verarbeitung")
    expect(nav).to_be_visible()
    expect(page.get_by_test_id("nav-admin")).to_have_attribute("href", "/group-management")
    expect(page.get_by_test_id("nav-clinic-new")).to_contain_class("top-action top-action--secondary")
    expect(_current(page)).to_have_text("Verarbeitung")
    expect(page.get_by_test_id("clinic-admin-crumb")).to_have_text("Administration › System & Verarbeitung")
    for label in ("Benutzer", "Diktierende", "Sekretariate", "Sprachprofile", "Diktatverlauf"):
        assert nav.get_by_text(label, exact=True).count() == 0, label
    search.fill("Wortschatz")
    search.press("Enter")
    expect(_current(page)).to_have_text("Wortschatz")
    expect(page.get_by_role("heading", level=1, name="Wortschatz", exact=True)).to_be_visible()
    assert page.evaluate("location.hash") == "#/verwaltung/wortschatz"

    _load(page, base, "/#/verwaltung/aktivitaet")
    expect(page.get_by_role("heading", level=1, name="Diktatverlauf", exact=True)).to_be_visible()
    expect(page.get_by_test_id("clinic-admin-crumb")).to_have_text("Administration › Protokolle & Auswertungen")
    expect(page.get_by_test_id("clinic-admin-denied")).to_contain_text("Freigabe erteilt die Klinik-IT.")
    assert not forbidden, forbidden
    assert not [message for message in console_errors if "403" in message], console_errors
    assert not errors, errors


@pytest.mark.parametrize("live_server", ["lead_statistics_grant"], indirect=True, scope="module")
def test_team_lead_with_a_statistics_grant_can_open_dictation_history(live_server, browser):
    base, _ids = live_server
    page, errors = _login(browser, base, LEAD_EMAIL)
    _load(page, base, "/#/verwaltung/aktivitaet")
    expect(_current(page)).to_have_text("Diktatverlauf")
    expect(page.get_by_role("heading", level=1, name="Diktatverlauf", exact=True)).to_be_visible()
    expect(page.get_by_test_id("statistics-section")).to_be_visible()
    expect(page.get_by_test_id("clinic-admin-denied")).to_have_count(0)
    assert not errors, errors


@pytest.mark.parametrize("width", [1024, 768])
def test_navigation_stays_reachable_on_compact_and_narrow_windows(live_server, browser, width):
    base, _ids = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.set_viewport_size({"width": width, "height": 800})
    _load(page, base, "/admin#/system/einstellungen")
    toggle = page.get_by_test_id("clinic-admin-nav-toggle")
    nav = page.locator(NAV)
    if width < 860:
        expect(toggle).to_have_text("Bereich: Systemeinstellungen")
        expect(nav).to_be_hidden()
        toggle.press("Enter")
        expect(toggle).to_have_attribute("aria-expanded", "true")
    expect(nav).to_be_visible()
    expect(page.get_by_role("searchbox", name="Seite suchen")).to_be_visible()
    expect(_current(page)).to_have_text("Systemeinstellungen")
    assert _open_groups(page) == ["System & Verarbeitung"]
    nav.locator("summary", has_text="Sprache & Vorlagen").click()
    nav.get_by_role("button", name="Wortschatz", exact=True).click()
    expect(_current(page)).to_have_text("Wortschatz")
    if width < 860:
        expect(toggle).to_have_attribute("aria-expanded", "false")
        expect(toggle).to_be_focused()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors


@pytest.mark.parametrize("dark", [False, True])
def test_shell_is_flat_with_accent_underline_and_secondary_new_recording(live_server, browser, dark):
    base, _ids = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.set_viewport_size({"width": 1440, "height": 900})
    csrf = page.locator('meta[name="csrf-token"]').get_attribute("content")
    assert page.request.post(base + "/api/user/preferences", data={"dark_mode": dark}, headers={"X-CSRFToken": csrf}).status == 200
    _load(page, base, "/admin#/regeln")
    assert page.locator("html").evaluate("el => el.classList.contains('dark')") == dark
    styles = page.evaluate("""() => {
        const style = (el) => getComputedStyle(el);
        const accent = style(document.documentElement).getPropertyValue('--brand-accent').trim();
        const probe = document.createElement('span');
        probe.style.color = accent;
        document.body.append(probe);
        const accentRgb = style(probe).color;
        probe.remove();
        const active = document.querySelector('[data-testid=clinic-v8-nav] [aria-current=page]');
        const idle = document.querySelector('[data-testid=clinic-v8-nav] .cadm-nav__item:not([aria-current])');
        const summary = document.querySelector('[data-testid=clinic-v8-nav] summary');
        const transparent = (c) => c === 'rgba(0, 0, 0, 0)' || c === 'transparent';
        return {
            accentRgb, activeShadow: style(active).boxShadow, activeBg: style(active).backgroundColor,
            idleShadow: style(idle).boxShadow, idleBg: style(idle).backgroundColor,
            summaryFlat: transparent(style(summary).backgroundColor) && style(summary).borderTopWidth === '0px',
            heights: [...document.querySelectorAll('[data-testid=clinic-v8-nav] :is(summary, .cadm-nav__item)')]
                .filter((el) => el.getClientRects().length).map((el) => el.getBoundingClientRect().height),
        };
    }""")
    assert styles["accentRgb"] in styles["activeShadow"] and "inset" in styles["activeShadow"], styles
    assert styles["activeBg"] in ("rgba(0, 0, 0, 0)", "transparent"), styles
    assert styles["idleShadow"] == "none" and styles["idleBg"] in ("rgba(0, 0, 0, 0)", "transparent"), styles
    assert styles["summaryFlat"], styles
    assert min(styles["heights"]) >= 44, styles
    header = page.get_by_test_id("clinic-primary-nav")
    expect(header.get_by_role("link", name="Administration", exact=True)).to_have_attribute("aria-current", "page")
    expect(page.get_by_test_id("nav-clinic-new")).to_have_class("top-action top-action--secondary")
    summary = page.locator(NAV + " summary").first
    summary.focus()
    page.keyboard.press("Shift")
    summary.focus()
    assert summary.evaluate("el => getComputedStyle(el).outlineStyle") != "none"
    assert not errors, errors
