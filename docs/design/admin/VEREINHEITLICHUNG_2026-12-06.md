# Admin-Oberfläche vereinheitlichen — Ist-Aufnahme und Plan (2026-12-06)

**Branch:** `docs/admin-vereinheitlichung-plan`  
**Checkout:** Worktree `admin-vereinheitlichung`  
**Auftrag:** Owner 06.12.2026 — nichts doppelt erfinden, vorhandene Bausteine wiederverwenden. Dieses Dokument ändert keinen Produktcode.  
**Belege:** Code-Lesen und grep; Screenshots `.wp/shots/admin-<id>.png` (1440×900, hell, synthetische Seed aus `tests/clinic/browser/v8_browser_support.py`, Skript `.wp/shot_admin_pages.py`); Inventar `.wp/inventory.json`.

## 1. Kurzfazit

- Register, `ADMIN_NAV_GROUPS` in `admin-shell.js` und Router in `templates/admin.html` nennen **dieselben 22 Seiten** (inkl. `devices`). Vertragsgate `design:admin` (Phase `contract`) ist grün: 22 Quelle = 22 Register.
- Stufe A/B1/B2 hat viele Listen und Formulare bereits auf `AdminListState`, `AdminPageHeader`, `AdminIconAction`, `.cadm-card` und `dialog.clinic-dialog` gezogen. **Restliche Doppelungen** sind vor allem handkopierte Leer-/Nulltreffer-Blöcke mit denselben CSS-Klassen, Inline-Styles in älteren Teilflächen, uneinheitliche Retry-Beschriftungen und fehlende `AdminListState`-Nutzung auf System-/Protokollseiten.
- Keine neue Abstraktion nötig, solange ≥ 2 Stellen denselben Zweck doppelt bauen: Umstellung auf `admin-list.js` / `admin-shell.js` / `primitives.css` (`clinic-dialog`) reicht. Ein neuer Baustein ist in diesem Plan **nicht** vorgesehen.
- Ältere Ist-Dokumente (`IST_ANALYSE_ADMIN.md`) sprechen noch von **21** Zielen ohne `devices`; das Register führt `devices` seit AWP-07. Das ist dokumentarische Drift, kein Routerfehler.

## 2. Seiteninventar: Registry ↔ Shell ↔ Code

| Quelle | Anzahl | IDs |
|---|---|---|
| `ADMIN_REGISTRY.json` → `pages` | 22 | users … audit inkl. devices |
| `admin-shell.js` → `ADMIN_NAV_GROUPS` | 22 | identisch, Delta leer (`.wp/inventory.json`) |
| `templates/admin.html` defs/v8defs/policyDefs + `clinic_system_sections` | 22 | Gate-Inventar, siehe Vertragsausgabe |

**Alias:** `#/aktivitaet` → `#/diktatverlauf` (Register + Code).  
**Zusätzliche Mounts (nicht eigene Produktseiten):** Klinik-Shell `#/verwaltung/<slug>` (10 Views inkl. devices), Team `/group-management` (eigene Ziel-IDs). Team-Migration bleibt ausserhalb dieses Plans (R-02).

**Abweichung Ist-Doku:** `IST_ANALYSE_ADMIN.md` §2 listet 21 Ziele ohne `devices`. Register + Shell + Gate: 22. Plan und künftige Doku-Updates folgen dem Register.

### 2.1 Screenshots

Alle unter `.wp/shots/` (nicht committen), 1440×900, hell, synthetische Admin-Rolle:

| ID | Datei | Route |
|---|---|---|
| users | admin-users.png | `/admin#/benutzer` |
| admin-pools | admin-admin-pools.png | `/admin#/schreibkraefte-pools` |
| authors | admin-authors.png | `/admin#/diktierende` |
| directory | admin-directory.png | `/admin#/verzeichnis` |
| categories | admin-categories.png | `/admin#/kategorien` |
| regex | admin-regex.png | `/admin#/regeln` |
| columns | admin-columns.png | `/admin#/spalten` |
| acceptance | admin-acceptance.png | `/admin#/abnahme` |
| vocabulary | admin-vocabulary.png | `/admin#/wortschatz` |
| commands-templates | admin-commands-templates.png | `/admin#/befehle-vorlagen` |
| recording-templates | admin-recording-templates.png | `/admin#/system/diktatvorlagen` |
| asr-profiles | admin-asr-profiles.png | `/admin#/sprachprofile` |
| jobs | admin-jobs.png | `/admin#/verarbeitung` |
| settings | admin-settings.png | `/admin#/system/einstellungen` |
| models | admin-models.png | `/admin#/system/modelle` |
| preferences | admin-preferences.png | `/admin#/vorgaben` |
| import | admin-import.png | `/admin#/import` |
| devices | admin-devices.png | `/admin#/diktiergeraete` |
| services | admin-services.png | `/admin#/system/andere-dienste` |
| stats | admin-stats.png | `/admin#/system/statistik` |
| activity | admin-activity.png | `/admin#/diktatverlauf` |
| audit | admin-audit.png | `/admin#/system/audit` |

## 3. Seite × Abweichung × Wiederverwendungsziel

Aufwand: **S** ≤ ~0,5 Tag / **M** ~1–2 Tage / **L** > 2 Tage. «Blueprint» laut Register.

