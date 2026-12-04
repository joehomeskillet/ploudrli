# CC-07 – Abschlussbericht Design-Auftrag (Entwurf)

**Stand:** 4. Dezember 2026 · **Manifest:** 1.1 («flach») · **Basis:** `48448559e` (`integrate/batch-20261204g`) · **Status:** Entwurf. Keine Produktiv- oder Release-Freigabe.

Quellen sind Commits, `docs/design/`, `scripts/design/`, `clinic-spec/` und die Arbeitsberichte in den lokalen Worktrees (`.wp/`, nicht eingecheckt). Zahlen aus früheren Läufen gelten für den dort genannten Stand.

## 1. Ergebnis je Auftrag

| Auftrag | Ergebnis | Commits |
|---|---|---|
| CC-01 Inventar | Komponenten-Inventar, Designschuld DD-01 bis DD-24, Paketschnitt, Referenzbilder. Reine Quellcode-Lektüre, nichts gerendert. | `b806df832` docs(design): integrate design manifest 1.1, governance, inventory and design gates (CC-01, CC-02, CC-04); `22f566aa7` docs(design): resolve contract and gate review findings |
| CC-02 Designvertrag | Manifest 1.1, Governance, Checkliste, Designkorrektur; Agenteneinstiege verweisen auf `docs/design/`. | `b806df832`, `22f566aa7` |
| CC-03 Tokens und Komponenten | Token-Ergänzungen (CC-03a); flache Reiter, freistehendes Logo, flaches Konto, Verwaltungs-Reiter (CC-03b bis d). | `95662dedc` feat(design): Overlay-Tokens fuer Geometrie und Typografie (CC-03a); `1cf68a3ee` feat(design): flat components and seven desktop states (CC-03b..d, CC-05a..f) |
| CC-04 Gates | `design:tokens`, `design:lint`, `test:design`, gerenderter Audit mit Gegenbeispielen. | `b806df832`, `22f566aa7` |
| CC-05 Desktop-Ansichten | Flache Zeilentitel, eine Hauptaktion je Kontext, Schriftboden 14 px, Fokusring 3 px; leere Rubriken zeigen «In der Quelle nicht genannt». | `1cf68a3ee` |
| CC-06 Review und Polish | Runde 1 erledigt: Review durch agy am Code-Diff mit 3 Befunden (Diktatleiste, Checkbox-Spalte, Filtereditor), dazu Polish und Korrekturen. Runde 2 und 3 offen. | `cd8279d9f` fix(design): Filter-Chip, Select-Kontrast, Sortierung und Status-Punkt; `a05c0d99d` fix(design): Diktatleiste umbrechen, Checkbox-Spalte und Filtereditor in schmalen Fenstern; `98d80bb02` fix(design): Browser-Regressionen und veraltete Prüfungen korrigieren |
| Integration Batch 6 | Design-Branch zusammengeführt, Handy-Rekorder bei grosser Schrift scrollbar. | `3c522c801` Merge branch 'feat/design-manifest-v1' into integrate/batch-20261204f; `9d247b605` fix(clinic): Handy-Rekorder bei grosser Schrift scrollbar halten |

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

### 2.2 Für diesen Bericht ausgeführt (Basis `48448559e`)

| Befehl | Ergebnis |
|---|---|
| `npm test` | Exit 0, 224 Dateien, 3300 Tests bestanden |
| `npm run test:design` | Exit 0, 2 Dateien, 33 Tests bestanden |
| `npm run design:tokens` | passed, 16 Dateien, 66 Tokens, 0 Verstösse, 9 Verbesserungen gegenüber der Basis |
| `npm run design:lint -- --base=fork/dev` (`a44401a91`) | passed, 11 Dateien, 499 neue Zeilen, 0 Befunde |
| `design_audit.py --views=all` | passed, 20/20 (neu dabei: `diktat-pruefen` hell und dunkel) |
| `Verify-SuedhangPackage.py --root clinic-spec` | passed, 2310 Prüfungen, 0 Fehler; keine Produkttests |

Nicht ausgeführt: volle Pytest-Suite, serielle Klinik-Suite, Release-Runner, Staging-Abnahme.

Batch 7: Gate 3 meldete laut Korrekturauftrag `6 failed, 13564 passed`. Auf `integrate/batch-20261204g` liegt danach `920df0d54` (Arbeitsliste und Freigabe-Regeln). Dieser Commit ist nicht in der Basis dieses Berichts; ein grünes Gate dazu ist hier nicht belegt.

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

