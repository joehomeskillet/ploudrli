# CC-07 – Abschlussbericht Design-Auftrag

**Stand:** 4. Dezember 2026, nachgeführt auf `f943a2a85` (`fork/dev`, Integration Batch 8) · **Manifest:** 1.1 («flach») · **Status:** Nachführung. Keine Produktiv- oder Release-Freigabe.

Quellen sind Commits, `docs/design/`, `scripts/design/`, `clinic-spec/` und die Arbeitsberichte in den lokalen Worktrees (`.wp/`, nicht eingecheckt). Zahlen aus früheren Läufen gelten für den dort genannten Stand. Was auf einem anderen Branch liegt und noch nicht in `fork/dev` ist, steht ausdrücklich als solches.

## 1. Ergebnis je Auftrag

| Auftrag | Ergebnis | Commits |
|---|---|---|
| CC-01 Inventar | Komponenten-Inventar, Designschuld DD-01 bis DD-24, Paketschnitt, Referenzbilder. Reine Quellcode-Lektüre, nichts gerendert. | `b806df832` docs(design): integrate design manifest 1.1, governance, inventory and design gates (CC-01, CC-02, CC-04); `22f566aa7` docs(design): resolve contract and gate review findings |
| CC-02 Designvertrag | Manifest 1.1, Governance, Checkliste, Designkorrektur; Agenteneinstiege verweisen auf `docs/design/`. | `b806df832`, `22f566aa7` |
| CC-03 Tokens und Komponenten | Token-Ergänzungen (CC-03a); flache Reiter, freistehendes Logo, flaches Konto, Verwaltungs-Reiter (CC-03b bis d). | `95662dedc` feat(design): Overlay-Tokens fuer Geometrie und Typografie (CC-03a); `1cf68a3ee` feat(design): flat components and seven desktop states (CC-03b..d, CC-05a..f) |
| CC-04 Gates | `design:tokens`, `design:lint`, `test:design`, gerenderter Audit mit Gegenbeispielen. | `b806df832`, `22f566aa7` |
| CC-05 Desktop-Ansichten | Flache Zeilentitel, eine Hauptaktion je Kontext, Schriftboden 14 px, Fokusring 3 px; leere Rubriken zeigen «In der Quelle nicht genannt». | `1cf68a3ee` |
| CC-06 Review und Polish | Runde 1 erledigt: Review durch agy am Code-Diff mit 3 Befunden (Diktatleiste, Checkbox-Spalte, Filtereditor), dazu Polish und Korrekturen. Runde 2: Bericht und Fixes auf `dev`. Runde 3: Bericht und Fixes liegen vor, aber noch nicht auf `dev` (Abschnitt 5). | Runde 1: `cd8279d9f`, `a05c0d99d`, `98d80bb02`. Runde 2: `9d7d45505`, `7f1d1a266`. Runde 3: `9b402906c`, `1e2fdc8ef`, `0237f3457` (nur Integration Batch 9) |
| Integration Batch 6 | Design-Branch zusammengeführt, Handy-Rekorder bei grosser Schrift scrollbar. | `3c522c801` Merge branch 'feat/design-manifest-v1' into integrate/batch-20261204f; `9d247b605` fix(clinic): Handy-Rekorder bei grosser Schrift scrollbar halten |
| Integration Batch 8 | Token-Pakete und der CSS-Abbau sind auf `dev` (`f943a2a85`). | `48aeb021a` integrate: refresh the clinic-spec build manifest for batch 8; `1644022a5`, `100908174`, `54b9f93cb`, `f943a2a85` (Abschnitt 4) |

## 2. Prüfungen mit tatsächlichem Ergebnis

### 2.1 Während der Umsetzung

