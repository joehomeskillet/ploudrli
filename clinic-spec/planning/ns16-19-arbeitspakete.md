# NS-16 bis NS-19 – Arbeitspakete (nur Planung)

Stand: 6. Dezember 2026. Branch `docs/ns16-19-arbeitspakete`.  
Quelle: [next-steps-2026-12-05.md](next-steps-2026-12-05.md) (NS-16 = P04, NS-17 = P08, NS-18 = P09, NS-19 = P06/P11/P07).  
Kein Produktcode. Kein Statuswechsel in `backlog.json` oder `tests/acceptance.json`.

Aufwand: **S** ≈ bis 80 Zeilen / 1–2 Dateien oder kurze Prüfung. **M** ≈ 80–250 Zeilen / 2–4 Dateien. **L** = darüber oder Labor/Hardware.

## 1. Gesamt-Ist-Stand

| NS | Backlog | Paritätsmatrix (`implementation_status`) | Akzeptanztests | Code-Lage |
|---|---|---|---|---|
| **NS-16 P04** | `not_started` | CFG-001…005 alle `implemented`, `parity_result` = `not_run` | BT-CFG-001…005 alle `not_run` | Module und UI vorhanden |
| **NS-17 P08** | `not_started` | 8× `implemented`, COR-001/005 `partial` | BT-COR-001…010 alle `not_run` | Schreibplatz, Anker, Tempo, Pedal-UI vorhanden |
| **NS-18 P09** | `not_started` | 7× `implemented`, VOC-003 `partial` | BT-VOC-001…008 alle `not_run` | Wortschatz, Befehle, Training-UI vorhanden |
| **NS-19 P06** | `not_started` | 3× `implemented`, 5× `partial` | BT-LIVE-001…008 `not_run`; X4-008 `not_run` | Live-Sitzung, Entwürfe, TTS vorhanden |
| **NS-19 P11** | `in_progress` (1/13: X4-015 `passed`) | 3× `implemented`, 7× `partial` | BT-EXP-001…010 `not_run`; X4-016/023 `not_run` | Ausgabe DOCX/ODT/RTF/Clipboard vorhanden |
| **NS-19 P07** | `not_started` | 7× `implemented`, IMP-007/009/010 `partial` | BT-IMP-001…010 `not_run`; X4-004 `not_run` | Importzentrale und Agent-Kanal vorhanden |

Abhängigkeiten laut Backlog: P04→P01; P08→S04/P05; P09→P01/P04/P06; P06→P03/P05/S06; P11→P03/P04/P08; P07→S07/P01/S06.

Entschiedene Abweichungen (nicht neu fragen): F7 / OSD-Q-13 (kein Dokumentimport in den Schreibplatz), OSD-Q-EDITOR (kein Rich-Text-Schreibmodus), OSD-Q-05 (keine KIS-Ausgabe), OSD-Q-10 (kein Dokument-ohne-Audio), OSD-Q-11 (kein Mail), OSD-Q-18 (Decoder-Negativliste bleibt Capability-offen), OSD-OQ-4/5 (keine PIN, keine Aufnahmeverschlüsselung).

---

## 2. NS-16 – Zentrale Vorgaben, Vorlagen, Metadaten (P04)

### 2.1 Ist-Stand

**Nutzen:** Einheitliche Vorgaben für alle Standorte, ohne IT vor Ort.

**Server (`src/clinic/`):** `presets.py`, `routes_templates.py`, `routes_regex.py`, `routes_categories.py`, `routes_columns.py`, `routes_metadata_fields.py`, `routes_recording_templates.py`, `recording_templates.py`, `docx_template.py`, `metadata_changes.py`, `list_layout.py`, `workflow_metadata.py`, `text_blocks.py`.

**UI (`static/js/clinic/`):** `templates-ui.js`, `regex-ui.js`, `categories-ui.js`, `columns-ui.js`, `metadata-edit-ui.js`, `admin-recording-templates.js`, `compose-commands-templates.js`, `compose-settings.js`.

