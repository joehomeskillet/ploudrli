# Ist-Analyse – Ploudrli Administration

**Stand:** 6. Dezember 2026 · **Repository:** `joehomeskillet/ploudrli`  
**Geprüfte Basis:** `f943a2a85269fc877cda3d261aa0aa392f357a33` auf `dev`.  
**Methode:** bereitgestellte Screenshots und read-only gelesene Primärquellen. Keine Produktivdaten, keine realen Rechteänderungen, keine ausgeführten Anwendungstests.

## 1. Warum die Administration uneinheitlich wirkt

Die Bilder zeigen nicht bloss unterschiedliche Abstände. Sie zeigen wechselnde Organisationsprinzipien:

- **Unklare Hierarchie:** «Personen», «Diktate», «Betrieb» und «Auswertungen» gliedern zwar das Menü, aber «Weitere Einstellungen» versteckt Vorgaben, Systemeinstellungen und Modellwahl. Innerhalb von Seiten kommt derselbe Begriff nochmals vor. Eine eindeutige Ortsangabe fehlt.
- **Wechselnde Hauptaktionen:** «Regel hinzufügen» ist eine Petrolpille unter dem Titel, «Wort hinzufügen» sitzt als Bordeauxbutton zwischen Filtern, «Aktualisieren» steht an anderer Stelle. Gleichzeitig bleibt «Neue Aufnahme» dominant.
- **Uneinheitlicher Seitenbeginn:** Titelgrössen, Überschriftenebenen und Inhaltskanten variieren. Im Code beginnen Teile mit H1, H2 oder H3; die gemeinsame Verwaltungsüberschrift ist nur für Screenreader vorhanden.
- **Inhaltsbreite ohne Aufgabenbezug:** Kurze Auswahlfelder reichen über fast den gesamten Bildschirm; Statushinweise liegen in mehreren breiten Rahmen. Der Vorlageneditor besitzt dagegen verschachtelte Flächen und mehrere gleichzeitig sichtbare Änderungsgegenstände.
- **Zustände ohne gemeinsamen Vertrag:** «Keine Modelle», «Keine Wörter», «Nicht aktiviert» und «Nicht abrufbar» brauchen unterschiedliche Folgeschritte, wirken aber wie austauschbare Leertexte.

Die passende Verbesserung ist ein gemeinsamer Seitenaufbau mit klaren Speicher- und Aktionsgrenzen. Zusätzliche Karten, Schlagschatten oder gerahmte Navigation würden das Strukturproblem nicht lösen. Diese Bewertung ist eine begründete Gestaltungsanalyse der Bilder, keine gemessene Nutzerstudie. [S1, S2]

## 2. Vollständige Zuordnung der 22 Hauptziele

Die folgende Tabelle beschreibt den Zielentwurf. Die Routen und IDs folgen dem Register (`ADMIN_REGISTRY.json`, 22 Seiten inkl. `devices`). Die Gruppen und Blueprint-Zuordnung sind die Vorgabe. Die Detailinhalte und Unteransichten stehen zusätzlich in `ADMIN_PAGE_CONTENT.json`.