| Zeitpunkt | Prüfung | Ergebnis |
|---|---|---|
| CC-04 Einführung | Design-Audit | 18 von 18 ausgeführt: 4 bestanden (Anmeldung), 14 an vorhandener Designschuld gescheitert |
| CC-06 Polish | `design_audit.py --views=all` | 18/18 bestanden |
| CC-06 Polish | `pytest tests/design/test_design_audit.py` | 56 bestanden |
| CC-06 Polish | `design:lint --base=fork/dev` (alte Basis) | rot, 211 Befunde |
| CC-06 Korrekturen (`a05c0d99d`) | neuer Browsertest `test_design_revfix_layout.py` | vorher 4 rot, 2 grün; danach 6 bestanden |
| CC-06 Browserlauf (`98d80bb02`) | `pytest tests/clinic/browser -n 4` | 657 bestanden, 24 übersprungen; die 24 bedingten Sichttests separat bestanden |
| CC-06 Browserlauf | `pytest tests/ -n 4 -k "not browser"` | 12730 bestanden, 100 übersprungen, 7 erwartete Fehler |
| CC-06 Browserlauf | `npm test` / `test:design` / Audit | 3275 / 33 bestanden, Audit 18/18 |
| CC-06 Browserlauf | OCR-Review | nicht abgeschlossen (HTTP 503) |
| Batch 6 (`9d247b605`) | `npm test` / `test:design` / `design:tokens` | 3288 / 33 bestanden, 0 Verstösse |
| Batch 6 | Design-Audit | 18/18 bestanden |
| Batch 6 | Pytest der berührten Testdateien / Paketvalidator | 109 bestanden / passed, 2197 Prüfungen |
| Batch 6 | `design:lint --base=fork/dev` (`9757885eb`) | rot, 253 Befunde auf dem gesamten Integrationsdiff |

### 2.2 Für den Entwurf ausgeführt (Basis `48448559e`)

Diese Läufe gehören zum Entwurf und wurden für diese Nachführung nicht wiederholt.

| Befehl | Ergebnis |
|---|---|
| `npm test` | Exit 0, 224 Dateien, 3300 Tests bestanden |
| `npm run test:design` | Exit 0, 2 Dateien, 33 Tests bestanden |
| `npm run design:tokens` | passed, 16 Dateien, 66 Tokens, 0 Verstösse, 9 Verbesserungen gegenüber der Basis |
| `npm run design:lint -- --base=fork/dev` (`a44401a91`) | passed, 11 Dateien, 499 neue Zeilen, 0 Befunde |
| `design_audit.py --views=all` | passed, 20/20 (neu dabei: `diktat-pruefen` hell und dunkel) |
| `Verify-SuedhangPackage.py --root clinic-spec` | passed, 2310 Prüfungen, 0 Fehler; keine Produkttests |

Nicht ausgeführt: volle Pytest-Suite, serielle Klinik-Suite, Release-Runner, Staging-Abnahme.

Batch 7: Gate 3 meldete laut Korrekturauftrag `6 failed, 13564 passed`. Auf `integrate/batch-20261204g` liegt danach `920df0d54` (Arbeitsliste und Freigabe-Regeln). Dieser Commit ist inzwischen in `fork/dev`; ein grünes Gate dazu ist hier nicht belegt.

## 3. Freigaben und Entscheide

### 3.1 Owner, 4. Dezember 2026

| Entscheid | Umsetzung / Beleg |
|---|---|
| Flache Richtung der ersten Polish-Runde | `DESIGN_KORREKTUR.md`, Manifest 1.1 |
| B1 ist das Ziel, B2 ist verworfen | `docs/design/references/B1_Ziel_Flach.webp`, `B2_Verworfen_Kastenheader.webp` |
| DD-17: kein eigener Zustand «kurze Quelle» | Commit-Text `1cf68a3ee`; leere Rubriken «In der Quelle nicht genannt» |
| «Prüfen und Freigeben» als nummerierte Schritte | `97ccde538` fix(clinic): Prüfen und Freigeben in nummerierte Schritte gliedern |
| Formatknöpfe im Dokumenteditor | `8e4b237da` fix(clinic): Formatknöpfe über dem Dokumentfeld |
| Filter-Beschriftungen sagen, was sie zeigen | `c69387bf7` fix(clinic): rename worklist status filter labels to match filtered buckets |
| Wortschatz-Hinweis statt Fenster | `2b0d240a1` feat(clinic): Wortvorschläge als Hinweis statt Fenster nach dem Beenden |
| OpenCloud-Speichern vor der Freigabe erlaubt, mit Hinweis | `06abc88df` fix(clinic): OpenCloud-Speichern vor der Freigabe nur kennzeichnen |
| «Nicht künstlich einsperren»: informieren statt sperren | Grundsatz im Auftrag zum OpenCloud-Paket; fachlich verlangte Bindungen und Rechte bleiben |
| Dialogstandard OpenCloud | Auftrag auf `feat/dialog-standard-opencloud`; der Branch hat noch keinen eigenen Commit über `f943a2a85` hinaus |

