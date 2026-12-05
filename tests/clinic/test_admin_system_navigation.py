"""Browser regression for the clinic and native administrative sections sharing one navigation."""

import pytest
from playwright.sync_api import expect
from test_wp_mount_admin import ADMIN_EMAIL, LEAD_EMAIL, _login, _render, browser, live_server  # noqa: F401

@pytest.mark.parametrize("width,height", [(1440, 900)])
def test_system_navigation_and_user_audit(live_server, browser, width, height):
    base, _ = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    page.set_viewport_size({"width": width, "height": height})
    page.goto(base + "/admin")
    nav = page.get_by_test_id("clinic-v8-nav")
    user_link = nav.get_by_role("button", name="Benutzer", exact=True)
    user_link.wait_for()
    assert nav.get_by_role("button", name="Klinik", exact=True).count() == 0
    assert page.locator("[data-user-sort-compact]").count() == 0
    account = page.get_by_test_id("clinic-users-view")
    account.locator("tbody tr").first.wait_for()
    assert len(nav.locator('[aria-current="page"]').all()) == 1
    picker = account.locator("#usr-login-account")
    picker.select_option(index=1)
    account.get_by_role("button", name="Anmelderichtlinie öffnen").click()
    assert account.locator("#acc-policy").evaluate("el => el === document.activeElement")
    activity = account.get_by_role("link", name="Systemaktivität dieses Kontos")
    user_id = activity.get_attribute("href").split("konto=")[1]
    activity.click()
    audit = page.locator("[data-audit-log]")
    audit.wait_for()
    assert audit.locator('[data-audit-filter="user"]').input_value() == user_id
    assert nav.locator('[aria-current="page"]').all_inner_texts() == ["Systemprotokoll"]
    assert not account.is_visible()
    nav.get_by_role("link", name="Systemstatistik").click()
    nav.locator("summary", has_text="System & Verarbeitung").click()
    nav.get_by_role("link", name="Systemeinstellungen").click()
    page.get_by_role("heading", name="Systemeinstellungen").wait_for()
    page.go_back()
    assert nav.locator('[aria-current="page"]').all_inner_texts() == ["Systemstatistik"]
    page.reload()
    nav.get_by_role("link", name="Systemstatistik").wait_for()
    assert nav.locator('[aria-current="page"]').all_inner_texts() == ["Systemstatistik"]
    nav.locator("summary", has_text="System & Verarbeitung").click()
    nav.get_by_role("link", name="Systemeinstellungen").click()
    page.get_by_role("heading", name="Systemeinstellungen").wait_for()
    expect_in_nav = """() => {
        const nav = document.querySelector('[data-testid="clinic-v8-nav"]');
        const active = nav.querySelector('[aria-current="page"]').getBoundingClientRect();
        const bounds = nav.getBoundingClientRect();
        return active.left >= bounds.left - 1 && active.right <= bounds.right + 1;
    }"""
    page.wait_for_function(expect_in_nav)
    page.locator("[data-user-menu-toggle]").first.click()
    menu = page.locator("[data-user-menu-dropdown]")
    menu.locator('a[href="/admin"]').click()
    nav.get_by_role("button", name="Sekretariate", exact=True).click()
    page.get_by_test_id("clinic-v8-view-admin-pools").wait_for()
    assert nav.locator('[aria-current="page"]').all_inner_texts() == ["Sekretariate"]
    page.goto(base + "/admin")
    account.locator("tbody tr").first.wait_for()
    nav.get_by_role("button", name="Sekretariate").click()
    page.go_back()
    account.locator("tbody tr").first.wait_for()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors


def test_team_admin_cannot_open_native_system_hash(live_server, browser):
    base, _ = live_server
    page, _errors = _login(browser, base, LEAD_EMAIL)
    response = page.goto(base + "/admin#/system/audit")
    assert response.status == 403
    assert not page.locator("[data-audit-log]").is_visible()
    assert page.request.get(base + "/admin/audit-log").status == 403


def test_settings_editor_closes_only_after_discarding_during_navigation(live_server, browser):
    base, _ = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    settings_url = base + "/admin#/system/einstellungen"
    page.goto(settings_url)
    page.locator("[data-setting-edit]").first.click()
    editor = page.locator('dialog.clinic-dialog[data-testid="setting-editor"]')
    value = editor.locator('input[type="number"]').first
    value.fill("17")

    page.evaluate("window.location.hash = '#/benutzer'")
    page.get_by_role("button", name="Weiter bearbeiten", exact=True).click()
    page.wait_for_url(settings_url)
    expect(value).to_have_value("17")

    page.evaluate("window.location.hash = '#/benutzer'")
    page.get_by_role("button", name="Änderungen verwerfen", exact=True).click()
    expect(page.get_by_role("heading", name="Benutzer", exact=True)).to_be_visible()
    expect(editor).to_be_hidden()
    assert not errors, errors


