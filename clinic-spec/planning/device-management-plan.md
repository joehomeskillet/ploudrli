# Plan: Geräteverwaltung über den Windows-Client

Stand 4. Dezember 2026. Basis `f943a2a85269fc877cda3d261aa0aa392f357a33` (Branch `docs/plan-device-management`, abgezweigt von `fork/dev`). Der Owner hat den Plan am 4. Dezember 2026 freigegeben (Welle 1). Die Textvorschläge in [Abschnitt 5](#5-anpassungsvorschlag-für-regeln-und-konfliktregister) sind mit [DM-00](#dm-00) angewendet. Der Plan ändert kein Produktverhalten. WG-IMP-009 und WG-IMP-010 bleiben `open`. BT-IMP-009 und BT-IMP-010 bleiben `not_run`.

## Owner-Entscheide zum Plan (4. Dezember 2026, verbindlich)

Diese Entscheide ersetzen abweichende Empfehlungen. Die Abschnitte unten sind entsprechend nachgeführt.

| Punkt | Entscheid |
|---|---|
| Freigabe | Plan freigegeben, Welle 1. |
| OQ-3 | Das Philips-SDK wird beantragt. Den Antrag stellt die Klinik oder ihre IT, nicht Ploudrli. Textvorlage: [philips-sdk-antrag.md](../../docs/devices/philips-sdk-antrag.md). |
| OQ-4 | Keine PIN. PIN-Felder, PIN-Speicherung und die Einstellung «Sperre mit PIN» entfallen. |
| OQ-8 | Die Vorgabe wird **automatisch** übertragen, sobald ein Gerät an einem Südhang-Arbeitsplatz angeschlossen wird: mit Audit, Sicherung vorher, Vergleich nachher und Abbruch bei Fehler. |
| OQ-1 | Laborgerät: SpeechMike / LFH 9600 (4. Dezember 2026, 19:52 Uhr). |
| OQ-2 | Keine SpeechExec-Enterprise- oder Remote-Device-Manager-Lizenz, kein Händlervertrag (19:52 Uhr). |
| OQ-5 | Aufnahmeverschlüsselung **nie** (19:52 Uhr). |
| OQ-6 | Eine Administratorin oder ein Administrator gibt Gerätesoftware frei. Rollout zuerst an markierten IT-Arbeitsplätzen (19:52 Uhr). |
| OQ-7 | Das Laborgerät enthält nur Testaufnahmen. Zurücksetzen über den Herstellerweg ist erlaubt (19:52 Uhr). |
| OQ-9 | Weg C ist als Übergang akzeptiert (19:52 Uhr). |

PAR-IMP-009 nennt «Aufnahmeverschlüsselung» und «PIN/Sperrregeln». Die PIN-Teilklausel (OQ-4) und die Aufnahmeverschlüsselung (OQ-5) werden nicht umgesetzt. Beide sind in [owner-scope-deviations.json](owner-scope-deviations.json) eingetragen (OSD-OQ-4, OSD-OQ-5). WG-IMP-009 und WG-IMP-010 bleiben `open`.

**Noch nicht nachgeführt zu OQ-5.** Stellen weiter unten, die Aufnahmeverschlüsselung, das Verschlüsselungskennwort oder `clinic_device_secret` planen, sind überholt. Der Entscheid in dieser Tabelle geht vor. Diese Teile werden nicht gebaut.

**Auslöser.** Owner-Entscheide vom 4. Dezember 2026, 17:26 Uhr (Register `.claude/state/acc-evidence/OWNER_QUESTIONS.json`):

- **O-WG-06:** «Ploudrli soll Gerätepflege (Autorenliste, PIN, Verschlüsselung, Energiesparen, Firmware) übernehmen, wenn möglich; der Windows-Client darf dafür erweitert werden. Owner bringt nächste Woche ein Diktiergerät mit (Labor).»
- **O-WG-09:** «Windows-App ist auf jedem Südhang-Gerät installiert und ist der Client, der Diktate abholt; Client und Server kommunizieren über REST-API; Geräteverwaltung im Admin-Menü mit Benutzerzuordnung.»

Beide Entscheide heben für den Geräteumfang die bisherige Grenze «Agent nur Import, kein HID-Control, kein Firmwareflash» auf (`AGENTS.md` «Hard boundaries», [clinic-spec/CLAUDE.md](../CLAUDE.md) §1, V4-005 und V4-010 in [requirements.json](requirements.json)). Unverändert gelten: keine Lizenz- oder Schutzumgehung und keine dekompilierten Altimplementierungen (§7), Mocks sind kein Gerätenachweis (§8), Secrets nie in Browserstorage oder URL (§6), Gerätequelllöschung initial aus (§6, C4-06).

Der Plan ersetzt für WG-IMP-009 und WG-IMP-010 die rein lesenden Vorschläge WG-WP-06 und WG-WP-07 aus `clinic-spec/planning/wg-alternatives-plan.md` (Branch `docs/plan-wg-alternatives`). WG-WP-06 geht in [DM-07](#dm-07) auf. WG-WP-07 bleibt als Übergangshinweis nützlich, bis [DM-09](#dm-09) abgenommen ist.

**Quellen.** Code auf der Basis oben (Fundstellen im Text), [web-parity-gaps.json](web-parity-gaps.json), [requirements.json](requirements.json), [conflicts-resolved.json](conflicts-resolved.json), [owner-scope-deviations.json](owner-scope-deviations.json), [04_Geraete_BYOD.md](../docs/04_Geraete_BYOD.md), [11_Paritaet_und_Webgrenze.md](../docs/11_Paritaet_und_Webgrenze.md), [12_Webclient_und_Importagent.md](../docs/12_Webclient_und_Importagent.md), `sources/dns-functional/specs/feature_parity.json` (PAR-IMP-009, PAR-IMP-010, Handbuchseiten 63–72), `clinic-evidence/parity/philips-import-evidence.md` (P-223) und die öffentlichen Herstellerseiten in [Abschnitt 2.1](#21-öffentliche-herstellerangaben).

## 1. Zielbild und Abgrenzung

### 1.1 Ziel

Eine Administratorin oder ein Administrator pflegt die Philips-Diktiergeräte in Ploudrli unter **Verwaltung → Betrieb → Diktiergeräte**:

1. Ploudrli kennt jedes Gerät (Modell, Seriennummer, Gerätesoftware, zuletzt gesehen an welchem Arbeitsplatz).
2. Jedes Gerät ist einer Person zugeordnet (persönliches Gerät) oder als geteiltes Gerät mehreren Personen.
3. Für jedes Gerät gibt es eine **Vorgabe** (Soll): Autorenliste, Aufnahmen verschlüsseln, Energiesparen, vorgesehene Gerätesoftware.
4. Der Windows-Client meldet den **Ist-Zustand**, sobald das Gerät an einem Südhang-Arbeitsplatz angeschlossen ist.
5. Weicht der Ist-Zustand ab, überträgt der Client die Vorgabe beim Anschliessen automatisch und meldet das Ergebnis zurück. Die Gerätesoftware wird nie automatisch aktualisiert, sondern nur auf Knopfdruck, mit freigegebenem Paket und nach festen Sicherungen.

### 1.2 Was Ploudrli (Server) tut

- Geräte, Zuordnungen, Vorgaben, Ist-Berichte, Aufträge und Gerätesoftware-Pakete speichern.
- Aufträge typisiert erzeugen, signieren, zustellen und quittieren. Jeder Schritt wird auditiert.
- Abweichungen zwischen Vorgabe und Ist anzeigen.
- Das Verschlüsselungskennwort nur verschlüsselt speichern. Die Oberfläche zeigt es nie wieder an.
- Die Gerätezuordnung mit der bestehenden Autorenzuordnung beim Import abgleichen (`ClinicImportSourceConfig.target_author_user_id`, `src/clinic/import_source_config.py:46`). Eine Zuordnung gibt keine zusätzlichen Diktatrechte (DM-09).

### 1.3 Was der Windows-Client tut

Der Client bekommt einen **zweiten, getrennten Dienst**: den **Ploudrli-Gerätedienst**. Der bestehende Import-Agent bleibt unverändert.

- Angeschlossene, freigegebene Philips-Geräte erkennen und Modell, Seriennummer, Gerätesoftware und lesbare Einstellungen melden.
- Signierte Geräteaufträge abholen, prüfen und nur über einen herstellerdokumentierten Weg ausführen.
- Vor jeder Änderung die aktuellen Einstellungen lesen und als Sicherung an den Server melden. Nach der Änderung erneut lesen und vergleichen.
- Gerätesoftware nur aus einem freigegebenen Paket mit geprüfter SHA-256-Summe aufspielen.

Begründung für den getrennten Dienst:

- Die Grenztests des Import-Agenten bleiben wörtlich bestehen. `GuardTests.Built_agent_has_no_prohibited_api_surface` durchsucht jede `.cs`-Datei unter `apps/windows-import/src` nach Fragmenten wie `Firmware`, `HidD_` und `DllImport` (`apps/windows-import/tests/Speakr.Clinic.ImportAgent.Tests/GuardTests.cs:324`). `BoundaryTests` verbietet `DllImport`, `NativeLibrary`, `Activator` und `Process` in beiden Import-Assemblies (`BoundaryTests.cs:13`). Ein Gerätezugriff im selben Projekt müsste diese Tests abschwächen. Das verbietet `AGENTS.md`.
- Ein Absturz im Gerätezugriff (Herstellerkomponente, USB) stoppt den Import nicht.
- Der Gerätedienst hat eine eigene Maschinenidentität mit eigenen Rechten (geringste Rechte).
- Eine proprietäre Herstellerkomponente bleibt in einem getrennt gebauten Teil (siehe [Lizenzfrage](#lizenz-und-agpl)).

### 1.4 Was nicht dazugehört

- Keine Aufnahme, Wiedergabe, Texteingabe, Hotkeys, Zwischenablage, Fenster- oder Office-Steuerung. Das gilt für beide Dienste.
- Kein lokaler HTTP- oder WebSocket-Listener, kein localhost-Tunnel, kein Browser-zu-Client-Weg, kein Native Messaging. Der Client holt Aufträge nur ab (Pull über HTTPS).
- Kein allgemeiner Befehl (`execute`, `shell`, `open_file`, beliebiger Pfad). Nur eine geschlossene Liste von Auftragsarten mit festem Schema.
- Keine Steuerung von SpeechMike, Fusspedal oder Handmikrofon über den Client. Das bleibt beim Browser (WebHID, PAR-OPS-002).
- Kein unbekannter HID-Bericht, kein Reverse Engineering von Geräteprotokollen oder Konfigurationsdateien, keine dekompilierte Altsoftware (§7).
- Keine Löschung von Aufnahmen auf dem Gerät durch die Geräteverwaltung. Quelllöschung bleibt beim Import und initial aus.
- Kein Cloud-Dienst des Herstellers (zum Beispiel SpeechLive) als Voraussetzung.

### 1.5 Ist-Stand (was schon existiert)

| Bereich | Fundstelle | Stand |
|---|---|---|
| Geräteerkennung je freigegebenem Laufwerk | `apps/windows-import/src/Speakr.Clinic.ImportAgent.Worker/WindowsDeviceProbe.cs` (WMI, nur `Present` und `ConfigManagerErrorCode`), `ImportOrchestrator.cs:166` | Meldet je konfigurierter Quelle «angeschlossen», Treiberstatus, Gerätetyp aus der lokalen Konfiguration. Keine Seriennummer, keine Gerätesoftware, keine Einstellungen. `device_id` ist die Quellen-ID (`ImportOrchestrator.cs:177`). |
| Gerätebericht am Server | `src/clinic/agent_channel.py:155` (`clinic_agent_device_report`), `:452` (`_clean_device_reports`) | Neuester Bericht je Agent und Quelle. Fähigkeiten `author_list`, `recording_encryption`, `pin_lock`, `power_saving` sind als Ja/Nein vorgesehen (`agent_channel.py:56`). Unbekannte Felder werden abgelehnt. |
| Inventar mit Gerätesoftware je Datei | `agent_channel.py:143` (`device_type`, `firmware_version` als Angabe) | Nur Angaben, kein Nachweis. |
| Lesende Ansichten | `src/clinic/routes_imports_web.py:482` (`GET /imports/devices`), `:495` (`GET /imports/firmware`), `src/clinic/device_inventory_view.py:44` | Sichtbereich: Administration alles; Teamleitung nur Geräte ihrer Pools. |
| Gerätesoftware-Katalog | `src/clinic/firmware_catalog.py`, `routes_imports_web.py:506` (`PUT /imports/firmware/<typ>`) | Vorgesehene Version je Gerätetyp mit Revisionsschutz und Audit. Vergleich «älter/gleich/neuer/unbekannt». Kein Paket, kein Schreibweg. |
| Sperrstatus | `device_inventory_view.py:152`, `:168` | `firmware_flash` und `device_config_write` liefern `blocked` mit WG-Kennung. |
| Oberfläche | `static/js/clinic/compose-import.js:662` (Diktiergeräte), `:692` («Geräteeinstellungen sind hier nur lesbar …»), `:846` (Gerätesoftware) | Teil der Seite «Dateien und Geräteimport». |
| Maschinenidentität | `src/clinic/routes_agent.py` (mTLS-Fingerabdruck über Ingress plus Proxy-Geheimnis), `src/clinic/routes_agent_admin.py` (Registrieren, Sperren, Schlüsselwechsel) | Vorlage für den Gerätedienst. |
| Grenztests Server | `tests/clinic/test_acc_12_agent_boundaries_recovery.py:374` (X4-010: keine `/agent/commands`, `/agent/rpc` usw.), `:387` (WB-002: Agent-Routen nur Import), `:435` (WB-012: Geräteschreibaufträge werden abgelehnt) | Bleiben mit diesem Plan unverändert grün (siehe [5.4](#54-tests-bei-der-grenzänderung)). |
| Grenzdatei Client | `apps/windows-import/tests/Speakr.Clinic.ImportAgent.Tests/Fixtures/import-agent-boundary.json` | Verbietet `hid_control`, `firmware_flash`, `device_configuration_write` für den Import-Agenten. Bleibt für den Import-Agenten gültig. |
| Laborprotokoll | `clinic-evidence/parity/philips-import-evidence.md` (P-223) | `not_run`. Schritt 6 prüft nur Ablehnung von Schreibaufträgen. |

## 2. Herstellerweg

### 2.1 Öffentliche Herstellerangaben

Abgerufen am 4. Dezember 2026. Nur öffentlich zugängliche Seiten, keine Anmeldung, kein Download.

| Produkt | Quelle | Was die Seite sagt | Was sie nicht sagt |
|---|---|---|---|
| **SDK for Dictation Hardware, LFH7445** | <https://www.dictation.philips.com/us/products/workflow-software/sdk-for-dictation-hardware-lfh7445/> | Schnittstelle zu «SpeechMike dictation microphones, Pocket Memo dictation recorders and foot pedals». «implemented as COM control». C#-Beispiele, API-Referenz, Windows-Installer-Merge-Modules. Windows 10/11, Server 2016–2022. Zugang über «Apply for SDK» im Partnerportal. Verwandte Produkte: PocketMemo 8000 series. | Keine Einstellungen (Autorenliste, PIN, Verschlüsselung, Energiesparen), keine Gerätesoftware-Aktualisierung, kein Preis, keine Lizenz- oder Weitergabebedingungen. LFH9600/9620 nicht erwähnt. |
| **SDK for SpeechExec Recorder and Dictation Hardware, LFH7440** | <https://www.dictation.philips.com/ie/products/workflow-software/sdk-for-speechexec-recorder-and-dictation-hardware-lfh7440/> | «encapsulates all required interfaces to integrate Philips SpeechMike, Digital Pocket Memo and foot pedal». .NET-basiert, C#- und VB6-Beispiele. Enthält «SpeechExec Enterprise license server with two concurrent SDK licenses». Partnerportal. | Keine Einstellungen, keine Gerätesoftware, keine Lizenzbedingungen. LFH9600/9620 nicht erwähnt. |
| **Remote Device Management Software, LFH7470** | <https://www.dictation.philips.com/products/workflow-software/remote-device-management-software-lfh7470/> | «allows administrators to centrally configure professional Philips dictation and transcription devices»; Konfigurationen für Benutzer, Gerätetypen und einzelne Geräte; «Remote backup and reset of settings»; «Easily update the firmware for SpeechAir, PocketMemo, and SpeechMike in one operation». Server (IIS, SQL Server), Konsole, Hintergrund-«client updater application». «Free version» bis 10 Geräte. Unterstützt PocketMemo 8000 series. | Keine Programmierschnittstelle. Keine einzelnen Einstellungen genannt. LFH9600/9620 nicht erwähnt. |
| **Firmware LFH9600-Familie** | <https://www.dictation.philips.com/fileadmin/Support/firmware/dpm3/lfh96x0-lfh95x0-lfh9380-lfh9370_rno_3.93.003_en.htm> | «Digital Pocket Memo LFH9600, LFH9500, LFH9520, LFH9380 and LFH9370», «Firmware v3.93(b003) technical release 2013-March-13». | Kein Ablauf, keine Aussage zu Einstellungen oder Rückweg. LFH9620 nicht genannt. |
| **Firmware DPM8000/7000/6000** | <https://www.dictation.philips.com/fileadmin/Support/firmware/dpm4/dpm8000-dpm7000-dpm6000_rno_234.html> | Letzte Version «V2.34 technical release 2026-04-20». V2.24: Fehler «while uploading the firmware to the DPM SD card». V2.15: «The Author PIN list did not work in DPM8000 series devices after upgrading to firmware 2.14.» V2.02: PIN-Sperrzeit und Energiespar-Zeit gekoppelt. V1.91: eine leere `list.csv` auf dem Gerät entfernt die vorhandene Datenliste. | Kein Schritt-für-Schritt-Ablauf, keine Aussage zu Rückstufung, Prüfsummen oder Lizenz. |

Die Supportseite <https://support.speech.com/hc/en-001/articles/4410606333330--Philips-Digital-Pocket-Memo-Update-Firmware> war nicht abrufbar (HTTP 403). Laut Suchergebnis gilt sie für DPM8000, DPM7000 und DPM6000. Ihr Inhalt ist nicht geprüft.

Im Projekt selbst ([sources/dns-functional](../sources/dns-functional)) gibt es nur das DNS-Comfort-Handbuch 03/2017 (Seiten 63–72 zu PAR-IMP-009/010) als funktionale Beschreibung. Es enthält keinen Herstellervertrag. Die Projektquellen nennen die Modelle 9600 und 9620 («LFH/DPM9600 und 9620» in R-002, «Philips 9600 oder 9620» in BT-IMP-001, «Philips LFH9600 oder LFH9620» in `compose-import.js:887`).

### 2.2 Folgerungen

1. **Es gibt drei legale Wege.** Keiner ist heute belegt. Entschieden wird nach dem Labor und nach der Antwort von Philips.

   | Weg | Inhalt | Voraussetzung | Bewertung |
   |---|---|---|---|
   | **A – Hersteller-SDK im Gerätedienst** | Der Gerätedienst nutzt LFH7445 (COM) oder LFH7440 (.NET) für Lesen, Schreiben und Gerätesoftware. | Partnerzugang, Lizenz für Einsatz im eigenen Klinikprogramm, Bestätigung durch Philips, dass das SDK Einstellungen und Gerätesoftware abdeckt, für die eingesetzten Modelle. | **Empfohlen**, wenn Philips die Abdeckung bestätigt. Einziger Weg mit dokumentierter Schnittstelle. |
   | **B – Dokumentierte Dateien auf dem Gerät** | Der Gerätedienst schreibt nur Dateien, deren Format und Wirkung im Handbuch des Modells beschrieben ist (zum Beispiel eine Liste wie `list.csv` oder eine Gerätesoftware-Datei auf der Speicherkarte). | Das Benutzerhandbuch des konkreten Modells beschreibt Datei, Ort, Format und Wirkung. Labor bestätigt es. | Nur für Einstellungen, die das Handbuch so beschreibt. Ohne Handbuchbeleg verboten (kein Erraten von Formaten). |
   | **C – Herstellerwerkzeug, Ploudrli zeigt Soll/Ist** | Die IT pflegt die Geräte mit dem Herstellerwerkzeug (zum Beispiel Remote Device Manager, bis 10 Geräte kostenlos). Ploudrli speichert Vorgabe und Zuordnung, zeigt Ist und Abweichungen. | Keine. | **Rückfallweg.** Erfüllt «übernehmen, wenn möglich» nur teilweise. WG-IMP-009/010 bleiben offen. |

2. **Gerätemodell entscheidet.** Die aktuellen Herstellerprodukte nennen nur die PocketMemo-8000-Serie (DPM8000 bis DPM8900) sowie SpeechAir und SpeechMike. Die LFH9600-Familie hat seit März 2013 keine neue Gerätesoftware. Falls die Klinik LFH9600 oder LFH9620 einsetzt, ist offen, ob ein aktuelles Herstellerwerkzeug sie noch konfigurieren kann. Das Labor klärt zuerst das Modell ([L1](#laborplan)).
3. **Verschlüsselung braucht den Schlüssel am Server.** Schaltet Ploudrli die Aufnahmeverschlüsselung ein, muss der Server jede verschlüsselte Aufnahme entschlüsseln können. Sonst sind importierte Aufnahmen unbrauchbar. `dss-codec` unterstützt verschlüsselte Eingaben laut Projekt; das ist für Philips-Dateien nicht belegt ([18_Web_Quellen.md](../docs/18_Web_Quellen.md)). Verschlüsselung bleibt deshalb bis zum Labornachweis ([L8](#laborplan)) aus.
4. **Gerätesoftware ist eine Einbahnstrasse.** Keine Herstellerseite nennt eine Rückstufung. Ploudrli verspricht deshalb keinen Rückweg für die Gerätesoftware, nur für die Einstellungen.
5. **Webweg bleibt ausgeschlossen.** WebHID-Schreibberichte an Pocket-Memo-Geräte bleiben verboten (kein Herstellervertrag, [12_Webclient_und_Importagent.md](../docs/12_Webclient_und_Importagent.md) «Browserhardware»).

<a id="lizenz-und-agpl"></a>
**Lizenz und AGPL.** Ploudrli steht unter AGPL-3.0. Ein proprietäres SDK im selben Programm ist eine Rechtsfrage, die dieser Plan nicht entscheidet. Vorschlag zur Entschärfung: Die Herstelleranbindung liegt in einem eigenen Adapterprojekt, das nur intern mit dem SDK gebaut wird. Öffentliche Vorschau-Builds (wie `windows-import-v0.11.1-preview.1` im README) enthalten nur den Simulator-Adapter. Vor Weg A braucht es die Antworten auf [OQ-3](#offene-fragen) und [HQ-2](#offene-fragen).

### 2.3 Offene Fragen

<a id="offene-fragen"></a>
**An den Owner** (Entscheid nötig; Empfehlung jeweils angegeben):

| Nr. | Frage | Empfehlung |
|---|---|---|
| OQ-1 | Welche Modelle setzt die Klinik ein, wie viele Geräte, welche Gerätesoftware? (LFH9600/9620 oder DPM8000-Serie) | **Entschieden (4.12.2026):** Laborgerät SpeechMike / LFH 9600. Das Labor liest Modell und Gerätesoftware am Gerät ab; Anzahl und Bestandsliste sind offen. |
| OQ-2 | Hat die Klinik eine SpeechExec-Enterprise-, Remote-Device-Manager- oder Partnerlizenz? Wer ist der Philips-Händler? | **Entschieden (4.12.2026):** keine SpeechExec-Enterprise- oder Remote-Device-Manager-Lizenz, kein Händlervertrag. |
| OQ-3 | Darf Ploudrli das Philips-SDK beantragen und intern einsetzen? Kosten? Rechtliche Prüfung der Kombination mit AGPL-Code? | **Entschieden (4.12.2026):** beantragen; den Antrag stellt Klinik/IT. SDK nur im internen Adapterprojekt; Rechtsprüfung vor dem ersten produktiven Build. |
| OQ-4 | PIN: eine PIN je Gerät oder je Person? | **Entschieden (4.12.2026):** keine PIN. |
| OQ-5 | Aufnahmen verschlüsseln: überhaupt einschalten? | **Entschieden (4.12.2026):** nie. |
| OQ-6 | Gerätesoftware: Wer gibt ein Paket frei? Vier-Augen-Prinzip? Nur an IT-Arbeitsplätzen? | **Entschieden (4.12.2026):** Freigabe durch eine Administratorin oder einen Administrator; Rollout zuerst an markierten IT-Arbeitsplätzen. |
| OQ-7 | Enthält das Laborgerät nur synthetische Aufnahmen? Darf es zurückgesetzt werden? | **Entschieden (4.12.2026):** nur Testaufnahmen; Zurücksetzen über den Herstellerweg erlaubt. |
| OQ-8 | Vorgabe automatisch übertragen, sobald ein Gerät angeschlossen wird, oder nur auf Knopfdruck? | **Entschieden (4.12.2026):** automatisch, mit Audit, Sicherung vorher, Vergleich nachher und Abbruch bei Fehler. |
| OQ-9 | Falls Weg A und B für das Modell nicht möglich sind: Ist Weg C (Herstellerwerkzeug plus Soll/Ist in Ploudrli) akzeptiert? | **Entschieden (4.12.2026):** ja, als Übergang; WG-IMP-009/010 bleiben offen. |

**An den Hersteller** (Philips / Speech Processing Solutions, über den Händler):

| Nr. | Frage |
|---|---|
| HQ-1 | Deckt LFH7445 oder LFH7440 das Lesen und Schreiben von Autorenliste, Aufnahmeverschlüsselung und Energiesparen sowie das Aktualisieren der Gerätesoftware ab? Für welche Modelle, auch LFH9600/9620? |
| HQ-2 | Lizenzbedingungen: Einsatz in einer klinikeigenen Software, Verteilung im eigenen Installer auf rund N Arbeitsplätze, Laufzeitlizenzen je Arbeitsplatz, Kombination mit AGPL-Code, Kosten. |
| HQ-3 | Gibt es eine dokumentierte, für Drittsoftware freigegebene Dateischnittstelle auf dem Gerät (Konfigurations- oder Listendateien, Ablage einer Gerätesoftware-Datei)? |
| HQ-4 | Gerätesoftware: Ist eine Rückstufung möglich? Bleiben Einstellungen und Aufnahmen erhalten? Gibt es veröffentlichte Prüfsummen? Unter welcher Lizenz darf die Datei gespeichert und verteilt werden? |
| HQ-5 | Hat der Remote Device Manager (LFH7470) eine Programmierschnittstelle, über die Ploudrli Vorgaben setzen oder lesen kann? |

## 3. Architektur

### 3.1 Bausteine

```
Browser (Admin)                Ploudrli-Server                         Windows-Arbeitsplatz
---------------                ---------------                         --------------------
Diktiergeräte-Seite  --HTTPS-> /api/clinic/v1/admin/devices/...        Import-Agent (unverändert)
(Sitzung + CSRF)               device_management (Dienstschicht)        /api/clinic/v1/agent/...
                               /api/clinic/v1/device-service/... <---- Ploudrli-Gerätedienst (neu)
                               (mTLS über Ingress, nur Abholen)          Adapter: Simulator | Philips-SDK | Handbuch-Dateien
```

Der Gerätedienst ruft nur den Server. Der Server ruft nie den Client. Das Präfix `device-service` vermeidet die in X4-010 verbotenen Pfade `/agent/commands`, `/agent/rpc`, `/agent/exec` und `/agent/shell` und bleibt ausserhalb der Import-Routen, die WB-002 festschreibt.

### 3.2 Datenmodell (Server)

Neue Tabellen in einem neuen Modul `src/clinic/device_management.py`, angelegt wie die Agent-Tabellen über eine `create_tables`-Funktion (Muster `agent_channel.py:246`). Nur hinzufügen, nichts löschen.

| Tabelle | Zweck | Wichtige Felder |
|---|---|---|
| `clinic_device_station` | Maschinenidentität des Gerätedienstes je Arbeitsplatz | `id`, `display_name`, `credential_fingerprint` (eindeutig, auch gegen `clinic_agent`), `enabled`, `key_version`, `firmware_allowed` (Standard falsch), `created_at` |
| `clinic_device` | Physisches Gerät | `id`, `device_type` (normalisiert wie `firmware_catalog.normalize_device_type`), `serial` (vom Gerät gemeldet), `label` (zum Beispiel «Gerät 07»), `status` (`active`, `retired`, `lost`), `profile_id`, `import_root_id` (Verknüpfung zur Importquelle, optional), `first_seen_at`, `last_seen_at`, `last_station_id`; eindeutig (`device_type`, `serial`) |
| `clinic_device_assignment` | Zuordnung Gerät–Person mit Verlauf | `device_id`, `user_id`, `kind` (`personal`, `shared`), `valid_from`, `valid_to`, `created_by`; beendet statt gelöscht |
| `clinic_device_profile` | Vorgabe je Modell | `id`, `name`, `device_type`, `settings` (JSON nach geschlossenem Schema), `revision`, `updated_by`, `updated_at` |
| `clinic_device_secret` | Verschlüsselungskennwort | `device_id`, `kind` (`encryption`), `ciphertext` (MultiFernet mit Schlüsseldatei wie `opencloud_connection.py:35`, eigene Variable `PLOUDRLI_DEVICE_SECRET_KEY_FILE`), `revision`, `set_by`, `set_at`. Nie über eine Leseroute ausgegeben. |
| `clinic_device_state` | Ist-Bericht (auch Sicherung vor jeder Änderung) | `id`, `device_id`, `station_id`, `reported_at`, `firmware_version`, `settings` (JSON, nur nicht geheime Werte; das Kennwort nur als «gesetzt ja/nein»), `capabilities`, `adapter` (`simulator`, `sdk`, `file`), `sha256` der kanonischen Form |
| `clinic_device_job` | Geräteauftrag | `id`, `device_id`, `kind` (`read_state`, `apply_settings`, `update_firmware`), `desired_revision`, `payload_sha256`, `firmware_package_id`, `status` (`OPEN`, `CLAIMED`, `DONE`, `FAILED`, `UNKNOWN`, `CANCELLED`, `EXPIRED`), `station_id` (ab Übernahme), `lease_until`, `created_by` (leer bei automatisch erzeugten Aufträgen), `trigger` (`auto`, `manual`), `created_at`, `expires_at`, `before_state_id`, `after_state_id`, `result` (JSON), `claim_key`, `result_key` |
| `clinic_firmware_package` | Gerätesoftware-Datei | `id`, `device_type`, `version`, `sha256`, `size`, `storage_ref` (Datei im bestehenden Ablageverzeichnis, Name = SHA-256), `origin` (Herstellerquelle und Abrufdatum), `status` (`draft`, `approved`, `withdrawn`), `uploaded_by`, `approved_by`, `approved_at`, `lab_evidence_ref` |

Bezug zum Bestand:

- Die vorgesehene Version je Gerätetyp bleibt in `firmware_catalog` (`ClinicPreset`-Schlüssel `firmware:<TYP>`). Ein freigegebenes Paket muss genau diese Version tragen.
- Die Fähigkeiten verwenden die bestehende geschlossene Liste `author_list`, `recording_encryption`, `pin_lock`, `power_saving` (`agent_channel.py:56`). `pin_lock` bleibt nur eine Angabe im bestehenden Importbericht; die Geräteverwaltung zeigt und schreibt sie nicht (OQ-4).
- `clinic_device_job` ist **keine allgemeine Warteschlange**. Die Auftragsarten sind geschlossen, nur der Gerätedienst führt sie aus, und sie folgen dem Muster der bestehenden Importaufträge (`clinic_agent_intent`). `ProcessingJob` und `JobQueue` bleiben für Serverarbeit zuständig. Der Orchestrator bestätigt diese Einordnung im Paket [DM-01](#dm-01) (AGENTS.md: «No new general-purpose queue»).

**Schema der Vorgabe** (geschlossen; unbekannte Schlüssel werden abgelehnt):

```json
{
  "author_list": {"authors": ["SYNTH-A", "SYNTH-B"], "default": "SYNTH-A"},
  "recording_encryption": {"enabled": false},
  "power_saving": {"standby_after_minutes": 5}
}
```

- `author_list.authors` entsteht aus den Zuordnungen und den bestehenden Autorenkürzeln (`src/clinic/author_aliases.py`). Ein persönliches Gerät hat genau einen Eintrag.
- Werte und Grenzen je Modell kommen aus dem Labor und dem Handbuch. Bis dahin lehnt der Server Werte ausserhalb einer konservativen Liste ab.
- Ein Schlüssel wird nur übertragen, wenn das Gerät die Fähigkeit meldet. Nicht unterstützte Werte zeigt die Oberfläche als «Kann dieses Gerät nicht» und nie als wirksam (BT-IMP-009).

### 3.3 REST-Kommandomodell Server → Client

Alle Maschinenrouten liegen in einem neuen Blueprint `src/clinic/routes_device_service.py` unter `/api/clinic/v1/device-service`. Muster und Hilfsfunktionen wie `routes_agent.py`: Problem-JSON, `Cache-Control: no-store`, Grössenlimits, Inhaltstyp-Prüfung, keine Bodies im Log, CSRF-ausgenommen (nur Maschinenrouten), keine Sitzungscookies.

| Methode und Pfad | Zweck | Antwort |
|---|---|---|
| `PUT /states` | Ist-Bericht für angeschlossene Geräte: `device_type`, `serial`, `firmware_version`, `capabilities`, `settings`, `pnp_instance_id_sha256`, `adapter` | `{accepted}`; legt unbekannte Geräte als «neu erkannt» an (ohne Zuordnung) |
| `GET /jobs` | Offene, signierte Aufträge für Geräte, die diese Station in den letzten 5 Minuten als angeschlossen gemeldet hat | Liste ohne Nutzdaten und ohne Geheimnisse |
| `POST /jobs/{id}/claim` | Auftrag übernehmen; Kopf `Idempotency-Key`; Body: `serial`, `observed_state_sha256` | Nutzdaten inklusive Geheimnisse, `lease_until`; nur in dieser Antwort |
| `POST /jobs/{id}/result` | Ergebnis melden; Kopf `Idempotency-Key`; Body: `outcome`, Ergebnis je Einstellung, `before_state_sha256`, `after_state_sha256`, `firmware_version_after`, `detail` (bereinigt, höchstens 240 Zeichen) | Quittung mit Endstatus |
| `GET /firmware/{package_id}` | Paket herunterladen, nur mit übernommenem `update_firmware`-Auftrag dieser Station; `Range`-Unterstützung; Kopf `X-Content-SHA256` | Bytes |

**Auftrag.** Ein Auftrag nennt genau ein Gerät (`device_type` + `serial`) und eine Auftragsart. Pro Gerät und Art ist höchstens ein Auftrag offen. Eine neue Vorgabe ersetzt einen noch nicht übernommenen `apply_settings`-Auftrag (`CANCELLED`, mit Audit).

**Signatur.** HMAC-SHA256 je Station, Schlüssel abgeleitet aus dem bestehenden Master-Secret mit eigenem Label `ploudrli-device-job-key-v1` (Domänentrennung zu `speakr-agent-intent-key-v1`, `agent_channel.py:49`). Signierter Text, LF-getrennt, ohne abschliessendes LF:

```
ploudrli-device-job-v1
<job_id>
<kind>
<station_id>
<device_type>
<serial>
<payload_sha256>
<expires_at yyyy-MM-ddTHH:mm:ssZ>
```

Der Gerätedienst führt einen Auftrag nur aus, wenn Signatur, Station, Gerät (angeschlossen, gleiche Seriennummer und gleicher Typ), Ablaufzeit und `payload_sha256` der Claim-Antwort übereinstimmen und das Schema geschlossen passt. Sonst meldet er `refused` und ändert nichts.

**Automatische Übertragung (OQ-8).**

- Auslöser: Eine registrierte, nicht gesperrte Station meldet ein angeschlossenes Gerät mit Status `active`, Zuordnung und Vorgabe, dessen Ist-Zustand abweicht. Der Server erzeugt dann selbst einen `apply_settings`-Auftrag (`trigger` `auto`). Neue oder nicht zugeordnete Geräte erhalten nichts.
- Sicherung vorher: Der Client liest die Einstellungen und meldet sie als Ist-Bericht. Erst nach Annahme durch den Server (`before_state_id`) schreibt er.
- Vergleich nachher: Der Client liest erneut. `applied` gilt nur, wenn die gelesenen Werte der Vorgabe entsprechen.
- Abbruch bei Fehler: Beim ersten Fehler schreibt der Client nichts weiter und meldet das Ergebnis. Nach `refused`, `failed`, `partially_applied` oder `unknown` erzeugt der Server für dieses Gerät und diese Vorgabe-Revision keinen weiteren automatischen Auftrag. Weiter geht es erst mit «Erneut übertragen» oder einer neuen Revision.
- Audit: Erzeugung (mit `trigger`) und Ergebnis jedes Auftrags werden auditiert.
- Die Sperre während eines Imports ([3.4](#34-gerätedienst-client)) gilt auch hier.
- `update_firmware` wird nie automatisch erzeugt.

**Quittung und Zustände.**

| Ergebnis (`outcome`) | Bedeutung | Auftragsstatus |
|---|---|---|
| `applied` | Alle verlangten Werte geschrieben und zurückgelesen | `DONE` |
| `unchanged` | Gerät entsprach schon der Vorgabe | `DONE` |
| `partially_applied` | Einzelne Werte nicht unterstützt oder fehlgeschlagen; je Wert angegeben | `FAILED` |
| `refused` | Vorprüfung im Client nicht bestanden; nichts geändert | `FAILED` |
| `failed` | Schreiben fehlgeschlagen, Rücklesen zeigt Ausgangszustand | `FAILED` |
| `unknown` | Verbindung oder Gerät während des Schreibens verloren; Zustand offen | `UNKNOWN` |

Regel wie bei KIS UNKNOWN (§6): Nach `UNKNOWN` erzeugt der Server zuerst einen `read_state`-Auftrag. Ein neuer Schreibauftrag ist erst nach einem frischen Ist-Bericht erlaubt.

**Idempotenz.**

- `claim` und `result` sind über (`station_id`, `Idempotency-Key`) eindeutig. Eine Wiederholung liefert dieselbe Antwort.
- Ein abgelaufener Lease gibt den Auftrag wieder frei. Ein spätes Ergebnis der alten Übernahme wird abgewiesen und als Konflikt auditiert. Lease-Logik nach Muster `src/clinic/lease.py`.
- `apply_settings` setzt einen Zielzustand. Der Client liest vorher und schreibt nur abweichende Werte. Eine Wiederholung ändert nichts.
- `update_firmware` prüft vorher die installierte Version. Ist sie schon die Zielversion, lautet das Ergebnis `unchanged`.

**Audit.** Neue Ereignisse in `src/services/audit.py` (`EVENTS`, Gruppe `admin` beziehungsweise `change`), geschrieben mit `audit.record_in_tx` in derselben Transaktion wie die Änderung:

| Ereignis | Erlaubte Details |
|---|---|
| `admin.device.changed` | `fields` |
| `admin.device.assigned` | `device_id`, `kind`, `old`, `new` |
| `admin.device.secret_set` | `device_id`, `kind` (nie der Wert) |
| `admin.device.job_created` | `device_id`, `kind`, `desired_revision`, `trigger` |
| `admin.firmware.package_changed` | `device_type`, `version`, `status` |
| `device.job.finished` | `device_id`, `kind`, `outcome`, `station_id` |

Die Abdeckungsprüfung `tests/test_audit_log_coverage.py` erhält die neuen Marker im selben Paket.

**Rechte nach Rolle.**

| Rolle | Darf |
|---|---|
| Administration (`_is_active_site_admin`) | Alles: Geräte, Zuordnung, Vorgaben, Kennwort setzen, Aufträge auslösen und abbrechen, Pakete hochladen und freigeben, Stationen registrieren |
| Teamleitung (geführte Pools) | Lesen: Geräte der eigenen Pool-Autorinnen und -Autoren mit Soll/Ist-Status (Sichtbereich wie `device_inventory_view.py:44`); keine Änderung |
| Autorin, Autor, Schreibdienst | Keine Geräteverwaltung |
| Gerätedienst (Station) | Nur `/device-service/*`; keine Diktat-, Benutzer- oder Importrouten; kann keine Aufträge erzeugen |
| Import-Agent | Unverändert; wird auf `/device-service/*` mit 401 abgewiesen |

**Authentisierung des Clients.**

- mTLS am vertrauenswürdigen Ingress wie beim Import-Agenten: Der Ingress leitet den SHA-256-Fingerabdruck des geprüften Client-Zertifikats und das Proxy-Geheimnis weiter (`routes_agent.py:42`). Der Ingress muss das neue Präfix genauso behandeln (Deploy-Konfiguration ausserhalb dieses Repositorys).
- Der Fingerabdruck wird in `clinic_device_station` aufgelöst, nicht in `clinic_agent`. Gesperrte Station: sofort 401.
- Registrierung, Sperren und Schlüsselwechsel über die Administration (Muster `routes_agent_admin.py`). Der Signaturschlüssel wird einmal bei der Registrierung ausgegeben und im Client mit DPAPI gespeichert (Muster `DpapiFileSecretStore.cs`).
- Geheimnisse (Kennwort) gehen nur über die mTLS-Verbindung in der Claim-Antwort. Der Client hält sie nur im Speicher, bis der Auftrag abgeschlossen ist, und schreibt sie nie in Log, Ereignisprotokoll oder Datei.

### 3.4 Gerätedienst (Client)

Neues Projekt unter `apps/windows-import/device/` mit eigener Solution und eigenen Tests. Es liegt bewusst nicht unter `apps/windows-import/src`, damit die bestehenden Grenzscans des Import-Agenten unverändert bleiben.

- `src/Ploudrli.DeviceService/`: Abholschleife (Intervall 15 s wie `PollIntervalSeconds`), Signaturprüfung, Claim, Ausführung, Ergebnis, Ist-Bericht.
- `IDeviceAdapter` mit `ReadStateAsync`, `ApplySettingsAsync`, `ApplyFirmwareAsync`, `Capabilities`. Umsetzungen: `SimulatorDeviceAdapter` (Tests), später `PhilipsSdkDeviceAdapter` (Weg A, internes Projekt) oder `DocumentedFileDeviceAdapter` (Weg B).
- Gerätewahl nur aus einer Freigabeliste (USB-Hersteller- und Produktkennung je Modell aus dem Labor). Andere Geräte werden ignoriert.
- Sperre je Gerät: Solange der Import-Agent für die verknüpfte Quelle eine Übertragung offen hat, führt der Gerätedienst keinen Schreibauftrag aus. Der Server prüft das zusätzlich vor der Auftragsausgabe (alle Inventarzeilen dieser Quelle haben eine `STORED`-Quittung).
- Eigene Grenztests: kein Listener, kein `Process`, keine Shell, kein Registry-Schreiben, keine Zwischenablage, kein Mikrofon; Dateizugriff nur auf dem Datenträger des freigegebenen Geräts; native oder COM-Aufrufe nur im Adapterprojekt.
- Paket: zweiter Windows-Dienst im bestehenden Installer (`apps/windows-import/packaging/Build-Package.ps1`), standardmässig aus. Die IT schaltet ihn je Arbeitsplatz ein.

### 3.5 Admin-Oberfläche

Neue Ansicht `clinic-devices-view` in `static/js/clinic/compose-devices.js`, registriert in `templates/admin.html` (Liste `v8defs`, Gruppe «Betrieb» in `NAV_GROUPS`, `templates/admin.html:2292` und `:2313`) und in `static/js/app.modular.js` (`CLINIC_ADMIN_VIEWS`, Hash `#/verwaltung/diktiergeraete`, `app.modular.js:494`). Nur Desktop; auf dem Handy gilt der bestehende Hinweis «nur am Computer».

Designvorgaben: Manifest 1.1, DM-06 (eine Hauptaktion), DM-08 (Farben), DM-09 (Zuordnung ist kein Recht), DM-10 (Liste), DM-11 (Filter), DM-13 (leere Zustände), DM-14 (Wirkung benennen), DM-15 (Zustände in der Komponente), DM-16 (Fokus), DM-17 (Grössen), DM-20 (Konsequenz zeigen), DM-21 (synthetische Beispiele), DM-22 (Nachweise).

**Geräteliste.**

| Spalte | Inhalt |
|---|---|
| Gerät | Bezeichnung als flache Zeilennavigation (DM-10), darunter Modell |
| Person | Zugeordnete Person oder «Geteilt (3 Personen)» oder «Noch niemand zugeordnet» |
| Einstellungen | «Stimmt überein», «Weicht ab», «Noch nicht gelesen», «Wird übertragen» |
| Gerätesoftware | Installierte Version, Vergleich «aktuell», «älter», «unbekannt» |
| Zuletzt gesehen | Zeit (Schweizer Zeit) und Arbeitsplatz |

Filter: Suche (Bezeichnung, Person, Seriennummer) und «Nur Abweichungen» direkt sichtbar. Neue Geräte erscheinen von selbst, sobald sie an einem Arbeitsplatz angeschlossen werden; die Liste zeigt sie oben mit «Neu erkannt».

**Gerätedetail.** Eine Hauptaktion: **«Zuordnung speichern»** (Bordeaux, gefüllt). Die Einstellungen werden automatisch übertragen. Nur nach einem Abbruch erscheint der Knopf **«Erneut übertragen»** und ist dann die Hauptaktion.

1. Kopf: Bezeichnung, Modell, Seriennummer, Status. Knopf «Bezeichnung ändern».
2. Person: Auswahl «Persönliches Gerät von …» oder «Geteiltes Gerät für …», Knopf «Zuordnung speichern». Hinweis: «Aufnahmen von diesem Gerät gehen an diese Person. Die Zuordnung gibt keine zusätzlichen Rechte.»
3. Einstellungen als Tabelle mit den Spalten «Vorgesehen», «Auf dem Gerät», «Stimmt?»: Autorenliste, Aufnahmen verschlüsseln, Energiesparen.
4. Hinweis bei den Einstellungen: «Die Einstellungen werden von selbst übertragen, sobald das Gerät an einem Südhang-Computer angeschlossen ist. Bitte das Gerät bis zur Meldung «Übertragen» angeschlossen lassen.»
5. Gerätesoftware: installiert und vorgesehen; Knopf «Gerätesoftware aktualisieren» (umrandet, Nebenaktion) mit Bestätigungsdialog nach [3.6](#36-ablauf-gerätesoftware-aktualisieren).
6. Verlauf: Aufträge mit Zeit, Person, Ergebnis in einfachen Worten («Übertragen», «Teilweise übertragen: Energiesparen kann dieses Gerät nicht», «Nicht übertragen: Gerät wurde abgezogen»).

**Vorgaben je Modell.** Liste der Modelle mit ihrer Vorgabe; Knopf «Vorgabe bearbeiten», Hauptaktion im Formular «Vorgabe speichern». Das Formular nennt die Folge: «Die neue Vorgabe wird beim nächsten Anschliessen von selbst auf die Geräte übertragen.» (DM-20).

**Gerätesoftware-Katalog.** Bestehender Katalog (vorgesehene Version je Gerätetyp) plus Pakete: Knopf «Paket hochladen», Spalten Modell, Version, Prüfsumme (gekürzt), Herkunft, Status; Knopf «Paket freigeben» nur bei Status «Entwurf». Die bestehende Anzeige in `compose-import.js:846` bleibt lesend und verweist auf die neue Seite.

**Arbeitsplätze.** Liste der Gerätedienst-Stationen; Knopf «Arbeitsplatz registrieren», «Sperren», «Gerätesoftware hier erlauben».

Die Persona-Prüfung (AGENTS.md) läuft für die Teamleitungs-Leseansicht und einmal als Brainstorm zur Frage, wie Autorinnen und Autoren die automatische Übertragung beim Anschliessen erleben.

### 3.6 Ablauf «Gerätesoftware aktualisieren»

Voraussetzungen, vom Server vor dem Erzeugen des Auftrags geprüft:

1. Das Modell ist für Gerätesoftware im Labor freigegeben (Nachweis in `lab_evidence_ref`).
2. Ein Paket mit Status `approved` passt zu Modell und vorgesehener Version, und die Version ist neuer als die installierte.
3. Alle Aufnahmen der verknüpften Importquelle haben eine dauerhafte `STORED`-Quittung. Sonst: «Zuerst alle Aufnahmen übertragen.»
4. Ein Ist-Bericht ist höchstens 24 Stunden alt (Sicherung der Einstellungen).
5. Die Station ist als «Gerätesoftware erlaubt» markiert.

Bestätigungsdialog (Klartext): «Die Gerätesoftware wird auf Version 2.34 aktualisiert. Alle Aufnahmen auf dem Gerät sind in Ploudrli gespeichert. Die Einstellungen sind gesichert. Das Gerät darf während der Aktualisierung nicht abgezogen werden. Eine Rückkehr zur alten Version ist nicht möglich.» Knöpfe «Aktualisierung starten» und «Abbrechen». Das Häkchen «Akku ist voll geladen oder das Gerät hängt am Netz» ist Pflicht, solange der Akkustand nicht lesbar ist.

Ablauf im Gerätedienst:

1. Auftrag übernehmen; Signatur, Gerät, Modell und Version prüfen.
2. Einstellungen lesen und als Ist-Bericht melden (Sicherung `before_state_id`).
3. Dateien auf dem Gerät mit der Liste der gespeicherten Aufnahmen aus der Claim-Antwort abgleichen. Eine Aufnahme ohne Quittung: Ergebnis `refused`.
4. Paket herunterladen; Grösse und SHA-256 prüfen. Abweichung: `refused`.
5. Gerätesoftware über den freigegebenen Herstellerweg aufspielen (Weg A oder ein im Handbuch beschriebener Weg B).
6. Auf das erneute Anmelden des Geräts warten (Zeitgrenze aus dem Labor); Version lesen.
7. Einstellungen erneut lesen. Weichen sie von der Sicherung ab, erzeugt der Server danach einen `apply_settings`-Auftrag mit der Vorgabe.
8. Ergebnis melden: `applied` nur bei gelesener Zielversion; `unknown`, wenn das Gerät nicht wiederkam.

Ausrollen: erst das Laborgerät, dann ein Pilotgerät, dann eine kleine Gruppe, dann alle. Je Station höchstens eine Aktualisierung gleichzeitig. Ein bekannter Fehler einer Version (zum Beispiel V2.14 und die Autoren-PIN-Liste, V2.33 und Stottern im Überschreibmodus) sperrt die Freigabe dieser Version.

## 4. Arbeitspakete

Aufwand: **S** bis etwa 80 Zeilen in 1–2 Dateien plus gezielter Test; **M** etwa 80–250 Zeilen in 2–4 Dateien; **L** mehr Code, .NET-Projekt oder echte Hardware. Alle Pakete zweigen von `dev` ab und laufen in eigenen Worktrees.

| Paket | Inhalt | Aufwand | Abhängig von | Ohne Gerät/SDK machbar |
|---|---|---|---|---|
| [DM-00](#dm-00) | Grenzänderung in Regeln und Register übernehmen | S | Owner-Freigabe des Texts | ja |
| [DM-01](#dm-01) | Datenmodell und Dienstschicht | M | DM-00 | ja |
| [DM-02](#dm-02) | Maschinenkanal Gerätedienst | M | DM-01 | ja |
| [DM-03](#dm-03) | Admin-API, Audit, Rechte | M | DM-01 | ja |
| [DM-04](#dm-04) | Gerätesoftware-Pakete | M | DM-03 | ja (ohne echtes Paket) |
| [DM-05](#dm-05) | Admin-Oberfläche «Diktiergeräte» | M–L | DM-03 (API-Vertrag; Entwicklung mit Fixture parallel möglich) | ja |
| [DM-06](#dm-06) | Gerätedienst (.NET) mit Simulator | L | DM-02 (Vertrag) | ja |
| [DM-07](#dm-07) | Zuordnung und Importquelle abgleichen, Soll/Ist | S–M | DM-03 | ja |
| [DM-08](#dm-08) | Herstelleradapter | L | Labor, HQ-1/HQ-2, OQ-3 | nein |
| [DM-09](#dm-09) | Gerätesoftware Ende zu Ende | L | DM-04, DM-08, Labor, OQ-6 | nein |
| [DM-10](#dm-10) | Nachweise und Paritätszeilen | S | Laborläufe | nein |

Reihenfolge und Parallelität:

1. **Sofort nach Owner-Freigabe des Texts:** DM-00.
2. **Welle 1:** DM-01, danach DM-02 und DM-03 parallel. Beide ändern nur je eine Registrierungszeile in `src/app.py`; der Orchestrator integriert sie nacheinander. DM-06 kann gegen den Vertrag aus DM-02 parallel starten.
3. **Welle 2:** DM-04, DM-05, DM-07. DM-05 und DM-07 berühren beide `compose-devices.js`; ein Zug, nicht gleichzeitig.
4. **Nach Labor und Herstellerantwort:** DM-08, dann DM-09, dann DM-10.

Hot-Dateien: `templates/admin.html` und `static/js/app.modular.js` nur in DM-05. `src/services/audit.py` nur in DM-03. `src/app.py` in DM-01, DM-02 und DM-03, jeweils nur Start- oder Registrierungszeilen, nacheinander integriert.

<a id="dm-00"></a>
### DM-00 – Grenzänderung übernehmen · S · nur Dokumente

- **Ziel:** Die Textvorschläge aus [Abschnitt 5](#5-anpassungsvorschlag-für-regeln-und-konfliktregister) nach Owner-Freigabe anwenden.
- **Dateien:** `AGENTS.md`, `clinic-spec/CLAUDE.md` (§1, §8), `clinic-spec/planning/conflicts-resolved.json` (neuer Eintrag), `clinic-spec/planning/web-parity-gaps.json` (nur `permitted_web_route` von WG-IMP-009/010; `status` bleibt `open`), `clinic-spec/docs/04_Geraete_BYOD.md`, `clinic-spec/docs/11_Paritaet_und_Webgrenze.md`, `clinic-spec/docs/12_Webclient_und_Importagent.md`, `apps/windows-import/README.md` (Abschnitt «Prohibitions» um den Verweis auf den getrennten Gerätedienst ergänzen).
- **Tests:** Paketvalidator, `refresh_build_manifest.py`, `tests/clinic/test_acc_12_agent_boundaries_recovery.py` unverändert grün (liest `web-parity-gaps.json`).

<a id="dm-01"></a>
### DM-01 – Datenmodell und Dienstschicht · M

- **Ziel:** Tabellen aus [3.2](#32-datenmodell-server), Schemaprüfung der Vorgabe, Ableitung der Autorenliste, Signatur, Lease, Zustandsübergänge, Geheimnisspeicher.
- **Dateien:** `src/clinic/device_management.py` (neu), Tabellenanlage beim Start neben `agent_channel.create_tables` (`src/app.py`).
- **Tests:** `tests/clinic/test_device_management.py` (neu): Schema lehnt unbekannte Schlüssel ab; Signatur-Referenz wie `verify_intent_wire`; ein offener Auftrag je Gerät und Art; `UNKNOWN` erzwingt `read_state`; Geheimnis nur verschlüsselt gespeichert; `pin_lock` in der Vorgabe wird abgelehnt; automatischer Auftrag nur bei Abweichung und nach Abbruch kein neuer ohne «Erneut übertragen» oder neue Revision; Zuordnungsverlauf wird beendet, nicht gelöscht.
- **Klären im Paket:** Einordnung von `clinic_device_job` gegenüber «No new general-purpose queue» im Bericht begründen.

<a id="dm-02"></a>
### DM-02 – Maschinenkanal Gerätedienst · M

- **Ziel:** Routen aus [3.3](#33-rest-kommandomodell-server--client), Stationsauthentisierung, Vertrag `clinic-evidence/contracts/device-channel.openapi.json`.
- **Dateien:** `src/clinic/routes_device_service.py` (neu), Registrierung und `csrf.exempt` in `src/app.py` (neben `src/app.py:1345`), `tests/clinic/data/clinic_route_table.txt`.
- **Tests:** `tests/clinic/test_device_service_routes.py` (neu): 401 ohne Proxy-Geheimnis, mit Import-Agent-Zertifikat und mit gesperrter Station; Claim und Ergebnis idempotent; Lease-Ablauf; Geheimnisse nur in der Claim-Antwort; keine Diktat-, Benutzer- oder Importroute mit Stationszertifikat erreichbar (Muster WB-004). X4-010, WB-002 und WB-012 bleiben unverändert grün.

<a id="dm-03"></a>
### DM-03 – Admin-API, Audit, Rechte · M

- **Ziel:** Geräte lesen und bearbeiten, Zuordnung, Vorgaben, Kennwort setzen (nur schreiben), Aufträge erzeugen und abbrechen, Stationen registrieren und sperren, Teamleitungs-Leseansicht.
- **Dateien:** `src/clinic/routes_device_admin.py` (neu, Präfix `/api/clinic/v1/admin/devices`), `src/services/audit.py` (`EVENTS`), Registrierung in `src/app.py`.
- **Tests:** `tests/clinic/test_device_admin_api.py` (neu): Rechte je Rolle, CSRF, Revisionsschutz, kein Geheimnis in einer Antwort oder im Audit; `tests/test_audit_log_coverage.py` mit neuen Markern.

<a id="dm-04"></a>
### DM-04 – Gerätesoftware-Pakete · M

- **Ziel:** Paket hochladen (Grössenlimit, SHA-256, Modell und Version aus Formular, nie aus Dateinamen erraten), freigeben, zurückziehen; Download nur für übernommene Aufträge.
- **Dateien:** `src/clinic/firmware_catalog.py` (Paketfunktionen), `src/clinic/routes_device_admin.py`, `src/clinic/routes_device_service.py`.
- **Tests:** neue Tests in `tests/clinic/test_device_firmware_packages.py`; bestehende `tests/clinic/test_wp_firmware_catalog_api.py` unverändert grün. `get_firmware_action_status` bleibt `blocked`, solange kein Modell im Labor freigegeben ist. Dadurch bleibt WB-012 unverändert grün.

<a id="dm-05"></a>
### DM-05 – Admin-Oberfläche «Diktiergeräte» · M–L

- **Ziel:** Ansichten aus [3.5](#35-admin-oberfläche).
- **Dateien:** `static/js/clinic/compose-devices.js` (neu), `templates/admin.html`, `static/js/app.modular.js`, `scripts/design/audit.config.json` (neue Ansicht), Verweis in `static/js/clinic/compose-import.js:692`.
- **Tests:** `tests/clinic/ui/compose-devices.test.js` (neu), Browsertest `tests/clinic/browser/test_devices_admin.py` (neu); `npm run test:design`, `npm run design:tokens`, `npm run design:lint -- --base=fork/dev`, `npm run design:audit -- --views=<neue Ansicht>`; Bildschirmfotos 1440×900 und 320×640 mit synthetischen Geräten.
- **UI-Regeln:** Manifest 1.1, DM-06, DM-08, DM-09, DM-10, DM-11, DM-13, DM-14, DM-15, DM-16, DM-17, DM-20, DM-21, DM-22; Bericht mit dem Block aus `docs/design/AGENT_DESIGN_CHECKLIST.md`.

<a id="dm-06"></a>
### DM-06 – Gerätedienst (.NET) mit Simulator · L

- **Ziel:** Dienst nach [3.4](#34-gerätedienst-client) mit `SimulatorDeviceAdapter`; ohne Herstellerkomponente.
- **Dateien:** `apps/windows-import/device/Ploudrli.DeviceService.sln`, `apps/windows-import/device/src/Ploudrli.DeviceService/*`, `apps/windows-import/device/tests/*`, Paketierung in `apps/windows-import/packaging/Build-Package.ps1` (zweiter Dienst, standardmässig aus).
- **Tests:** `dotnet test apps/windows-import/device/Ploudrli.DeviceService.sln` auf dem Windows-Host: Signatur, falsches Gerät, abgelaufener Auftrag, Schema, Lease, `unknown` bei Abbruch, keine Geheimnisse im Log, eigene Grenztests. `dotnet test apps/windows-import/Speakr.Clinic.ImportAgent.sln` unverändert grün.
- **Hinweis:** Simulatorläufe sind Kontrollen, kein Gerätenachweis (§8).

<a id="dm-07"></a>
### DM-07 – Zuordnung und Importquelle abgleichen, Soll/Ist · S–M

- **Ziel:** Gerät ↔ Importquelle verknüpfen (über `pnp_instance_id_sha256` und die Quellen-ID). Eine Zuordnung auf der Geräteseite ändert die Zielperson der verknüpften Importquelle über `import_source_config.update_source_config` in derselben Transaktion, mit Audit. Abweichung zwischen zugeordneter Person und vom Gerät gemeldetem Autor anzeigen (ersetzt WG-WP-06).
- **Dateien:** `src/clinic/device_management.py`, `src/clinic/routes_device_admin.py`, `static/js/clinic/compose-devices.js`.
- **Tests:** gezielte Tests; bestehende Tests der Importzuordnung unverändert grün.

<a id="dm-08"></a>
### DM-08 – Herstelleradapter · L · blockiert bis Labor und Herstellerantwort

- **Ziel:** `PhilipsSdkDeviceAdapter` (Weg A) oder `DocumentedFileDeviceAdapter` (Weg B) für die im Labor bestätigten Modelle und Einstellungen. Fähigkeitsmatrix je Modell und Gerätesoftware.
- **Dateien:** eigenes Adapterprojekt unter `apps/windows-import/device/`; SDK-Dateien nie im Repository.
- **Tests:** Adaptertests mit Simulator; Labornachweis mit echtem Gerät in DM-10.

<a id="dm-09"></a>
### DM-09 – Gerätesoftware Ende zu Ende · L · blockiert

- **Ziel:** Ablauf aus [3.6](#36-ablauf-gerätesoftware-aktualisieren) mit echtem Paket auf dem Laborgerät; Freigabe des Modells; danach `get_firmware_action_status` für freigegebene Modelle `available`.
- **Voraussetzung:** gesonderte Autorisierung für Firmwareflash (§8), OQ-6, HQ-4, dokumentierter Wiederherstellungsweg (BT-IMP-010).

<a id="dm-10"></a>
### DM-10 – Nachweise und Paritätszeilen · S

- **Ziel:** Laborprotokoll `clinic-evidence/parity/philips-device-management-evidence.md`, `target_evidence` in `parity-matrix.json` für PAR-IMP-009/010. Ein BT-Status ändert sich nur mit echter Beobachtung. WG-IMP-009/010 bleiben offen, bis BT-IMP-009/010 am echten Gerät bestanden sind.

<a id="laborplan"></a>
### Laborplan für nächste Woche

**Rahmen.** Ein Windows-Laborrechner mit installiertem Import-Agenten gegen Staging (`speakr.joelduss.xyz`), synthetische Konten, ein vom Owner mitgebrachtes Gerät. Kein Produktivnetz für Schreibtests. Protokoll: `clinic-evidence/parity/philips-device-lab-2026-12.md` mit den Spalten Schritt, Erwartung, Beobachtung, Beleg (Dateiname), Status (`passed`, `not_run`, `blocked`), Bedienperson, Zeit (Schweizer Zeit). Fotos und Bildschirmfotos ohne Patientendaten, Seriennummern im Protokoll gekürzt.

**Stoppregel.** Enthält das Gerät echte Patientenaufnahmen, stoppt der Lauf vor L4. Nichts wird kopiert, importiert oder fotografiert. Das Gerät wird erst nach dem klinikinternen Ablauf geleert oder durch ein Gerät ohne Patientendaten ersetzt.

| Schritt | Prüfung | Erwartung | Nachweis |
|---|---|---|---|
| L1 | Modell (Typschild, Gerätemenü), Gerätesoftware-Version (Gerätemenü), USB-Kennung und PnP-Instanz-ID im Gerätemanager, Massenspeichermodus ja/nein, Laufwerk und Ordnerstruktur (nur Namen) | Modell und Version eindeutig; Entscheid, ob LFH96x0 oder DPM8000-Serie | Foto Typschild, Bildschirmfoto Gerätemanager und Gerätemenü |
| L2 | Vorhandene Herstellerwerkzeuge und Lizenzen in der Klinik (SpeechExec, Remote Device Manager, Konfigurationsassistent) | Liste mit Version und Lizenzart | Protokollzeile, Bildschirmfoto «Info» |
| L3 | Offizielles Benutzerhandbuch des Modells: welche Einstellungen, welche Dateien auf dem Gerät, welcher Ablauf für Gerätesoftware, welcher Rücksetzweg | Seitenangaben für Autorenliste, Verschlüsselung, Energiesparen, Gerätesoftware | Seitenverweise im Protokoll |
| L4 | Import mit dem bestehenden Agenten: freigegebene Quelle, synthetische Aufnahme («Test eins zwei drei»), Übertragung an Staging | `STORED`-Quittung, gleiche SHA-256 am Gerät und am Server | Quittungs-ID, Prüfsummen, Bildschirmfoto Importseite |
| L5 | Ausgangszustand lesen: Einstellungen im Gerätemenü oder mit dem Herstellerwerkzeug, nur lesen | Vollständige Liste der lesbaren Einstellungen als Ausgangszustand (BT-IMP-009 «dokumentierter Ausgangszustand») | Bildschirmfotos, Tabelle im Protokoll |
| L6 | Rücksetzweg laut Handbuch bestimmen, nicht ausführen | Dokumentierter Weg vorhanden oder nicht; ohne ihn keine Schreibtests | Seitenverweis |
| L7 | Nur mit L6 und Owner-Zustimmung: einen unkritischen Wert (Energiesparen) mit dem Herstellerwerkzeug oder im Gerätemenü ändern, am Gerät ablesen, zurücksetzen | Wert ändert sich und lässt sich zurücksetzen | Vorher-/Nachher-Bildschirmfotos |
| L8 | Entfällt: Aufnahmeverschlüsselung nie (OQ-5, 4.12.2026) | – | – |
| L9 | Gerätesoftware nur lesen: installierte Version gegen Herstellerangabe des Modells; **kein Aufspielen** in diesem Labor | Vergleich «älter/gleich/neuer» stimmt mit `GET /imports/firmware` überein | Bildschirmfoto Gerätemenü und Ploudrli |
| L10 | Abziehen und wieder anstecken, auch an einem anderen USB-Anschluss | Gerätebericht wechselt «angeschlossen/nicht angeschlossen», keine doppelten Importe (P-223 Schritt 4) | Bildschirmfotos Geräteliste |
| L11 | Falls DM-06 schon läuft: Gerätedienst im Simulator-Modus neben dem echten Gerät; Ist-Bericht des Simulators mit L5 vergleichen | Felder decken sich mit den echten Einstellungen; Lücken werden Fähigkeiten «unbekannt» | Protokoll, kein Gerätenachweis |

Was das Labor **nicht** tut: keine Gerätesoftware aufspielen, keine PIN setzen, keine Verschlüsselung am Klinikgerät einschalten, keine Quelle löschen, keine Herstellerdateien kopieren oder verändern, kein Herstellerprotokoll mitschneiden.

Ergebnis des Labors: Modell und Weg (A, B oder C) je Einstellung, Fähigkeitsmatrix als Grundlage für DM-08, Bestätigung von Modell und Gerätesoftware zu OQ-1.

## 5. Anpassungsvorschlag für Regeln und Konfliktregister

Freigegeben und mit [DM-00](#dm-00) angewendet. Die Texte unten enthalten die Owner-Entscheide.

### 5.1 `AGENTS.md`, Abschnitt «Hard boundaries»

Heute:

> `apps/windows-import` is the only local agent. It only imports dictation files from approved devices and folders, plus the narrow post-processing the spec allows. It does not record, play, edit text or automate other applications.

Vorschlag:

> `apps/windows-import` holds the only local agents: the import agent and the device service. The import agent only imports dictation files from approved devices and folders, plus the narrow post-processing the spec allows. The device service only maintains approved Philips dictation devices (author list, recording encryption, power saving, firmware; no PIN function) through typed, signed device jobs that it pulls from the server, and only through manufacturer-documented interfaces (owner decisions O-WG-06 and O-WG-09, 2026-12-04). The device settings profile is transferred automatically when an approved device is connected to a Südhang workstation, with an audit entry, a backup before, a comparison after and abort on error. Neither agent records, plays, edits text, automates other applications, listens on a local port or runs generic commands. No reverse-engineered device protocols, no decompiled vendor code, no unknown HID reports. A firmware update needs an approved package, a lab-released model and the separate authorization of `clinic-spec/CLAUDE.md` §8.

### 5.2 `clinic-spec/CLAUDE.md`

§1, Satz 3 und 4, heute: «Die einzige lokale Projektanwendung ist `apps/windows-import`: Diktatdateien … abholen und sicher übertragen, inklusive eng begrenzter Importnachbearbeitung. Kein Mikrofon, Player, Texteditor, Hotkeydienst, Office-/Clipboard-/Fensterautomation, HID-Control, Firmwareflash oder Browser-to-localhost-Tunnel in diesem Agenten.»

Angewendet: «Die einzige lokale Projektanwendung ist `apps/windows-import` mit zwei Diensten: Der Import-Agent holt Diktatdateien von freigegebenen Philips-Geräten/Ordnern ab und überträgt sie sicher, inklusive eng begrenzter Importnachbearbeitung. Der Gerätedienst pflegt freigegebene Philips-Diktiergeräte (Autorenliste, Aufnahmeverschlüsselung, Energiesparen, Firmware; keine PIN-Funktion) über typisierte, signierte Geräteaufträge des Servers und nur über herstellerdokumentierte Schnittstellen (Owner O-WG-06, O-WG-09 vom 4.12.2026). Die Vorgabe wird automatisch übertragen, sobald ein freigegebenes Gerät an einem Südhang-Arbeitsplatz angeschlossen wird: mit Audit, Sicherung vorher, Vergleich nachher und Abbruch bei Fehler. Kein Mikrofon, Player, Texteditor, Hotkeydienst, Office-/Clipboard-/Fensterautomation, allgemeine HID-Steuerung, unbekannte HID-Berichte oder Browser-to-localhost-Tunnel in diesen Diensten.»

§8, letzter Satz: unverändert lassen. «kein Firmwareflash … ohne separate Autorisierung» bleibt die Schranke für DM-09.

### 5.3 Konfliktregister

Neuer Eintrag in `clinic-spec/planning/conflicts-resolved.json`:

```json
{
  "id": "C4-19",
  "conflict": "V4-005/V4-010 und §1: Agent nur Import, kein HID-Control, kein Firmwareflash vs. Owner O-WG-06/O-WG-09: Ploudrli übernimmt die Gerätepflege über den Windows-Client.",
  "binding_resolution": "Getrennter Gerätedienst in apps/windows-import neben dem unveränderten Import-Agenten. Nur typisierte, signierte Geräteaufträge (Einstellungen lesen, Vorgabe übertragen, Firmware aktualisieren), Pull über HTTPS mit mTLS, keine allgemeinen Befehle, kein Listener. Nur herstellerdokumentierte Schnittstellen; keine Schutzumgehung, kein Reverse Engineering. Owner 4.12.2026: Die Vorgabe wird automatisch übertragen, sobald ein Gerät an einem Südhang-Arbeitsplatz angeschlossen wird (Audit, Sicherung vorher, Vergleich nachher, Abbruch bei Fehler); keine PIN-Funktion, keine PIN-Felder und keine PIN-Speicherung. Firmware nur mit freigegebenem Paket, laborfreigegebenem Modell und separater Autorisierung nach §8. WG-IMP-009/010 bleiben open bis BT-IMP-009/010 am echten Gerät bestanden sind.",
  "area": "Geräte/Importagent",
  "authority": "latest_user_request_plus_retained_safety_constraints",
  "status": "binding_user_decision_lab_validation_pending"
}
```

Änderung in `clinic-spec/planning/web-parity-gaps.json`, nur das Feld `permitted_web_route`, `status` bleibt `open`:

- WG-IMP-009: «Geräteinventar und Soll/Ist im Web; Autorenliste/Aufnahmeverschlüsselung/Energiesparen über den Gerätedienst des Windows-Clients mit typisierten, signierten Aufträgen und herstellerdokumentierter Schnittstelle (C4-19). Automatische Übertragung der Vorgabe beim Anschliessen an einem Südhang-Arbeitsplatz mit Audit, Sicherung vorher, Vergleich nachher und Abbruch bei Fehler. Keine PIN-Funktion (Owner 4.12.2026); die PIN-Teilklausel bleibt offen. Kein WebHID-Schreibweg ohne Herstellervertrag.»
- WG-IMP-010: «Firmwarekatalog, Pakete und Versionsvergleich im Web; Aktualisierung nur über den Gerätedienst mit freigegebenem Paket, laborfreigegebenem Modell und separater Autorisierung (C4-19, §8).»

Folgeänderungen in DM-00: Tabellenzeilen PAR-IMP-009/010 in `docs/11_Paritaet_und_Webgrenze.md`, Absatz «Quellenpflege ist keine Gerätesteuerung» in `docs/04_Geraete_BYOD.md`, Satz «er ist kein Remote-Managementprodukt» in `docs/12_Webclient_und_Importagent.md` mit Verweis auf C4-19. `requirements.json` (V4-005, V4-010) bleibt unverändert; der Vorrang des Registers gilt nach §2.

O-WG-06 und O-WG-09 erweitern den Umfang. OQ-4 (keine PIN) und OQ-5 (Aufnahmeverschlüsselung nie) lassen dagegen zwei Teilklauseln von PAR-IMP-009 weg. Die Einträge OSD-OQ-4 und OSD-OQ-5 stehen in `owner-scope-deviations.json` (DM-11).

### 5.4 Tests bei der Grenzänderung

| Test | Wirkung dieses Plans |
|---|---|
| `test_x4_010_no_browser_to_agent_bridge_protocol_handler_or_command_rpc` | Unverändert. Präfix `/device-service/` und Pull-Modell treffen das Muster nicht. Der Gerätedienst bekommt eine eigene gleichwertige Prüfung. |
| `test_wb_002_agent_source_openapi_and_routes_expose_only_import` | Unverändert. Neue Routen liegen in einem eigenen Blueprint mit eigenem Vertrag. |
| `test_wb_012_agent_and_admin_reject_device_writes_but_allow_inventory_and_import` | Unverändert grün: Importaufträge, Inventar, Agent-Administration und Katalog lehnen Gerätefelder weiter ab; `firmware_action` bleibt ohne laborfreigegebenes Modell `blocked`. Erst DM-09 ändert diesen Status; dann wird WB-012 im selben Paket auf das neue Verhalten umgeschrieben, mit Begründung im Bericht und Freigabe durch den Orchestrator. |
| `test_wp_device_inventory_view.py` (Sperrstatus) | Wie WB-012. |
| .NET `GuardTests`, `BoundaryTests`, `import-agent-boundary.json` | Unverändert; sie gelten weiter für den Import-Agenten. |

## 6. Risiken und Rückweg

| Risiko | Wirkung | Massnahme |
|---|---|---|
| Patientendaten auf dem Gerät | Aufnahmen auf dem Gerät sind Gesundheitsdaten | Geräteverwaltung liest und überträgt keine Aufnahmeinhalte; Ist-Bericht nur Einstellungen; Gerätesoftware erst nach `STORED` aller Aufnahmen; Labor nur mit synthetischen Aufnahmen. |
| Kennwort gelangt nach aussen | Aufnahmen ungeschützt | Verschlüsselt gespeichert, nie angezeigt, nie im Browserstorage, in der URL, im Log oder im Audit; nur in der Claim-Antwort über mTLS. |
| Automatische Übertragung verteilt eine falsche Vorgabe | Geräte erhalten falsche Einstellungen | Sicherung vorher, Vergleich nachher, Abbruch bei Fehler, kein automatischer neuer Versuch; zuerst ein Pilotgerät; Rückweg über `before_state_id`. |
| Verschlüsselung ohne Schlüssel am Server | Importierte Aufnahmen nicht lesbar | Verschlüsselung erst nach L8; Kennwort zentral; Probe-Import nach jeder Änderung. |
| Gerät nach Gerätesoftware unbrauchbar | Ausfall des Geräts | Nur freigegebene Pakete mit Prüfsumme; Labor, Pilot, Gruppe; Sicherungen nach [3.6](#36-ablauf-gerätesoftware-aktualisieren); Ersatzgerät bereithalten; Herstellersupport als Wiederherstellung. |
| Gerätesoftware mit bekanntem Fehler | Fehlfunktion im Alltag | Freigabe je Version; bekannte Fehler aus den Herstellerhinweisen sperren die Version. |
| Keine Rückstufung | Neue Version bleibt | Im Dialog benannt; Ausrollen in Stufen. |
| Gleichzeitige Verwaltung durch Herstellerwerkzeug | Einstellungen springen hin und her | Pro Gerät nur ein Verwaltungsweg; Feld «verwaltet durch Ploudrli» im Gerät. |
| Gerätedienst schreibt während eines Imports | Unvollständige Übertragung | Sperre je Gerät; Schreibaufträge erst nach `STORED` aller Aufnahmen. |
| Missbrauch des Maschinenkanals | Fremde Aufträge an Geräte | Geschlossenes Schema, Signatur mit Domänentrennung, Stationsregister, Freigabeliste der Geräte, keine allgemeinen Befehle, Audit jeder Änderung. |
| Lizenzverletzung (SDK, AGPL) | Rechtliches Risiko | OQ-3 und HQ-2 vor Weg A; SDK nur im internen Adapterprojekt; öffentliche Builds ohne SDK. |
| Herstellerweg fehlt für das Modell | Ziel nicht erreichbar | Weg C (OQ-9); WG-IMP-009/010 bleiben offen. |

**Rückweg.**

1. **Sofort:** Station in der Administration sperren (401 für den Gerätedienst) oder den Dienst am Arbeitsplatz ausschalten. Der Import-Agent läuft unabhängig weiter.
2. **Einstellungen:** `apply_settings` mit dem gesicherten Ist-Bericht vor der Änderung (`before_state_id`).
3. **Gerätesoftware:** kein Rückweg in Ploudrli; Herstellersupport oder Ersatzgerät.
4. **Code:** Alle Tabellen sind neu und nur ergänzend. Es wird nichts entfernt, was der Import braucht. Ein Zurücknehmen der Pakete lässt den Import unberührt.
5. **Regeln:** Der Owner kann C4-19 zurücknehmen; dann gilt Weg C mit Soll/Ist-Anzeige.