**Tests (Auszug):** `tests/clinic/test_presets.py`, `test_wp_templates_api.py`, `test_wp_template_export_api.py`, `test_wp_regex_api.py`, `test_wp_categories_api.py`, `test_wp_columns_api.py`, `test_wp_metadata_fields_api.py`, `test_tpl_*.py`, `test_list_layout.py`, `test_metadata_changes.py`.

**Offen:** Alle fünf BT-CFG `not_run`. Backlog hinkt dem Code nach (`not_started` trotz Matrix `implemented`). Keine Hardware-Blocker. Abhängigkeit P01 (Pools/Rechte) für Pool-Vorlagen und zentrale Sperren.

### 2.2 Arbeitspakete

| ID | Ziel | Dateien (typisch) | Akzeptanz | Tests | Abhängig | Blocker | Aufwand | Hot-File-Konflikt |
|---|---|---|---|---|---|---|---|---|
| **NS-16a** | Herkunft zentral/lokal je Vorgabe sichtbar; Abbrechen verwirft nur neue Änderung (PAR-CFG-001) | `presets.py`, `compose-settings.js` oder Admin-Einstellseite | Admin sieht Herkunft; Neustart stellt zentrale Werte wieder her; lokale Werte bleiben wo erlaubt | BT-CFG-001; `test_presets.py` | P01 | – | M | `compose-settings.js` |
| **NS-16b** | Benutzer-/Poolvorlagen mit Anzeigename, Anmerkung, Einfügemarke; Serverkopie ohne Ursprungsdatei (PAR-CFG-002) | `routes_templates.py`, `templates-ui.js` | Vorlage nutzbar ohne externe Datei; Zuordnung User/Pool | BT-CFG-002; `test_wp_templates_api.py` | P01 | – | M | `templates-ui.js` |
| **NS-16c** | Versandkategorien als Sets; Pflichtabfrage Recorder/Client; Wirkung auf Anmerkung (PAR-CFG-003) | `routes_categories.py`, `categories-ui.js` | Pflichtset blockiert Start ohne Angabe; keine klinische ID aus Kategorie | BT-CFG-003; `test_wp_categories_api.py` | P01 | – | M | – |
| **NS-16d** | Regex-Regeln Titel/Anmerkung/Dringlichkeit/Frist mit Vorschau und Textgrenze; keine Integrations-IDs (PAR-CFG-004) | `routes_regex.py`, `regex-ui.js` | Vorschau = Anwendungscode; Timeout/Grenze; ID-Ziele abgewiesen | BT-CFG-004; `test_wp_regex_api.py` | – | – | M | `regex-ui.js` |
| **NS-16e** | Zusätzliche Metadatenspalten und Zeit-/Namensformat in der Diktatliste (PAR-CFG-005) | `routes_columns.py`, `columns-ui.js`, `list_layout.py` | Spalten aus konfigurierten Feldern; XML ohne externe Entitäten | BT-CFG-005; `test_wp_columns_api.py`, `test_list_layout.py` | – | – | M | `columns-ui.js` |
| **NS-16f** | Software-Abnahmewelle: ACC-Knoten und Belege für BT-CFG-001…005 (ohne Originalreferenzlabor) | `clinic-spec/evidence/acceptance/*`, ggf. dünne ACC-Harness-Datei | Jeder BT hat Softwarebeleg oder ehrliche Laborlücke; `passed` nur mit Ausgabe | BT-CFG-001…005 | NS-16a…e | Referenzlabor für 1:1 | M | – |

---

## 3. NS-17 – Korrekturparität (P08)

### 3.1 Ist-Stand

**Nutzen:** Schreibkräfte korrigieren schneller (Anker, Tempo, Pedalmodi).

**Server:** `correction.py`, `correction_modes.py`, `alignment.py`, `alignment_tokens.py`, `playback_tempo.py`, `playback_gain.py`, `routes_correction.py`, `routes_alignment.py`, `unicode_anchor_map.py`, `recognition_marks.py`.

