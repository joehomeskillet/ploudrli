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
        dialog.get_by_label("Sprechform (optional)").fill("synthetischer pruef begriff")
        dialog.get_by_role("button", name="Speichern", exact=True).click()
        expect(dialog).to_be_hidden()
        expect(view.get_by_text("Synthetischer Prüfbegriff", exact=True)).to_be_visible()
        expect(view.get_by_text("synthetischer pruef begriff", exact=True)).to_be_visible()

        # BT-VOC-001: edit dialog once cancelled, once saved.
        view.get_by_role("button", name="Bearbeiten: Synthetischer Prüfbegriff").click()
        edit = page.get_by_role("dialog", name="Wort bearbeiten")
        expect(edit.get_by_label("Schreibweise")).to_have_value("Synthetischer Prüfbegriff")
        edit.get_by_label("Schreibweise").fill("Verworfene Form")
        edit.get_by_label("Sprechform (optional)").fill("ver worfen")
        edit.get_by_role("button", name="Abbrechen", exact=True).click()
        expect(edit).to_be_hidden()
        expect(view.get_by_text("Synthetischer Prüfbegriff", exact=True)).to_be_visible()
        expect(view.get_by_text("Verworfene Form")).to_have_count(0)

        view.get_by_role("button", name="Bearbeiten: Synthetischer Prüfbegriff").click()
        edit = page.get_by_role("dialog", name="Wort bearbeiten")
        edit.get_by_label("Schreibweise").fill("Bestätigte Form")
        edit.get_by_label("Sprechform (optional)").fill("bestaetigte sprech form")
        edit.get_by_role("button", name="Speichern", exact=True).click()
        expect(edit).to_be_hidden()
        expect(view.get_by_text("Bestätigte Form", exact=True)).to_be_visible()
        expect(view.get_by_text("bestaetigte sprech form", exact=True)).to_be_visible()
        expect(view.get_by_text("Synthetischer Prüfbegriff")).to_have_count(0)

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
        expect(view.get_by_text("Bestätigte Form", exact=True)).to_be_visible()

        pattern = "**/api/clinic/v1/vocabulary/search?*"
        page.route(pattern, lambda route: route.fulfill(status=503, json={"error": "unavailable"}))
        search.fill("Bestätigte")
        search.press("Enter")
        expect(view.get_by_test_id("load-error")).to_contain_text("Wortliste konnte nicht geladen werden")
        page.unroute(pattern)
        view.get_by_role("button", name="Erneut laden").click()
        expect(search).to_have_value("Bestätigte")
        expect(view.get_by_text("Bestätigte Form", exact=True)).to_be_visible()
        view.get_by_role("button", name="Wort hinzufügen").click()
        dialog = page.get_by_role("dialog", name="Wort hinzufügen")
        dialog.get_by_label("Schreibweise").fill("Bestätigte Form")
        dialog.get_by_role("button", name="Speichern", exact=True).click()
        expect(dialog.get_by_role("alert")).to_contain_text("bereits")
        expect(dialog.get_by_label("Schreibweise")).to_have_value("Bestätigte Form")
    finally:
        context.close()


