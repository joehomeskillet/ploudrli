"""ABP-01 against the seeded application and its vocabulary API."""

from playwright.sync_api import expect


def test_admin_vocabulary_create_search_and_retry(browser, app_base, role_states):
    context = browser.new_context(storage_state=role_states["admin"], viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        page.goto(app_base + "/admin#/wortschatz")
        view = page.locator('[data-admin-blueprint="ABP-01"]')
        expect(view.get_by_label("Wortliste", exact=True)).to_have_value("")
        expect(view.get_by_test_id("empty")).to_contain_text("Noch keine Wörter")
        view.locator(".pagehead").get_by_role("button", name="Wort hinzufügen").click()
        dialog = page.get_by_role("dialog", name="Wort hinzufügen")
        dialog.get_by_label("Schreibweise").fill("Synthetischer Prüfbegriff")
        dialog.get_by_role("button", name="Speichern", exact=True).click()
        expect(dialog).to_be_hidden()
        expect(view.get_by_text("Synthetischer Prüfbegriff", exact=True)).to_be_visible()

        search = view.get_by_label("Suchbegriff")
        search.fill("nicht vorhanden")
        search.press("Enter")
        expect(view.get_by_test_id("empty")).to_contain_text("Keine Wörter für diese Filter")
        page.get_by_role("tab", name="Aussprache").click()
        page.get_by_role("tab", name="Wörter").click()
        expect(search).to_have_value("nicht vorhanden")
        expect(view.get_by_test_id("empty")).to_contain_text("Keine Wörter für diese Filter")
        page.goto(app_base + "/admin#/benutzer")
        expect(page.get_by_role("heading", name="Benutzer", exact=True)).to_be_visible()
        page.go_back()
        expect(search).to_have_value("nicht vorhanden")
        expect(view.get_by_test_id("empty")).to_contain_text("Keine Wörter für diese Filter")
        view.get_by_role("button", name="Filter zurücksetzen").click()
        expect(view.get_by_text("Synthetischer Prüfbegriff", exact=True)).to_be_visible()

        pattern = "**/api/clinic/v1/vocabulary/search?*"
        page.route(pattern, lambda route: route.fulfill(status=503, json={"error": "unavailable"}))
        search.fill("Prüfbegriff")
        search.press("Enter")
        expect(view.get_by_test_id("load-error")).to_contain_text("Wortliste konnte nicht geladen werden")
        page.unroute(pattern)
        view.get_by_role("button", name="Erneut laden").click()
        expect(search).to_have_value("Prüfbegriff")
        expect(view.get_by_text("Synthetischer Prüfbegriff", exact=True)).to_be_visible()
        view.get_by_role("button", name="Wort hinzufügen").click()
        dialog.get_by_label("Schreibweise").fill("Synthetischer Prüfbegriff")
        dialog.get_by_role("button", name="Speichern", exact=True).click()
        expect(dialog.get_by_role("alert")).to_contain_text("bereits")
        expect(dialog.get_by_label("Schreibweise")).to_have_value("Synthetischer Prüfbegriff")
    finally:
        context.close()


def test_admin_category_draft_survives_navigation(browser, app_base, role_states):
    context = browser.new_context(storage_state=role_states["admin"], viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        page.goto(app_base + "/admin#/kategorien")
        view = page.locator('[data-admin-blueprint="ABP-01"]')
        view.get_by_role("button", name="Gruppe anlegen").click()
        view.get_by_label("Name der Gruppe").fill("Synthetische Themen")
        view.get_by_role("button", name="Kategorien erfassen").click()
        details = view.locator("details.cadm-list-item").filter(has_text="Synthetische Themen")
        category = details.get_by_role("textbox").first
        category.fill("Demo-Kategorie")
        page.goto(app_base + "/admin#/spalten")
        expect(page.get_by_role("heading", name="Spalten", exact=True)).to_be_visible()
        page.go_back()
        expect(category).to_have_value("Demo-Kategorie")
        category.press("Enter")
        details.get_by_role("button", name="Speichern", exact=True).click()
        expect(view.get_by_role("status").filter(has_text="Synthetische Themen gespeichert")).to_be_visible()
        query = view.get_by_label("Kategorien suchen")
        query.fill("nirgends vorhanden")
        expect(view.locator('[data-list-state="no-results"]')).to_be_visible()
        view.get_by_role("button", name="Filter zurücksetzen").click()
        expect(view.get_by_text("Synthetische Themen", exact=True).first).to_be_visible()
    finally:
        context.close()


def test_admin_columns_keep_definition_and_display_settings(browser, app_base, role_states):
    context = browser.new_context(storage_state=role_states["admin"], viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        page.goto(app_base + "/admin#/spalten")
        view = page.locator('[data-admin-blueprint="ABP-01"]')
        expect(view.locator('[data-list-state="empty"]')).to_be_visible()
        view.get_by_role("button", name="Neue Spalte anlegen").click()
        form = view.get_by_role("form", name="Neue Spalte anlegen")
        form.get_by_label("Spaltenname").fill("demo_spalte")
        form.get_by_label("Bezeichnung").fill("Demo-Spalte")
        form.get_by_label("Anzeigetyp").select_option("integer")
        form.get_by_role("button", name="Anlegen", exact=True).click()

        view.get_by_text("Demo-Spalte", exact=True).click()
        item = view.locator("details.cadm-list-item")
        expect(item.get_by_label("Anzeigetyp")).to_have_value("integer")
        item.get_by_text("Weitere Einstellungen", exact=True).click()
        expect(item.get_by_text("Spaltenname demo_spalte", exact=True)).to_be_visible()
        item.get_by_label("XML-Pfad").fill("Demo/Wert")
        item.get_by_role("button", name="Speichern", exact=True).click()
        expect(view.get_by_role("status").filter(has_text="Die Spalte wurde gespeichert")).to_be_visible()
        page.reload()
        view.get_by_text("Demo-Spalte", exact=True).click()
        item.get_by_text("Weitere Einstellungen", exact=True).click()
        expect(item.get_by_label("XML-Pfad")).to_have_value("Demo/Wert")
    finally:
        context.close()