| Seite | BP | Ist-Bausteine (kurz) | Abweichung / Doppelung | Ziel-Baustein | Dateien | Aufwand |
|---|---|---|---|---|---|---|
| users | ABP-01 | `AdminPageHeader`, `useAdminFormDialog`, `clinic-dialog`, Symbolzeilen; Leerzustand teils `cadm-empty` | Leer/Nulltreffer ohne `AdminListState` (`accounts-ui.js:615–617`); viele Inline-Styles in `statistics-grants-ui.js:15–57`, `grants-ui.js:345` | `AdminListState`; Layout-Klassen statt `:style` | `compose-users.js`, `accounts-ui.js`, `grants-ui.js`, `statistics-grants-ui.js` | M |
| admin-pools | ABP-01 | `AdminListState`, Form-Dialog, Header | Wenige Inline-Styles (`compose-admin-pools.js:669+`) | bestehende Klassen | `compose-admin-pools.js` | S |
| authors | ABP-01 | `AdminListState`, Form-Dialog | «Aktualisieren» statt einheitlichem Reload-Label (`compose-authors.js:28`) | Text «Erneut laden» wo Retry | `compose-authors.js` | S |
| directory | ABP-04 | eigener Host; `cadm-empty` (`directory-ui.js:387`) | kein `AdminListState`; Touch/Inline-Reste | `AdminListState` für Leer/Fehler | `directory-ui.js` | S |
| categories | ABP-01 | `AdminListState`, Search, Form-Dialog | weitgehend konform | — | `categories-ui.js` | — |
| regex | ABP-05 | `useAdminFormDialog`, `confirmDialog` | Leerzustand handkopiert (`regex-ui.js:530–532`) trotz Import aus `admin-list.js` | `<admin-list-state>` | `regex-ui.js` | S |
| columns | ABP-01 | `AdminListState`, Search, Form-Dialog | konform | — | `columns-ui.js` | — |
| acceptance | ABP-02 | Host in `admin.html`; Leerzustand handkopiert (`admin.html:2508–2510`) | kein Komponenten-Baustein | `AdminListState` | `templates/admin.html` (AcceptanceHost-Template) | S |
| vocabulary | ABP-01 | `AdminListState`, `clinic-dialog` | **nach Merge NS-18b/d** Feinschliff; «Aktualisieren»/`vocabulary-ui.js:25` | einheitliche Retry-Texte | `vocabulary-ui.js`, `compose-vocabulary.js` | S |
| commands-templates | ABP-01 | Compose + Header | Leerzustände in `templates-ui.js:496–504` handkopiert | `AdminListState` | `templates-ui.js` | S |
| recording-templates | ABP-03 | Markdown-Editor, `confirmDialog`, eigener Load-Error | Leer/Fehler ohne `AdminListState` (`admin-recording-templates.js:515–546`); «Neu laden» | `AdminListState`; Text «Erneut laden» | `admin-recording-templates.js` | M |
| asr-profiles | ABP-01 | Compose + Ressourcen | Inline-CSS-Block in `admin.html:2113–2137` für `.clinic-asr-profiles-view` | Token-Klassen in `clinic-admin.css` | `templates/admin.html`, ggf. `clinic-admin.css` | M |
| jobs | ABP-06 | `AdminPageHeader`, `AdminListState` | parallel «Aktualisieren» (`compose-jobs.js:52`) und «Erneut laden» (`:44`) | ein Retry-Label | `compose-jobs.js` | S |
| settings | ABP-02 | Jinja/`pagehead`, Setting-Rows (Stufe A) | grosse Template-Fläche; wenig `admin-list` | nur bei neuen Inline-Styles lint | `templates/admin.html` | — |
| models | ABP-02 | `AdminPageHeader`, Formularabschnitte | «Neu laden» (`admin-task-models.js:115`) | «Erneut laden» | `admin-task-models.js` | S |
| preferences | ABP-02 | CentralPreferences + Preferences; `confirmDialog`; teils `AdminListState`-frei | Inline/`mb-*`-Utilities; **nach Merge NS-16a/b** | cadm-/btn-Klassen; Retry-Text | `preferences-ui.js` | M |
| import | ABP-04 | Header; Routing-Leerzustand handkopiert (`import-source-routing.js:464–466`) | Doppel-Markup | `AdminListState` | `import-source-routing.js`, `compose-import.js` | S |
| devices | ABP-01 | `AdminListState`, `clinic-dialog` | weitgehend konform (Stufe A) | — | `compose-devices*.js` | — |
| services | ABP-04 | OpenCloud + Keycloak | Keycloak: handkopierte `cadm-list-state`-Blöcke (`admin-keycloak.js:398–422`) | `AdminListState` | `admin-keycloak.js` | S |
| stats | ABP-06 | Kennzahl-Karten; Nulltreffer handkopiert (`admin.html:419–421`) | Doppel-Markup | `AdminListState` | `templates/admin.html` | S |
| activity | ABP-06 | `AdminPageHeader`; Leerzustand handkopiert (`compose-activity.js:631–633`); Inline `style=` (`:623–624`) | Doppel + Inline | `AdminListState`; Klassen | `compose-activity.js` | M |
| audit | ABP-06 | Filter + Liste; Leer/Fehler handkopiert (`admin.html:853–855`) | Doppel-Markup | `AdminListState` | `templates/admin.html` | S |

## 4. Duplikate: was bleibt, was umgestellt wird

### D-01 Leer-/Nulltreffer-/Fehlerblock ohne Komponente

**Bleibt:** `AdminListState` in `static/js/clinic/admin-list.js` (Klassen `.cadm-list-state`).  
**Umstellen (handkopiertes Markup mit denselben Klassen):**

| Stelle | Beleg |
|---|---|
| regex Leer | `regex-ui.js:530–532` |
| templates Leer/Nulltreffer | `templates-ui.js:496–504` |
| import-source-routing Leer | `import-source-routing.js:464–466` |
| keycloak Gruppen/Zuordnung | `admin-keycloak.js:398–422` |
| stats Benutzerfilter | `templates/admin.html:419–421` |
| audit leer/fehler | `templates/admin.html:853–855` |
| acceptance leer | `templates/admin.html:2508–2510` |
| activity leer | `compose-activity.js:631–633` |
| accounts Leerzeile | `accounts-ui.js:615–617` (auf `AdminListState` ziehen) |

Seiten, die `AdminListState` bereits korrekt nutzen (Beispiele): `categories-ui.js`, `columns-ui.js`, `vocabulary-ui.js`, `compose-admin-pools.js`, `compose-authors.js`, `compose-devices-model.js`, `compose-jobs.js`.

