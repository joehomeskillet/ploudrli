# CC-06 Runde 2 – Unabhängiger Design-Review (gerenderter Stand `fork/dev`)

**Datum:** 4. Dezember 2026  
**Geprüfter Stand:** Commit `a44401a91` (`fork/dev`, Staging `83c11132c` + Batch-6-Fixes) im Worktree `/nvmetank1/projects/speakr/.claude/worktrees/cc06-review-r2`  
**Prüfgrundlage:** `docs/design/DESIGN_MANIFEST.md` (Manifest 1.1, DM-01…DM-22), `docs/design/DESIGN_KORREKTUR.md` (B1 Ziel, B2 verworfen), `docs/design/references/B1_Ziel_Flach.webp`, `docs/design/references/B2_Verworfen_Kastenheader.webp`  
**Prüfart:** Gerenderte Sichtprüfung (Chromium via Playwright, synthetische Seed-Daten) + DOM-/Stilmessung. Keine Produktänderungen; keine realen iPhone-Abnahmen (M-Prüfungen bleiben offen).

---

## 1. Geprüfte Bilder

### 1.1 Desktop & Login (`scripts/design/design_audit.py --views=all` → `scripts/design/out/audit/`, 18/18 `PASSED`)

- `login_desktop-1440_light.png`, `login_desktop-1440_dark.png`, `login_phone-390_light.png`, `login_phone-390_dark.png`
- `aufnahmen_desktop-1440_light.png`, `aufnahmen_desktop-1440_dark.png`
- `aufnahmen-nulltreffer_desktop-1440_light.png`, `aufnahmen-nulltreffer_desktop-1440_dark.png`
- `aufnahmen-fehler_desktop-1440_light.png`, `aufnahmen-fehler_desktop-1440_dark.png`
- `arbeitsliste_desktop-1440_light.png`, `arbeitsliste_desktop-1440_dark.png`
- `arbeitsliste-tabelle_desktop-1440_light.png`, `arbeitsliste-tabelle_desktop-1440_dark.png`
- `diktat-detail_desktop-1440_light.png`, `diktat-detail_desktop-1440_dark.png`
- `diktat-verarbeitung_desktop-1440_light.png`, `diktat-verarbeitung_desktop-1440_dark.png`

### 1.2 Mobil `390×844` (`.wp/shots/`, ungetrackt; über `tests/clinic/browser/test_mobile_recorder_only.py::test_pause_leave_resume_and_send` plus `#/neu` pausiert)

- `home-empty-390x844-light.png`, `home-empty-390x844-dark.png`
- `home-paused-390x844-light.png`, `home-paused-390x844-dark.png`
- `recorder-ready-390x844-light.png`, `recorder-ready-390x844-dark.png`
- `recorder-paused-390x844-light.png`, `recorder-paused-390x844-dark.png`
- `recorder-active-390x844-light.png`, `recorder-active-390x844-dark.png`
- `recorder-sent-390x844-light.png`, `recorder-sent-390x844-dark.png`

---

## 2. Befunde (höchstens 5, nach Schwere sortiert)

### Befund 1 — BLOCKER: Zwei dominante Bordeaux-/Rosé-Aktionen gleichzeitig in der Diktatansicht

- **Ansicht:** `diktat-detail` (und Header in `diktat-verarbeitung`)
- **Bild:** `scripts/design/out/audit/diktat-detail_desktop-1440_light.png`, `diktat-detail_desktop-1440_dark.png`, `diktat-verarbeitung_desktop-1440_light.png`, `diktat-verarbeitung_desktop-1440_dark.png`
- **DM-Regel:** **DM-06** («Pro Ansicht ist höchstens eine operative Aktion im Markenakzent visuell dominant: Bordeaux im hellen Modus, die bereits vorhandene Rosévariante im dunklen Modus. … SOLL: In der Liste ist ‹Neue Aufnahme› primär. In der Detailansicht ist ‹Dokument bearbeiten› beziehungsweise während der Bearbeitung ‹Änderungen speichern› primär; ‹Neue Aufnahme› im Header ist dort sekundär.»)
- **Was abweicht:** In `diktat-detail_desktop-1440_light.png` stehen gleichzeitig zwei ausgefüllte `--brand-accent`-Buttons (`rgb(122, 28, 62)` hell bzw. `#D18BA3` dunkel) in derselben Ansicht: oben rechts im Header `+ Neue Aufnahme` (`a.top-action[data-testid="nav-clinic-new"]`) und im Bereich `Word-Dokument «Bericht»` der Knopf `Ausfüllen` (`button.button.primary[data-testid="document-fill"]`). `templates/components/header-controls.html:21` blendet `.top-action` nur für `clinic-recordings` und `clinic-recording` aus, nicht für Diktatansichten, und `.v8-ui .top-action` setzt immer die volle Markenakzent-Füllung.
- **Konkreter Änderungsvorschlag:** In `templates/components/header-controls.html:21` dem Link `a[data-testid="nav-clinic-new"]` auf Diktatansichten (z. B. wenn `['clinic-detail', 'clinic-correction', 'clinic-review', 'clinic-output', 'clinic-jobs', 'clinic-history'].includes(currentView)` oder `request.endpoint == 'clinic_case.view'`) eine sekundäre Klasse `.top-action--secondary` geben und diese in `static/css/clinic-v8.css` (nach Zeile 548 / 951) mit `background: var(--surface); color: var(--v8-text); border-color: var(--v8-input-line);` definieren, sodass in der Diktatansicht nur die Detail-Hauptaktion (`Dokument bearbeiten` / `Ausfüllen` / `Mit KI ausfüllen` / `Speichern`) den Markenakzent trägt.