def test_admin_category_draft_survives_navigation(browser, app_base, role_states):
    context = browser.new_context(storage_state=role_states["admin"], viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        page.goto(app_base + "/admin#/kategorien")
        view = page.locator('[data-admin-blueprint="ABP-01"]')
        trigger = view.get_by_role("button", name="Gruppe anlegen")
        expect(trigger).to_have_count(1)
        trigger.click()
        dialog = page.locator("dialog.clinic-dialog[open]")
        expect(dialog.get_by_label("Name der Gruppe")).to_be_visible()
        page.keyboard.press("Escape")
        expect(dialog).to_have_count(0)
        expect(trigger).to_be_focused()
        trigger.click()
        view.get_by_label("Name der Gruppe").fill("Synthetische Themen")
        view.get_by_role("button", name="Kategorien erfassen").click()
        details = page.get_by_role("dialog", name="Synthetische Themen")
        expect(details).to_be_visible()
        category = details.get_by_role("textbox").first
        category.fill("Demo-Kategorie")
        page.goto(app_base + "/admin#/spalten")
        expect(page.get_by_role("heading", name="Spalten", exact=True)).to_be_visible()
        page.go_back()
        expect(category).to_have_value("Demo-Kategorie")
        category.press("Enter")
        details.get_by_role("button", name="Speichern", exact=True).click()
        expect(details).to_have_count(0)
        expect(view.get_by_role("status").filter(has_text="Synthetische Themen gespeichert")).to_be_visible()
        view.get_by_role("button", name="Synthetische Themen bearbeiten").click()
        expect(page.get_by_role("dialog", name="Synthetische Themen").get_by_text("Demo-Kategorie", exact=True)).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator("dialog.clinic-dialog[open]")).to_have_count(0)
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
        trigger = view.get_by_role("button", name="Neue Spalte anlegen")
        expect(trigger).to_have_count(1)
        trigger.click()
        expect(page.locator("dialog.clinic-dialog[open]")).to_have_count(1)
        page.keyboard.press("Escape")
        expect(page.locator("dialog.clinic-dialog[open]")).to_have_count(0)
        trigger.click()
        form = page.locator("dialog.clinic-dialog[open]").get_by_role("form", name="Neue Spalte anlegen")
        form.get_by_label("Spaltenname").fill("demo_spalte")
        form.get_by_label("Bezeichnung").fill("Demo-Spalte")
        form.get_by_label("Anzeigetyp").select_option("integer")
        form.get_by_role("button", name="Anlegen", exact=True).click()

        view.get_by_role("button", name="Demo-Spalte bearbeiten").click()
        item = page.get_by_role("dialog", name="Demo-Spalte")
        expect(item.get_by_label("Anzeigetyp")).to_have_value("integer")
        item.get_by_text("Datenquelle und Anzeigeformat", exact=True).click()
        expect(item.get_by_text("Spaltenname demo_spalte", exact=True)).to_be_visible()
        item.get_by_label("XML-Pfad").fill("Demo/Wert")
        item.get_by_role("button", name="Speichern", exact=True).click()
        expect(view.get_by_role("status").filter(has_text="Die Spalte wurde gespeichert")).to_be_visible()
        page.reload()
        view.get_by_role("button", name="Demo-Spalte bearbeiten").click()
        item.get_by_text("Datenquelle und Anzeigeformat", exact=True).click()
        expect(item.get_by_label("XML-Pfad")).to_have_value("Demo/Wert")
    finally:
        context.close()