### D-02 Retry-Beschriftung

**Bleibt:** «Erneut laden» (ADM-Muster, u. a. `accounts-ui.js:65`, `categories-ui.js:309`, `vocabulary-ui.js:551`).  
**Umstellen:** «Neu laden» → «Erneut laden» in `admin-recording-templates.js:518,621`, `admin-task-models.js:115`, `preferences-ui.js:70,652`, `asr-profiles-ui.js:78`.  
«Aktualisieren» als Listen-Refresh nur behalten, wo es bewusst «Daten neu holen ohne Fehlerzustand» meint; bei Ladefehler immer «Erneut laden» (`compose-authors.js:28`, `compose-jobs.js:52`, `compose-import.js:80`, `compose-devices-model.js:200`, `admin.html` Audit/Stats).

### D-03 Dialoge

**Bleibt:** `dialog.clinic-dialog` (`primitives.css`) + `useAdminFormDialog` für Anlage/Bearbeitung; `confirmDialog` aus `static/js/modules/utils/dialogs.js` für Rückfragen.  
**Kein** Browser-`window.confirm` in den geprüften Admin-Quellen (Treffer auf `confirm(` sind Methoden/API-Namen, z. B. `accounts-ui.js:369`).  
Keine zweite Dialog-Optik einführen.

### D-04 Inline-Styles

Schwerpunkte mit Beleg:

- `statistics-grants-ui.js:15–57` — Layout und Buttons per `style=` / `:style`
- `compose-activity.js:623–724` — Abstände und Fehlerflächen per `style=`
- `templates/admin.html:2113–2137` — kompletter ASR-Profil-CSS-Block im Template
- `grants-ui.js:345`, `pools-ui.js:219` — Statusflächen per `:style` (teils Token-Accessor — prüfen, ob Klasse reicht)

**Ziel:** bestehende `cadm-*` / `btn` / `banner` / `hint` / `note`; keine neuen Hex-Farben, kein `bg-[#…]`.

### D-05 CSS-Überlappung

Klassenwurzel-Schnitt `clinic-admin.css` ∩ `primitives.css`: **0**.  
Schnitt `clinic-admin.css` ∩ `clinic-v8.css`: nur `.v8-ui` (1).  
`clinic-dialog` lebt in `primitives.css` (Owner); `clinic-admin.css` und `clinic-v8.css` referenzieren mit. Kein paralleles Dialog-CSS neu bauen.  
`pagehead` kommt in admin und v8 vor — bei Admin-Seiten `AdminPageHeader` / `.cadm` bevorzugen (bereits Shell-Vertrag).

### D-06 API-Helfer

Admin-Seiten nutzen durchgängig den Clinic-`client` / `adminClient` (`request`), nicht ad-hoc `fetch`+CSRF. Keine zweite Fetch-Schicht einführen. Fehlertexte bleiben seitenfachlich; nur die **Zustandsflächen** (error/empty) vereinheitlichen (D-01).

### D-07 Aktionsworte

| Wort | Befund |
|---|---|
| Speichern / Sichern | «Sichern» in Admin-Quellen **0**; «Speichern» dominant — belassen |
| Löschen / Entfernen | fachlich getrennt (Eintrag löschen vs. Mitglied/Filter entfernen) — **keine** Zwangsgleichung |
| Abbrechen / Schliessen | Abbrechen = Vorgang verwerfen; Schliessen = Dialog ohne Speichern — belassen |
| Filter zurücksetzen | bereits weit verbreitet — belassen |

## 5. Umsetzungspakete (dateidisjunkt)

Jedes Paket: ein Ziel, Dateiliste, Akzeptanz, Tests, Screenshots. Keine neuen Module. Reihenfolge: zuerst reine Markup-/Text-Umschwünge, dann Template-Blöcke, dann Dateien fremder laufender Pakete **nach deren Merge**.

### UV-01 — Handkopierte Leerzustände → `AdminListState` (ohne NS-Dateien)