Die UX-Entscheide stützen sich auf den Persona-Lauf `clinic-spec/evidence/persona/2026-12-04-b6/`. Er ist ein Ersatzlauf mit Claude, kein Test mit echten Personen. Aus demselben Lauf: `b45d1eade` fix(clinic): Rückfrage vor neuem Einmalcode, Zeilenknopf «Neues Passwort». Weitere Korrekturen danach: `58a8cd03e` (Statusspalte), `b141ef721` (Handy-Konto rund), `183c8b274` (Kontozeilen-Knöpfe).

### 3.2 Orchestrator-Freigabe V1 (Tests zum Kastenlook)

Der Owner hat den Kastenlook verworfen. Unter V1 wurden in `1cf68a3ee` folgende Tests umgestellt. Laut Commit bleiben die Prüfungen zu 44/48 px und Fokus erhalten.

| Testdatei | Anlass | In `DESIGN_DEBT.md` als V1 vorgemerkt |
|---|---|---|
| `tests/clinic/ui/button-rule-v8.test.js` | Diktat-Reiter ohne Kasten | ja |
| `tests/clinic/ui/primitives-buttons.test.js` | flache Reiter | ja |
| `tests/clinic/browser/test_primitives_button_rules.py` | flache Reiter | ja |
| `tests/clinic/browser/test_v8_header_menus.py` | freistehendes Logo | ja |
| `tests/clinic/ui/list-views-visual.test.js` | flache Zeilentitel | ja |
| `tests/clinic/ui/tooltip.test.js` | Fokus 2 px zu 3-px-Token | nein |
| `tests/clinic/ui/dictation-document-tab.test.js` | «Dokument bearbeiten» primär, Word sekundär | nein |
| `static/js/clinic/dictation-summary-ui.test.js` | Wortlaut leerer Rubriken | nein |
| `tests/clinic/ui/worklist-filters-ui.test.js` | Kastenstil entfernt | nein |

Spätere Anpassungen an Browser- und Specificity-Tests in `98d80bb02` (Beschriftung «Diktatdetails», «Dokument bearbeiten», Schriftgrösse 14 px, Gewicht 600) sind nicht Teil dieser Liste.

## 4. Designschuld

### 4.1 Zähler auf `fork/dev` (`scripts/design/token-baseline.json`, `f943a2a85`)

Gezählt werden Zeilen je Datei und Regel. Die Zahlen dürfen nur sinken. Die Summe der Datei ist 1750, gerechnet aus den fünf Rohwertarten je Datei. Der Entwurf nannte die Obergrenze 3201 bei Einführung von CC-04. `1644022a5` schreibt die Basis nach Batch 8 neu und nennt im Betreff 1811; die Datei auf `dev` liegt danach tiefer, weil `54b9f93cb` und `f943a2a85` die Zeile für `clinic-v8.css` nochmals gesenkt beziehungsweise um 1 Abstand erhöht haben.