### Befund 2 — MAJOR: Konto im mobilen Recorder-Header als abgerundeter Rechteckkasten statt flach ohne Box

- **Ansicht:** Mobiler Header (`clinic-recorder-header`) auf `/` und `#/neu` (`390×844`, Light & Dark)
- **Bild:** `.wp/shots/home-empty-390x844-light.png`, `home-empty-390x844-dark.png`, `home-paused-390x844-light.png`, `home-paused-390x844-dark.png`, `recorder-ready-390x844-light.png`, `recorder-ready-390x844-dark.png`, `recorder-paused-390x844-light.png`, `recorder-paused-390x844-dark.png`, `recorder-active-390x844-light.png`, `recorder-active-390x844-dark.png`, `recorder-sent-390x844-light.png`, `recorder-sent-390x844-dark.png`
- **DM-Regel:** **DM-06** («Das Konto ist über Avatar und zugängliche Bezeichnung erkennbar und erhält keinen zusätzlichen Rechteckkasten.») und **`docs/design/DESIGN_KORREKTUR.md`** («Konto: Erkennbarer Avatar mit Kontozugang, ohne äusseren Rechteckkasten.»)
- **Was abweicht:** Während der Desktop-Header (`clinic-header.html`) das Konto über `button.topavatar` als runde Avatar-Fläche (`border: 0; border-radius: 50%`) darstellt, nutzt der mobile Recorder-Header in `templates/index.html:144-147` (`header[data-testid="clinic-recorder-header"]`) weiterhin `<details class="v6-admin"><summary class="!min-h-12 !min-w-12" aria-label="Benutzermenü">`. Durch `.v8-ui .v6-admin summary` (`static/css/clinic-v8.css:899`) wird der Kontozugang als 48×48-px-Rechteckkasten mit 1-px-Rahmen (`rgb(213, 221, 218)` hell / `rgb(52, 75, 79)` dunkel), Hintergrundfüllung (`rgb(237, 240, 237)` hell / `rgb(32, 54, 58)` dunkel) und `border-radius: 8px` gerendert.
- **Konkreter Änderungsvorschlag:** In `templates/index.html:144-147` und `static/css/clinic-v8.css` (bei `.recorder-header`, ab Zeile 1104) den Kontozugang `.v8-ui .recorder-header .v6-admin summary` analog zu `button.topavatar` rund und ohne äusseren Rechteckkasten gestalten (`border: 0; border-radius: 50%; background: var(--v8-s2); padding: 0; display: grid; place-items: center;`), mit `min-width: var(--ui-touch-min); min-height: var(--ui-touch-min);` und sichtbarem Fokus (`3 px / 3 px`).

### Befund 3 — MAJOR: Verschachtelte gerahmte Karten («Karte in Karte») im Aktionsbereich von `diktat-detail`