| Bestehende ID | Zielbeschriftung | Bestehende Route | Neuer Bereich | Blueprint |
|---|---|---|---|---|
| `users` | Benutzer | `/admin#/benutzer` | Personen & Zugriff | ABP-01 |
| `admin-pools` | Sekretariate | `/admin#/schreibkraefte-pools` | Personen & Zugriff | ABP-01 |
| `authors` | Diktierende | `/admin#/diktierende` | Personen & Zugriff | ABP-01 |
| `directory` | Verzeichnisabgleich | `/admin#/verzeichnis` | Personen & Zugriff | ABP-04 |
| `categories` | Kategorien | `/admin#/kategorien` | Diktat & Workflow | ABP-01 |
| `regex` | Regeln | `/admin#/regeln` | Diktat & Workflow | ABP-05 |
| `columns` | Spalten | `/admin#/spalten` | Diktat & Workflow | ABP-01 |
| `acceptance` | Abnahme je Diktat | `/admin#/abnahme` | Diktat & Workflow | ABP-02 |
| `vocabulary` | Wortschatz | `/admin#/wortschatz` | Sprache & Vorlagen | ABP-01 |
| `commands-templates` | Befehle und Vorlagen | `/admin#/befehle-vorlagen` | Sprache & Vorlagen | ABP-01 |
| `recording-templates` | Diktatvorlagen | `/admin#/system/diktatvorlagen` | Sprache & Vorlagen | ABP-03 |
| `asr-profiles` | Sprachprofile | `/admin#/sprachprofile` | Sprache & Vorlagen | ABP-01 |
| `jobs` | Verarbeitung | `/admin#/verarbeitung` | System & Verarbeitung | ABP-06 |
| `settings` | Systemeinstellungen | `/admin#/system/einstellungen` | System & Verarbeitung | ABP-02 |
| `models` | Modellwahl | `/admin#/system/modelle` | System & Verarbeitung | ABP-02 |
| `preferences` | Vorgaben | `/admin#/vorgaben` | System & Verarbeitung | ABP-02 |
| `import` | Import | `/admin#/import` | Integrationen | ABP-04 |
| `devices` | Diktiergeräte | `/admin#/diktiergeraete` | Integrationen | ABP-01 |
| `services` | Andere Dienste | `/admin#/system/andere-dienste` | Integrationen | ABP-04 |
| `stats` | Systemstatistik | `/admin#/system/statistik` | Protokolle & Auswertungen | ABP-06 |
| `activity` | Diktatverlauf | `/admin#/diktatverlauf` | Protokolle & Auswertungen | ABP-06 |
| `audit` | Systemprotokoll | `/admin#/system/audit` | Protokolle & Auswertungen | ABP-06 |

Die Navigation hat heute zwei technische Quellen: Klinik-Komponenten und Systemseiten; Register, Shell und Router nennen dieselben 22 IDs. Die neue Shell muss beide Mount-Wege abdecken. `#/aktivitaet` bleibt Alias für `#/diktatverlauf`; bekannte Weiterleitungen von `/#/verwaltung/…` sowie Queryparameter, Reload und Browserhistorie bleiben erhalten. [S2]

## 3. Fachliche Unterschiede, die beim Aufräumen erhalten bleiben

### Abnahme je Diktat

Der vorhandene Host lädt genau eine Diktat-ID und bearbeitet deren Abnahmeregel: erforderlich, einzelne Freigebende, Autorenpools und Ausnahmen. Er zeigt Entscheidungen und verwendet Versionsschutz. Die neue Bezeichnung «Abnahme je Diktat» macht diesen Scope sichtbar. Eine globale Freigaberichtlinie oder KIS-Signatur wird daraus nicht. Der heutige ID-Eingabeweg wird nicht durch einen behaupteten Livesuchdienst ersetzt. [S5]

### Regeln

Die Regeln weisen Metadaten anhand von Regex, Zielfeld, Ersetzung und Priorität zu. Eine Vorschau benötigt einen berechtigten Diktatkontext und Beispieltext. Die explizite Übernahme bindet den geprüften Snapshot an Regelversion und Input-Digest. Die UI-Neuanlage unterstützt Titel, Anmerkungen, Priorität und Frist. Das Backend kennt die entsprechenden englischen Aliasfelder; Kategorie gehört nicht dazu. Ersetzungen verwenden Python-Gruppenreferenzen, beispielsweise `\1`, nicht JavaScript-`$1`. Es handelt sich nicht um Sekretariat-Routing und nicht um eine freie klinische Textumschreibung. [S6]

### Diktatvorlagen und globale Anweisung

Je Aufnahmeart existieren Dokument-Markdown, Zusammenfassungsvorlage und optionaler Briefkopf. Diese Inhalte gehören zu einem gemeinsamen Aufnahmeart-Save und erzeugen eine neue Version. Die globale Zusammenfassungsanweisung hat eine eigene Speicheroperation. Alte Versionen werden als neue übernommen. Eine Layoutvereinheitlichung darf diese Transaktionsgrenzen nicht verwischen. [S3]

### Ressourcen-Befehle und Vorlagen