| Datei (`static/css/`) | Hex | Farbfunktion | Radius | Abstand | Schrift | Summe |
|---|---:|---:|---:|---:|---:|---:|
| `styles.css` | 326 | 78 | 52 | 157 | 58 | 671 |
| `clinic-v8.css` | 0 | 5 | 4 | 170 | 31 | 210 |
| `themes/workspace.css` | 71 | 37 | 4 | 42 | 10 | 164 |
| `themes/focus.css` | 49 | 7 | 16 | 52 | 23 | 147 |
| `themes/classic.css` | 52 | 24 | 11 | 28 | 22 | 137 |
| `themes/cards.css` | 40 | 32 | 4 | 33 | 3 | 112 |
| `primitives.css` | 4 | 27 | 3 | 19 | 23 | 76 |
| `themes/desk.css` | 31 | 5 | 4 | 12 | 21 | 73 |
| `phone.css` | 0 | 11 | 1 | 44 | 13 | 69 |
| `queue.css` | 0 | 3 | 5 | 20 | 15 | 43 |
| `clinic-login.css` | 0 | 2 | 0 | 10 | 2 | 14 |
| `clinic-errors.css` | 0 | 4 | 0 | 2 | 5 | 11 |
| `loading.css` | 6 | 2 | 0 | 2 | 0 | 10 |
| `clinic-lists.css` | 0 | 1 | 1 | 4 | 1 | 7 |
| `clinic-admin.css` | 0 | 1 | 0 | 4 | 1 | 6 |
| **Total** | **579** | **239** | **105** | **599** | **228** | **1750** |

CSS, das als Zeichenkette in JS-Modulen steht, erfasst der Token-Check nicht.

### 4.2 Abbau seit dem Entwurf

| Beleg | Stand |
|---|---|
| `100908174` fix(clinic): entferne ungenutzte Speakr-CSS-Regeln | 3881 Zeilen gelöscht, 268 hinzugefügt, in `styles.css`, den fünf Theme-Dateien und `queue.css` |
| `1644022a5`, `54b9f93cb`, `4bcb7c283`, `5ec766ce7`, `5dcd14067`, `72833b17a` | Rohwerte auf Tokens; alle sechs Commits sind in `fork/dev` |
| `54b9f93cb` fix(clinic): Design-Lint für Batch 8 bereinigen | Commit auf `dev`; der letzte ausgeführte Lint mit 0 Befunden im Bericht ist der Lauf gegen `a44401a91` (Abschnitt 2.2). Ein neuer Lauf für `f943a2a85` fehlt hier |
| Token-Pakete aus dem Entwurf | nicht mehr «in Arbeit»: ihre Commits liegen auf `dev` |

## 5. CC-06 Runde 2 und Runde 3

### 5.1 Runde 2

Bericht: `clinic-spec/evidence/design/cc06-round2.md`, Commit `9d7d45505`, auf `dev`. Geprüft wurde der gerenderte Stand `a44401a91`. Fünf Befunde: 1 Blocker (zwei dominante Bordeaux-/Rosé-Aktionen in der Diktatansicht), 3 Major (Konto im mobilen Recorder als Rechteckkasten, Karte in Karte, sechs gleich breite Filter), 1 Minor (Arbeitslistentabelle).

Fixes: `7f1d1a266` fix(clinic): Befunde 1, 3, 4 und 5 aus CC-06 Runde 2 beheben, Branch `fix/cc06-round2`, auf `dev`. Befund 2 (rundes Handy-Konto) war schon in `b141ef721` behoben. Die Runde-3-Prüfung bestätigt die Wirkung (Abschnitt 5.2).

### 5.2 Runde 3

Bericht: `clinic-spec/evidence/design/cc06-round3.md` auf Branch `docs/cc06-review-r3`, Commit `9b402906c`. Geprüft wurde `f943a2a85`. **Designurteil FAIL.** Fünf neue Befunde, darunter ein Blocker. Von den fünf Befunden aus Runde 2 sind vier behoben und einer teilweise behoben. Mit Runde 3 endet der vereinbarte Reviewzyklus; die Designabnahme bleibt offen. Die Datei ist nicht auf `dev`.

Neue Befunde:

| Nr. | Schwere | Befund |
|---|---|---|
| 1 | Blocker | Aktive Sammelausgabe im Dunkelmodus kaum lesbar: weisse Schrift auf fast weisser Füllung, gemessen 1,08:1 (DM-18) |
| 2 | Major | Versandhinweis läuft bei 200 % Schrift über die Aufnahmekarte (DM-17) |
| 3 | Major | Benutzerverwaltung hebt «Neue Aufnahme» statt der Kontoaktion hervor (DM-06, DM-08) |
| 4 | Major | «Aufnahme starten» kündigt den Start schon in der Vorbereitung an (DM-14) |
| 5 | Minor | Der Arbeitsstand «Zu schreiben» wechselt die Farbe zwischen den Ansichten (DM-08) |

Runde 2 aus Sicht dieses Berichts: Befunde 1 bis 4 behoben, Befund 5 teilweise (Titel und Kennung bündig, Dauer rechtsbündig, «Diktiert von» und «Erstellt» einzeilig; «Vorschau» und «Kennung» weiter unter dem Titel, Zeile rund 191 px).

Fixes, noch nicht auf `dev`:

| Branch | Commit | Deckt laut Commit und Test |
|---|---|---|
| `fix/cc06-round3-a` | `1e2fdc8ef` fix(clinic): behebe die Designbefunde aus CC-06 Runde 3 | Befund 3 (Kontoaktion einzig im Markenakzent), Befund 4 («Neue Aufnahme» bis zur Vorbereitung, «Aufnahme starten» erst am Mikrofon), Befund 5 (eine Farbe für «Zu schreiben») und den offenen Rest von Runde 2 Befund 5 (Aktionen neben dem Titel, kurze Zuständigkeit einzeilig, Zeile höchstens 156 px). Der Blocker Kontrast ist in diesem Commit nicht durch einen eigenen Test belegt |
| `fix/cc06-round3-b` | `0237f3457` fix(mobile): keep the dispatch hint inside the purpose cards at 200 % type (CC-06 R3 finding 2) | Befund 2, mit Browsertest gegen den Kartenrand |

Beide Commits sind Vorfahren von `integrate/batch-20261204i` (`ecf32cdc4` im Worktree `integrate-b9`). `fork/dev` ist `f943a2a85`; Batch 9 ist noch nicht nach `dev` integriert.

## 6. Offene Punkte

| Punkt | Stand |
|---|---|
| CC-06 Runde 3 | Bericht `FAIL` und beide Fix-Branches liegen vor, Integration Batch 9 noch nicht auf `dev` (Abschnitt 5.2). Der Blocker Kontrast hat in `1e2fdc8ef` keinen eigenen Testbeleg |
| Echte Geräteabnahme iPhone M1 bis M6 | offen, nicht ausgeführt. `UX-HANDY-A1` bis `UX-HANDY-A4` in `clinic-spec/planning/backlog.json` stehen auf `not_started`; dieser Bericht setzt sie nicht auf `passed` |
| Admin-Blueprints | Neuer Owner-Auftrag, in Arbeit auf `feat/admin-blueprints`: `70086f328` docs(admin): Bestand gegen Admin-Blueprints abgleichen (AWP-01), Datei `docs/design/admin/IST_ABGLEICH.md`, keine Produktänderung, nicht auf `dev` |
| Design-Lint auf `f943a2a85` | nicht neu ausgeführt. Der belegte Lauf mit 0 Befunden gilt für `a44401a91` (Abschnitt 2.2). Der Lint prüft nur neu hinzugefügte Zeilen; die Altlast von 1750 Rohwerten bleibt |
| Karten-Umbruch der Arbeitsliste (aus `a05c0d99d`) | Kopfzeile zweizeilig mit ungleich breiten Flächen, Titel und Mikrofon-Symbol versetzt; bei 1024 und 900 px steht «In Arbeitsliste anzeigen» auf eigener Zeile. Spätere Behebung nicht belegt |
| Handy bei 200 % Schrift und 320 × 640 | Hauptaktion nicht im ersten Bild, durch Scrollen erreichbar (Batch 6) |
| Staging-Abnahme der Basis `f943a2a85` | nicht belegt |
| Volle Pytest-Suite, serielle Klinik-Suite, Release-Runner | nicht ausgeführt |
