"""Browser checks for the synthetic OpenCloud save dialog and access matrix."""
import re

from playwright.sync_api import expect


# Fixed independent expectations. Source: the twelve synthetic entries of the
# Samba test AD matrix and the successfully tested OpenCloud group/share ACLs.
PERSONAL = "Persönlich"
CLINIC = "Klinik"
MAIN = "Team Hauptklinik"
OUT = "Team Ambulanz"
READ = "Lesemappe"
SHARE = "Fremdfreigabe Schreibdienst Ambulanz"
PROFILES = {
    "assistenzaerztin": [PERSONAL, MAIN, CLINIC],
    "chefarzt": [PERSONAL, MAIN, OUT, CLINIC],
    "psychologe": [PERSONAL, MAIN, CLINIC],
    "pflege": [PERSONAL, MAIN, CLINIC],
    "sozialarbeit": [PERSONAL, MAIN, CLINIC],
    "schreibkraft": [PERSONAL, MAIN, CLINIC],
    "leitung_schreibdienst": [PERSONAL, MAIN, OUT, CLINIC],
    "klinik_it": [PERSONAL],
    "datenschutz": [PERSONAL, READ],
    "psychologe_ambulant": [PERSONAL, OUT],
    "arzt_ambulant": [PERSONAL, OUT],
    "schreibkraft_ambulant": [PERSONAL, OUT, SHARE],
}

def vaults(ui):
    ui.select()
    options = ui.page.get_by_label("Testprofil", exact=True).locator("option")
    assert set(options.evaluate_all("options => options.map(x => x.value)")) == set(PROFILES)
    results = {}
    for profile, expected in PROFILES.items():
        ui.start(profile)
        locations = ui.testid("locations").get_by_role("button")
        actual = [
            button.get_attribute("aria-label") or button.inner_text().strip()
            for button in locations.all() if button.is_visible()
        ]
        assert sorted(actual) == sorted(expected), (profile, actual, expected)
        expect(ui.testid("submit-save")).to_be_disabled()
        ui.cancel()
        results[profile] = actual
    return results


def geometry(ui):
    return ui.testid("save-dialog").evaluate("""el => {
        let b = el.getBoundingClientRect();
        return {
            width: innerWidth, height: innerHeight, left: b.left, right: b.right,
            top: b.top, bottom: b.bottom, scrollWidth: document.documentElement.scrollWidth
        };
    }""")


def fit(ui):
    g = geometry(ui)
    assert g["left"] >= -1 and g["right"] <= g["width"] + 1, g
    assert g["top"] >= -1 and g["bottom"] <= g["height"] + 1, g
    assert g["scrollWidth"] <= g["width"] + 1, g
    return g


def navigation(ui):
    ui.start()
    if ui.name == "desktop":
        ui.screenshot("vaults")
    ui.location(CLINIC)
    ui.allowed(CLINIC)
    ui.location("Faelle")
    for fid in ("00142", "142", "00004201", "FID-0007"):
        expect(ui.testid("locations").get_by_role("button", name=fid, exact=True)).to_be_visible()
    ui.location("00142")
    ui.location("Verlauf")
    ui.location("Berichte")
    ui.path(CLINIC, "Faelle", "00142", "Verlauf", "Berichte")
    g = fit(ui)
    ui.screenshot("zielordner")
    ui.button("Eine Ebene nach oben").click()
    ui.path(CLINIC, "Faelle", "00142", "Verlauf")
    ui.testid("breadcrumbs").get_by_role("button", name="Faelle", exact=True).click()
    ui.path(CLINIC, "Faelle")
    ui.button("Zurück").click()
    ui.path(CLINIC, "Faelle", "00142", "Verlauf")
    ui.page.keyboard.press("Escape")
    expect(ui.testid("save-dialog")).not_to_be_visible()
    expect(ui.testid("opencloud-save")).to_be_focused()
    ui.open()
    expect(ui.testid("submit-save")).to_be_disabled()
    ui.cancel()
    return g