Befehle, Textbausteine und Ressourcen-Vorlagen haben einen eigenen fachlichen Kontext. Eine aktive System-DOCX-Vorlage kann als Briefkopf verwendet werden; sie wird weiterhin über die vorhandene Ressourcenverwaltung bereitgestellt. Die zusammengesetzte Oberfläche kennzeichnet Bausteine noch als nicht verfügbar, obwohl das Backend bereits Textblock-Routen besitzt. Das ist eine zu prüfende Anschlusslücke, kein Grund für eine zusätzliche erfundene API. [S7]

### Modelle, Sprachprofile und Systemeinstellungen

Die eigenständige Modellwahl konfiguriert CPU-ASR, GPU-ASR und Textmodell. Override und tatsächlich wirksamer Wert sind verschieden; kein aktives Modell kann trotz gespeichertem Namen ein gültiger angezeigter Zustand sein. Die Seite und API sind im vorhandenen Testvertrag Site-Admin vorbehalten. Systemeinstellungen enthalten andere Systemwerte mit typabhängigem Einzeleditor und einem Save pro Schlüssel sowie einen lesenden Modellkatalog. Sprachprofile/Training bleiben ein eigener Kontext. [S4, S8, S11]

### Vorgaben

Die Adminseite mountet zentrale Vorgaben: Presets und zentrale Arbeitsplatzsperren. Sie übergibt weder `recipientTarget` noch `workstationId`. Weitere persönliche oder arbeitsplatzbezogene Fähigkeiten im gemeinsam genutzten Modul belegen deshalb keine entsprechend vorhandene Admin-Unteransicht. Der Entwurf bleibt beim tatsächlich gemounteten Geltungsbereich. [S2, S8]

### Protokolle und Erhebung

Die Daten im Systemprotokoll sind lesend. «Hinweis schliessen» speichert jedoch separat die installationsweite Einstellung `audit_log_notice_dismissed`. Diktatverlauf/Statistik besitzt bearbeitbare Erhebungsvorgaben: aktiviert und Aufbewahrungsdauer je Art. Systemstatistik enthält ausser Kennzahlen auch «Stimmprofile prüfen» und «Referenz neu setzen». Letzteres ersetzt die bisherige Referenz und benötigt eine konkrete Bestätigung; es darf nicht als gewöhnlicher Refresh gestaltet werden. Diese unterschiedlichen Speicher- und Aktionsgrenzen bleiben erhalten. Nicht erhobene Werte bleiben «Nicht erhoben» statt 0. [S2, S8, S11]

### Diktiergeräte

Die Seite «Diktiergeräte» (`devices`, Route `/admin#/diktiergeraete`) liegt unter Integrationen neben dem Import. Sie verwaltet Bezeichnung, Personen-Zuordnung und Gerätevorgabe je getrennt nach Rückfrage. Kein Geräteauftrag und keine Übertragung starten aus dieser Oberfläche. Lesen und Ändern folgen dem Serverentscheid von `/api/admin/clinic/devices`; `read_only` blendet Aktionen aus. [S2, S11]

### Andere Dienste

Die Seite umfasst OpenCloud und die Identitätsintegration mit Keycloak/AD-Zuordnungen. Konfiguration, Verbindungszustand und wirksame Zuordnung sind getrennte Informationen. Bestehende Revisionsprüfungen und Konfliktantworten bleiben erhalten; ein unbekannter Status wird weder als verbunden noch als deaktiviert dargestellt. [S11]

## 4. Bestehende Rechte und Fehlersichtbarkeit

Der aktuelle Admin-Root versteckt Ziele nur bei bestätigter Verweigerung durch die vorhandenen Probes. Netzfehler und 404 lassen das bekannte Ziel erreichbar, damit dort der Fehler erklärt werden kann. Eine Vereinheitlichung darf daraus keine pauschale «nicht vorhanden»-Logik machen. [S2]

Ein Administratorrecht gewährt nicht pauschal Zugriff auf Diktate oder klinische Inhalte. Sichtbare Navigation ist kein Ersatz für serverseitige Autorisierung. Direkte URLs, APIs, lesende und schreibende Aktionen sind im echten Projekt gesondert zu prüfen. [S4, S9]