**UI:** `compose-correction.js` (sehr gross), `correction-editor-ui.js`, `correction-alignment-ui.js`, `correction-modes-ui.js`, `correction-waveform-ui.js`, `correction-audio-panel.js`, `playback-tempo-ui.js`, `playback-gain-ui.js`, `pedal-ui.js`, `pedal-webhid.js`, `alignment-binding.js`, `key-bindings-ui.js`.

**Tests:** `test_correction.py`, `test_correction_modes.py`, `test_cor_backstep_browser.py`, `test_cor_tempo_browser.py`, `test_cor_waveform_controls_browser.py`, `test_cor_named_indices_browser.py`, `test_playback_tempo.py`, `test_playback_gain.py`, `test_wp_v8_alignment_*.py`, `test_sdict_audio_anchors.py`.

**Partial / Lücken:**
- **PAR-COR-001:** Dokumentladen vom Datenträger entfällt (F7, OSD-Q-13). Offen: frei positionierbarer Player + Vorlagenwahl ohne Dateiimport; Gap nennt P-127/SA-04.
- **PAR-COR-005:** Zeitrücksprung belegt (P-145); Wortzahl-Rücksprung und physisches Pedal/`not_run` laut PROGRESS.

**Owner:** F7 bereits empfohlen und spezifiziert (nein zu DOCX-Laden). Keine neue Owner-Frage.

### 3.2 Arbeitspakete

| ID | Ziel | Dateien | Akzeptanz | Tests | Abhängig | Blocker | Aufwand | Hot-File |
|---|---|---|---|---|---|---|---|---|
| **NS-17a** | COR-001 Webumfang: Player + Benutzer-/Poolvorlage; Dokumentimport bleibt aus (OSD-Q-13) | `correction.py` oder `routes_correction.py`, `correction-editor-ui.js` / Vorlagenwahl | Schreibkraft öffnet Vorlage; kein Datei-Upload-Dialog für DOCX; Player frei im Schreibplatz | BT-COR-001 (Webteil); Scope-Hinweis in Evidenz | P05 | – | M | `compose-correction.js` meiden; Editor-UI bevorzugen |
| **NS-17b** | Wortzahl-Rücksprung nur bei belegten Wortankern (Rest PAR-COR-005) | `correction_modes.py`, `correction-modes-ui.js` | Modi stop/continue; Wort-Backstep nur mit Anker, sonst Zeit | BT-COR-005; `test_cor_backstep_browser.py` erweitern | Ankerdaten (Alignment) | – | M | `correction-modes-ui.js` |
| **NS-17c** | Tempo 0,5×–2× und Normaltempo; Tastaturvor-/rück (PAR-COR-004 Abnahme) | `playback_tempo.py`, `playback-tempo-ui.js` | Tempo an Audiozeit; Rechtsklick Normal; Belegdatei | BT-COR-004; `test_cor_tempo_browser.py` | – | – | S | – |
| **NS-17d** | Wellenform skalieren/ausblenden und Erkennungsmarken (PAR-COR-003) | `correction-waveform-ui.js`, `recognition_marks.py` | Marken Herkunft sichtbar; Skalierung ohne Audioänderung | BT-COR-003; `test_cor_waveform_controls_browser.py` | – | – | S–M | – |
| **NS-17e** | Ankerstabilität bei Tippen/Verschieben (PAR-COR-002) Regression | `alignment_tokens.py`, `correction-alignment-ui.js` | Anker folgen Edit; getippter Text ohne Fake-Audio | BT-COR-002; Alignment-Tests | – | – | M | `correction-alignment-ui.js` |
| **NS-17f** | Pedal-/WebHID-Modi: synthetisch ok, physisches Pedal Labor (PAR-COR-004/005 Laborteil) | `pedal-ui.js`, `pedal-webhid.js`, Laborprotokoll | Synthetische Events grün; physisch in NS-05 | BT-COR-004/005 Labor | NS-05 (Gerätelabor) | Pedal-Hardware | S (Code) / M (Labor) | – |
| **NS-17g** | Indizes, Autosave-Position, AGC, Undo/Vokabular-Vormerk, keine ASR am Schreibplatz (COR-006…010) – Abnahmebündel | vorhandene Module; Evidenz | Je Anforderung Softwarebeleg oder ehrliche Lücke | BT-COR-006…010 | – | – | M | `compose-correction.js` nur lesen |

