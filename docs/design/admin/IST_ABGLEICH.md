# Ist-Abgleich Administration gegen Admin-Blueprints (AWP-01)

**Stand:** 4. Dezember 2026 · **Branch:** `feat/admin-blueprints` · **Basis:** `f943a2a85269fc877cda3d261aa0aa392f357a33` (= `fork/dev`, identisch mit `sourceRevision` im Paket)
**Paket:** Ploudrli_Admin_Blueprints 1.0 (`ADMIN_REGISTRY.json`, `ADMIN_PAGE_CONTENT.json`, `WPS_ADMIN.md`). Keine Produktänderung in diesem Schritt.

## 1. Ergebnis in Kürze

- Der Checkout steht auf dem Paketstand: `git log f943a2a85..HEAD` ist leer. Alle in Register und Seiteninhalt referenzierten Dateien (40 Pfade, Quelltexte und Tests) sind byteidentisch zum `SOURCE_SNAPSHOT` des Pakets. Es gibt keine neuen Ziele seit `f943a2a85`.
- Die 21 Hauptziele (15 Klinikziele aus `defs`/`v8defs`/`policyDefs`, 6 Systemziele aus `clinic_system_sections`) stimmen in Slug und Route mit dem Register überein. Der einzige Alias `#/aktivitaet` → `#/diktatverlauf` stimmt.
- Die zuletzt dazugekommenen Benutzer-Änderungen (Rückfrage vor neuem Einmalcode, Zeilenknopf «Neues Passwort», umbrechende Zeilenknöpfe; Commits `44f8efc33`, `b45d1eade`, `183c8b274`) liegen schon vor der Paketbasis. Das Paket beschreibt sie nur umschrieben. Der Registerinhalt für «Benutzer» muss auf den realen Wortlaut gezogen werden (Abschnitt 5).
- Abweichungen betreffen Beschriftungen, die Navigationsgruppen und zwei im Paket nicht geführte Mount-Wege (Klinik-Shell, Team-Seite).

## 2. Mount-Wege (Ist)

| Mount | Einstieg | Datei | Berechtigung | Im Paket |
|---|---|---|---|---|
| Administration | `GET /admin` | `templates/admin.html` (`data-mode="admin"`) | `current_user.is_admin`, sonst `refuse_admin_page()`; jedes Ziel wird zusätzlich per Probe-GET geprüft und bei 401/403 ausgeblendet («Für dieses Konto nicht freigegeben») | ja, 21 Ziele |
| Klinik-Shell | `#/verwaltung/<slug>` (9 Ansichten, `CLINIC_ADMIN_VIEWS` in `static/js/app.modular.js`) | `templates/index.html` | Probe je Ansicht; Administratoren werden per `adminLocation` nach `/admin#/<slug>` weitergeleitet, alle anderen sehen die Ansicht in der Shell | **nein** |
| Team-Seite | `GET /group-management` (Menü «Team verwalten») | `templates/group-admin.html` (`data-mode="team"`) | Leitung eines aktiven Sekretariats (`can_manage_clinic_team`); Administratoren werden nach `/admin` umgeleitet | **nein** |

Details:

- Shell-Slugs: schreibkraefte-pools, diktierende, benutzer, wortschatz, befehle-vorlagen, sprachprofile, import, verarbeitung, aktivitaet. Shell-Titel weichen ab: «Diktierende und Autorenpools», «Benutzer und Rollen», «Sprachbefehle und Vorlagen», «ASR und Sprachprofile», «Dateien und Geräteimport», «Aktivität und Audit». `#/verwaltung/aktivitaet` führt auf `/admin#/aktivitaet` und dort per replaceState auf `#/diktatverlauf`.
- Team-Seite: eigene Ziele «Konten», «Meine Teams», «Fachrechte», «Verzeichnis», «Vorlagen», «Kategorien», «Regeln», «Spalten», «Vorgaben» mit eigenem Probe-Weg. Die Seite verwendet noch einen gerahmten Kasten (`bg-secondary … rounded-xl shadow-lg border`) um den Inhalt. Die `team`-Zweige in `templates/admin.html` sind dort tot (`data-mode` ist immer `admin`).
- Die «zwei Mount-Wege» des Pakets (SDD 4.2) meinen Klinikziele gegen Systemziele innerhalb von `/admin`. Beide Wege sind weiter getrennt: Klinikziele sind Buttons mit `pushState`, Systemziele sind per Jinja/Teleport eingehängte `<a href>`; das Systemziel schaltet über das Ereignis `clinic-admin-panelchange` und `activeTab`.

