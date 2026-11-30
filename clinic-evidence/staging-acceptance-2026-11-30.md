# Staging-Abnahme 30.11.2026 (C8-01)

- Datum: 30.11.2026, 17:53–18:02 MEZ (Lauf `accept.py`, letzter vollständiger Lauf ab 18:00).
- Staging: https://speakr.joelduss.xyz, Container `speakr-clinic-app-1`, Image `speakr-clinic:staging`, erstellt 2026-11-30T16:42:17+01:00.
- Deployter Stand: `cc2012d97edefdf8022a8515a1a02df20c8c5743` (Merge PR #161). Quelle: Reflog von `speakr-deploy/src`, Eintrag `HEAD@{2026-11-30 16:42:11 +0100}: checkout … to cc2012d97…`; das Image entstand 6 s danach. Der spätere Checkout `9c634ee41` (17:20, PR #162) unterscheidet sich nur in `AGENTS.md` (`git diff --stat cc2012d97 9c634ee41`: `AGENTS.md | 5 +++++`) und wurde nicht neu gebaut. `/api/system/info` meldet `"version":"v1.0.0-preview"`; Fusszeile und `/api/version` nennen keinen Commit (`/api/version` → HTTP 404).
- Konten: synthetische QA-Konten aus `/root/.config/speakr-staging/` (Autor, Teamleitung, QA-Visuell, Identitätsadministration). Werte wurden nicht ausgegeben; Benutzernamen und E-Mail-Adressen sind in allen Belegen als `<redacted>` ersetzt.
- Werkzeug: Playwright 1.x (venv/bin/python, Chromium headless, 1440×900, Telefon 390×844 mit Touch) und HTTP-Aufrufe über den angemeldeten Browserkontext. Skript und Rohdaten ausserhalb des Repos: `/root/work/wp-backlog/acceptance-20261130/accept.py`, `results.json`, Screenshots `*.png` im selben Ordner.
- Nur lesend: Der Browser bricht jede Anfrage an Staging ausser GET/HEAD und dem Login-POST ab. Schreibende HTTP-Proben gingen nur an entfernte Routen (Antwort 404/405). Es wurden keine Diktate angelegt, geändert oder gelöscht. Nebenwirkung: Das Lesen erzeugt die üblichen Audit-Ereignisse (`recording.content.read`, `audit.viewed`).
- Ein weiterer Nachweis wurde im laufenden Staging-Container erhoben (nur lesend): `docker exec … grep`, `ls` und `python scripts/generic_speakers_dry_run.py` (schreibt laut Kopfkommentar nichts, Ausgabe: «Nothing was changed.»).

## Übersicht

| PROGRESS-Zeile | Eintrag | Urteil |
|---|---|---|
| 9 | SA-44 Ausgabe und Statistik ohne Modusschalter | bestanden |
| 15 | SA-27 Klinikstandards für Sprache, Transkript und Audit | bestanden |
| 18 | SA-20 Konto und Anmeldung | bestanden mit Abweichung (owner decision Q-ACCOUNT-SIMPLE) |
| 34 | SA-56 Assistent und semantischer Index | bestanden |
| 38 | SA-46 Unbenutzte Oberflächenbausteine | bestanden |
| 41 | SA-45 Organizer- und System-API | bestanden |
| 99 | LY-10 Arbeitsliste und Schreibplatz | bestanden |
| 164 | SA-55 Betriebsdokumentation und Paketinventar | bestanden mit Abweichung (owner decision: `main` nur per Owner-PR; das Handbuch wird aus `main` veröffentlicht) |

## Zeile 9 – SA-44 Ausgabe und Statistik ohne Modusschalter

Aussage: Diktatpakete, Zwischenablage, Dateiausgabe und Statistik prüfen den Zugriff unabhängig vom Modusschalter; Ausgaben bleiben an die berechtigte Fassung gebunden; Berichte bleiben auf gewährte Autorinnen, Autoren und Pools begrenzt.

| Prüfung | Beleg (wörtlich) | Ergebnis |
|---|---|---|
| Ohne Anmeldung `GET /api/clinic/v1/statistics/aggregates` | `HTTP 401 {"code":"authentication_required","error":"Anmeldung erforderlich"}` | ok |
| Ohne Anmeldung `GET /api/clinic/v1/statistics/export.csv` | `HTTP 401 {"code":"authentication_required","error":"Anmeldung erforderlich"}` | ok |
| Autor `GET /api/clinic/v1/statistics/collection` (Admin-Route) | `HTTP 403 {"code":"forbidden","error":"forbidden"}` | ok |
| Autor ohne Statistikfreigabe `GET /api/clinic/v1/statistics/aggregates` | `HTTP 403 {"code":"FORBIDDEN","status":403,"title":"Zugriff verweigert","type":"about:blank"}` | ok |
| Admin `GET /api/clinic/v1/statistics/users/4/grants` (Freigaben des Autors) | `HTTP 200 {"items":[],"user_id":4,"version":0}` | ok: keine Freigabe, darum 403 oben |
| Admin `GET /api/clinic/v1/statistics/collection` | `HTTP 200 {"history":{"enabled":false,"retention_days":null},"usage":{"enabled":false,"retention_days":null}}` | ok |
| Autor `GET …/dictations/29253585-…/output-targets` (eigenes, nicht freigegebenes Diktat) | `HTTP 200 {"dictation_id":"29253585-49ed-44c2-9f36-739feb44cb5d","released_revision_id":null,"targets":[{"available":false,"channel":"file","id":"txt","reason":"not_released"},…` | ok: Ausgabe an freigegebene Fassung gebunden |
| Autor `GET …/dictations/<eigenes>/clipboard/<zufällige Fassung>` | `HTTP 404 {"code":"NOT_FOUND",…,"title":"Diktat nicht gefunden"}` | ok |
| Autor `GET …/dictations/47f4a24e-…/output-targets` (Diktat des Kontos QA-Visuell) | `HTTP 404 {"code":"NOT_FOUND",…,"title":"Diktat nicht gefunden"}` | ok |
| Autor `GET …/dictations/47f4a24e-…/clipboard/<Fassung>` (fremd) | `HTTP 404 {"code":"NOT_FOUND",…,"title":"Diktat nicht gefunden"}` | ok |
| Autor `GET /api/clinic/v1/bundles/47f4a24e-…/export` (Diktatpaket, fremd) | `HTTP 404 {"code":"NOT_FOUND",…,"title":"Nicht gefunden"}` | ok |
| Modusschalter wirkungslos: `docker exec speakr-clinic-app-1 grep -rn -e CLINIC_MODE -e clinic_mode_enabled` in `/app/src/clinic/*.py`, obwohl `CLINIC_MODE=1` in der Staging-`.env` steht | Nur Kommentare/Docstrings, z. B. `/app/src/clinic/__init__.py:4:leftover CLINIC_MODE variable, set or unset, true or false, changes nothing.`; `/app/src/clinic/config.py:3:The clinic policy always applies; there is no mode switch (CLINIC_MODE is not` | ok |

Urteil: **bestanden**.

## Zeile 15 – SA-27 Klinikstandards für Sprache, Transkript und Audit

Aussage: Deutsch ist Standard ohne Sprachwahl; bestehende Einstellungen bleiben; der einfache Transkriptexport verwendet Zeitstempel; die Anwendung löscht keine Audit-Einträge; historische Ereignisse bleiben filterbar.

| Prüfung | Beleg (wörtlich) | Ergebnis |
|---|---|---|
| `/account` als Autor: Sprache der Seite, keine Sprachwahl | `html lang=de, select-Felder=['account-secretariat-select'], 'Sprache' im Text=False` | ok |
| Anmeldeseite ohne Sprachwahl | `HTTP 200, html lang=de` (siehe SA-20) | ok |
| Gespeicherte Einstellungen `GET /api/v1/users/me` | `ui_language=de, transcription_language=de, output_language=German` | ok |
| Einfacher Transkriptexport `GET /api/v1/recordings/119/transcript?format=text` (ohne eigene Vorlage) | `HTTP 200 {"content":"[00:00:00]  Bis zum nächsten Mal.","format":"text"}` | ok: Zeitstempel `[hh:mm:ss]` |
| Alter Stock-Download `GET /recording/119/download/transcript` | `HTTP 403 {"code":"clinic_feature_disabled","error":"clinic feature disabled","feature":"stock_unversioned_export"}` | Info: unversionierter Stock-Export ist gesperrt (SA-14) |
| `DELETE /admin/audit-log` (Admin) | `HTTP 405 {"error": "Aktion hier nicht möglich"}` | ok |
| `POST /admin/audit-log` (Admin) | `HTTP 405 {"error": "Aktion hier nicht möglich"}` | ok |
| Systemprotokoll `/admin#/system/audit` | `Filter=['from', 'to', 'user', 'group', 'recording_id', 'outcome', 'actor_kind'], Löschknöpfe=0`, Screenshot `sa27-audit.png` | ok |
| Historische Ereignisse filterbar `GET /admin/audit-log?event=audit.pruned&limit=2` | `HTTP 200 {"enabled":true,"events":[],"has_newer":false,"has_older":false,"notice":true,"retention_days":365,"store_ip":"full","users":{}}` | ok |
| dito `event=recording.exported` | `HTTP 200 {"enabled":true,"events":[],…}` | ok |
| dito `event=auth.sso.linked` | `HTTP 200 {"enabled":true,"events":[],…}` | ok |
| Laufendes Ereignis `event=recording.content.read` | `HTTP 200 {"enabled":true,"events":[{"actor_kind":"session",…,"details":{"part":"worklist"…` | ok |
| Unbekanntes Ereignis `event=kein.ereignis` | `HTTP 400 {"code":"invalid_audit_filter","error":"Ein Filter des Audit-Protokolls hat einen ungültigen Wert"}` | ok: Filter wird geprüft |

Urteil: **bestanden**.

## Zeile 18 – SA-20 Konto und Anmeldung

Aussage: Klinikansichten für Konto und Anmeldung; «Im Konto bleiben Anzeige, Sprache, Schlagwörter, Ordner und Vorlagen erreichbar»; auf Geräten mit reiner Aufnahme führt der Kontohinweis zurück zur Aufnahme.

Abweichung: Die Owner-Entscheidung Q-ACCOUNT-SIMPLE ersetzt den Satz über Anzeige, Sprache, Schlagwörter, Ordner und Vorlagen. Das Konto zeigt nur Name, Benutzername, Passwort und Standard-Sekretariat, die Einstellungen nur hell/dunkel und Schriftgrösse. Geprüft wird darum der neue Umfang; das Fehlen der alten Bereiche ist das erwartete Ergebnis.

| Prüfung | Beleg (wörtlich) | Ergebnis |
|---|---|---|
| `/login` ohne Anmeldung | `HTTP 200, html lang=de, Text: Ploudrli / › / Zugriff / › / Anmelden / Anmelden / Lokale Anmeldung am Arbeitsplatz. Der Zugriff richtet sich nach Ihrer Rolle und Ihren Berechtigungen. / Anmelden / Benutzername oder E-Mail / Passwor…`, Screenshot `sa20-login.png` | ok |
| Login-POST (alle Konten) | `POST /login 302 -> https://speakr.joelduss.xyz/` | ok |
| `/account` als Autor (1440×900) | `Text: Aufnahmen / Arbeitsliste / Neue Aufnahme / QA / 1 / Konto / Einstellungen / Über / Mein Konto / Name und Benutzername / Name / Benutzername / <redacted> / Damit melden Sie sich an. Den Benutzernamen kann nur die Administration ändern. / Passwort / Passwort ändern / Standard-Sekretariat / Ihre Berichte gehen an / Kein Sekretariat …`; keine der Wörter «Schlagwörter», «Ordner», «Vorlagen», «Sprache»; Screenshot `sa20-account.png` | ok (Q-ACCOUNT-SIMPLE) |
| Reiter «Einstellungen» | `'Hell oder dunkel' sichtbar=1, Schriftgrösse-Feld: Schriftgrösse / Normal / Gross / Sehr gross / Gilt für diesen Computer.`, Screenshot `sa20-account-settings.png` | ok |
| Telefon 390×844 (Touch), `/account` als Autor | `Hinweis sichtbar, Knopfhöhe 48px, nach Klick URL /#/aufnahme` (Überschrift «Diese Seite ist nur am Computer verfügbar.», Knopf «Zur Aufnahme»), Screenshot `sa20-phone-account.png` | ok |

Urteil: **bestanden mit Abweichung (owner decision Q-ACCOUNT-SIMPLE)**.

## Zeile 34 – SA-56 Assistent und semantischer Index

Aussage: Aufnahmechat, Assistentenseite und Suchindex sind entfernt; Stichwortsuche und Bereinigung historischer Sprecherlabels bleiben verfügbar.

| Prüfung | Beleg (wörtlich) | Ergebnis |
|---|---|---|
| `GET /inquire` | `HTTP 404 <!doctype html> <html lang="de-CH"> …` | ok |
| `GET /ask` | `HTTP 404 <!doctype html> …` | ok |
| `GET /api/inquire/sessions` | `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| `POST /api/inquire/chat` | `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| `POST /api/inquire/search` | `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| `POST /chat` (Aufnahmechat) | `HTTP 404 <!doctype html> …` | ok |
| `POST /api/v1/recordings/119/chat` | `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| Semantische Suche `GET /api/v1/search?q=Diktat&mode=semantic` | `HTTP 409 {"code":"semantic_unavailable","error":"Die semantische Suche ist auf dieser Instanz nicht verfügbar"}` | ok: Index entfernt |
| Stichwortsuche API `GET /api/v1/search?q=Diktat&mode=keyword&limit=3` | `HTTP 200 {"has_more":true,"mode_used":"keyword","page":1,"query":"Diktat","results":[{"end_time":null,"field":"title","match_spans":[[0,6]],…` | ok |
| Stichwortsuche UI (Admin, Aufnahmen) «garten» | `Zeilen mit 'Diktat ' vorher 15, nachher 0; 'Keine passenden Aufnahmen' sichtbar=True`, Screenshot `sa56-search-none.png` | ok |
| Stichwortsuche UI «29.11.2026 10:57» | `Zeilen mit 'Diktat ' vorher 15, nachher 1; 'Diktat 29.11.2026 10:57' sichtbar=True`, Screenshot `sa56-search-hit.png` | ok |
| Bereinigung Sprecherlabels: `docker exec -w /app speakr-clinic-app-1 python scripts/generic_speakers_dry_run.py` | `Diarization-label cleanup, dry run. Nothing was changed.` … `Recordings with a segment transcript: 86` … `generic_number (…): 0 recording(s)` | ok: Werkzeug läuft |
| Start-Bereinigung verdrahtet: `grep remove_generic_speakers /app/src/init_db.py` | `1350:            run_once(engine, '0008_remove_generic_speaker_labels',` | ok |

Urteil: **bestanden**.

## Zeile 38 – SA-46 Unbenutzte Oberflächenbausteine

Aussage: Sammelmodul der Composables, ungenutztes Aufnahme-Panel und vier Theme-Slots sind entfernt; alle sechs gespeicherten Theme-IDs und die aktiven Slots bleiben verfügbar.

| Prüfung | Beleg (wörtlich) | Ergebnis |
|---|---|---|
| Sammelmodul `GET /static/js/modules/composables/index.js` | `composables/index.js HTTP 404` | ok |
| Slot-Partials im Container `ls /app/templates/themes/default` | `status-area.html` `transcript-turn-mobile.html` `transcript-turn.html` (keine `sidebar-nav`, `sidebar-row`, `header-actions`, `detail-meta`) | ok |
| Theme `default` auf `/#/aufnahmen` (`speakrApplyUiTheme(id, {save:false})`) | `speakrApplyUiTheme -> default, data-ui-theme=default, Stylesheet (keins, Standard) HTTP None`, Screenshot `sa46-theme-default.png` | ok |
| Theme `classic` | `speakrApplyUiTheme -> classic, data-ui-theme=classic, Stylesheet /static/css/themes/classic.css HTTP 200` | ok |
| Theme `workspace` | `speakrApplyUiTheme -> workspace, data-ui-theme=workspace, Stylesheet /static/css/themes/workspace.css HTTP 200` | ok |
| Theme `focus` | `speakrApplyUiTheme -> focus, data-ui-theme=focus, Stylesheet /static/css/themes/focus.css HTTP 200` | ok |
| Theme `desk` | `speakrApplyUiTheme -> desk, data-ui-theme=desk, Stylesheet /static/css/themes/desk.css HTTP 200` | ok |
| Theme `cards` | `speakrApplyUiTheme -> cards, data-ui-theme=cards, Stylesheet /static/css/themes/cards.css HTTP 200`, Screenshot `sa46-theme-cards.png` | ok |

Die Themes wurden nur im Browser angewendet (`save: false`); am Konto wurde nichts gespeichert.

Urteil: **bestanden**.

## Zeile 41 – SA-45 Organizer- und System-API

Aussage: Ungenutzte Stock-Teamrouten und separate Gruppenordner-/Gruppenschlagwort-Routen sind entfernt; Gruppen- und Pooldaten bleiben; Schlagwortrechte und Aufnahme-Routing gelten unabhängig vom Modusschalter.

| Prüfung | Beleg (wörtlich) | Ergebnis |
|---|---|---|
| Admin `GET /api/admin/groups` | `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| Admin `GET /api/admin/groups/1` | `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| Admin `GET /api/groups/1/folders` | `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| Admin `GET /api/groups/1/tags` | `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| Admin `GET /api/permissions/can-delete` | `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| Teamleitung `GET /api/groups/1/folders` und `/api/groups/1/tags` | je `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| Gruppendaten: Teamleitung `GET /api/v1/users/me` | `group_memberships=[('Staging Schreibdienst', 'admin')]`; `GET /group-management` → `HTTP 200` | ok |
| Pooldaten: Admin `GET /api/clinic/v1/pools` | `HTTP 200, Schlüssel ['author_pools', 'revision', 'staff_pools'], Poolnamen ['Ambulatorium Bern', 'Ambulatorium Biel', 'Ambulatorium Burgdorf', 'Hauptklinik Pflege', 'Hauptklinik Psychologie', 'Hauptklinik Ärztinnen und Ärzte', 'QA isoliert Aufnahme 42', 'Schreibdienst Ambulatorien (Bern)', 'Schreibdienst Hauptklinik', 'Sozialdienst', 'Staging Autoren', 'Staging Schreibdienst']` | ok |
| Schlagwortrechte: Autor `GET /api/tags` | `HTTP 200 []` | ok |
| Aufnahme-Routing: Autor `GET /api/clinic/v1/worklist/rows`, `staff_pools` der ersten fünf Zeilen | `Staging Schreibdienst; Staging Schreibdienst; Staging Schreibdienst; Staging Schreibdienst; Staging Schreibdienst` | ok |
| Modusschalter wirkungslos | siehe SA-44 (`grep` im Container, `CLINIC_MODE=1` gesetzt, nur Kommentare) | ok |

Urteil: **bestanden**.

## Zeile 99 – LY-10 Arbeitsliste und Schreibplatz

Aussage: Klick oder Tastatur auf einer Diktatzeile öffnet am Computer den Schreibplatz; in der Tabellenansicht haben Vorschau und Mehrfachauswahl eigene Bedienelemente; Schutzcode und Rechte werden weiterhin geprüft.

Konto: `staging-identity-admin` (Zeilen mit `open_mode` `correction` im Pool «Staging Schreibdienst»). Die synthetische Persona «Schreibkraft» hat auf Staging eine leere Arbeitsliste («Keine Diktate vorhanden.», beobachtet im Vorlauf; der Screenshot wurde vom Endlauf überschrieben) und wurde darum nicht verwendet. Weil der Browser alle schreibenden Anfragen abbricht, übernimmt der Schreibplatz keine Bearbeitung («Nicht zur Bearbeitung geöffnet.», Knopf «Übernehmen und bearbeiten»); kein Lock und kein Statuswechsel auf Staging.

| Prüfung | Beleg (wörtlich) | Ergebnis |
|---|---|---|
| Arbeitsliste über `[data-testid=nav-clinic-worklist]` | `20 Zeilen`, Screenshot `ly10-worklist.png` | ok |
| Klick auf die erste Karte | `Protection-Request /api/clinic/v1/dictations/29253585-49ed-44c2-9f36-739feb44cb5d/protection, history.state.dictationId==Karte: True, Vorschau-Panel=0, URL /#/diktat/29253585-49ed-44c2-9f36-739feb44cb5d`, Screenshot `ly10-open-click.png` (Überschrift «Schreibplatz») | ok |
| «Zurück zur Arbeitsliste», dann Enter auf der Karte | `Protection-Request /api/clinic/v1/dictations/29253585-…/protection, history.state.dictationId==Karte: True, Vorschau-Panel=0, URL /#/diktat/29253585-…`, Screenshot `ly10-open-enter.png` | ok |
| Tabellenansicht (`worklist-table-toggle`, `aria-pressed=true`) | `Checkbox=1, Vorschau-Knopf=1`, Screenshot `ly10-table.png` | ok |
| Vorschau-Knopf der ersten Zeile | `Vorschau-Panel=1, Schreibplatz=0`, Screenshot `ly10-preview.png` | ok |

Urteil: **bestanden**.

## Zeile 164 – SA-55 Betriebsdokumentation und Paketinventar

Aussage: Handbuch, Seiten zu Systemeinstellungen und Modellwahl sowie Fehlersuche beschreiben Ploudrli ohne Modusschalter; `CLINIC_MODE` wirkt nicht mehr; die Aufnahmemodellliste in den Systemeinstellungen ist nur lesbar; das KIS erhält keine Lieferungen; Manifest passt; WG- und Hardwarestatus unverändert.

| Prüfung | Beleg (wörtlich) | Ergebnis |
|---|---|---|
| `CLINIC_MODE` wirkungslos | Staging-`.env` Zeile `19:CLINIC_MODE=1`; im Container lesen nur Kommentare die Variable (siehe SA-44) | ok |
| `/admin#/system/einstellungen`: Abschnitt «Modelle für die Aufnahme» | `Abschnitt 'Modelle für die Aufnahme' gefunden=1, Bedienelemente im Abschnitt=0, Text: Modelle für die Aufnahme / Die Standardwahl gilt für den Prozessor, bis Sie unter «Modellwahl» ein anderes Modell festlegen. / Keine Modelle eingerichtet.`, Screenshot `sa55-settings.png` | ok |
| `GET /admin/settings` (Rohliste) | `HTTP 200; 'transcription_models_visible_json' enthalten=False, 'clinic_task_models' enthalten=False` | ok |
| `/admin#/system/modelle` | Seite mit «Modellwahl», Screenshot `sa55-models.png` | ok |
| `POST /api/clinic/v1/kis/deliveries` | `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| `POST /api/clinic/v1/dictations/47f4a24e-…/kis/deliver` | `HTTP 404 {"error": "Seite nicht gefunden"}` | ok |
| Veröffentlichtes Handbuch `GET https://joehomeskillet.github.io/ploudrli/de/admin-guide/system-settings/` | `HTTP 200`; enthält weder «CLINIC_MODE» noch «Modusschalter» (`grep -c` → `0`), aber noch nicht den neuen Satz «reine Leseliste» und noch den Navigationseintrag «Ambrose» | Abweichung: Stand von `main` |
| Handbuch im Repository (`docs/de/admin-guide/system-settings.md` auf dem deployten Stand) | Zeile 53: «Die Einstellungsseite zeigt **Modelle für die Aufnahme** als reine Leseliste …»; Zeile 98: «`CLINIC_MODE` wird nicht mehr gelesen» | ok |

Abweichung: `.github/workflows/docs.yml` veröffentlicht das Handbuch nur bei Pushes auf `main` (`branches: [main]`). `main` ändert nur der Owner per Pull Request. Das veröffentlichte Handbuch zeigt darum noch den älteren Stand. Die Seiten passen nach der nächsten Owner-Freigabe von `dev` nach `main`. Staging liefert kein Handbuch aus (`/app` enthält kein `docs/`). Manifest sowie WG- und Hardwarestatus sind Repository-Inhalte; der Paketvalidator prüft sie in diesem Paket.

Urteil: **bestanden mit Abweichung (owner decision: `main` nur per Owner-PR; das Handbuch wird aus `main` veröffentlicht)**.