---

## 4. NS-18 – Wortschatz, Befehle, Aussprache (P09)

### 4.1 Ist-Stand

**Nutzen:** Weniger Korrekturen bei Fachwörtern.

**Server:** `vocabulary.py`, `negative_lexicon.py`, `caution_words.py`, `voice_command_runtime.py`, `pronunciation_training.py`, `routes_vocabulary.py`, `routes_vocabulary_review.py`, `routes_commands.py`, `routes_training.py`, `text_blocks.py`.

**UI:** `vocabulary-ui.js`, `vocabulary-review-ui.js`, `voice-commands-ui.js`, `compose-vocabulary.js`, `correction-vocabulary-ui.js`, `compose-commands-templates.js`.

**Tests:** `test_wp_vocabulary_api.py`, `test_wp_vocabulary_review_api.py`, `test_wp_commands_api.py`, `test_wp_voice_command_runtime.py`, `test_wp_pronunciation_training.py`, `test_wp_negative_lexicon.py`, `test_par_negative_lexicon_capability.py`, `test_par_caution_list_admin.py`, `test_par_text_blocks.py`, `test_wp_training_*.py`.

**Partial:** PAR-VOC-003 – Decoder-Unterdrückung laut OSD-Q-18 Capability unavailable; Anforderung bleibt offen. **G-ASR-PARITY** blockiert Wirksamkeitsnachweis (Live/Phonetik/Negativliste/Training).

### 4.2 Arbeitspakete

| ID | Ziel | Dateien | Akzeptanz | Tests | Abhängig | Blocker | Aufwand | Hot-File |
|---|---|---|---|---|---|---|---|---|
| **NS-18a** | Persönliche/Pool-Wortlisten written/spoken pflegen (PAR-VOC-001) | `vocabulary.py`, `vocabulary-ui.js` | Getrennte Listen; Version/Status | BT-VOC-001; `test_wp_vocabulary_api.py` | P01 | – | M | `vocabulary-ui.js` |
| **NS-18b** | Import/Export Textlisten Roundtrip (PAR-VOC-002) | `routes_vocabulary.py`, `vocabulary-ui.js` | Preview, Duplikatregel, UTF-8; nur neue Testlisten | BT-VOC-002 | NS-18a | – | S–M | `vocabulary-ui.js` |
| **NS-18c** | Vorbehaltsliste und Sitzungsende-Prüfung (PAR-VOC-004/005) | `routes_vocabulary_review.py`, `vocabulary-review-ui.js` | Prüfer entscheidet; Abbruch = pending | BT-VOC-004/005; Review-API-Tests | P01 | – | M | – |
| **NS-18d** | Suche und Markierung → Phrase (PAR-VOC-006) | `vocabulary-ui.js`, `correction-vocabulary-ui.js` | prefix/suffix/contains; Markierung als Vorschlag | BT-VOC-006 | NS-18a | – | S | – |
| **NS-18e** | Befehle/Textbausteine web-sicher, exportierbar (PAR-VOC-008) | `routes_commands.py`, `voice-commands-ui.js`, `text_blocks.py` | before/after nur erlaubte Webaktionen; kein Shell/eval | BT-VOC-008; `test_wp_commands_api.py` | P04 (Bausteine) | – | M | `compose-commands-templates.js` |
| **NS-18f** | Aussprache/Phonetik: Capability ehrlich melden und trainieren wo Engine kann (PAR-VOC-007) | `pronunciation_training.py`, Training-UI/Routen | Keine leeren Knöpfe; Vorlesen ≠ Training; Beleg Engine | BT-VOC-007; `test_wp_pronunciation_training.py` | P06 (TTS/Live) | **G-ASR-PARITY** für volle Wirkung | M | – |
| **NS-18g** | Negativliste: Persistenz/Reaktivierung UI; Decoderwirkung als Capability-Lücke führen (PAR-VOC-003) | `negative_lexicon.py`, kurze UI/Hinweis | UI und Speicherung; keine Behauptung Decoder-Suppression | BT-VOC-003 bleibt offen bis Engine-Nachweis | – | **G-ASR-PARITY**, OSD-Q-18 | S | – |