## 3. Navigation und Router (Ist gegen Paket)

| Merkmal | Ist | Paket |
|---|---|---|
| Gruppen | 4: Personen (Benutzer, Sekretariate, Diktierende, Verzeichnis); Diktate (Kategorien, Regeln, Spalten, Wortschatz, Befehle und Vorlagen, Diktatvorlagen, Abnahme); Betrieb (Sprachprofile, Import, Verarbeitung, Andere Dienste; eingeklappt «Weitere Einstellungen»: Vorgaben, Systemeinstellungen, Modellwahl); Auswertungen (Systemstatistik; eingeklappt «Protokolle»: Diktatverlauf, Systemprotokoll) | 6: Personen & Zugriff, Diktat & Workflow, Sprache & Vorlagen, System & Verarbeitung, Integrationen, Protokolle & Auswertungen |
| Einklappbare Blöcke | zwei `<details>`-Blöcke «Weitere Einstellungen», «Protokolle» | keine; jedes Ziel direkt erreichbar |
| Einstiegsseite | ohne Hash `#/benutzer`; sind Benutzer ausgeblendet, das erste sichtbare Ziel | nicht ausdrücklich geführt |
| Kleinfenster | Umschalter «Bereich: <Ziel>» (`aria-expanded`, Esc schliesst) | nicht ausdrücklich geführt |
| Alias | `#/aktivitaet` mit erhaltener Query | gleich |
| Query | `#/system/audit?konto=<Ziffern>` setzt den Benutzerfilter | nicht als Route geführt |
| Seitenüberschrift | ausgeblendetes `h2` «Verwaltung»; Systemseiten mit `h1.pagehead`, Klinikseiten mit `h2`/`h3` | `h1` je Seite (ABP-00) |
| Beschriftungen | «Verzeichnis», «Abnahme», «Diktatverlauf und Statistik» | «Verzeichnisabgleich», «Abnahme je Diktat», «Diktatverlauf» |
| Testmarker, die Tests nutzen | `admin-tab-clinic`, `clinic-admin-nav-services`, `data-audit-tab`, `clinic-v8-nav`, `clinic-policy-nav`, `clinic-admin-withheld`, `clinic-admin-denied` | nicht geführt |

Jedes Ziel hat genau einen Zielort in `/admin`. Die Shell-Slugs leiten Site-Admins auf dieselben Ziele weiter. Für die anderen Konten bleiben die bereits erlaubten Ansichten in der Klinik-Shell erreichbar.

### Nachtrag AWP-03b, Owner-Entscheide vom 4. Dezember 2026

- O-ADM-LABELS und O-ADM-H1. «Verzeichnisabgleich», «Abnahme je Diktat», «Diktatverlauf», «Benutzer» und «Diktierende» stehen in der Navigation und als H1. Die früheren Bezeichnungen bleiben Suchsynonyme. Der Kontextpfad nennt den jeweiligen Bereich.
- O-ADM-LEAD-SHELL. `/group-management` und `/#/verwaltung/<slug>` verwenden die gemeinsame Shell ABP-00. Der Vertragsvalidator inventarisiert beide Quellen unabhängig. Die vorhandenen Serverrechte greifen bei jedem Zugriff.
- O-ADM-ZOOM. Die Verwaltung bleibt dem Desktop vorbehalten. `narrow || coarse` bleibt die Regel für den Desktop-Hinweis. Für **200 % Browserzoom / 320 px CSS-Breite** ist die Benutzbarkeit der Admin-Oberfläche gemäss Owner-Entscheid nicht als `passed` gewertet. Das Register führt den Zustand als `not_run`. Ein gerenderter Desktop-Hinweis belegt nur die Sperre.

## 4. Tabelle Ziel → Route → Datei → Unterfunktionen → Abweichung

Dateien: die Quellen laut `ADMIN_PAGE_CONTENT.json` (gelesen und gegen den Checkout verglichen). «Unterfunktionen»: Zahl und Titel der Unteransichten des Pakets; im Checkout überall vorhanden, Abweichungen stehen in der letzten Spalte.