- **Ansicht:** `diktat-detail`
- **Bild:** `scripts/design/out/audit/diktat-detail_desktop-1440_dark.png` (unterer Bildrand unter «Statusdetails»; im Light-Mode-DOM ebenfalls ab `y=843 px` vorhanden)
- **DM-Regel:** **DM-07** («Eine Fläche bezeichnet eine sachliche Einheit. Zusätzliche Karten innerhalb einer bereits gerahmten Einheit brauchen einen funktionalen Grund.»)
- **Was abweicht:** In `static/js/clinic/compose-detail.js:708` umschliesst `<section v-if="!c.sentReport()" class="panel v8-hosted" data-testid="actions">` (`1px solid var(--line)`, Radius `12px`) die eingebundene Komponente `parts.Workflow`, deren Wurzel `<section class="clinic-workflow-actions v8-page panel stack">` ebenfalls die Klasse `.panel` mit eigenem `1px`-Rahmen und `12px`-Radius trägt. Am unteren Rand von `diktat-detail_desktop-1440_dark.png` ist sichtbar eine gerahmte Karte («Normal: Nicht zur Bearbeitung geöffnet.») in einer zweiten äusseren gerahmten Karte verschachtelt.
- **Konkreter Änderungsvorschlag:** In `static/js/clinic/compose-detail.js:708` bei `section[data-testid="actions"]` auf das äussere `.panel` verzichten bzw. eine ungerahmte Abschnittsklasse nutzen, oder in `static/css/clinic-v8.css` über `.v8-ui [data-testid="actions"] .clinic-workflow-actions.panel { border: 0; padding: 0; border-radius: 0; background: transparent; }` den inneren Kartenrahmen innerhalb des Aktionsbereichs entfernen.

### Befund 4 — MAJOR: `aufnahmen` zeigt sechs gleich breite Filter ohne «Weitere Filter» und ohne hervorgehobene Suche

- **Ansicht:** `aufnahmen`, `aufnahmen-nulltreffer`, `aufnahmen-fehler`
- **Bild:** `scripts/design/out/audit/aufnahmen_desktop-1440_light.png`, `aufnahmen_desktop-1440_dark.png`, `aufnahmen-nulltreffer_desktop-1440_light.png`
- **DM-Regel:** **DM-11** («MUSS: Suche und die für die Aufgabe häufigen Kriterien sind direkt sichtbar; vorhandene fachliche Filter bleiben erhalten. Weitere Kriterien sind geordnet erreichbar. … SOLL: ‹Suche›, ‹Bearbeitung›, ‹Weitere Filter› und eine zurückhaltende Sortierung bilden den Ausgangspunkt.») sowie Manifest Abschnitt 6 («Die häufigste Suche ist deutlich breiter als der Statusfilter. Zusätzliche Filter werden nach Bedarf geöffnet.»)
- **Was abweicht:** In `aufnahmen_desktop-1440_light.png` und `_dark.png` stehen unter `form#crv-filters` alle sechs Filter (`Suche`, `Status`, `Zeitraum`, `Art`, `Sekretariat`, `Diktiert von`) über `.v8-ui .clinic-list-page .record-filter-grid` (`static/css/clinic-lists.css:280`, `grid-template-columns: repeat(6, minmax(0, 1fr))`) als sechs identisch breite (`219 px` bei 1440 px Viewport) Felder nebeneinander. `Suche` ist nicht breiter gewichtet und die selteneren Kriterien sind nicht in einen geordneten Bereich «Weitere Filter» ausgelagert. (Positiv: Die einzeln entfernbaren aktiven Filter-Chips in `aufnahmen-nulltreffer` sind bereits umgesetzt.)
- **Konkreter Änderungsvorschlag:** In `static/js/clinic/compose-recordings.js:307-343` Suche und häufige Hauptfilter (z. B. `Suche`, `Status` / Bearbeitung) direkt in der ersten Zeile mit breiterem Suchfeld (`static/css/clinic-lists.css:280`, z. B. `grid-template-columns: minmax(0, 2fr) minmax(0, 1fr) auto`) anzeigen und die übrigen Kriterien (`Zeitraum`, `Art`, `Sekretariat`, `Diktiert von`) in einen aufklappbaren Bereich «Weitere Filter» (analog `worklist-filters-ui.js`) verschieben; alle sechs Filter und die aktiven Filter-Chips bleiben funktional erhalten.

### Befund 5 — MINOR: `arbeitsliste-tabelle`: Titel gegen eigene Metadaten versetzt, eingezwängte Spaltenbreiten und linksbündige Dauer