## 5. Bestehender Designstand

Manifest 1.1 und die flache Designkorrektur sind im geprüften aktuellen Repository bereits vorhanden. Der vorherige Designpatch gegen `6ef965…` ist für diesen neuen Auftrag keine passende Änderungsbasis. Dieses Paket liefert eine gezielte Admin-Ergänzung gegen `f943a2…`; bestehende Regeln und Release-Gates bleiben bestehen. [S10]

## 6. Quellen

Alle GitHub-Verweise sind auf den geprüften Commit gepinnt. `SOURCE_SNAPSHOT/SOURCE_METADATA.json` dokumentiert die gelesenen Originaldateien und ihre Git-Blob-Identitäten. Ein vorhandener Test ist ein Vertragsbeleg, kein Nachweis einer Ausführung in diesem Auftrag.

- **S1 – bereitgestellte Bilder:** `REFERENZEN/A1_Verzeichnis.webp`, `A2_Systemeinstellungen.webp`, `A3_Verzeichnis_weitere_Ansicht.webp`, `A4_Regeln.webp`, `A5_Wortschatz.webp`, `A6_Diktatvorlagen.webp`. Unveränderte Kopien der Nutzeranhänge.
- **S2 – Admin-Shell und Router:** [templates/admin.html](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/templates/admin.html), [Navigationstests](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/tests/clinic/test_admin_system_navigation.py).
- **S3 – versionierte Vorlagen:** [admin-recording-templates.js](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/static/js/clinic/admin-recording-templates.js), [routes_recording_templates.py](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/src/clinic/routes_recording_templates.py).
- **S4 – Modellwahl und Rolle:** [test_admin_task_models_page.py](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/tests/clinic/test_admin_task_models_page.py), [routes_task_models.py](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/src/clinic/routes_task_models.py).
- **S5 – Abnahme:** [acceptance-policy-ui.js](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/static/js/clinic/acceptance-policy-ui.js), [routes_acceptance_policy.py](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/src/clinic/routes_acceptance_policy.py).
- **S6 – Regeln:** [regex-ui.js](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/static/js/clinic/regex-ui.js), [routes_regex.py](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/src/clinic/routes_regex.py).
- **S7 – Ressourcen:** [compose-commands-templates.js](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/static/js/clinic/compose-commands-templates.js), [templates-ui.js](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/static/js/clinic/templates-ui.js), [routes_commands.py](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/src/clinic/routes_commands.py).
- **S8 – Vorgaben, Dienste und Erhebung:** [preferences-ui.js](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/static/js/clinic/preferences-ui.js), [admin-other-services.js](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/static/js/clinic/admin-other-services.js), [compose-activity.js](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/static/js/clinic/compose-activity.js).
- **S9 – Rechte-/Routenverträge:** [route_policy.py](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/src/clinic/route_policy.py), [route_policy_admin.py](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/src/clinic/route_policy_admin.py).
- **S10 – bestehende Arbeits-/Designregeln:** [AGENTS.md](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/AGENTS.md), [Design-Manifest](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/docs/design/DESIGN_MANIFEST.md).
- **S11 – ergänztes vollständiges Seiteninventar:** `ADMIN_REGISTRY.json` und `ADMIN_PAGE_CONTENT.json` enthalten für alle 22 Hauptseiten (inkl. `devices` / Diktiergeräte) die präzisen Quellpfade und Stellen. Systemstatistik, Einzeleinstellungen und installationsweite Protokollhinweise stammen aus [templates/admin.html](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/templates/admin.html); Identitätsintegration aus [admin-keycloak.js](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/static/js/clinic/admin-keycloak.js); Modellstatus aus [admin-task-models.js](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/static/js/clinic/admin-task-models.js); erlaubte Metadatenfelder aus [presets.py](https://github.com/joehomeskillet/ploudrli/blob/f943a2a85269fc877cda3d261aa0aa392f357a33/src/clinic/presets.py); Diktiergeräte aus `compose-devices.js` / `compose-devices-model.js`.