---

## 5. NS-19 – Live (P06), Ausgabe (P11), Importzentrale (P07)

### 5.1 Ist-Stand Live (P06)

**Server:** `live_session.py`, `live_drafts.py`, `live_phrases.py`, `live_commit.py`, `live_asr_adapter.py`, `live_asr_transport.py`, `live_reconnect.py`, `routes_live.py`, `routes_live_drafts.py`, `routes_live_stream.py`, `local_tts.py`, `local_tts_engine.py`.

**UI:** `compose-live.js`, `live-session-ui.js`, `live-capture-ui.js`, `live-drafts-ui.js`, `live-binding-ui.js`, `live-float-ui.js`, `live-handoff-ui.js`, `live-transfer-ui.js`, `read-aloud-ui.js`.

**Tests:** `test_wp_live_*.py`, `test_audit_live_*.py`, `test_live_session.py`, `test_live_silence_gate.py`, `test_wp_local_tts.py`, `test_audit_live_tts_browser.py`.

**Partial / WG:** LIVE-002/006/007 offene Webkonflikte (WG-LIVE-*); LIVE-003 Recovery-API da, UI-Anschluss laut PROGRESS offen; LIVE-005 Rich-Text per OSD-Q-EDITOR gestrichen (Wortanker-Editor bleibt).

Verwandte Folgepakete ausserhalb dieses Schnitts: NS-01 (kein erfundener Text bei Stille), NS-02 (Warterückmeldung).

### 5.2 Ist-Stand Ausgabe (P11)

**Server:** `output.py`, `export.py`, `output_rtf.py`, `odt_export.py`, `odt_output.py`, `document_docx.py`, `clipboard_ledger.py`, `routes_output.py`, `routes_clipboard.py`, `bundle_store.py`, `original_audio_output.py`, `output_destinations.py`, `output_preferences.py`.

**UI:** `compose-output.js`, `clipboard-ui.js`, `document-ui.js`, `finish-options-ui.js`.

**Tests:** `test_output.py`, `test_output_rtf.py`, `test_wp_output_*.py`, `test_wp_clipboard_api.py`, `test_wp_docx_bookmarks.py`, `test_odt_export.py`, `test_wp_v8_output_browser.py`; X4-015 `passed`.

**Partial / WG:** EXP-004/005/007/009/010 Webkonflikte; EXP-001 Mehrfachziele + OSD-Q-05 (kein KIS); EXP-008/010 durch OSD-Q-10/13 stark eingeschränkt.

### 5.3 Ist-Stand Import (P07)

**Server:** `import_centre.py`, `import_source_config.py`, `import_visibility.py`, `ingest.py`, `batch_ingest.py`, `web_ingest.py`, `routes_imports_web.py`, `routes_import_sources_web.py`, `routes_batch_import.py`, `agent_channel.py`, `agent_channel_ingest.py`.

**UI:** `compose-import.js`, `batch-import-ui.js`, `import-source-routing.js`.

**Tests:** `test_import_centre.py`, `test_ingest.py`, `test_wp_import_*.py`, `test_wp_v8_import_*.py`, `test_wp_batch_*.py`, `test_dropfolder_rules.py`, `test_acc_11_import_identity_eol.py`, `test_acc_12_agent_boundaries_recovery.py`.

**Partial:** IMP-007 Dokumentteil gestrichen (OSD-Q-13), Audio bleibt; IMP-009/010 Geräte schreiben → Gerätedienst/DM (NS-22…24), WG offen.

### 5.4 Arbeitspakete Live