- **Dateien:** `static/js/clinic/regex-ui.js`, `templates-ui.js`, `import-source-routing.js`, `admin-keycloak.js`, `compose-activity.js` (nur Leerblock + offensichtliche `style=`-Abstände im Leer-/Fehlerzweig)
- **Akzeptanz:** betroffene Stellen rendern `<admin-list-state …>`; keine parallelen `.cadm-list-state`-Divs ohne Komponente; bestehende Tests grün
- **Tests:** vorhandene UI-Tests der betroffenen Module; `npm run design:admin`
- **Shots:** regex, commands-templates, import, services, activity @ 1440×900 hell
- **Aufwand:** M

### UV-02 — Template-Leerzustände in `admin.html` (stats, audit, acceptance)

- **Dateien:** `templates/admin.html` (nur die drei Markup-Blöcke + ggf. Import der List-Komponente im jeweiligen Host)
- **Akzeptanz:** stats-Nulltreffer, audit-leer/fehler, acceptance-leer nutzen `AdminListState` bzw. äquivalente Vue-Hülle
- **Tests:** `test_admin_system_navigation.py`, Acceptance-/Audit-UI-Tests soweit vorhanden
- **Shots:** stats, audit, acceptance
- **Aufwand:** S–M

### UV-03 — Retry-Texte und Autoren/Jobs-Labels

- **Dateien:** `admin-task-models.js`, `asr-profiles-ui.js`, `compose-authors.js`, `compose-jobs.js`, `compose-import.js`, `compose-devices-model.js` (nur String-Literale für Retry)
- **Akzeptanz:** Ladefehler-Aktion heisst «Erneut laden»; keine «Neu laden»-Strings in diesen Dateien
- **Tests:** String-Assertions in vorhandenen Tests anpassen falls hart kodiert
- **Shots:** models, authors, jobs (Stichprobe)
- **Aufwand:** S

### UV-04 — Inline-Styles Benutzer-Nebenflächen

- **Dateien:** `statistics-grants-ui.js`, `grants-ui.js` (Layout-`:style` → Klassen), `accounts-ui.js` (Leerzeile → `AdminListState`)
- **Akzeptanz:** design-lint ohne neue Inline-Styles in geänderten Zeilen; Konten-Leer/Nulltreffer über Baustein
- **Tests:** `accounts-ui.test.js`, grants-Tests
- **Shots:** users (Konten + Statistik-Reiter)
- **Aufwand:** M

### UV-05 — ASR-Profil-CSS aus Template nach `clinic-admin.css`

- **Dateien:** `templates/admin.html` (Block `.clinic-asr-profiles-view` entfernen), `static/css/clinic-admin.css` (Token-Klassen ergänzen)
- **Akzeptanz:** gleiche Darstellung ohne `<style>` im Template; keine Hex-Farben
- **Tests:** asr-profiles UI/Visuell falls vorhanden; design-lint
- **Shots:** asr-profiles light/dark Stichprobe
- **Aufwand:** M

### UV-06 — Diktatvorlagen Zustandsflächen

- **Dateien:** `admin-recording-templates.js`
- **Akzeptanz:** Load-Error/Empty über `AdminListState`; Retry «Erneut laden»; Speichergrenzen unverändert (ADM-03)
- **Tests:** `admin-recording-templates.test.js`
- **Shots:** recording-templates
- **Aufwand:** M

### UV-07 — Vorgaben (nach Merge NS-16a/b)

- **Dateien:** `preferences-ui.js` — **nach Merge von NS-16a/b**
- **Akzeptanz:** keine neuen Inline-Utilities; Retry «Erneut laden»; CentralPreferences behält Speichergrenzen
- **Tests:** `preferences-ui.test.js`, `preferences-panel.test.js`
- **Shots:** preferences
- **Aufwand:** M

### UV-08 — Wortschatz Feinschliff (nach Merge NS-18b/d)