| Ziel | Route | Datei | Unterfunktionen | Abweichung zum Paket |
|---|---|---|---|---|
| users (Benutzer) | `/admin#/benutzer` | `static/js/clinic/compose-users.js`<br>`static/js/clinic/accounts-ui.js`<br>`static/js/clinic/grants-ui.js`<br>`static/js/clinic/statistics-grants-ui.js` | 4: Konten; Zuordnung zu Sekretariaten; Fachrechte; Statistik | Zeilenknöpfe real: «Bearbeiten», «Deaktivieren»/«Reaktivieren», «Neues Passwort» (pinned in `tests/design/test_account_row_button_wrap.py`, `tests/clinic/ui/accounts-ui.test.js`). Das Paket nennt die Aktion nur umschrieben («Einmalcode für neues Passwort ausstellen»). Real: Rückfrage «Neuen Einmalcode für «X» ausstellen?» (bei aktivem Konto Zusatz Abmeldung), Bestätigung «Einmalcode ausstellen», Code einmalig sichtbar, «Code ausblenden», nach Anlage Hinweistext mit «Neues Passwort» und «Konto aktivieren». Limits heissen «Tokenlimit pro Monat» und «Transkriptionslimit pro Monat (Sekunden)» (Paket: «…budget», ohne Einheit; Nutzung wird in Minuten angezeigt). «Anzeigename» ist bei Anlage und Bearbeitung vorhanden (Paket: nur bei Anlage). Nicht-eingebettet «OK», eingebettet «Speichern und schliessen». Audit-Sprung real `/admin#/system/audit?konto=<id>` als Link im Knopfstil. |
| admin-pools (Sekretariate) | `/admin#/schreibkraefte-pools` | `static/js/clinic/compose-admin-pools.js`<br>`static/js/clinic/pools-ui.js` | 3: Sekretariate; Sekretariat bearbeiten; Mitglieder | Zusätzlich im Klinik-Shell-Mount `#/verwaltung/schreibkraefte-pools` (Probe `/pool-admin/pools`, kein Admin-Flag); im Paket fehlt dieser Mount-Weg. |
| authors (Diktierende) | `/admin#/diktierende` | `static/js/clinic/compose-authors.js`<br>`static/js/clinic/pools-ui.js` | 3: Diktierende; Autorenpools; Poolmitgliedschaften (bisher Weitere Einstellungen) | Shell-Titel «Diktierende und Autorenpools». «Zugehörigen Autorenpool öffnen» ist real der Poolnamen-Knopf «Zum Autorenpool: <Name>» (springt zur Poolkarte). |
| directory (Verzeichnis) | `/admin#/verzeichnis` | `templates/admin.html`<br>`static/js/clinic/directory-ui.js` | 2: Verfügbarkeit; Änderungsvorschau | Admin-Label real «Verzeichnis», Paket «Verzeichnisabgleich» (Seitentitel). Probe `null`: Ziel immer sichtbar. Team-Mount hat eigenes Ziel mit Probe `/directory/capability`. |
| categories (Kategorien) | `/admin#/kategorien` | `static/js/clinic/categories-ui.js` | 2: Kategoriegruppen; Vorschau fürs Senden | Keine Abweichung gefunden. Im Team-Mount (`/group-management`) ohne `canManage`. |
| regex (Regeln) | `/admin#/regeln` | `static/js/clinic/regex-ui.js`<br>`templates/admin.html`<br>`src/clinic/routes_regex.py`<br>`src/clinic/presets.py` | 2: Regelverwaltung; Vorschau und Übernahme (Soll-Reiter Testen) | Probe `null`: Ziel immer sichtbar; Host verlangt zuerst Diktat-ID («Regeln laden»). Keine inhaltliche Abweichung gefunden. |
| columns (Spalten) | `/admin#/spalten` | `static/js/clinic/columns-ui.js` | 3: Vorhandene Spalten; Neue Spalte; Vorschau Spalten | Keine Abweichung gefunden (Escape-Verhalten des Entwurfs nicht wörtlich im Quelltext belegt, in AWP-04 prüfen). |
| acceptance (Abnahme) | `/admin#/abnahme` | `templates/admin.html`<br>`static/js/clinic/acceptance-policy-ui.js`<br>`src/clinic/routes_acceptance_policy.py` | 3: Diktat laden; Pflichtfreigabe; Entscheidungen | Admin-Label real «Abnahme», Paket «Abnahme je Diktat». Eingabe real nur per Benutzer-ID (Zahl) und Pool-UUID; keine Personenquelle (Anschlusslücke L-02). Eigener Probe-Weg `/admin/users` über Admin-Client. |
| vocabulary (Wortschatz) | `/admin#/wortschatz` | `static/js/clinic/compose-vocabulary.js`<br>`static/js/clinic/vocabulary-ui.js`<br>`static/js/clinic/vocabulary-review-ui.js`<br>`static/js/clinic/voice-commands-ui.js`<br>`static/js/clinic/compose-resources.js` | 6: Wörter; Wörter → Import/Export; Vorschläge; Vorschläge → Vorbehaltswörter; Aussprache; Spracherkennung | «Ausblenden/Reaktivieren» real als `clinic.vocabulary.suppress` («Ausblenden») bzw. «Zum Ausblenden vorschlagen»; Mehrfachlöschung, Duplikatregel und Poolkontext-Beispieltext nicht wörtlich im Quelltext belegt, in AWP-04 gegen gerenderte Seite prüfen. |
| commands-templates (Befehle und Vorlagen) | `/admin#/befehle-vorlagen` | `static/js/clinic/compose-commands-templates.js`<br>`static/js/clinic/voice-commands-ui.js`<br>`static/js/clinic/templates-ui.js`<br>`src/clinic/routes_commands.py` | 3: Befehle; Bausteine; Vorlagen | Shell-Titel «Sprachbefehle und Vorlagen». Textbaustein-Backend `GET /api/clinic/v1/resources/text-blocks` (routes_commands.py) vorhanden, UI nicht eingebunden (Anschlusslücke L-01). |
| recording-templates (Diktatvorlagen) | `/admin#/system/diktatvorlagen` | `static/js/clinic/admin-recording-templates.js`<br>`src/clinic/routes_recording_templates.py` | 2: Bericht / Sitzung / Patientengespräch / Persönliche Notizen; Globale Anweisung für Zusammenfassungen | Kein eigener Router-Eintrag: Jinja-Abschnitt `#/system/diktatvorlagen` in templates/admin.html (Teleport, `<a href>`-Navigation). Entwurfsschutz real als Dialog «Änderungen verwerfen?» (Dialogcode gehört dem Dialogpaket, nicht anfassen). |
| asr-profiles (Sprachprofile) | `/admin#/sprachprofile` | `static/js/clinic/compose-asr-profiles.js`<br>`static/js/clinic/compose-resources.js`<br>`static/js/clinic/asr-profiles-ui.js`<br>`static/js/clinic/voice-consent-ui.js` | 4: Profilkonfiguration; Profilstand und technische Details; Eigenes Stimmprofil (freiwillig); Optimierung | Shell-Titel «ASR und Sprachprofile». Eigene Stimmprofil-Einwilligung kommt aus voice-consent-ui.js. |
| jobs (Verarbeitung) | `/admin#/verarbeitung` | `static/js/clinic/compose-jobs.js`<br>`static/js/clinic/jobs-ui.js` | 2: Übersicht; Fehlgeschlagene Aufträge | Real `canRetry: !team`, `adminLayout: true`; keine inhaltliche Abweichung gefunden. |
| settings (Systemeinstellungen) | `/admin#/system/einstellungen` | `templates/admin.html` | 3: Modelle für die Aufnahme; Weitere Einstellungen; Einstellung bearbeiten | Systemabschnitt in admin.html (Jinja `clinic_system_sections`), Navigation als `<a href>`, nicht als Button mit pushState. In Gruppe «Weitere Einstellungen» (Betrieb). |
| models (Modellwahl) | `/admin#/system/modelle` | `templates/admin.html`<br>`static/js/clinic/admin-task-models.js`<br>`src/clinic/routes_task_models.py` | 3: Transkription; Zusammenfassung; Wirksame Auswahl | Wie settings. Server-Grenze `test_model_selection_site_admin_only` (tests/clinic/test_admin_task_models_page.py). |
| preferences (Vorgaben) | `/admin#/vorgaben` | `templates/admin.html`<br>`static/js/clinic/preferences-ui.js` | 2: Zentrale Vorgaben – Arbeitsplatz; Zentrale Vorgaben – Diktatablauf | In admin.html zwei Komponenten gemountet: `CentralPreferences` und `createPreferencesComponent(client, {})` (Probe `/preferences/recipient-default`, ohne `recipientTarget`/`workstationId`). Paket beschreibt nur zentrale Presets/Arbeitsplatzsperren. In AWP-06 klären, was die zweite Komponente real rendert. |
| import (Import) | `/admin#/import` | `static/js/clinic/compose-import.js`<br>`static/js/clinic/import-source-routing.js` | 8: Diktiergeräte; Importstationen; Importaufträge; Dateien auf Geräten; Gerätesoftware; Importzuordnung; Klärliste; Geräteautor am Philips LFH9600/LFH9620 | Shell-Titel «Dateien und Geräteimport». Quellauswahl über import-source-routing.js. |
| services (Andere Dienste) | `/admin#/system/andere-dienste` | `templates/admin.html`<br>`static/js/clinic/admin-other-services.js`<br>`static/js/clinic/admin-keycloak.js` | 3: OpenCloud; Keycloak – Verzeichnis; Keycloak – Zuordnungen | Systemabschnitt (`#/system/andere-dienste`), Testkennung `clinic-admin-nav-services`. OpenCloud und Keycloak in getrennten Modulen (admin-other-services.js, admin-keycloak.js). |
| stats (Systemstatistik) | `/admin#/system/statistik` | `templates/admin.html` | 5: Übersicht; Aufnahmen und Verarbeitung; Stimmprofile; Nutzung und Kosten; Benutzerübersicht | Systemabschnitt (`#/system/statistik`); Texte über i18n-Schlüssel `adminDashboard.statsPage.*` in static/locales, nicht im Template; Registerprüfung von Beschriftungen muss dort lesen. Überschrift `<header class="pagehead"><h1>`. |
| activity (Diktatverlauf und Statistik) | `/admin#/diktatverlauf` | `static/js/clinic/compose-activity.js`<br>`templates/admin.html` | 3: Verlauf eines Diktats; Statistik; Statistikerfassung einstellen | Admin-Label real «Diktatverlauf und Statistik», Paket «Diktatverlauf». Alias `#/aktivitaet` bleibt (replaceState, Query bleibt erhalten). Shell-Titel «Aktivität und Audit», Shell-Slug `#/verwaltung/aktivitaet`. Probe mit Rückfall `/statistics/collection`. |
| audit (Systemprotokoll) | `/admin#/system/audit` | `templates/admin.html` | 5: Hinweis zur Protokollierung; Protokollierungs- und Schutzstatus; Filter; Ereignisse; Ereignisdetails | Systemabschnitt (`#/system/audit`), Query `?konto=<Ziffern>` setzt Benutzerfilter; Registerroute führt sie nicht. Testmarker `data-audit-tab`. |