def readonly(ui):
    ui.start("datenschutz")
    ui.location(READ)
    for name in (None, "Allgemein"):
        if name:
            ui.location(name)
        for fmt in ("md", "docx"):
            ui.testid("format").select_option(fmt)
            expect(ui.testid("submit-save")).to_be_disabled()
            expect(ui.page.locator("#rights")).to_contain_text("ansehen")
            expect(ui.testid("locations").locator(".file-entry")).to_have_count(0)
    ui.testid("breadcrumbs").get_by_role("button", name="Arbeitsbereiche", exact=True).click()
    ui.location(PERSONAL)
    filename = ui.testid("filename").input_value()
    ui.testid("submit-save").click()
    successful(ui, filename, PERSONAL)
    expect(ui.page.locator("#result")).to_have_attribute("data-count", "1")
    ui.button("Schliessen").click()
    ui.start("schreibkraft_ambulant")
    ui.location(SHARE)
    ui.allowed(SHARE)
    ui.cancel()


def successful(ui, filename, target):
    expect(ui.testid("open-result")).to_be_visible()
    expect(ui.page.locator("#saved-name")).to_have_text(filename)
    expect(ui.page.locator("#saved-path")).to_contain_text(target)


def no_file(ui, filename):
    expect(ui.testid("locations")).not_to_contain_text(filename)
    expect(ui.testid("open-result")).not_to_be_visible()


def explicit_save(ui):
    ui.start("schreibkraft")
    source = ui.page.locator("#doc-body").text_content()
    meta = ui.page.locator("#doc-meta").text_content()
    expect(ui.testid("filename")).to_have_value("Verlaufsbericht-00142.md")
    ui.location(PERSONAL)
    ui.allowed(PERSONAL)
    filename = "QA-00142.md"
    ui.testid("filename").fill(filename)
    title = ui.page.locator("#doc-title").text_content()
    ui.page.keyboard.press("Escape")
    expect(ui.testid("opencloud-save")).to_be_focused()
    expect(ui.page.locator("#doc-title")).to_have_text(title)
    expect(ui.page.locator("#doc-meta")).to_have_text(meta)
    ui.open()
    expect(ui.testid("filename")).to_have_value("Verlaufsbericht-00142.md")
    expect(ui.testid("destination-path")).to_have_text("Noch kein Zielordner gewählt")
    ui.location(PERSONAL)
    no_file(ui, filename)
    ui.testid("filename").fill(filename)
    ui.testid("submit-save").dblclick()
    successful(ui, filename, PERSONAL)
    expect(ui.page.locator("#result")).to_have_attribute("data-count", "1")
    ui.testid("open-result").click()
    expect(ui.page.locator("#preview-body")).to_contain_text(source)
    ui.button("Schliessen").click()
    expect(ui.testid("opencloud-save")).to_be_focused()
    ui.open()
    ui.location(PERSONAL)
    occurrences = ui.testid("locations").get_by_text(filename, exact=True)
    expect(occurrences).to_have_count(1)
    ui.testid("filename").fill(filename)
    ui.testid("submit-save").click()
    expect(ui.page.locator("#message-text")).to_contain_text(re.compile("vorhanden|existiert|bereits", re.I))
    expect(ui.testid("open-result")).not_to_be_visible()
    expect(occurrences).to_have_count(1)
    ui.cancel()
    assert ui.page.locator("#doc-body").text_content() == source
    assert ui.page.locator("#doc-meta").text_content() == meta and "00142" in meta


def format_and_deep_save(ui):
    ui.start("sozialarbeit")
    for name in (CLINIC, "Faelle", "142",):
        ui.location(name)
    ui.testid("breadcrumbs").get_by_role("button", name="Faelle", exact=True).click()
    for name in ("00142", "Verlauf", "Berichte"):
        ui.location(name)
    dest = "Klinik / Faelle / 00142 / Verlauf / Berichte"
    ui.testid("format").select_option("docx")
    expect(ui.testid("filename")).to_have_value("Verlaufsbericht-00142.docx")
    ui.testid("filename").fill("bericht/00142.docx")
    expect(ui.testid("submit-save")).to_be_disabled()
    ui.testid("filename").fill("Stellungnahme-00142.md")
    expect(ui.testid("submit-save")).to_be_disabled()
    ui.testid("filename").fill("Stellungnahme-00142.docx")
    ui.testid("submit-save").click()
    successful(ui, "Stellungnahme-00142.docx", dest)
    ui.button("Schliessen").click()
    ui.open()
    for folder in (CLINIC, "Faelle", "00142", "Verlauf", "Berichte"):
        ui.location(folder)
    expect(ui.testid("locations").get_by_text("Stellungnahme-00142.docx", exact=True)).to_have_count(1)
    for _ in ("Verlauf", "00142", "Faelle"):
        ui.button("Eine Ebene nach oben").click()
        no_file(ui, "Stellungnahme-00142.docx")
    ui.location("142")
    no_file(ui, "Stellungnahme-00142.docx")
    ui.cancel()
    ui.select()
    ui.page.get_by_label("Dokument ohne Fall-ID").check()
    ui.open()
    ui.location(CLINIC)
    ui.location("Allgemein")
    filename = ui.testid("filename").input_value()
    assert "00142" not in filename
    ui.testid("submit-save").click()
    successful(ui, filename, "Klinik / Allgemein")