| ID | Ziel | Dateien | Akzeptanz | Tests | Abhängig | Blocker | Aufwand | Hot-File |
|---|---|---|---|---|---|---|---|---|
| **NS-19a** | Phrase-Recovery-UI an bestehende Recovery-API (PAR-LIVE-003 Rest) | `live-drafts-ui.js` oder `compose-live.js`-Ausschnitt, Anbindung `routes_live_drafts.py` | Nach Neustart Entwürfe/Phrasen/Audio abrufbar | BT-LIVE-003; `test_audit_live_recovery_browser.py` | P05 | – | M | `compose-live.js` |
| **NS-19b** | Webbindung Entwurf sichtbar umschalten (Alternative WG-LIVE-006/007) | `live-binding-ui.js`, `live-float-ui.js` | Bindungszustand sichtbar; keine OS-Fenstersteuerung behauptet | BT-LIVE-006/007 Webteil; Binding-Browser-Tests | – | WG bleibt `open` | S–M | – |
| **NS-19c** | Bewusster Clipboard-/Datei-Transfer aus Live (Alternative WG-LIVE-002) | `live-transfer-ui.js`, ggf. Clipboard-Pfad | Transfer nur nach Nutzeraktion; kein Fremdfenster | BT-LIVE-002 Webteil | – | WG-LIVE-002 | S | – |
| **NS-19d** | Lokales TTS Vorlesen Stimme/Tempo (PAR-LIVE-008) | `local_tts.py`, `read-aloud-ui.js` | Fehlende DE-Stimme als Fehler; konfigurierbare Geschwindigkeit | BT-LIVE-008; TTS-Browser-Tests | – | – | S | – |
| **NS-19e** | X4-008 späte Live-Events Softwarebeleg | Live-Stream/Commit-Tests + Evidenz | Belegdatei; Status nur mit Ausgabe | X4-008 | – | – | S | – |
| **NS-19f** | Mehrere Entwürfe Laden/Wechseln/Verwerfen (PAR-LIVE-004 Abnahme) | `live_drafts.py`, `live-drafts-ui.js` | Keine Autorenvermischung; Schliessen fragt | BT-LIVE-004 | – | – | S | `live-drafts-ui.js` |

### 5.5 Arbeitspakete Ausgabe

| ID | Ziel | Dateien | Akzeptanz | Tests | Abhängig | Blocker | Aufwand | Hot-File |
|---|---|---|---|---|---|---|---|---|
| **NS-19g** | Mehrere benannte DeliveryTargets ohne KIS (PAR-EXP-001 Rest / OSD-Q-05) | `output_destinations.py`, `output_preferences.py`, `finish-options-ui.js` | Mehrere Ziele unabhängig committed/failed; kein KIS-Pfad | BT-EXP-001 Webteil; Destination-Tests | P04 | G-KIS für echte KIS | M | `compose-output.js` meiden wo möglich |
| **NS-19h** | Zwischenablage plain/RTF und RTF-Datei (PAR-EXP-002/003) | `clipboard_ledger.py`, `clipboard-ui.js`, `output_rtf.py` | Explizite Aktion; Roundtrip Format | BT-EXP-002/003 | – | – | S–M | – |
| **NS-19i** | DOCX aus Vorlage/Textmarken Download (PAR-EXP-004 Webteil) | `document_docx.py`, `docx_template.py`, Ausgabe-UI | DOCX gültig; kein offenes Word steuern | BT-EXP-004 Web; `test_wp_docx_bookmarks.py` | P04 Vorlagen | WG-EXP-004; Labor Word = NS-06 | M | – |
| **NS-19j** | ODT aus Vorlage Download (PAR-EXP-005 Webteil) | `odt_output.py`, `odt_export.py` | ODT gültig; kein Writer steuern | BT-EXP-005 Web; ODT-Tests | P04 | WG-EXP-005 | M | – |
| **NS-19k** | Dateiname/Kollision/Workflowablage (PAR-EXP-006 Abnahme) | `output.py` / Destinations, `compose-output.js`-Ausschnitt | Platzhalter; Download ≠ «auf Datenträger gespeichert» vortäuschen | BT-EXP-006 | – | – | S | `compose-output.js` |
| **NS-19l** | Originalaudio-Download berechtigt (PAR-EXP-009 Audio; Mail gestrichen) | `original_audio_output.py`, Ausgabe-UI | Recht geprüft; kein EML/Mail | BT-EXP-009 Audio-Teil | – | WG-EXP-009 Mail | S | – |
| **NS-19m** | X4-016 Arbeitsstand vs. final; X4-023 Paketbindung Softwarebelege | Output-/Bundle-Tests + Evidenz | Belege; `passed` nur mit Ausgabe | X4-016, X4-023 | P08 Textstand | – | M | – |