## 5. Neue oder im Paket ungenaue Punkte (für AWP-02 ins Register)

| Nr. | Punkt | Wohin im Register |
|---|---|---|
| R-01 | Mount-Weg Klinik-Shell `#/verwaltung/<slug>` (9 Ansichten) und Shell-Titel | `aliases` bzw. neues Feld `shellMounts` |
| R-02 | Mount-Weg `/group-management` mit eigenen Zielen (Team-Seite) | eigener Abschnitt; Seite nicht migrieren ohne eigenen Auftrag |
| R-03 | Benutzer: Aktion «Neues Passwort» (Rückfrage, Bestätigung «Einmalcode ausstellen», Einmalanzeige, «Code ausblenden», Folgehinweis nach Anlage) mit realem Wortlaut | `users`, Unteransicht Konten |
| R-04 | Benutzer: Limit-Beschriftungen «Tokenlimit pro Monat», «Transkriptionslimit pro Monat (Sekunden)»; «Anzeigename» auch bei Bearbeitung | `users` |
| R-05 | Beschriftungsabweichungen «Verzeichnis», «Abnahme», «Diktatverlauf und Statistik» (Ist) gegen Zielbeschriftung (Paket): als Umbenennung mit Test-Umstellung führen, nicht stillschweigend | `label` / Anmerkung |
| R-06 | Query `?konto=<Ziffern>` am Systemprotokoll | `audit` |
| R-07 | Vorgaben: zwei gemountete Komponenten (`CentralPreferences` und `createPreferencesComponent` ohne `recipientTarget`/`workstationId`) | `preferences` |
| R-08 | Probe-Verhalten: Ziel wird bei 401/403 ausgeblendet; `directory`, `regex` ohne Probe immer sichtbar | alle Seiten, Zustand `access-denied` |
| R-09 | Statistikbeschriftungen kommen aus `static/locales/*.json` (`adminDashboard.statsPage.*`) | `stats` |