def fid_and_teams(ui):
    ui.start("chefarzt")
    filename = ui.testid("filename").input_value()
    for folder in (CLINIC, "Faelle", "142"):
        ui.location(folder)
    expect(ui.testid("filename")).to_have_value(filename)
    ui.testid("submit-save").click()
    successful(ui, filename, "Klinik / Faelle / 142")
    ui.testid("open-result").click()
    expect(ui.page.locator("#preview-body")).to_contain_text("Fall-ID 00142")
    ui.button("Schliessen").click()
    for team in (MAIN, OUT):
        ui.open()
        for folder in (team, "Allgemein", "Unterlagen"):
            ui.location(folder)
        ui.testid("submit-save").click()
        successful(ui, filename, team + " / Allgemein / Unterlagen")
        ui.button("Schliessen").click()
    return {"source_fid": "00142", "chosen_folder": "142", "verified_teams": [MAIN, OUT]}


def failures(ui):
    completed = []
    for condition, description, remedy in (
        ("offline", "Verbindung", "Verbindung prüfen"),
        ("expired", "Anmeldung", "Verbindung erneuern"),
        ("unknown", "Status|unklar|fest", "Status prüfen"),
        ("revoked", "Schreibrecht|Berechtigung|Recht", None),
        ("conflict", "bereits|vorhanden|existiert", None),
    ):
        ui.start(scenario=condition)
        ui.location(PERSONAL)
        filename = ui.testid("filename").input_value()
        step = ui.testid("submit-save")
        step.click()
        expect(ui.page.locator("#message-text")).to_contain_text(re.compile(description, re.I))
        expect(ui.testid("open-result")).not_to_be_visible()
        if condition == "conflict":
            filename = "anderer-Dateiname.md"
            ui.testid("filename").fill(filename)
        else:
            expect(step).to_be_disabled()
        if remedy:
            ui.button(remedy).click()
        if condition == "revoked":
            ui.cancel()
            completed.append(condition)
            continue
        if condition != "unknown":
            expect(ui.testid("open-result")).not_to_be_visible()
            expect(step).to_be_enabled()
            step.click()
        successful(ui, filename, PERSONAL)
        ui.button("Schliessen").click()
        ui.open()
        ui.location(PERSONAL)
        expect(ui.testid("locations").get_by_text(filename, exact=True)).to_have_count(1)
        ui.cancel()
        completed.append(condition)
    return completed


def center_id(ui, selector):
    return ui.page.evaluate("""selector => {
        const el = document.querySelector(selector);
        const box = el.getBoundingClientRect();
        const node = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2);
        return node ? node.id : "";
    }""", selector)


def short_viewport(ui):
    ui.start()
    ui.location(PERSONAL)
    filename = ui.page.locator("#filename")
    filename.focus()
    filename.scroll_into_view_if_needed()
    assert center_id(ui, "#filename") == "filename", "full"
    size = ui.page.viewport_size
    try:
        for height in (415, 490):
            ui.page.set_viewport_size({"width": 390, "height": height})
            filename.focus()
            filename.scroll_into_view_if_needed()
            assert center_id(ui, "#filename") == "filename", height
            for selector, name in (("#cancel", "cancel"), ("#save", "save")):
                ui.page.locator(selector).scroll_into_view_if_needed()
                assert center_id(ui, selector) == name, (height, name)
    finally:
        ui.page.set_viewport_size(size)


