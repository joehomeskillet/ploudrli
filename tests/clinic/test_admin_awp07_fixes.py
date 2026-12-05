"""Browser regressions for the AWP-07 review findings fixed outside the list dialogs.

H-03 system setting editor in dialog.clinic-dialog with keyboard focus inside, H-04 one accent colour for every
admin main action, H-05 team page deep links, M-01 settings load error, M-06 statistics range as a selection.
Synthetic accounts and data only (fixture server of test_wp_mount_admin).
"""

import pytest
from playwright.sync_api import expect
from test_wp_mount_admin import ADMIN_EMAIL, LEAD_EMAIL, _login, browser, live_server  # noqa: F401

ACCENT_PROBE = """(selector) => {
    const probe = document.createElement('span');
    probe.style.background = 'var(--brand-accent)';
    const host = document.querySelector('.cadm') || document.body;
    host.appendChild(probe);
    const accent = getComputedStyle(probe).backgroundColor;
    probe.remove();
    const actions = [...document.querySelectorAll(selector)]
        .filter((el) => el.offsetParent !== null && !el.disabled && !el.closest('dialog'));
    return { accent, colours: actions.map((el) => [el.textContent.trim(), getComputedStyle(el).backgroundColor]) };
}"""


def test_setting_editor_keeps_the_keyboard_in_the_dialog(live_server, browser):
    base, _ = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.goto(base + "/admin#/system/einstellungen")
    pen = page.locator("[data-setting-edit]").first
    pen.click()
    editor = page.locator('dialog.clinic-dialog[data-testid="setting-editor"]')
    expect(editor).to_have_attribute("open", "")
    assert page.evaluate("document.activeElement.matches('[data-setting-value]')")
    reached = set()
    for _ in range(8):
        page.keyboard.press("Tab")
        # The modal makes the page inert: focus is in the editor or, past its last control, in the browser itself.
        where = page.evaluate("""() => {
            const el = document.activeElement;
            if (!el || el === document.body) return 'browser';
            return el.closest('dialog[data-testid="setting-editor"]') ? (el.textContent || '').trim() || el.tagName : 'page';
        }""")
        assert where != "page", "focus reached the page behind the setting editor"
        reached.add(where)
    assert "Änderungen speichern" in reached
    page.keyboard.press("Escape")
    expect(editor).not_to_have_attribute("open", "")
    assert pen.evaluate("el => el === document.activeElement")
    assert not errors, errors


def test_settings_load_error_is_not_an_empty_list(live_server, browser):
    base, _ = live_server
    page, _errors = _login(browser, base, ADMIN_EMAIL)
    page.route("**/admin/settings", lambda route: route.fulfill(status=500, body="{}"))
    page.route("**/admin/transcription/visible-models", lambda route: route.fulfill(status=500, body="{}"))
    page.goto(base + "/admin#/system/einstellungen")
    error = page.locator("[data-settings-error]")
    expect(error).to_be_visible()
    expect(error).to_contain_text("konnten nicht geladen werden")
    expect(error.get_by_role("button", name="Erneut laden", exact=True)).to_be_visible()
    expect(page.locator("[data-settings-models-error]")).to_be_visible()
    expect(page.get_by_text("Keine Modelle eingerichtet.", exact=True)).to_be_hidden()
    expect(page.get_by_text("Keine Systemeinstellungen gefunden", exact=False)).to_be_hidden()


def test_statistics_range_is_a_selection_and_refresh_is_named(live_server, browser):
    base, _ = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.goto(base + "/admin#/system/statistik")
    ranges = page.get_by_role("group", name="Zeitraum").get_by_role("button")
    expect(ranges).to_have_count(3)
    expect(page.locator(".cadm-range.btn--primary")).to_have_count(0)
    expect(page.locator('.cadm-range[aria-pressed="true"]')).to_have_count(1)
    visible_page = page.locator(".tab-content:not(.hidden)")
    expect(visible_page.get_by_role("button", name="Aktualisieren", exact=True)).to_have_count(1)
    assert not errors, errors


def test_statistics_user_search_narrows_the_list_and_resets(live_server, browser):
    base, _ = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.goto(base + "/admin#/system/statistik")
    users = page.locator("[data-stats-users]")
    rows = users.locator("tbody tr")
    expect(rows.first).to_be_visible()
    total = rows.count()
    users.locator("[data-stats-user-search]").fill("gibt-es-nicht")
    expect(users.get_by_text("Kein passender Benutzer", exact=True)).to_be_visible()
    users.get_by_role("button", name="Suche zurücksetzen", exact=True).click()
    expect(rows).to_have_count(total)
    assert not errors, errors