- **Dateien:** `vocabulary-ui.js` (und nur wenn nötig `compose-vocabulary.js`) — **nach Merge von NS-18b/d**
- **Akzeptanz:** Retry-Label einheitlich; keine Regression der bereits vorhandenen `AdminListState`-Pfade
- **Tests:** `vocabulary-ui.test.js`, `test_admin_lists_blueprint.py`
- **Shots:** vocabulary
- **Aufwand:** S

### UV-09 — Verzeichnis Leer/Fehler

- **Dateien:** `directory-ui.js`
- **Akzeptanz:** `AdminListState` für empty/error; 48-px-Ziele bleiben
- **Tests:** `directory-ui.test.js`
- **Shots:** directory
- **Aufwand:** S

### Explizit nicht in diesem Plan

| Thema | Grund |
|---|---|
| NS-19g Ausgabeziele / `finish-options-ui.js` | kein Admin-Hauptziel; **nach Merge NS-19g** nur falls Admin-Oberfläche betroffen |
| NS-19p / `batch-import-ui.js` | Mehrfachversand; Admin-Import nur anfassen wenn UV-01 Import-Dateien konfliktfrei |
| Ballast `templates/modals`, `static/js/modules/composables` | Ballast-Bereinigung besitzt die Dateien bis Merge; Admin-Vereinheitlichung startet dort nicht |
| Team-Seite `/group-management` | eigener Auftrag (R-02) |
| Neue gemeinsame Abstraktion | nicht nötig; D-01–D-04 reichen |

## 6. Abhängigkeiten laufender Pakete

| Laufendes Paket | Dateien (bis Merge) | Betroffene UV |
|---|---|---|
| NS-16a/b zentrale Vorgaben | `preferences-ui.js` (u. a.) | UV-07 nach Merge |
| NS-18b/d Wortlisten | `vocabulary-ui.js` | UV-08 nach Merge |
| NS-19g Ausgabeziele | `finish-options-ui.js`, output-destination-UI | kein UV; beobachten |
| NS-19p Mehrfachversand | `batch-import-ui.js` | Import-UI nur UV-01 `import-source-routing.js` / `compose-import.js` wenn konfliktfrei |
| Ballast-Bereinigung | `templates/modals/*`, `static/js/modules/composables/*` | keine parallelen Edits |

`admin-shell.js` / `admin-list.js` / `primitives.css` (Dialog) sind die stabilen Ziele; Änderungen daran nur bei nachgewiesenem Vertragsbedarf und nicht parallel zu Shell-Paketen.

## 7. Owner-Fragen

Nur wo eine Entscheidung nötig ist:

1. **O-UV-01 Retry-Wort «Aktualisieren»:** Soll jede Admin-Liste bei manuellem Refresh ebenfalls «Erneut laden» heissen, oder bleibt «Aktualisieren» für den Erfolgsfall-Refresh erlaubt?  
   *Empfehlung:* «Erneut laden» nur im Fehler-/Denied-Zweig; «Aktualisieren» darf als ruhiger Refresh bleiben, wenn Tests/Shot das so zeigen.

2. **O-UV-02 IST-Doku 21 vs. 22:** `IST_ANALYSE_ADMIN.md` auf 22 Seiten inkl. `devices` nachziehen in einem Docs-Mikro-Paket?  
   *Empfehlung:* ja, separat, kein Produktcode.

Keine Owner-Frage zu Dialogstandard, Blueprint-IDs oder Team-Mount — bereits entschieden bzw. ausser Scope.

## 8. Gates (dieses Plan-Paket)

```
rtk venv/bin/python scripts/design/admin/verify_admin_blueprints.py \
  --registry docs/design/admin/ADMIN_REGISTRY.json --source-root . --phase contract
→ outcome: passed; sourcePages=22; registeredPages=22; errors=[]

rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec
→ status: passed; passed_check_count: 2450; errors=[]
```

Phase `implementation` des Blueprint-Gates bleibt erwartungsgemäss offen (viele `not_run`) — kein Gegenstand dieses Docs-Pakets.

## 9. Quellen