def dirty(ui):
    ui.start(scenario="dirty")
    expect(ui.testid("save-dialog")).to_contain_text(re.compile("ungespeichert|Änderung", re.I))
    expect(ui.testid("submit-save")).to_be_disabled()
    ui.button("Zur Bearbeitung").click()
    expect(ui.page.get_by_role("dialog", name="Dokument bearbeiten")).to_be_visible()


def unknown_open(ui):
    ui.start(scenario="unknown-open")
    ui.location(PERSONAL)
    filename = ui.testid("filename").input_value()
    ui.testid("submit-save").click()
    expect(ui.testid("submit-save")).to_be_disabled()
    ui.button("Status prüfen").click()
    expect(ui.page.locator("#message-text")).to_contain_text(re.compile("weiterhin offen", re.I))
    expect(ui.page.locator("#remedy")).to_be_hidden()
    expect(ui.testid("cancel-save")).to_have_text("Schliessen")
    expect(ui.testid("submit-save")).to_be_disabled()
    expect(ui.testid("open-result")).not_to_be_visible()
    ui.cancel()
    ui.open()
    ui.location(PERSONAL)
    expect(ui.testid("filename")).to_have_value(filename)
    expect(ui.testid("submit-save")).to_be_disabled()
    expect(ui.testid("open-result")).not_to_be_visible()
    no_file(ui, filename)


def revoked_subtree(ui):
    ui.start(scenario="revoked")
    ui.location(PERSONAL)
    ui.testid("submit-save").click()
    expect(ui.page.locator("#message-text")).to_contain_text(re.compile("entzogen", re.I))
    ui.location("Notizen")
    ui.path(PERSONAL, "Notizen")
    expect(ui.testid("submit-save")).to_be_disabled()
    explanation = re.compile("ansehen|nur les|kein Schreibrecht|entzogen|nicht beschreibbar", re.I)
    expect(ui.testid("save-dialog").get_by_text(explanation).first).to_be_visible()
    expect(ui.testid("open-result")).not_to_be_visible()
    ui.cancel()


def conflict_navigation(ui):
    ui.start(scenario="conflict")
    ui.location(PERSONAL)
    field = ui.testid("filename")
    original = field.input_value()
    conflict = re.compile("bereits|vorhanden|existiert", re.I)
    ui.testid("submit-save").click()
    expect(ui.page.locator("#message-text")).to_contain_text(conflict)
    ui.location("Notizen")
    ui.button("Zurück").click()
    ui.path(PERSONAL)
    expect(ui.page.locator("#message-text")).to_contain_text(conflict)
    expect(ui.page.locator("#message-text")).to_be_visible()
    existing = ui.testid("locations").get_by_text(original, exact=True)
    expect(existing).to_be_visible()
    expect(ui.testid("submit-save")).to_be_disabled()
    renamed = "Anderer-Bericht.md"
    field.fill(renamed)
    expect(ui.testid("submit-save")).to_be_enabled()
    ui.testid("submit-save").click()
    successful(ui, renamed, PERSONAL)
    ui.button("Schliessen").click()
    ui.open()
    ui.location(PERSONAL)
    expect(existing).to_have_count(1)
    expect(ui.testid("locations").get_by_text(renamed, exact=True)).to_have_count(1)
    ui.cancel()


def unknown_reopen_existing(ui):
    ui.start(scenario="unknown")
    ui.location(CLINIC)
    filename = ui.testid("filename").input_value()
    ui.testid("submit-save").click()
    expect(ui.testid("submit-save")).to_be_disabled()
    expect(ui.testid("open-result")).not_to_be_visible()
    expect(ui.testid("cancel-save")).to_have_text("Schliessen")
    ui.cancel()
    ui.open()
    ui.location(CLINIC)
    expect(ui.testid("submit-save")).to_be_disabled()
    existing = ui.testid("locations").get_by_text(filename, exact=True)
    expect(existing).to_be_visible()
    expect(existing).to_have_count(1)
    ui.button("Status prüfen").click()
    successful(ui, filename, CLINIC)
    expect(ui.page.locator("#result")).to_have_attribute("data-count", "1")
    ui.button("Schliessen").click()
    ui.open()
    ui.location(CLINIC)
    expect(existing).to_have_count(1)
    ui.cancel()


CASES = [vaults, navigation, readonly, explicit_save, format_and_deep_save,
         fid_and_teams, failures, unknown_open, revoked_subtree, conflict_navigation,
         unknown_reopen_existing, dirty, short_viewport]