### 4.1 Zähler der Basis (`scripts/design/token-baseline.json`)

Gezählt werden Zeilen je Datei und Regel. Die Zahlen dürfen nur sinken. `design:tokens` meldet auf `48448559e` bereits 9 Verbesserungen, die Datei zeigt also Obergrenzen.

| Datei (`static/css/`) | Hex | Farbfunktion | Radius | Abstand | Schrift | Summe |
|---|---:|---:|---:|---:|---:|---:|
| `styles.css` | 399 | 128 | 94 | 254 | 108 | 983 |
| `clinic-v8.css` | 87 | 5 | 96 | 337 | 201 | 726 |
| `themes/workspace.css` | 71 | 40 | 12 | 141 | 52 | 316 |
| `themes/focus.css` | 49 | 7 | 34 | 89 | 36 | 215 |
| `themes/classic.css` | 52 | 24 | 31 | 59 | 47 | 213 |
| `themes/cards.css` | 44 | 39 | 5 | 82 | 16 | 186 |
| `phone.css` | 7 | 11 | 10 | 92 | 58 | 178 |
| `themes/desk.css` | 33 | 5 | 12 | 39 | 52 | 141 |
| `primitives.css` | 4 | 44 | 9 | 22 | 26 | 105 |
| `queue.css` | 0 | 3 | 5 | 33 | 23 | 64 |
| `clinic-login.css` | 0 | 2 | 0 | 20 | 6 | 28 |
| `clinic-lists.css` | 0 | 1 | 4 | 7 | 3 | 15 |
| `clinic-errors.css` | 0 | 4 | 0 | 2 | 6 | 12 |
| `loading.css` | 7 | 2 | 0 | 2 | 1 | 12 |
| `clinic-admin.css` | 0 | 1 | 0 | 5 | 1 | 7 |
| **Total** | **753** | **316** | **312** | **1184** | **636** | **3201** |

CSS, das als Zeichenkette in JS-Modulen steht, erfasst der Token-Check nicht.

### 4.2 Laufende Token-Pakete

Keines ist in der Basis enthalten. Neue Zählerstände werden erst nach der Integration geführt.

| Paket / Branch | Stand |
|---|---|
| `chore/legacy-css-ballast` (DEBT-LEGACY-CSS) | in Arbeit, Gates im Bericht noch nicht eingetragen |
| `chore/tokens-primitives` | in Arbeit |
| `chore/tokens-v8-part-a` | in Arbeit |
| `chore/tokens-hosted-css` (DEBT-HOSTED-CSS) | in Arbeit |
| `chore/tokens-v8-part-b` | in Arbeit: Commit `7fe988a5d` gemeldet, nicht integriert |
| `chore/tokens-login-lists-admin` | in Arbeit: Commit `5dcd14067` gemeldet, nicht integriert |
| `chore/tokens-phone-css` | in Arbeit: Commit `72833b17a` gemeldet, nicht integriert |

## 5. Offene Punkte

| Punkt | Stand |
|---|---|
| CC-06 Runde 2 (gerenderter Stand, höchstens 5 Befunde) | Auftrag auf `docs/cc06-review-r2` erteilt, noch kein Ergebnis-Commit |
| CC-06 Runde 3 | offen; Rahmen: höchstens 3 Runden |
| Echte Geräteabnahme iPhone M1 bis M6 (`UX-HANDY-A1` bis `A4` in `clinic-spec/planning/backlog.json`) | offen, nicht ausgeführt |
| Alte Lint-Befunde | Vor der Integration 211 gegen die damalige Basis `fork/dev` (192 gegen `15a1f75df`, 253 auf dem Integrationsdiff Batch 6). Heute 0 gegen `fork/dev` = `a44401a91`, weil der Lint nur neu hinzugefügte Zeilen prüft. Die Altlast ist damit nicht behoben; sie wird über die Token-Pakete abgebaut. |
| Karten-Umbruch der Arbeitsliste (aus `a05c0d99d`) | Kopfzeile zweizeilig mit ungleich breiten Flächen, Titel und Mikrofon-Symbol versetzt; bei 1024 und 900 px steht «In Arbeitsliste anzeigen» auf eigener Zeile. Spätere Behebung nicht belegt. |
| Handy bei 200 % Schrift und 320 × 640 | Hauptaktion nicht im ersten Bild, durch Scrollen erreichbar (Batch 6) |
| Integration Batch 7 | grünes Gate noch zu belegen (Abschnitt 2.2) |
| Staging-Abnahme der Basis `48448559e` | nicht belegt |