- `docs/design/admin/ADMIN_REGISTRY.json`, `ADMIN_PAGE_CONTENT.json`, `ADMIN_BLUEPRINTS.md`, `IST_ANALYSE_ADMIN.md`, `IST_ABGLEICH.md`, `WPS_ADMIN.md`
- Bausteine: `static/js/clinic/admin-shell.js`, `admin-list.js`, `static/css/clinic-admin.css`, `static/css/primitives.css`
- Schwesterprojekt: `../flask-tabler-starter` — Muster bereits in ADMIN_BLUEPRINTS §7 übernommen; keine Tabler-CSS-Kopie
- Harness: `tests/clinic/browser/v8_browser_support.py`, Skript `.wp/shot_admin_pages.py`
- Inventarscan: `.wp/inventory_admin_dupes.py` → `.wp/inventory.json`

## 10. Review Orchestrator (06.12.2026) — Ergänzungen aus den Screenshots und Schnitt der Umsetzung

### Zusätzliche Befunde (Bilder .wp/shots, Regeln ADMIN_BLUEPRINTS.md)

| ID | Befund | Regel | Paket |
|---|---|---|---|
| V-B | «Aktualisieren» im Seitenkopf mal mit Symbol (Systemeinstellungen, Diktiergeräte, Statistik, Befehle), mal ohne (Diktierende, Import, Systemprotokoll) | ein Baustein, eine Darstellung; Monitor: «Aktualisieren» sekundär | alle UV je eigene Dateien |
| V-C | Speichertexte uneinheitlich: «Einstellung übernehmen» (Andere Dienste), «Profilvorgabe übernehmen» (Sprachprofile) neben «Modellwahl speichern» | ADMIN_BLUEPRINTS Z. 86: «Änderungen speichern» bzw. etablierter spezifischer Speichertext; «Wert festlegen und sperren» bleibt (andere Bedeutung) | UV-03 |
| V-D | Diktatvorlagen: Aufnahmearten und Dokument/Zusammenfassung als Kasten-Reiter | ADMIN_BLUEPRINTS Z. 138: flache Textreiter | UV-06 |
| V-E | Systemprotokoll: Hinweis-Box mit «Schliessen» als reiner Text | Owner Q-BUTTONS: jede Aktion ein Knopf | UV-02 |
| V-F | Diktatverlauf ohne Recht zeigt «Die Statistik ist für dieses Konto nicht freigegeben» | Text passt nicht zur Seite | UV-01 |

### Entscheide zu den Owner-Fragen (Empfehlung übernommen, reversibel)
- O-UV-01: «Erneut laden» nur im Fehler-/Kein-Zugriff-Zweig über AdminListState; «Aktualisieren» bleibt als ruhiger Refresh im Seitenkopf, überall gleich dargestellt (Symbol + Text, sekundär).
- O-UV-02: IST_ANALYSE_ADMIN.md auf 22 Seiten nachziehen — eigenes Docs-Mikropaket später.

### Schnitt der Umsetzung (dateidisjunkt)
- **UV-A** = UV-01 ohne import-source-routing.js (gehört NS-19q bis Merge) + V-F: regex-ui.js, templates-ui.js, admin-keycloak.js, compose-activity.js
- **UV-B** = UV-02 + UV-05 + V-E + Kopf-Aktionen Audit/Statistik: templates/admin.html, static/css/clinic-admin.css
- **UV-C** = UV-03 + V-C: admin-task-models.js, asr-profiles-ui.js, compose-authors.js, compose-jobs.js, compose-import.js, compose-devices-model.js, admin-other-services.js
- **UV-D** = UV-04 + UV-09: statistics-grants-ui.js, grants-ui.js, accounts-ui.js, directory-ui.js
- **UV-E** = UV-06 + V-D: admin-recording-templates.js
- Später (nach Merge der Besitzer): UV-07 preferences-ui.js (NS-16a/b), UV-08 vocabulary-ui.js, import-source-routing.js-Leerzustand (NS-19q), Docs O-UV-02.