### 5.6 Arbeitspakete Importzentrale

| ID | Ziel | Dateien | Akzeptanz | Tests | Abhängig | Blocker | Aufwand | Hot-File |
|---|---|---|---|---|---|---|---|---|
| **NS-19n** | Geräteliste und Status in Importzentrale (PAR-IMP-001 Web) | `import_centre.py`, `compose-import.js`-Ausschnitt | Geräte/Dateien sichtbar; Typfilter | BT-IMP-001 Web; `test_import_centre.py` | S07 Simulator | Echtes Gerät = NS-05 | M | `compose-import.js` |
| **NS-19o** | Autorauflösung Geräte-ID / Header; unklar → bewusste Wahl (PAR-IMP-002) | `author_resolution.py` / Import-Wire, Import-UI | Kein Login-Fallback; manuelle Wahl | BT-IMP-002; Author-Wire-Tests | P01 | – | M | – |
| **NS-19p** | Mehrfachversand Metadaten tri-state (PAR-IMP-003) | Batch-Routen, `batch-import-ui.js` | Pro-Datei Ergebnis; kein atomarer Stapel-Erfolg | BT-IMP-003 | – | – | M | – |
| **NS-19q** | Autosend + EOL-Filter getrennt (PAR-IMP-004) | `eol_filter.py`, `autosend_evaluator.py`, Quellen-UI | Defaults dokumentiert; Filter unabhängig | BT-IMP-004; EOL/Autosend-Tests | – | – | S–M | – |
| **NS-19r** | Dropfolder-Regeln Mehrfachpfade (PAR-IMP-008) | `dropfolder_rules.py`, `import_source_config.py`, Quellen-UI | Non-recursive Default; Priorität/Sprache/ASR | BT-IMP-008; Dropfolder-Tests | S07 | – | M | – |
| **NS-19s** | Audio-Webimport WAV/DSS/DS2/AMR Mehrfach (PAR-IMP-007 Audio; Dokumente aus) | `web_ingest.py`, Import-UI | Codecs validiert; Dateinamen erhalten; kein Dokumentimport | BT-IMP-007 Audio-Teil | – | OSD-Q-13 Dokumente | M | – |
| **NS-19t** | Inventar lesen / Firmware vergleichen Anzeige (PAR-IMP-009/010 Leseteil) | Geräte-Admin-Views, Firmware-Katalog-UI | Lesen und Vergleich; Schreiben nur Gerätedienst | BT-IMP-009/010 Leseteil | DM-Code | Schreiben = NS-22…24; WG offen | S–M | – |
| **NS-19u** | X4-004 Löschung falscher Quelle Softwarebeleg | Import-Löschpfad-Tests + Evidenz | Beleg; Geräteabnahme getrennt | X4-004 | P-263 vorhanden | Laborgerät | S | – |

---

## 6. Reihenfolge und Parallelisierung

### Welle A – sofort parallel (keine äusseren Blocker, geringe Hot-File-Überlappung)