- **Ansicht:** `arbeitsliste-tabelle`
- **Bild:** `scripts/design/out/audit/arbeitsliste-tabelle_desktop-1440_light.png`, `arbeitsliste-tabelle_desktop-1440_dark.png`
- **DM-Regel:** **DM-10** («MUSS: Aufnahmetitel, Zeitpunkt, relevante Zuständigkeit und Arbeitsstand bleiben in einer stabilen Spaltenordnung erkennbar. … SOLL: Titel flexibel breit, Zeiten und Dauer kompakt, Status und Zuständigkeit so breit, dass normale Begriffe lesbar sind. … Dauern rechtsbündig, Zeitwerte mit gleich breiten Ziffern.»)
- **Was abweicht:**
  1. In `arbeitsliste-tabelle_desktop-1440_light.png` beginnt der Titel `Diktat vom 04.12.2026, 15:58` (`button.cl-open-title`, `x=137`) gegenüber der direkt darunter stehenden Kennung `Diktat #…` und der Verarbeitungszeile (`x=129`) um 8 px nach rechts eingerückt, weil `HOSTED_CSS` (`static/js/clinic/compose-worklist.js:100`) `padding: 0 var(--ui-space-2)` auf `.cl-open-title` setzt, die Geschwisterzeilen `.cl-row-reference` und `.cl-processing` aber ohne Innenabstand beginnen.
  2. Die 14 Spalten der Tabelle teilen sich `1376 px` mit schmalen Prozentwerten aus `static/css/clinic-v8.css:871-879` (`dictatorcol: 15%` rendert `75 px`, `datecol: 12%` rendert `103 px`, `titlecol: 24%` rendert `260 px`). Dadurch bricht `author-v860` mitten im Namen um (`author-\nv860`), das Datum bricht um (`04.12.2026,\n15:58`), und `.cl-row-actions` (`Vorschau`, `Kennung`) rutscht unter `.titlecell`, sodass eine einzelne Zeile `191 px` hoch wird.
  3. Die Spalte `Dauer` (`00:04`) ist linksbündig statt rechtsbündig (`text-align: end` mit `tabular-nums`, im Gegensatz zur Listen-/Zeitleistenansicht `clinic-lists.css:235`).
- **Konkreter Änderungsvorschlag:** In `static/js/clinic/compose-worklist.js` (`HOSTED_CSS` Z. 100 und Zellen-Markup Z. 1456-1482) `.cl-open-title` ohne linken Versatz (`padding-inline: 0` oder konsistenten `padding-inline`-Versatz auf `.titletext`, mit `-margin-inline` nur für Hover-Fläche) ausrichten, der `Dauer`-Spalte (`td[data-label="Dauer"]` / `th.timecol`) `text-align: end; font-variant-numeric: tabular-nums;` geben und in `static/css/clinic-v8.css:871-879` bzw. `compose-worklist.js` `min-width` / Spaltengewichtung so anpassen, dass `Diktiert von` und `Erstellt` nicht bei kurzem Inhalt umbrechen und die Titelspalte flexibel Priorität erhält.

---

## 3. Verifizierte Positivpunkte gegen `B1_Ziel_Flach.webp` und Manifest 1.1

- **Flacher Desktop-Header (`clinic-header.html`, `aufnahmen`, `arbeitsliste`, `diktat-detail`):** Logo freistehend ohne Rahmen/Kachel, Hauptreiter `Aufnahmen`/`Arbeitsliste` und Diktat-Reiter flach mit Bordeaux-/Rosé-Unterlinie am aktiven Reiter, Desktop-Konto als runder Avatar (`44×44 px`) ohne äusseren Rechteckkasten (entspricht B1 und `DESIGN_KORREKTUR.md`).
- **Listen (`aufnahmen`, `arbeitsliste` Zeitleiste):** `80 px` Zeilenhöhe, `16 px` Aufnahmetitel als flache Datensatznavigation, `14 px` Metadaten und Status, rechtsbündige Dauer mit gleich breiten Ziffern, einzeln entfernbare aktive Filter-Chips (`aufnahmen-nulltreffer`), konsistente Hell-/Dunkel-Darstellung.
- **Login & Mobile `#/neu` Ablauf:** Kein horizontaler Überlauf (`pageOverflow: false`), klare Hierarchie und ≥ 48-px-Ziele in `recorder-ready`, `recorder-paused`, `recorder-active`, `recorder-sent`.
- **Hinweis zur Audit-Aufnahme:** In `diktat-detail_desktop-1440_dark.png` wurden Audio-, Zusammenfassungs- und Dokumentbereich noch während des asynchronen Ladens fotografiert (die vollständige Prüfung des Inhalts erfolgte zusätzlich im stabilen Light-Render und im DOM). In `arbeitsliste-tabelle` wurden die in `audit.config.json:384` ausgeschlossenen `thead th`-Zellen direkt im DOM geprüft: Sie rendern mit `14 px` und Gewicht `600` (DM-04/DM-05 eingehalten).