## 6. Ausdrückliche Anschlusslücken (getrennt registrieren)

| Nr. | Lücke | Beleg | Regel |
|---|---|---|---|
| L-01 | Baustein-UI fehlt trotz Backend | `GET /api/clinic/v1/resources/text-blocks` in `src/clinic/routes_commands.py`; `compose-commands-templates.js` bindet keine Bausteinansicht | nicht als kosmetische Nebenarbeit schliessen, keinen weiteren Endpunkt erfinden |
| L-02 | Abnahme ohne Personenquelle | `AcceptanceHost` nimmt Benutzer-ID (Zahl) und Pool-UUID als Text | Abnahme bleibt je Diktat; keine globale Policy |
| L-03 | Vorgaben: Admin-Mount ohne Empfänger-/Arbeitsplatzkontext | `createPreferencesComponent(…, {})` | persönliche Funktionen des Moduls sind keine Adminfunktionen |

## 7. Berechtigungsgrenzen (zu bewahren)

- Abnahme: je Diktat. Systemstatistik, Systemprotokoll und Diktatverlauf bleiben berechtigungsbezogen getrennt (Probe `/statistics/aggregates` mit Rückfall `/statistics/collection` nur für Diktatverlauf).
- Benutzer und Sprachprofile prüfen über den Admin-Client (`/admin/users`, `/admin/clinic/training/schedule`); Modellwahl nur Site-Admin (serverseitig).
- UI-Sichtbarkeit ist keine Berechtigungsquelle; die Probe-Regel bleibt, wie sie ist.