1. **NS-16c** Kategorien  
2. **NS-16d** Regex  
3. **NS-16e** Spalten  
4. **NS-17c** Tempo  
5. **NS-17d** Wellenform  
6. **NS-18a** Wortlisten (nach P01-Stand)  
7. **NS-18c** Vorbehalt/Sitzung  
8. **NS-19d** TTS  
9. **NS-19h** Clipboard/RTF  
10. **NS-19l** Originalaudio-Download  
11. **NS-19q** Autosend/EOL  
12. **NS-19e / NS-19u / NS-19m** X4-Softwarebelege  

### Welle B – nach Welle A oder mit leichter Abhängigkeit

1. **NS-16a / NS-16b** zentrale Vorgaben und Vorlagen (P01)  
2. **NS-17b** Wort-Backstep  
3. **NS-17e** Ankerstabilität  
4. **NS-18b / NS-18d / NS-18e** Import/Suche/Befehle (18e nach P04-Bausteinen)  
5. **NS-19a** Phrase-Recovery-UI  
6. **NS-19b / NS-19c** Webbindung und Transfer  
7. **NS-19g / NS-19i / NS-19j** DeliveryTargets, DOCX, ODT  
8. **NS-19n / NS-19o / NS-19p / NS-19r / NS-19s** Importzentrale  

### Welle C – Blocker oder Labor

| Paket | Blocker |
|---|---|
| NS-16f, NS-17g, Abnahmewellen BT | Referenzlabor / Original-BT |
| NS-17f Pedal physisch | NS-05 Gerätelabor |
| NS-18f / NS-18g Decoder- und Trainingswirkung | **G-ASR-PARITY** |
| NS-19t Schreiben Geräte | NS-22 SDK, NS-23/24 DM |
| NS-19i Labor Word / NS-19j Writer | NS-06 |
| P07 Gesamtabnahme Gerät | S07 + NS-05 |

### Hot-File-Regeln

Gleichzeitig höchstens **ein** Schreibpaket auf:

- `static/js/clinic/compose-correction.js`
- `static/js/clinic/compose-live.js`
- `static/js/clinic/compose-import.js`
- `static/js/clinic/compose-output.js`
- `static/js/clinic/compose-settings.js`
- `static/js/clinic/vocabulary-ui.js`

Bevorzugt ausschnittweise Module (`correction-*-ui.js`, `live-*-ui.js`, …) statt der Compose-Monolithen.

---

## 7. Owner-Fragen

Nur wo die Spezifikation wirklich offen ist. Bereits Entschiedenes nicht neu fragen.

| Nr. | Frage | Empfehlung | Betrifft |
|---|---|---|---|
| **O1** | PAR-EXP-010: Bleibt der Web-Upload eines Dokuments mit bewusst gewählter Audiositzung im Scope, obwohl OSD-Q-10/13 Dokument-ohne-Audio und Dokumentimport ausschliessen? | Nur gebundene bestehende Audiofassung erlauben; dokument-only und natives Add-in bleiben draussen; WG-EXP-010 bleibt `open`. | NS-19 (P11) |
| **O2** | Sollen die Backlog-Status von P04/P06/P07/P08/P09 an die Matrix (`implemented`/`partial`) angeglichen werden, sobald Softwarebelege vorliegen (ohne BT `passed`)? | Ja, in einem eigenen Nachführpaket (ähnlich NS-09), getrennt von Code. | alle |

Nicht neu fragen: F7, OSD-Q-05/10/11/13/18/EDITOR, OQ-4/5, WG-WP-03 «nicht bauen».

---

## 8. Quellen

- [next-steps-2026-12-05.md](next-steps-2026-12-05.md)
- `planning/backlog.json` (P04, P06, P07, P08, P09, P11)
- `planning/parity-matrix.json` (PAR-CFG/LIVE/IMP/COR/VOC/EXP)
- `planning/web-parity-gaps.json` (WG-LIVE-*, WG-IMP-*, WG-EXP-*)
- `planning/owner-scope-deviations.json`
- `planning/blockers.json` (G-ASR-PARITY, G-KIS, …)
- `tests/acceptance.json`
- `clinic-spec/CLAUDE.md`, `PROGRESS.md`
- Code unter `src/clinic/` und `static/js/clinic/` wie oben