def test_system_hash_changed_while_capabilities_are_loading(live_server, browser):
    base, _ = live_server
    page, errors = _login(browser, base, ADMIN_EMAIL)
    held = []
    path = "**/api/clinic/v1/categories"
    page.route(path, lambda route: held.append(route))
    with page.expect_request(path):
        page.goto(base + "/admin")
    assert page.locator("#clinic-admin-system-nav").count() == 0

    page.evaluate("""() => new Promise(resolve => {
        window.addEventListener('hashchange', () => setTimeout(resolve, 0), { once: true });
        window.location.hash = '#/system/einstellungen';
    })""")
    assert not errors, errors

    held[0].continue_()
    page.get_by_role("heading", name="Systemeinstellungen").wait_for()
    assert page.get_by_role("link", name="Systemeinstellungen").get_attribute("aria-current") == "page"
    assert not errors, errors


def test_admin_retains_clinic_navigation_and_user_inventory_without_mode_flag(tmp_path):
    html = _render(tmp_path, clinic=False)["/admin"]
    assert "clinic-admin-system-nav" in html
    assert "data-user-sort-compact" not in html
    assert "clinic-users-view" in html


def test_account_form_has_one_primary_action(live_server, browser):
    base, _ = live_server
    page, _ = _login(browser, base, ADMIN_EMAIL)
    page.goto(base + "/admin#/benutzer")
    users = page.get_by_test_id("clinic-users-view")
    create = users.get_by_role("button", name="Konto anlegen", exact=True)
    primary = users.locator("button.primary:visible, button.btn--primary:visible")
    expect(primary).to_have_text(["Konto anlegen"])

    create.click()
    # In the modal the dialog action is the one main action; the header action recedes (ADM-04, DM-06).
    dialog = users.locator("dialog.clinic-dialog[open]")
    expect(primary).to_have_count(0)
    form = users.get_by_role("form", name="Neues Konto")
    expect(form.locator(".cadm-form__actions button")).to_have_text(["Abbrechen", "Konto anlegen"])
    expect(dialog.locator("button.accent")).to_have_text(["Konto anlegen"])
    expect(users.locator("dialog[open]").get_by_role("button", name="Konto anlegen", exact=True)).to_have_count(1)
    # The page button stays where it was behind the dialog, so nothing moves.
    expect(users.locator(".head-actions").get_by_role("button", name="Konto anlegen", exact=True)).to_have_count(1)

    users.get_by_role("button", name="Abbrechen", exact=True).click()
    expect(primary).to_have_text(["Konto anlegen"])

def test_new_account_opens_as_dialog_and_keeps_the_page(live_server, browser):
    base, _ = live_server
    page, _ = _login(browser, base, ADMIN_EMAIL)
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(base + "/admin#/benutzer")
    users = page.get_by_test_id("clinic-users-view")
    table = users.get_by_role("table", name="Konten", exact=True)
    expect(table).to_be_visible()

    users.get_by_role("button", name="Konto anlegen", exact=True).click()
    dialog = users.locator("dialog.clinic-dialog[open]")
    expect(dialog).to_have_count(1)
    expect(dialog).to_be_visible()
    expect(dialog).to_be_in_viewport()
    expect(users.get_by_role("form", name="Neues Konto")).to_be_visible()
    expect(table).to_be_visible()
    expect(users.get_by_role("searchbox")).to_be_visible()
    expect(users.get_by_test_id("user-stats")).to_be_visible()

    users.get_by_role("button", name="Abbrechen", exact=True).click()
    expect(dialog).to_have_count(0)
    expect(table).to_be_visible()
    users.get_by_role("button", name="Bearbeiten: ").first.click()
    expect(users.locator("dialog.clinic-dialog[open]")).to_be_visible()
    expect(table).to_be_visible()


@pytest.mark.parametrize("width,height", [(1440, 900)])
def test_account_actions_and_active_pool_group_have_clear_context(live_server, browser, width, height):
    base, _ = live_server
    page, _ = _login(browser, base, ADMIN_EMAIL)
    page.set_viewport_size({"width": width, "height": height})
    page.goto(base + "/admin")
    users = page.get_by_test_id("clinic-users-view")
    user_region = users.get_by_role("region", name="Konten", exact=True)
    user_region.get_by_label("Anmelderichtlinie für").wait_for()
    assert user_region.get_by_role("button", name="Anmelderichtlinie öffnen").is_visible()
    role_note = users.get_by_text("Administrationsrollen geben keinen Zugriff auf Diktate.", exact=True)
    assert not role_note.is_visible()
    users.get_by_role("button", name="Fachrechte", exact=True).click()
    assert role_note.is_visible()
    assert not users.get_by_label("Anmelderichtlinie für").is_visible()

    nav = page.get_by_test_id("clinic-v8-nav")
    pool = nav.get_by_role("button", name="Sekretariate", exact=True)
    pool.focus()
    pool.press("Enter")
    page.get_by_test_id("clinic-v8-view-admin-pools").wait_for()
    page.wait_for_function("""() => {
      const nav = document.querySelector('[data-testid="clinic-v8-nav"]');
      const item = nav.querySelector('[aria-current="page"]');
      const label = item.closest('[role="group"]').querySelector('.cadm-nav__label');
      const bounds = nav.getBoundingClientRect();
      return [item, label].every(el => {
        const r = el.getBoundingClientRect();
        return r.left >= bounds.left - 1 && r.right <= bounds.right + 1;
      });
    }""")
    assert pool.get_attribute("aria-current") == "page"
    assert pool.evaluate("el => el === document.activeElement")