## 8. Tests je Ziel (vorhandene Abdeckung)

Treffer nach Komponenten- und Routennamen in `tests/` und `static/js`. Das ist eine Fundliste, kein Nachweis der Abdeckung.

| Ziel | Testdateien |
|---|---|
| users | `test_acc_01_local_auth.py`, `test_acc_10_workflow_context_stats.py`, `test_adm_account_note.py`, `test_adm_action_matrix.py`, `test_adm_author_exceptions.py`, `test_adm_plain_admin_accounts.py`, `test_adm_recipient_choices.py`, `test_adm_statistics_accounts.py`, `test_archive_release_flow.py`, `test_v8_grants_revoke.py`, `test_wfb_notification_navigation.py`, `test_admin_system_navigation.py` |
| admin-pools | `test_wp_v8_142_clients.py`, `test_wp_v8_admin_mount.py`, `test_wp_v8_verwaltung_shell.py`, `admin-pool-lead.test.js`, `compose-admin-pools.test.js` |
| authors | `test_adm_author_pool_create.py`, `test_adm_pool_routing.py`, `v8_page_navigation.py`, `test_wp_v8_142_clients.py`, `test_wp_v8_admin_mount.py`, `admin-pool-lead.test.js`, `compose-admin-pools.test.js`, `compose-authors.test.js`, `compose-users.test.js`, `grants-ui.test.js`, `pools-ui.test.js` |
| directory | `directory-ui.test.js` |
| categories | `categories-ui.test.js` |
| regex | `test_wp_mount_admin.py`, `test_wp_regex_api.py`, `test_wp_v8_upstream_lockdown.py`, `regex-ui.test.js` |
| columns | `columns-ui.test.js` |
| acceptance | `test_wfb_acceptance_scopes.py`, `test_wp_acceptance_policy_api.py`, `test_wp_v8_admin_followups.py`, `acceptance-policy-ui.test.js`, `compose-review.test.js`, `compose-worklist.test.js`, `wfb-acceptance-scopes.test.js` |
| vocabulary | `test_adm_active_pool_browser.py`, `test_p13_vocabulary_mobile.py`, `test_v8_vocabulary_pool_selector.py`, `test_wp_v8_admin_mount.py`, `caution-words.test.js`, `compose-commands-templates.test.js`, `compose-correction.test.js`, `compose-vocabulary.test.js`, `v8-verwaltung-content.test.js`, `vocabulary-family-v8.test.js`, `vocabulary-family-v8.visual.py`, `vocabulary-review-ui.test.js`, `vocabulary-ui.test.js`, `voice-commands-ui.test.js` |
| commands-templates | `test_wp_commands_api.py`, `test_wp_mount_resources.py`, `test_wp_v8_admin_mount.py`, `compose-asr-profiles.test.js`, `compose-command-catalog.test.js`, `compose-commands-templates.test.js`, `compose-resources-presentation.test.js`, `compose-resources.test.js`, `compose-vocabulary.test.js`, `templates-ui.test.js`, `v8-verwaltung-content.test.js`, `vocabulary-family-v8.test.js`, `vocabulary-family-v8.visual.py` |
| recording-templates | `test_tpl_document_tab.py`, `admin-recording-templates.test.js`, `single-primary-action.test.js` |
| asr-profiles | `test_wp_v8_150b_visual.py`, `test_wp_v8_admin_mount.py`, `asr-consent-v8.test.js`, `asr-profiles-ui.test.js`, `compose-asr-profiles.test.js`, `par-own-enrollment.test.js`, `par-training-capability.test.js`, `v8-verwaltung-content.test.js`, `voice-consent-ui.test.js` |
| jobs | `test_wp_v8_admin_mount.py`, `test_wp_v8_jobs_route.py`, `compose-jobs.test.js`, `compose-ops-v8.test.js`, `compose-scoped-views.test.js`, `jobs-ui.test.js`, `processing-state.test.js` |
| settings | `test_admin_system_navigation.py`, `test_env_backed_settings.py` |
| models | `test_admin_task_models_page.py`, `test_task_models.py` |
| preferences | `compose-settings.test.js`, `preferences-panel.test.js`, `preferences-ui.test.js` |
| import | `test_import_source_routing.py`, `test_acc_11_import_identity_eol.py`, `test_wp_v8_admin_mount.py`, `compose-import.test.js`, `compose-ops-v8.test.js` |
| services | `admin-keycloak-ui.test.js`, `admin-other-services.test.js`, `single-primary-action.test.js` |
| stats | `test_admin_stats_overview.py`, `test_voice_embedding_check.py`, `test_admin_system_navigation.py` |
| activity | `test_acc_10_workflow_context_stats.py`, `test_adm_statistics_accounts.py`, `test_v8_named_dictation_entry.py`, `test_admin_page_heading.py`, `test_wp_v8_149_entry_points.py`, `test_wp_v8_admin_mount.py`, `test_wp_v8_verwaltung_shell.py`, `compose-activity.test.js`, `compose-ops-v8.test.js`, `compose-scoped-views.test.js` |
| audit | `test_audit_log_ui.py`, `test_audit_log_admin.py`, `test_audit_log_routes.py`, `test_audit_log_core.py`, `test_audit_log_coverage.py`, `test_wp_admin_dictations_access.py` |

Übergreifend: `tests/clinic/test_wp_v8_admin_mount.py`, `test_wp_v8_admin_unify.py`, `test_wp_v8_99_admin_shell.py`, `test_wp_v8_verwaltung_shell.py`, `test_admin_system_navigation.py`, `test_admin_page_heading.py`, `tests/design/test_account_row_button_wrap.py`.

## 9. Offene Punkte

1. Nicht wörtlich im Quelltext belegte Paketangaben (Wortschatz: Mehrfachlöschung, Duplikatregel; Spalten: Escape; Regelvorschau): in AWP-04/AWP-05 gegen die gerenderte Seite prüfen.
2. Gerenderte Seiten, Themes und Zustände sind in diesem Schritt nicht geprüft; der Abgleich beruht auf Quelltext und Registerdaten.
3. Entscheid Owner: Umbenennung der drei abweichenden Beschriftungen und Umgang mit den Mount-Wegen R-01/R-02.
4. Die Dialoge (z. B. «Änderungen verwerfen?», Rückfrage «Neues Passwort») gehören zum parallelen Dialogpaket; hier nur als Bestand geführt.