def test_audit_log_result_is_a_status_chip(live_server, browser):
    base, _ = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.goto(base + "/admin#/system/audit")
    chip = page.locator("[data-audit-outcome]").first
    expect(chip).to_be_visible()
    expect(chip).to_have_class("tag neutral")
    expect(chip).to_have_text("Erfolgreich")
    assert not errors, errors


@pytest.mark.parametrize("slug", ["schreibkraefte-pools", "kategorien", "regeln", "wortschatz", "import"])
def test_every_admin_main_action_uses_the_brand_accent(live_server, browser, slug):
    base, _ = live_server
    page, _errors = _login(browser, base, ADMIN_EMAIL)
    page.goto(base + "/admin#/" + slug)
    page.wait_for_load_state("networkidle")
    result = page.evaluate(ACCENT_PROBE, ".cadm :is(button, a, summary):is(.primary, .btn--primary)")
    assert result["colours"], f"no main action on #/{slug}"
    wrong = [(text, colour) for text, colour in result["colours"] if colour != result["accent"]]
    assert not wrong, (slug, result["accent"], wrong)


def test_team_page_keeps_the_target_in_the_hash(live_server, browser):
    base, _ = live_server
    page, errors = _login(browser, base, LEAD_EMAIL)
    page.goto(base + "/group-management#/vorlagen")
    heading = page.locator("#clinic-team-page-title")
    expect(heading).to_have_text("Vorlagen")
    nav = page.get_by_test_id("clinic-v8-nav")
    expect(nav.locator('[aria-current="page"]')).to_have_text(["Vorlagen"])
    page.reload()
    expect(heading).to_have_text("Vorlagen")
    nav.get_by_role("button", name="Spalten", exact=True).click()
    page.wait_for_function("window.location.hash === '#/spalten'")
    page.go_back()
    expect(heading).to_have_text("Vorlagen")
    expect(page.get_by_test_id("clinic-view-templates").get_by_role("button", name="Vorlage hochladen")).to_be_visible()
    # B-01 follow-up: after Vorlagen the Vorgaben page renders (no «instance.update is not a function»).
    nav.get_by_role("button", name="Vorgaben", exact=True).click()
    expect(heading).to_have_text("Vorgaben")
    # Same content as a direct call of #/vorgaben (the fixture has no workstation fields).
    expect(page.get_by_test_id("clinic-view-preferences").get_by_role("region", name="Arbeitsplatz")).to_have_count(1)
    assert not errors, errors
    page.goto(base + "/group-management#/konten")
    expect(nav.locator('[aria-current="page"]')).to_have_count(1)
    assert page.evaluate("window.location.hash") != "#/konten"
    assert not errors, errors


def test_team_page_starts_with_every_area_open_and_picks_a_dictation_by_title(live_server, browser):
    base, _ = live_server
    page, errors = _login(browser, base, LEAD_EMAIL)
    row = {"dictation_id": "ebadda40-66ab-45a7-b279-eb42846e89a4", "title": "Testdiktat Verlauf",
           "created_at": "2026-12-01T08:00:00Z"}
    page.route("**/api/clinic/v1/worklist/rows?**",
               lambda route: route.fulfill(json={"items": [row], "total": 1, "page": 1, "page_size": 100}))
    page.goto(base + "/group-management")
    nav = page.get_by_test_id("clinic-v8-nav")
    nav.wait_for(state="visible", timeout=20000)
    expect(nav.locator("details:not([open])")).to_have_count(0)
    nav.get_by_role("button", name="Regeln", exact=True).click()
    view = page.get_by_test_id("clinic-view-regex")
    expect(view.get_by_text("Diktat-ID")).to_have_count(0)
    picker = view.get_by_label("Diktat", exact=True)
    expect(picker.locator("option")).to_have_text(["Bitte wählen", "Testdiktat Verlauf, 1.12.2026"])
    picker.select_option(row["dictation_id"])
    expect(view.get_by_role("region", name="Regeln für Diktatangaben")).to_be_visible()
    assert not errors, errors


def test_confirm_dialog_shows_the_focus_of_its_start_control(live_server, browser):
    base, _ = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.goto(base + "/admin#/benutzer")
    users = page.get_by_test_id("clinic-users-view")
    # A mouse click opens the question, as in the review (AWP-07 N-03); Escape answers no, nothing is changed.
    users.get_by_role("button", name="Deaktivieren").last.click()
    question = page.locator("dialog.app-dialog[open]")
    start = question.get_by_role("button", name="Abbrechen", exact=True)
    expect(start).to_be_focused()
    assert start.evaluate("el => getComputedStyle(el).outlineStyle") != "none"
    page.keyboard.press("Escape")
    expect(question).to_have_count(0)
    assert not errors, errors