def test_admin_rule_form_is_a_dialog_with_cancel_question(browser, app_base, role_states):
    context = browser.new_context(storage_state=role_states["admin"], viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        page.goto(app_base + "/admin#/regeln")
        add = page.get_by_test_id("regex-add-rule")
        expect(add).to_have_count(1)
        add.click()
        dialog = page.locator("dialog.clinic-dialog[open]")
        expect(dialog.get_by_role("heading", name="Regel hinzufügen")).to_be_visible()
        # Empty draft: Escape closes without question.
        page.keyboard.press("Escape")
        expect(dialog).to_have_count(0)
        add.click()
        dialog.get_by_label("Name", exact=True).fill("Synthetische Regel")
        # Filled draft: Escape asks before discarding.
        page.keyboard.press("Escape")
        question = page.locator("dialog.clinic-dialog[open]").filter(has_text="Diesen ungespeicherten Entwurf verwerfen?")
        expect(question).to_be_visible()
        question.get_by_role("button", name="Abbrechen").click()
        expect(dialog.get_by_label("Name", exact=True)).to_have_value("Synthetische Regel")
        page.keyboard.press("Escape")
        question.get_by_role("button", name="Verwerfen").click()
        expect(page.locator("dialog.clinic-dialog[open]")).to_have_count(0)
        expect(page.get_by_role("tab", name="Testen")).to_be_visible()
    finally:
        context.close()


def _clear_personal_vocabulary(page, view):
    """Remove leftover personal entries so sibling browser tests keep an empty list."""
    status = view.get_by_label("Status", exact=True)
    if status.count():
        status.select_option("all")
    search = view.get_by_label("Suchbegriff")
    if search.input_value():
        search.fill("")
        search.press("Enter")
    else:
        view.get_by_role("button", name="Suchen", exact=True).click()
    boxes = view.locator('input[type="checkbox"][aria-label^="Auswählen:"]')
    while boxes.count():
        count = min(boxes.count(), 50)
        for i in range(count):
            boxes.nth(i).check()
        view.get_by_role("button", name=f"Auswahl löschen ({count})").click()
        confirm = page.locator("dialog.clinic-dialog[open]")
        confirm.get_by_role("button", name="Dauerhaft löschen", exact=True).click()
        expect(confirm).to_have_count(0)
        boxes = view.locator('input[type="checkbox"][aria-label^="Auswählen:"]')


def test_admin_vocabulary_import_export_roundtrip(browser, app_base, role_states):
    """BT-VOC-002 UI: Vorschau, sichtbare Duplikatregel, UTF-Import, Exporttext."""
    context = browser.new_context(storage_state=role_states["admin"], viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        page.goto(app_base + "/admin#/wortschatz")
        view = page.locator('[data-admin-blueprint="ABP-01"]')
        expect(view.get_by_label("Wortliste", exact=True)).to_have_value("")
        _clear_personal_vocabulary(page, view)

        panel = view.locator("details").filter(has_text="Import und Export")
        panel.locator("summary").click()
        expect(panel.get_by_label("Wortliste (Text)")).to_be_visible()
        expect(panel.get_by_label("Bei doppelten Einträgen")).to_be_visible()
        panel.get_by_label("Bei doppelten Einträgen").select_option("skip")
        panel.get_by_label("Wortliste (Text)").fill(
            "Grösse\tgroesse\nHerzinsuffizienz chronisch\therz in suf\nÄrztin\taerztin\n"
            + ("X" * 300) + "\nDuplikatWort\terst"
        )
        panel.get_by_role("button", name="Vorschau", exact=True).click()
        expect(panel.locator(".note")).to_contain_text("Vorschau (nicht gespeichert)")
        expect(panel.locator(".note")).to_contain_text("Hinzugefügt:")
        expect(panel.locator(".note")).to_contain_text("Fehlerhafte Zeilen:")
        expect(view.get_by_text("Grösse", exact=True)).to_have_count(0)

        panel.get_by_role("button", name="Wortliste importieren", exact=True).click()
        expect(panel.locator(".note")).to_contain_text("Importbericht")
        expect(view.get_by_text("Grösse", exact=True)).to_be_visible()
        expect(view.get_by_text("Ärztin", exact=True)).to_be_visible()
        expect(view.get_by_text("Herzinsuffizienz chronisch", exact=True)).to_be_visible()
        expect(view.get_by_text("DuplikatWort", exact=True)).to_be_visible()

        panel.get_by_label("Wortliste (Text)").fill("DuplikatWort\tneu\nFrischwort")
        panel.get_by_role("button", name="Wortliste importieren", exact=True).click()
        expect(panel.locator(".note")).to_contain_text("Übersprungen:")
        expect(view.get_by_text("Frischwort", exact=True)).to_be_visible()
        expect(view.get_by_text("erst", exact=True)).to_be_visible()

        with page.expect_download() as download_info:
            panel.get_by_role("button", name="Wortliste exportieren", exact=True).click()
        download = download_info.value
        assert download.suggested_filename.endswith(".txt")
        expect(panel.get_by_label("Exportierte Wortliste")).to_be_visible()
        exported = panel.get_by_label("Exportierte Wortliste").input_value()
        assert "Grösse\tgroesse" in exported
        assert "Ärztin\taerztin" in exported
        assert "DuplikatWort\terst" in exported
        assert "Frischwort" in exported
        _clear_personal_vocabulary(page, view)
    finally:
        context.close()


def test_admin_vocabulary_search_selection_and_bulk_delete(browser, app_base, role_states):
    """BT-VOC-006 UI: Suchmodi, Markierung als editierbarer Vorschlag, Mehrfachlöschung."""
    context = browser.new_context(storage_state=role_states["admin"], viewport={"width": 1440, "height": 900})
    try:
        page = context.new_page()
        page.goto(app_base + "/admin#/wortschatz")
        view = page.locator('[data-admin-blueprint="ABP-01"]')
        _clear_personal_vocabulary(page, view)

        for written, spoken in (
            ("Hypertonie", "Bluthochdruck"),
            ("Hypotonie", "niedriger druck"),
            ("Blutbild", "Labor"),
        ):
            view.locator(".pagehead").get_by_role("button", name="Wort hinzufügen").click()
            dialog = page.get_by_role("dialog", name="Wort hinzufügen")
            dialog.get_by_label("Schreibweise").fill(written)
            dialog.get_by_label("Sprechform (optional)").fill(spoken)
            dialog.get_by_role("button", name="Speichern", exact=True).click()
            expect(dialog).to_be_hidden()
            expect(view.get_by_text(written, exact=True)).to_be_visible()

        # Expand further filters (admin layout) and apply prefix on written form.
        filters = view.locator("details").filter(has_text="Weitere Filter")
        if filters.count():
            filters.locator("summary").click()
        mode = view.get_by_label("Suchmodus", exact=True)
        expect(mode).to_be_visible()
        mode.select_option("prefix")
        field = view.get_by_label("Suchen nach", exact=True)
        if field.count():
            field.select_option("written")
        search = view.get_by_label("Suchbegriff")
        search.fill("Hyper")
        search.press("Enter")
        rows = view.locator("tbody tr")
        expect(rows).to_have_count(1)
        expect(rows.first).to_contain_text("Hypertonie")

        mode.select_option("suffix")
        search.fill("tonie")
        search.press("Enter")
        expect(rows).to_have_count(2)
        expect(view.get_by_text("Hypertonie", exact=True)).to_be_visible()
        expect(view.get_by_text("Hypotonie", exact=True)).to_be_visible()

        mode.select_option("contains")
        if field.count():
            field.select_option("spoken")
        search.fill("Labor")
        search.press("Enter")
        expect(rows).to_have_count(1)
        expect(rows.first).to_contain_text("Blutbild")

        view.get_by_role("button", name="Filter zurücksetzen").click()
        expect(view.get_by_text("Hypertonie", exact=True)).to_be_visible()

        # Markierung → editierbarer Vorschlag (Abbrechen verwirft).
        written_cell = view.locator("strong", has_text="Hypertonie").first
        written_cell.evaluate(
            """el => {
                const range = document.createRange();
                range.selectNodeContents(el);
                const sel = window.getSelection();
                sel.removeAllRanges();
                sel.addRange(range);
                document.dispatchEvent(new Event('selectionchange'));
            }"""
        )
        add_marked = view.get_by_role("button", name="Markierten Text hinzufügen", exact=True)
        expect(add_marked).to_be_visible()
        add_marked.click()
        add = page.get_by_role("dialog", name="Wort hinzufügen")
        expect(add.get_by_label("Schreibweise")).to_have_value("Hypertonie")
        add.get_by_label("Schreibweise").fill("Hypertonie geändert")
        add.get_by_label("Sprechform (optional)").fill("geaendert")
        add.get_by_role("button", name="Abbrechen", exact=True).click()
        expect(add).to_be_hidden()
        expect(view.get_by_text("Hypertonie geändert")).to_have_count(0)

        # Mehrfachlöschung verlangt Bestätigungsdialog.
        view.get_by_label("Auswählen: Hypertonie").check()
        view.get_by_label("Auswählen: Hypotonie").check()
        view.get_by_role("button", name="Auswahl löschen (2)").click()
        confirm = page.get_by_role("dialog", name="2 Einträge löschen?")
        expect(confirm).to_be_visible()
        expect(confirm).to_contain_text("dauerhaft")
        confirm.get_by_role("button", name="Abbrechen", exact=True).click()
        expect(confirm).to_be_hidden()
        expect(view.get_by_text("Hypertonie", exact=True)).to_be_visible()
        expect(view.get_by_text("Hypotonie", exact=True)).to_be_visible()

        view.get_by_role("button", name="Auswahl löschen (2)").click()
        confirm = page.get_by_role("dialog", name="2 Einträge löschen?")
        confirm.get_by_role("button", name="Dauerhaft löschen", exact=True).click()
        expect(confirm).to_be_hidden()
        expect(view.get_by_text("Hypertonie", exact=True)).to_have_count(0)
        expect(view.get_by_text("Hypotonie", exact=True)).to_have_count(0)
        expect(view.get_by_text("Blutbild", exact=True)).to_be_visible()
        _clear_personal_vocabulary(page, view)
    finally:
        context.close()
