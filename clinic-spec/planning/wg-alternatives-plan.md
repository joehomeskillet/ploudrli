# Plan: Webalternativen für offene Paritätslücken (WG)

Stand 4. Dezember 2026. Basis `48aeb021a256d41a95e3f4f9b32e79918c10a2a5` (`integrate/batch-20261204h`). Das Dokument ist nur ein Plan. Es ändert weder das Produkt noch einen Status. Alle 13 Einträge in [web-parity-gaps.json](web-parity-gaps.json) bleiben `open`. Alle zugehörigen BT-Fälle bleiben `not_run`. Keine Webalternative wird als 1:1 bezeichnet (`clinic-spec/CLAUDE.md` §2, §5 und §9, [11_Paritaet_und_Webgrenze.md](../docs/11_Paritaet_und_Webgrenze.md)).

Quellen: [web-parity-gaps.json](web-parity-gaps.json), [parity-matrix.json](parity-matrix.json) (Felder `target_evidence` und `implementation_gaps`), [20_Alle_101_Pflichtfunktionen.md](../docs/20_Alle_101_Pflichtfunktionen.md), [dns-behavior-tests.original.json](../tests/dns-behavior-tests.original.json), [web-only-tests.json](../tests/web-only-tests.json) (WB-012, WB-013), [owner-scope-deviations.json](owner-scope-deviations.json), [12_Webclient_und_Importagent.md](../docs/12_Webclient_und_Importagent.md), [18_Web_Quellen.md](../docs/18_Web_Quellen.md) und der Code auf der Basis oben.

## Regeln für jede Webalternative

1. **Bezeichnung.** Docstring, WP-Bericht und Paritätszeile nennen sie «Webalternative zu WG-…». Die Oberfläche beschreibt die tatsächliche Wirkung in einfacher Sprache (DM-14, DM-20), zum Beispiel «Der Text wird nicht automatisch in andere Programme geschrieben.» WG-Kennungen und Fachbegriffe erscheinen nicht in Nutzertexten.
2. **Status.** `web-parity-gaps.json` bleibt unverändert. In `parity-matrix.json` darf ein WP nur `target_evidence` ergänzen. `open_conflict.status` bleibt `open`, `parity_result` bleibt `not_run`.
3. **Grenzen.** Kein nativer Client, keine Browsererweiterung, kein Native Messaging, kein localhost-Tunnel und keine neue Funktion im Import-Agenten (AGENTS.md «Hard boundaries», `clinic-spec/CLAUDE.md` §1). Erlaubt sind nur Fähigkeiten, die der verwaltete Browser selbst anbietet. Jede solche Fähigkeit braucht eine Erkennung im Code und einen ehrlichen Hinweis, wenn sie fehlt.
4. **Owner-Entscheide gelten.** OSD-Q-07, OSD-Q-10, OSD-Q-11, OSD-Q-13, OSD-Q-14, OSD-Q-15 und OSD-Q-21 werden nicht erneut gefragt.
5. **Unbelegte Browserfähigkeiten.** Document Picture-in-Picture, Start bei der Anmeldung, Zähler am App-Symbol und WebHID-Eingaben ohne Fokus gelten bis zur Messung auf einem Klinikarbeitsplatz als unbelegt. Das umsetzende WP trägt die Primärquelle in [18_Web_Quellen.md](../docs/18_Web_Quellen.md) nach.

Aufwand: **S** = bis etwa 80 Zeilen in 1–2 Dateien plus gezielter Test. **M** = etwa 80–200 Zeilen in 2–4 Dateien. **L** = mehr Code oder echte Hardware- und Laborarbeit.

## Übersicht

| WG | Originalklausel (PAR/BT) | Heute vorhanden (Teilimplementierung) | Zusätzliche Webalternative | Aufwand | Owner-Entscheid | Bleibt `blocked_constraint` |
|---|---|---|---|---|---|---|
| [WG-ADM-009](#wg-adm-009) | Benutzer aus lokalem Windows oder AD wählen; Gruppenabgleich mit Bestätigung (PAR-ADM-009, BT-ADM-009) | Abgleich mit Vorschau, Einzelbestätigung und getrennter E-Mail-Bestätigung, aber nur aus synthetischer Quelle | AD-föderiertes Keycloak-Verzeichnis als lesende Abgleichquelle ([WG-WP-05](#wg-wp-05)) | M | [O-WG-05](#o-wg-05) | Lokale Windows-Konten (SAM) des Arbeitsplatzes |
| [WG-LIVE-002](#wg-live-002) | Erkannter Text erscheint im Feld einer fremden Desktopanwendung (PAR-LIVE-002, BT-LIVE-002) | Live-Diktat in eigenen Entwurf; Übergabe als Text oder mit Formatierung kopieren, mit Kopierbeleg | Schwebendes Diktatfenster mit Kopierknopf ([WG-WP-02](#wg-wp-02)); Einfügebestätigung ([WG-WP-03](#wg-wp-03)) | M + M | [O-WG-02](#o-wg-02), [O-WG-03](#o-wg-03) | Direkte Eingabe in fremde native Textfelder |
| [WG-LIVE-006](#wg-live-006) | SpeechLock: Diktat bleibt an einem Fenster, auch bei Arbeit in einem anderen (PAR-LIVE-006, BT-LIVE-006) | Bindung an eigenen Entwurf mit Status, Knopf «Bindung lösen» und Kürzel Alt+Shift+L | Nachweis, dass die Bindung bei Fokuswechsel hält ([WG-WP-01](#wg-wp-01)) | S | keiner | Bindung an ein fremdes Betriebssystemfenster |
| [WG-LIVE-007](#wg-live-007) | Fenster automatisch binden und optional immer oben halten (PAR-LIVE-007, BT-LIVE-007) | Regel «Automatisch verbinden» für eine Ansicht; angeheftete Bedienung | Schwebendes Diktatfenster über anderen Programmen ([WG-WP-02](#wg-wp-02)) | M | [O-WG-02](#o-wg-02) | Fensterklassenerkennung und «immer oben» für fremde Programme |
| [WG-IMP-009](#wg-imp-009) | Geräte mit Autorenliste, PIN, Verschlüsselung und Energiesparen konfigurieren (PAR-IMP-009, BT-IMP-009) | Lesende Geräteansicht mit Hinweis «nur lesbar»; Agent verweigert Schreibaufträge | Lesender Soll/Ist-Abgleich der Autorenzuordnung je Gerät ([WG-WP-06](#wg-wp-06)) | S–M | [O-WG-06](#o-wg-06) | Jeder Schreibzugriff auf die Gerätekonfiguration |
| [WG-IMP-010](#wg-imp-010) | Firmware pro Typ hinterlegen, vergleichen, Gerät aktualisieren (PAR-IMP-010, BT-IMP-010) | Firmwarekatalog und Vergleich «Älter/Neuer/Unbekannt» mit Sperrhinweis | Handlungshinweis bei älterer Firmware ([WG-WP-07](#wg-wp-07)) | S | [O-WG-06](#o-wg-06) | Firmware schreiben (Flashen) |
| [WG-EXP-004](#wg-exp-004) | Word: Vorlage, Textmarke, geöffnetes Dokument oder Workflow (PAR-EXP-004, BT-EXP-004) | DOCX aus Vorlage mit Textmarke, Moduswahl, Ablage in OpenCloud, Kopie mit Formatierung | Einfügehinweis und Laborprüfung in Word ([WG-WP-04](#wg-wp-04)) | S + Labor | keiner | Einfügen in ein geöffnetes Word-Dokument ohne Nutzeraktion; Wahl unter mehreren offenen Dokumenten |
| [WG-EXP-005](#wg-exp-005) | Writer: Vorlage, offenes Dokument, Text oder Formatierung (PAR-EXP-005, BT-EXP-005) | ODT aus Vorlage; Kopie mit Formatierung | Einfügehinweis und Laborprüfung in LibreOffice Writer ([WG-WP-04](#wg-wp-04)) | S + Labor | keiner | Steuerung einer laufenden Writer-Instanz |
| [WG-EXP-007](#wg-exp-007) | Ziel über Fensterklasse oder -titel wählen, nach vorne holen, Tasten simulieren (PAR-EXP-007, BT-EXP-007) | Kopie als Text oder mit Formatierung mit Kopierbeleg; Dateidownload | Einfügebestätigung als Selbstauskunft ([WG-WP-03](#wg-wp-03)); schwebendes Fenster ([WG-WP-02](#wg-wp-02)) | M | [O-WG-03](#o-wg-03) | Fensterauflistung, Vordergrundholen, Tastensimulation |
| [WG-EXP-009](#wg-exp-009) | Aufnahme speichern oder an das lokale Mailprogramm übergeben (PAR-EXP-009, BT-EXP-009) | Berechtigter Download des exakten Originalaudios | keine (OSD-Q-11) | – | bereits entschieden | Mailentwurf mit Audioanhang |
| [WG-EXP-010](#wg-exp-010) | Word-Add-in sendet RTF/Text, Vorlage und Audio (PAR-EXP-010, BT-EXP-010) | Diktat mit Audio und Text im Ablauf; Textvorlagen je Aufnahmetyp; Audio-Text-Paket; Vorlagenexport | keine neue (OSD-Q-10, OSD-Q-13) | – | bereits entschieden | Natives Add-in; Dokument hochladen |
| [WG-OPS-003](#wg-ops-003) | Lokale und globale Hotkeys einstellen und zurücksetzen (PAR-OPS-003, BT-OPS-003) | Eigene Kürzel mit Konflikt- und Reservierungsprüfung und Einzelreset; Pedal und Handmikrofon über WebHID | Labormessung: Handmikrofon- und Pedaltasten bei fremdem Vordergrundfenster ([WG-WP-08](#wg-wp-08)) | S + Labor | [O-WG-08](#o-wg-08) nach der Messung | Systemweite Tastatur-Hotkeys |
| [WG-OPS-004](#wg-ops-004) | Tray, Autostart, Startparameter; Schliessen ist nicht Beenden (PAR-OPS-004, BT-OPS-004) | PWA mit Schnellzugriffen; Serverjobs laufen nach dem Schliessen des Tabs weiter | Start bei der Anmeldung per Browserrichtlinie; Zähler am App-Symbol ([WG-WP-09](#wg-wp-09)) | S | [O-WG-09](#o-wg-09) | Eigener Trayprozess; Autostart ausserhalb des Browsers |

## Lücken im Einzelnen

<a id="wg-adm-009"></a>
### WG-ADM-009 – Windows- und AD-Benutzer wählen

**Original.** Benutzer können aus lokalem Windows oder aus AD gewählt werden. Ein gruppenbasierter Abgleich zeigt neue und entfernte Benutzer und Mitgliedschaften zur Bestätigung. E-Mail-Daten können aus AD stammen. BT-ADM-009 prüft in einer isolierten Testdomäne: Vorschau nennt echte Unterschiede, ohne Bestätigung keine Änderung, nur ausgewählte Änderungen werden übernommen.

**Web-Only-Grenze.** Weder Browser noch Server können die lokalen Windows-Konten (SAM) eines Arbeitsplatzes lesen. Der Import-Agent darf das nicht übernehmen. OSD-Q-14 legt fest: lesender, versionierter Verzeichnis- oder Föderationsdienst, kein SAM-Zugriff, keine E-Mail-Autoverknüpfung.

**Heute vorhanden.**
- Abgleich mit Vorschau und Einzelbestätigung: `src/clinic/directory_diff.py`, `src/clinic/directory_reconcile.py`, `src/clinic/routes_directory.py`, `static/js/clinic/directory-ui.js`. Tests: `tests/clinic/test_wp_directory_diff.py`, `tests/clinic/test_directory_reconcile.py`, `tests/clinic/browser/test_adm_directory_confirmation.py`, `tests/clinic/ui/directory-ui.test.js`.
- E-Mail aus dem Verzeichnis nur nach eigener Bestätigung (P-219): `tests/clinic/test_adm_directory_email.py`. Verknüpfung mit wartenden Konten (P-226): `tests/clinic/test_adm_directory_new_link.py`.
- Einzige Abgleichquelle ist `synthetic-v1`: `src/clinic/directory_provider.py:17` (`select_provider`). Test: `tests/clinic/test_adm_directory_provider.py`.
- Ein lesendes, AD-föderiertes Keycloak-Verzeichnis existiert, dient aber nur der Gruppenzuordnung beim Login: `src/clinic/keycloak_directory.py`, `src/clinic/keycloak_mappings.py`, `src/app.py:1161`. Test: `tests/clinic/test_keycloak_directory.py`. In der OpenCloud-Testumgebung mit echten AD-Gruppen geprüft (OC-18 in [OpenCloud_Arbeitspakete.md](OpenCloud_Arbeitspakete.md)).

**Webalternative.** [WG-WP-05](#wg-wp-05): Keycloak-Verzeichnis als zweite lesende Abgleichquelle. Vorschau und Bestätigung bleiben unverändert. Das erfüllt den AD-Teil der Klausel auf dem Weg, den OSD-Q-14 vorgibt. Offener Nachweis: P-237 (echter Tenant, `not_run`).

**Bleibt `blocked_constraint`.** Auswahl lokaler Windows-Konten des Arbeitsplatzes.

<a id="wg-live-002"></a>
### WG-LIVE-002 – Diktieren in fremde Textfenster

**Original.** Erkannter Text erscheint an der gewählten Stelle einer unterstützten Desktopanwendung. BT-LIVE-002: Fenster A und B erhalten je nur ihren Text; ein nicht unterstütztes Ziel zeigt ein klares Verhalten statt Text an unbekannter Stelle.

**Web-Only-Grenze.** Eine Webseite kann nicht in Textfelder anderer Programme schreiben. Der einzige erlaubte Weg ist die bewusste Übergabe durch die Nutzerin oder den Nutzer: Kopieren und selbst einfügen.

**Heute vorhanden.**
- Live-Diktat in serverseitige Entwürfe: `src/clinic/live_drafts.py`, `src/clinic/live_session.py`, `static/js/clinic/compose-live.js`, `static/js/clinic/live-drafts-ui.js`. Tests: `tests/clinic/test_wp_live_drafts.py`, `tests/clinic/test_audit_live_drafts_api.py`, `tests/clinic/test_audit_live_draft_picker_browser.py`.
- Übergabe aus dem Live-Diktat (P-238): «Text kopieren und die Ansicht leeren» oder «… und das Diktat schliessen», Dateiformate TXT, DOCX, RTF, ODT: `static/js/clinic/live-transfer-ui.js`. Tests: `tests/clinic/test_audit_live_transfer_browser.py`, `tests/clinic/test_audit_live_transfer_close_browser.py`, `tests/clinic/test_audit_live_handoff_browser.py`.
- Kopieren als Text oder mit Formatierung (`text/plain` und `text/html`), Ergebnis wird serverseitig belegt: `static/js/clinic/clipboard-ui.js` (`NATIVE_WINDOW_TRANSFER = 'unresolved'`), `src/clinic/routes_clipboard.py`, `src/clinic/clipboard_ledger.py`. Tests: `tests/clinic/ui/clipboard-ui.test.js`, `tests/clinic/test_wp_clipboard_api.py`, `tests/clinic/test_audit_clipboard_ledger.py`.

**Webalternative.** [WG-WP-02](#wg-wp-02): Schwebendes Diktatfenster mit Kopierknopf. Wer im KIS oder in Word arbeitet, sieht den Aufnahmestatus weiter und kopiert den Text ohne Fensterwechsel. Optional [WG-WP-03](#wg-wp-03): Knopf «Im anderen Programm eingefügt» als Selbstauskunft.

**Bleibt `blocked_constraint`.** Text erscheint ohne Nutzeraktion im Feld einer fremden Anwendung; Unterscheidung unterstützter und nicht unterstützter Fremdfenster.

<a id="wg-live-006"></a>
### WG-LIVE-006 – Diktat an ein Fenster binden (SpeechLock)

**Original.** SpeechLock bindet Diktat und Befehle an ein Fenster, auch wenn in einem anderen Fenster gearbeitet wird. Zustand und Umschaltung sind sichtbar. BT-LIVE-006: A gebunden, B im Vordergrund, Text geht nach A; Lösen per Hotkey; Schliessen oder Neubindung hebt die alte Bindung auf.

**Web-Only-Grenze.** Die Webseite kennt keine fremden Betriebssystemfenster. Möglich ist nur die Bindung an einen eigenen Entwurf.

**Heute vorhanden.**
- Bindung an genau einen Entwurf, Status «Gebunden: …» oder «Bindung nicht bestätigt», Knopf «Bindung lösen»: `static/js/clinic/live-binding-ui.js`, `src/clinic/live_drafts.py`. Test: `tests/clinic/test_audit_live_binding_browser.py`.
- Lösen per Tastenkürzel: Aktion `release_binding`, Standard Alt+Shift+L in `src/clinic/key_bindings.py:43`.
- Das Live-Diktat endet nur bei `pagehide`, nicht bei Fokusverlust (`static/js/clinic/compose-live.js:720`). Ob die Bindung beim Wechsel in ein anderes Programm hält, ist aber nicht durch einen Test belegt.

**Webalternative.** [WG-WP-01](#wg-wp-01): Browsertest, der BT-LIVE-006 auf Webebene nachstellt. Er braucht keinen Owner-Entscheid.

**Bleibt `blocked_constraint`.** Bindung an ein fremdes Betriebssystemfenster und Befehle an dieses Fenster.

<a id="wg-live-007"></a>
### WG-LIVE-007 – Automatische Bindung und «immer oben»

**Original.** Bestimmte Fenster werden beim Fokus automatisch gebunden und optional oben gehalten. Eine globale Abschaltung schaltet das aus. BT-LIVE-007 prüft automatische Bindung, «immer oben», globale Abschaltung und Wiederbindung nach Neustart.

**Web-Only-Grenze.** Keine Fensterklassenerkennung fremder Programme und keine Steuerung ihrer Fensterebene.

**Heute vorhanden.**
- Regel «Automatisch verbinden» nur für einen Entwurf in dieser Ansicht, Knöpfe «Automatik einschalten» und «Automatik ausschalten»; die Aufnahme startet nicht von selbst: `static/js/clinic/live-binding-ui.js:29`. Test: `tests/clinic/test_audit_live_binding_browser.py`.
- «Bedienung anheften» hält die Aufnahmeknöpfe im eigenen Fenster sichtbar: `static/js/clinic/compose-live.js:849`. Test: `tests/clinic/test_audit_live_layout_browser.py`.

**Webalternative.** [WG-WP-02](#wg-wp-02): Schwebendes Diktatfenster. Chromium-Browser bieten dafür Document Picture-in-Picture an. Das Fenster bleibt über anderen Programmen, bis es geschlossen wird. Es ist ein Browserfenster der eigenen Seite, kein Fenster-Lock.

**Bleibt `blocked_constraint`.** Automatische Bindung nach Fensterklasse fremder Programme; «immer oben» für fremde Fenster.

<a id="wg-imp-009"></a>
### WG-IMP-009 – Geräte konfigurieren

**Original.** Geräte werden inventarisiert und mit Autoren- und Listenwerten, Aufnahmeverschlüsselung, PIN- und Sperrregeln sowie Energiesparwerten konfiguriert. BT-IMP-009 verlangt ein Laborgerät, das gesetzte Werte bestätigt und zurückgesetzt werden kann.

**Web-Only-Grenze.** Der Import-Agent darf keine Konfiguration schreiben. Ein direkter Browserweg (WebHID) braucht einen geprüften Herstellervertrag. Unbekannte HID-Berichte dürfen nicht gesendet werden ([12_Webclient_und_Importagent.md](../docs/12_Webclient_und_Importagent.md), «Browserhardware»).

**Heute vorhanden.**
- Lesende Geräteansicht mit Herkunft und Meldezeit; der Gap-Status wird ausgegeben: `src/clinic/device_inventory_view.py:171` (`web_gap: WG-IMP-009`). Hinweis in der Oberfläche «Geräteeinstellungen sind hier nur lesbar …»: `static/js/clinic/compose-import.js:692`. Tests: `tests/clinic/test_wp_device_inventory_view.py`, `tests/clinic/ui/compose-import.test.js`.
- Der Server verweigert PIN-, Autorenlisten- und Flash-Aufträge: `tests/clinic/test_acc_12_agent_boundaries_recovery.py:441` (WB-012).
- Geräte- und Autorenaliasse für die Importzuordnung: `src/clinic/author_aliases.py`, `src/clinic/author_resolution.py`. Spalte für den vom Gerät gemeldeten Autor: `src/clinic/migration_inventory_hints.py`.
- Offener Laborauftrag für Philips-Geräte (P-223), Status `not_run`: `clinic-evidence/parity/philips-import-evidence.md`.

**Webalternative.** [WG-WP-06](#wg-wp-06): Lesender Soll/Ist-Abgleich. Die Geräteansicht zeigt je Gerät den in Ploudrli zugeordneten Autor und den zuletzt vom Gerät gemeldeten Autor und markiert Abweichungen. Die Änderung am Gerät macht die IT ausserhalb von Ploudrli ([O-WG-06](#o-wg-06)).

**Bleibt `blocked_constraint`.** Autorenliste, PIN, Verschlüsselung und Energiesparwerte auf das Gerät schreiben, auch über WebHID, solange kein geprüfter Herstellervertrag vorliegt.

<a id="wg-imp-010"></a>
### WG-IMP-010 – Firmware

**Original.** Firmware wird pro Gerätetyp hinterlegt. Beim Anschluss werden Versionen verglichen, ein älteres Gerät kann aktualisiert werden. BT-IMP-010 erlaubt einen echten Update-Lauf nur mit Laborgerät, Paket und Wiederherstellungsweg.

**Web-Only-Grenze.** Kein Flashen im Import-Agenten. Kein nachgewiesener Browserweg zum Flashen.

**Heute vorhanden.**
- Firmwarekatalog und Vergleich: `src/clinic/firmware_catalog.py`, `src/clinic/routes_imports_web.py:503`, `src/clinic/device_inventory_view.py:155`. Anzeige «Vorgesehene Versionen», «Gemeldete Versionen», Vergleich «Älter/Neuer/Unbekannt» und Hinweis «Die Gerätesoftware kann hier nicht aktualisiert werden.»: `static/js/clinic/compose-import.js:93` und `:846`. Tests: `tests/clinic/test_wp_firmware_catalog_api.py`, `tests/clinic/ui/compose-import.test.js`, `tests/clinic/test_acc_12_agent_boundaries_recovery.py:453`.

**Webalternative.** [WG-WP-07](#wg-wp-07): Bei «Älter» erscheint ein klarer nächster Schritt («Bitte der IT melden …») und ein Zähler der betroffenen Geräte. Kein Schreibweg.

**Bleibt `blocked_constraint`.** Firmware auf das Gerät schreiben.

<a id="wg-exp-004"></a>
### WG-EXP-004 – Word-Ausgabe

**Original.** Word-Export nutzt Vorlage, Textmarke, ein geöffnetes Dokument oder ein Dokument im Workflow; Text oder Formatierung ist wählbar. BT-EXP-004: an Textmarke einer Vorlage exportieren; in eines von zwei geöffneten Dokumenten exportieren; ohne geöffnetes Dokument einen nachvollziehbaren Fehler zeigen.

**Web-Only-Grenze.** Keine Steuerung eines am Arbeitsplatz geöffneten Word-Dokuments (keine COM-Automation, kein Add-in).

**Heute vorhanden.**
- DOCX aus freigegebener Vorlage mit Textmarke: `src/clinic/docx_template.py`, `src/clinic/routes_output.py`. Vorlagen, Modusauswahl und Fehler bei fehlender Marke in der Ausgabeansicht: `static/js/clinic/compose-output.js`. Tests: `tests/clinic/test_wp_template_export_api.py` (prüft auch, dass WG-EXP-004 offen bleibt, WB-013), `tests/clinic/test_wp_docx_bookmarks.py`, `tests/clinic/ui/compose-output.test.js`.
- Ablage als Word-Datei in OpenCloud (Workflowablage, OC-12e): `src/clinic/routes_opencloud_export.py`, `static/js/clinic/opencloud-save.js`. Tests: `tests/clinic/test_opencloud_export_route.py`, `tests/clinic/browser/test_opencloud_save_dialog.py`.
- «Mit Formatierung kopieren» (`text/html`) für das Einfügen in ein offenes Dokument: `static/js/clinic/clipboard-ui.js:19`, `src/clinic/routes_clipboard.py:162`.

**Webalternative.** [WG-WP-04](#wg-wp-04): Kurzer Hinweis neben dem Kopierknopf, wie in ein geöffnetes Dokument eingefügt wird, und eine Laborprüfung mit Word, ob Absätze, Fett, Listen und Kopf-/Fusszeile beim Einfügen erhalten bleiben. Das Einfügen bleibt eine Nutzeraktion.

**Bleibt `blocked_constraint`.** Einfügen in ein geöffnetes Word-Dokument ohne Nutzeraktion; Wahl unter mehreren offenen Dokumenten; Fehlermeldung «kein Dokument geöffnet».

<a id="wg-exp-005"></a>
### WG-EXP-005 – Writer-Ausgabe

**Original.** Writer-Ausgabe mit Vorlage, offenem Dokument, Text oder Formatierung und optionaler Weiterbearbeitung. BT-EXP-005: an vorgesehene Position exportieren; nur das gewählte von mehreren offenen Dokumenten wird verändert.

**Web-Only-Grenze.** Keine Fernsteuerung einer laufenden Writer-Instanz.

**Heute vorhanden.**
- ODT aus Vorlage, nur serverseitig: `src/clinic/odt_output.py` (Docstring nennt WG-EXP-005 offen), `src/clinic/odt_export.py`. Tests: `tests/clinic/test_wp_odt_output.py`, `tests/clinic/test_odt_export.py`.
- Download fertiger Dateien (P-042, P-063) und «Mit Formatierung kopieren» wie bei WG-EXP-004.

**Webalternative.** [WG-WP-04](#wg-wp-04), Laborteil mit LibreOffice Writer.

**Bleibt `blocked_constraint`.** Einfügen in eine laufende Writer-Instanz ohne Nutzeraktion; Zielwahl unter mehreren offenen Writer-Dokumenten.

<a id="wg-exp-007"></a>
### WG-EXP-007 – Übertragung an ein beliebiges Fenster

**Original.** Die Zielanwendung wird über Fensterklasse oder -titel gewählt und nach vorne geholt. Übertragen wird per Zwischenablage, Tastensimulation oder formatiert. BT-EXP-007: Text erreicht nur das bestätigte Ziel; fehlendes oder mehrdeutiges Ziel und Abbruch erzeugen keinen Erfolgseintrag; nie blind ins aktive Fenster senden.

**Web-Only-Grenze.** Keine Fensterauflistung, kein Vordergrundholen, kein SendInput.

**Heute vorhanden.**
- Kopie als Text oder mit Formatierung mit gebundener Version und Ergebnisbeleg (`copied`, `denied`, `aborted` …): `static/js/clinic/clipboard-ui.js`, `src/clinic/routes_clipboard.py:37`, `src/clinic/clipboard_ledger.py`. Tests: `tests/clinic/test_wp_clipboard_api.py`, `tests/clinic/test_audit_clipboard_ledger.py`, `tests/clinic/ui/clipboard-ui.test.js`.
- Kanonische Fassung für Kopie und Paket (P-167): `tests/clinic/test_audit_canonical_output.py`.
- Der Beleg `copied` sagt nur, dass die Zwischenablage gefüllt wurde. Ein Erfolg im Zielprogramm wird nicht behauptet; damit ist «kein Erfolgseintrag bei Abbruch» für den Webweg erfüllt.

**Webalternative.** [WG-WP-03](#wg-wp-03): Optionaler Knopf «Im anderen Programm eingefügt». Er legt einen getrennten Beleg `user_confirmed` als Selbstauskunft an, wie ihn [12_Webclient_und_Importagent.md](../docs/12_Webclient_und_Importagent.md) («Dateiausgabe und Netz») vorsieht. [WG-WP-02](#wg-wp-02) erlaubt das Kopieren aus dem schwebenden Fenster.

**Bleibt `blocked_constraint`.** Zielwahl nach Fensterklasse oder -titel, Vordergrundholen und Tastensimulation.

<a id="wg-exp-009"></a>
### WG-EXP-009 – Originalaudio an das Mailprogramm

**Original.** Berechtigte Nutzer speichern die Aufnahme auf einen Datenträger oder übergeben sie dem lokalen Standardmailprogramm. BT-EXP-009 prüft Speichern, Mailentwurf mit Anhang und Sperre ohne Exportrecht.

**Web-Only-Grenze.** `mailto:` kann keinen Anhang mitgeben. OSD-Q-11 (27.11.2026): keine Mailintegration, kein EML-Download, kein Mailadapter; P-183 und P-214 entfallen.

**Heute vorhanden.**
- Berechtigter Download des exakten Originalaudios mit Hashprüfung: `src/clinic/original_audio_output.py`, `src/clinic/routes_audio.py`. Tests: `tests/clinic/test_wp_audio_export_routes.py`, `tests/clinic/test_wp_original_audio_output.py`, `tests/clinic/test_original_audio_right.py`, `tests/clinic/test_wp_v8_original_audio_grant_browser.py`.

**Webalternative.** Keine weitere. Auch Web Share mit Dateianhang wird nicht vorgeschlagen, weil sie unter OSD-Q-11 fällt. Der Speicherteil bleibt Pflicht und ist teilweise umgesetzt.

**Bleibt `blocked_constraint`.** Übergabe an einen lokalen Mailentwurf mit Audioanhang (zugleich Owner-Abweichung OSD-Q-11).

<a id="wg-exp-010"></a>
### WG-EXP-010 – Word-Add-in mit Audio

**Original.** Die Word-Integration sendet RTF plus Audio, RTF plus Vorlage plus Audio, Text plus Audio oder nur das Word-Dokument; ohne aktive Diktatsitzung nur das Dokument. BT-EXP-010: Versandart bestimmt die Bestandteile; ohne Sitzung wird kein Audio erfunden; die Vorlagenvariante stellt Kopf-/Fusszeile wieder her.

**Web-Only-Grenze.** Kein natives Add-in. Der in der Lückenliste erlaubte Webweg «Dokument hochladen» ist durch OSD-Q-10 (keine Fälle nur mit Dokument) und OSD-Q-13 (kein Dokumentimport an Diktaten) ausgeschlossen. P-191 ist deshalb blockiert, P-127 wurde zurückgebaut (`parity-matrix.json`, `implementation_gaps`).

**Heute vorhanden.**
- Diktat mit Audio und Text geht im Ablauf vom Autor an das Schreibbüro: `src/clinic/workflow.py`, `src/clinic/routes_workflow.py`.
- Textvorlagen je Aufnahmetyp: `src/clinic/recording_templates.py`, `src/clinic/routes_recording_templates.py`, `static/js/clinic/admin-recording-templates.js`. Test: `tests/clinic/ui/admin-recording-templates.test.js`.
- Audio-Text-Paket `.sdict`: `src/clinic/sdict_bundle.py`, `src/clinic/routes_bundle.py`. Tests: `tests/clinic/test_wp_bundle_api.py`, `tests/clinic/test_sdict_bundle.py`.
- DOCX-Vorlagenexport wie bei WG-EXP-004.

**Webalternative.** Keine neue. Der vorhandene Ablauf deckt «Text plus Audio» und «Vorlage plus Audio» im eigenen Webclient ab, nicht aus Word heraus. Die Owner-Entscheide werden nicht erneut gefragt.

**Bleibt `blocked_constraint`.** Natives Word-Add-in und jede Übergabe aus einem Word-Dokument (auch als Upload, wegen OSD-Q-10 und OSD-Q-13).

<a id="wg-ops-003"></a>
### WG-OPS-003 – Hotkeys

**Original.** Befehle lassen sich über einstellbare lokale und globale Hotkeys auslösen und auf Standard zurücksetzen. BT-OPS-003: Belegung ändern, Wirkung bei Editorfokus und bei anderem Fenster, Einzelreset, sichtbarer Konflikt oder sichtbare fehlgeschlagene globale Registrierung.

**Web-Only-Grenze.** Tastatureingaben erreichen die Seite nur, wenn das Browserfenster den Fokus hat. Keyboard Lock wirkt nur im Vollbild der eigenen Seite ([18_Web_Quellen.md](../docs/18_Web_Quellen.md), WEB06).

**Heute vorhanden.**
- Eigene Kürzel je Person mit Versionierung, Konfliktprüfung, festen Reservierungen und Einzelreset: `src/clinic/key_bindings.py` (Docstring nennt WG-OPS-003 offen), `static/js/clinic/key-bindings-ui.js:42`. Tests: `tests/clinic/test_key_bindings.py`, `tests/clinic/test_par_key_binding_storage.py`, `tests/clinic/test_wp_key_bindings_api.py`, `tests/clinic/ui/key-bindings-ui.test.js`.
- Fusspedal als Tastatur und über WebHID; beim Fokusverlust stoppt die Wiedergabe gewollt: `static/js/clinic/pedal-ui.js:204`, `static/js/clinic/pedal-webhid.js`. Tests: `tests/clinic/ui/pedal-ui.test.js`, `tests/clinic/ui/pedal-webhid.test.js`, `tests/clinic/ui/par-pedal-replay.test.js`.
- Handmikrofon SpeechMike SMP3700/SMP3710 über WebHID: `static/js/clinic/handmic-webhid.js`, eingebunden in `compose-recording.js` und `compose-correction.js`. Test: `tests/clinic/ui/handmic-webhid.test.js`.
- Laborprotokoll für Pedal und Handmikrofon inklusive Fokusverlust, alle Zellen `not_run`: `clinic-evidence/parity/pedal-handmic-evidence.md` (P-230).

**Webalternative.** [WG-WP-08](#wg-wp-08): Labormessung, ob WebHID-Tasten von Handmikrofon und Pedal ankommen, wenn ein anderes Programm im Vordergrund ist. Erst nach dem Ergebnis entscheidet der Owner, ob solche Tasten ohne Browserfokus wirken dürfen ([O-WG-08](#o-wg-08)).

**Bleibt `blocked_constraint`.** Systemweite Tastatur-Hotkeys bei fremdem Vordergrundfenster und die sichtbare «globale Registrierung».

<a id="wg-ops-004"></a>
### WG-OPS-004 – Tray, Autostart und Start mit Parametern

**Original.** Client und Workflow laufen im Hintergrund oder im Tray, haben Startoptionen für Benutzer und Pool; Schliessen einer Liste kann minimieren, Beenden ist separat. BT-OPS-004: Hintergrundmodus und Beenden unterscheidbar; ungültiger Benutzerparameter umgeht keine Anmeldung.

**Web-Only-Grenze.** Eine Web-App hat keinen eigenen Trayprozess und keinen eigenen Autostart. Electron, Tauri, WPF und WebView-Wrapper sind ausgeschlossen.

**Heute vorhanden.**
- Installierbare PWA mit Schnellzugriffen «Neue Aufnahme», «Aufnahmen», «Arbeitsliste» hinter der Anmeldung (P-254): `src/app.py`. Test: `tests/clinic/test_wp_clinic_manifest.py`. Handbuch: `docs/de/user-guide/pwa.md` (nennt ausdrücklich: kein Autostart, kein Symbol im Infobereich).
- Serverjobs laufen nach dem Schliessen des Tabs weiter: `tests/clinic/test_par_pwa_background_job_browser.py`.
- Offline-Aufnahmeprofil nur nach Freigabe (kein Hintergrundprozess): `src/clinic/offline_policy.py`, `static/js/clinic/compose-offline.js`. Tests: `tests/clinic/test_wp_offline_policy.py`, `tests/clinic/test_par_offline_recorder_grant.py`.

**Webalternative.** [WG-WP-09](#wg-wp-09): (a) Start der installierten App bei der Windows-Anmeldung über die Browserrichtlinie der IT, dokumentiert als Browserfunktion; (b) Zahl offener Arbeitslisteneinträge am App-Symbol, ohne Patientendaten.

**Bleibt `blocked_constraint`.** Eigener Trayprozess, Autostart ausserhalb des Browsers, Weiterlaufen der Oberfläche nach dem Beenden.

## Arbeitspaket-Vorschläge

Alle Pakete: eigener Worktree von `dev`, Gate gemäss AGENTS.md, keine Statusänderung in `web-parity-gaps.json`. UI-Pakete nennen Manifest 1.1 und die angegebenen DM-Regeln und liefern Bildschirmfotos bei 1440×900. Die Persona-Prüfung ist nötig für neue oder geänderte Abläufe von Autoren, Schreibkräften oder Teamleitungen. Mobil ändert sich nichts; Handy und Tablet bleiben reine Aufnahmegeräte.

<a id="wg-wp-01"></a>
### WG-WP-01 – Webbindung bei Fokuswechsel belegen (WG-LIVE-006) · S · ohne Owner-Entscheid

- **Ziel:** BT-LIVE-006 auf Webebene nachstellen. Entwurf A gebunden; eine zweite Seite oder ein Fenster erhält den Fokus; synthetisches Audio landet nur in A; Alt+Shift+L löst; danach B binden; Schliessen von A hebt die Bindung auf.
- **Dateien:** `tests/clinic/test_audit_live_binding_browser.py` erweitern (oder neu `tests/clinic/browser/test_wg_live_binding_focus.py`). Produktcode nur, wenn der Test einen echten Fehler zeigt; dann Fix in `static/js/clinic/live-drafts-ui.js` oder `compose-live.js` im selben Paket.
- **Tests:** genau dieser Browsertest; `npm test` nur bei JS-Änderung.
- **Risiken:** Der Fokus im Headless-Browser ist nur eine Annäherung. Beleg heisst «Webbindung im Browser», nicht «Fensterbindung».
- **Abnahme:** Testausgabe wörtlich; `target_evidence` von PAR-LIVE-006 ergänzt; WG bleibt offen.

<a id="wg-wp-02"></a>
### WG-WP-02 – Schwebendes Diktatfenster (WG-LIVE-007, WG-LIVE-002, WG-EXP-007) · M · nach O-WG-02

- **Ziel:** Auf dem Desktop öffnet der Knopf «Schwebendes Fenster öffnen» ein kleines Fenster über allen Programmen (Document Picture-in-Picture). Es zeigt den gebundenen Entwurf, den Aufnahmestatus, eine Hauptaktion (Aufnahme starten oder pausieren) und «Text kopieren» über den vorhandenen Kopierweg. Kein neuer Server-Endpunkt.
- **Dateien:** neu `static/js/clinic/live-float-ui.js`; `static/js/clinic/compose-live.js` (Knopf und Erkennung); neu `tests/clinic/ui/live-float-ui.test.js`; Browsertest `tests/clinic/browser/test_wg_live_float.py` mit Ersatzobjekt, falls Headless-Chromium die API nicht anbietet.
- **Verhalten ohne Unterstützung:** Der Knopf fehlt. Ein Satz erklärt: «Dieser Browser kann kein schwebendes Fenster öffnen.» Firefox und Safari bieten die API nach heutigem Kenntnisstand nicht an; das WP belegt die Unterstützung mit Primärquelle und Messung.
- **Risiken:** nur Chromium-Browser; Öffnen braucht einen Klick; ein Fenster pro Tab; es schliesst mit dem Tab. Kürzel wirken nur, solange das schwebende Fenster den Fokus hat. Klinischer Text über anderen Programmen ist bei Bildschirmfreigabe sichtbar, daher standardmässig nur Status und Knöpfe ohne Text. `compose-live.js` ist eine Hot-Datei: nicht parallel mit anderen Live-Paketen.
- **UI:** DM-06 (eine Hauptaktion), DM-14, DM-15, DM-16, DM-17, AGENTS.md-Knopfregel (mindestens 44 px, 48 px bei Touch, sichtbarer Fokus). Persona-Prüfung für den Autorenablauf «im KIS arbeiten und diktieren».
- **Abnahme:** Vitest und Browsertest; Laborbeleg auf einem Klinikarbeitsplatz mit verwaltetem Edge (Fenster bleibt über KIS oder Word, Aufnahme läuft weiter); BT-LIVE-007 bleibt `not_run`.

<a id="wg-wp-03"></a>
### WG-WP-03 – Einfügebestätigung als Selbstauskunft (WG-EXP-007, WG-LIVE-002) · M · nach O-WG-03

- **Ziel:** Nach «In die Zwischenablage kopiert.» erscheint optional der Knopf «Im anderen Programm eingefügt». Er legt einen getrennten Beleg `user_confirmed` an. Der Beleg ist ausdrücklich eine Angabe der Person, kein technischer Nachweis.
- **Dateien:** `src/clinic/routes_clipboard.py` (neues Ergebnis nach `copied`, nur auf eigenen Anspruch), `src/clinic/clipboard_ledger.py`, `static/js/clinic/clipboard-ui.js`, `static/js/clinic/live-transfer-ui.js`.
- **Tests:** `tests/clinic/test_wp_clipboard_api.py` (Bestätigung nur nach `copied`, nicht nach `aborted` oder `denied`, idempotent), `tests/clinic/ui/clipboard-ui.test.js`.
- **Risiken:** Ein zusätzlicher Knopf belastet wenig technikerfahrene Nutzer. Personen könnten bestätigen, ohne geprüft zu haben. Darum nur, wenn der Owner den Nutzen sieht. `compose-output.js` und `clipboard-ui.js` liegen im selben Zug wie WG-WP-04.
- **UI:** DM-06 (Bestätigung ist Nebenaktion), DM-14, DM-20. Persona-Prüfung für den Ablauf Schreibkraft und Ausgabe.

<a id="wg-wp-04"></a>
### WG-WP-04 – Einfügen in geöffnetes Word- oder Writer-Dokument erklären und prüfen (WG-EXP-004, WG-EXP-005) · S + Labor · ohne Owner-Entscheid

- **Ziel:** Neben «Mit Formatierung kopieren» steht ein Satz: «Danach im geöffneten Dokument an die gewünschte Stelle klicken und Strg+V drücken.» Zusätzlich eine Laborprüfung mit Word und LibreOffice Writer: Einfügen einer synthetischen formatierten Fassung (Überschrift, Fett, Liste, Absatz) an eine Textmarke in einer Vorlage mit Kopf-/Fusszeile. Das Ergebnis wird mit Bildschirmfotos festgehalten.
- **Dateien:** `static/js/clinic/compose-output.js` (Hinweistext), `tests/clinic/ui/compose-output.test.js`; Laborprotokoll unter `clinic-evidence/parity/` (Name im Paket festlegen).
- **Risiken:** Word und Writer übernehmen HTML-Formatierung unterschiedlich. Abweichungen werden berichtet, nicht geglättet.
- **UI:** DM-14, DM-20. Keine neue Aktion, nur Mikrocopy; Persona-Prüfung nicht nötig.
- **Abnahme:** BT-EXP-004 und BT-EXP-005 bleiben `not_run`; der Laborbeleg ergänzt nur `target_evidence`.

<a id="wg-wp-05"></a>
### WG-WP-05 – Keycloak-Verzeichnis als Abgleichquelle (WG-ADM-009) · M · nach O-WG-05

- **Ziel:** `select_provider` kennt neben `synthetic-v1` eine Quelle `keycloak-v1`. Sie liest Mitglieder konfigurierter AD-föderierter Gruppen gepaged und lesend und liefert einen `DirectorySnapshot`. Vorschau, Einzelbestätigung und getrennte E-Mail-Bestätigung bleiben unverändert. Keine E-Mail-Autoverknüpfung.
- **Dateien:** `src/clinic/directory_provider.py`, `src/clinic/keycloak_directory.py` (Mitgliederabfrage), `src/app.py` (Konfiguration, kein neuer CLINIC_MODE-Zweig).
- **Tests:** `tests/clinic/test_adm_directory_provider.py`, `tests/clinic/test_keycloak_directory.py` mit synthetischem Keycloak-Fixture; Beleg gegen die OpenCloud-Testumgebung (echte AD-Gruppen) als Staging-Nachweis.
- **Risiken:** Rechte des Dienstkontos nur lesend; Geheimnis nur als Datei; Paging und Abbruch; Benutzer ohne stabile ID werden verworfen.
- **Abnahme:** BT-ADM-009 bleibt `not_run` bis zum Lauf in einer isolierten Testdomäne; P-237 bleibt der offene Tenant-Nachweis.

<a id="wg-wp-06"></a>
### WG-WP-06 – Soll/Ist der Autorenzuordnung je Gerät (WG-IMP-009) · S–M · Text nach O-WG-06

- **Ziel:** Die Geräteansicht zeigt je Gerät den in Ploudrli zugeordneten Autor (Gerätealias) und den zuletzt im Dateikopf gemeldeten Autor und markiert eine Abweichung. Rein lesend, kein Auftrag an den Agenten.
- **Dateien:** `src/clinic/device_inventory_view.py`, `static/js/clinic/compose-import.js`.
- **Tests:** `tests/clinic/test_wp_device_inventory_view.py`, `tests/clinic/ui/compose-import.test.js`; WB-012-Prüfung in `tests/clinic/test_acc_12_agent_boundaries_recovery.py` muss unverändert grün bleiben.
- **Vorab im Paket klären:** ob Inventarzeilen die Geräte-ID tragen. Sonst Abgleich nur auf Quellen- oder Stationsebene und das im Bericht nennen.
- **UI:** DM-08, DM-09, DM-10, DM-14. Persona-Prüfung für die Teamleitung oder IT-Ansicht.

<a id="wg-wp-07"></a>
### WG-WP-07 – Handlungshinweis bei älterer Firmware (WG-IMP-010) · S · Text nach O-WG-06

- **Ziel:** Bei Vergleich «Älter» erscheint ein klarer nächster Schritt (Wortlaut nach O-WG-06, zum Beispiel «Bitte der IT melden. Die Gerätesoftware wird ausserhalb von Ploudrli aktualisiert.») und oben die Zahl betroffener Geräte.
- **Dateien:** `static/js/clinic/compose-import.js`, `tests/clinic/ui/compose-import.test.js`.
- **UI:** DM-13, DM-14. Persona-Prüfung nicht nötig (nur Hinweistext).

<a id="wg-wp-08"></a>
### WG-WP-08 – Handmikrofon und Pedal ohne Browserfokus messen (WG-OPS-003) · S + Labor · Messung ohne Owner-Entscheid

- **Ziel:** Auf einem Klinikarbeitsplatz mit verwaltetem Edge messen, ob WebHID-Eingaben des SpeechMike (SMP3700/SMP3710) und des Fusspedals im Browser ankommen, wenn ein anderes Programm im Vordergrund ist. Gleiche Messung für ein minimiertes Browserfenster. Geräte gemäss Owner-Antwort Q-20 (in der Klinik eingesetzte Philips-Modelle).
- **Dateien:** nur das bestehende Laborprotokoll `clinic-evidence/parity/pedal-handmic-evidence.md` (P-230) um eine Spalte «Ereignis bei fremdem Vordergrundprogramm» ergänzen; kein Produktcode. Die Regel aus Schritt 5 dieses Protokolls bleibt: Eingaben ohne Seitenfokus werden nicht verarbeitet.
- **Folgepaket nach O-WG-08:** nur wenn die Messung ankommende Eingaben belegt und der Owner der Ausnahme von Schritt 5 zustimmt. Dann `static/js/clinic/handmic-webhid.js` und `pedal-ui.js` mit sichtbarem Status «Handmikrofon steuert auch im Hintergrund» und eigenem Test.
- **Risiken:** versehentliches Aufnehmen im Hintergrund; ohne Messung bleibt das Ergebnis `not_run`.

<a id="wg-wp-09"></a>
### WG-WP-09 – App beim Anmelden starten und Zähler am App-Symbol (WG-OPS-004) · S · nach O-WG-09

- **Ziel:** (a) `docs/de/user-guide/pwa.md` und die Betriebsdoku beschreiben die Browserrichtlinie der IT, die die installierte App bei der Windows-Anmeldung öffnet. Der Text bleibt dabei: Das ist der Browser, kein eigener Trayprozess. (b) Zahl offener Arbeitslisteneinträge am App-Symbol über die Badging-Schnittstelle, ohne Namen oder Inhalte; bei Abmeldung wird der Zähler entfernt.
- **Dateien:** `docs/de/user-guide/pwa.md`; `static/js/clinic/worklist-refresh-ui.js`; `tests/clinic/ui/worklist-refresh-ui.test.js`.
- **Risiken:** OSD-Q-07 erlaubt nur Hinweise in der App; ein Zähler am App-Symbol braucht deshalb eine eigene Zustimmung. Badging funktioniert nur bei installierter App in Chromium-Browsern.
- **UI:** DM-14. Persona-Prüfung nicht nötig, wenn nur der Zähler hinzukommt.

### Reihenfolge

1. **Ohne Owner-Entscheid sofort:** WG-WP-01, WG-WP-04, WG-WP-08 (Messung). Sie berühren verschiedene Dateien und können parallel laufen.
2. **Nach Owner-Entscheid:** WG-WP-05, WG-WP-06 mit WG-WP-07 (gleiche Datei `compose-import.js`, ein Zug), WG-WP-09, WG-WP-02, WG-WP-03.
3. **Hot-Dateien:** `compose-live.js` (WG-WP-02) und `compose-output.js` oder `clipboard-ui.js` (WG-WP-03, WG-WP-04) jeweils nur ein Paket gleichzeitig.

## Owner-Entscheide

<a id="o-wg-02"></a>
**O-WG-02 – Schwebendes Diktatfenster.** Darf Ploudrli auf dem Desktop ein Browserfenster anbieten, das über anderen Programmen bleibt? Empfehlung: ja, nur mit Status und Knöpfen, ohne Diktattext, nur auf Klick.

<a id="o-wg-03"></a>
**O-WG-03 – Einfügebestätigung.** Soll nach dem Kopieren ein Knopf «Im anderen Programm eingefügt» erscheinen? Empfehlung: zuerst nicht bauen; erst wenn Schreibbüro oder Revision die Angabe brauchen.

<a id="o-wg-05"></a>
**O-WG-05 – Verzeichnisquelle.** Ist das AD-föderierte Keycloak die vorgesehene produktive Quelle für den Benutzerabgleich (passend zu OSD-Q-14)? Empfehlung: ja, lesend, mit eigenem Dienstkonto.

<a id="o-wg-06"></a>
**O-WG-06 – Gerätepflege.** Wer ändert Autorenliste, PIN, Verschlüsselung, Energiesparen und Firmware der Philips-Geräte, solange Ploudrli das nicht darf? Empfehlung: die IT mit dem Werkzeug des Herstellers, ausserhalb von Ploudrli; Ploudrli zeigt nur Abweichungen.

<a id="o-wg-08"></a>
**O-WG-08 – Handmikrofon ohne Browserfokus.** Erst nach WG-WP-08: Dürfen Handmikrofontasten wirken, wenn ein anderes Programm vorne ist? Das wäre eine Ausnahme von Schritt 5 in `clinic-evidence/parity/pedal-handmic-evidence.md`. Empfehlung: nur «Aufnahme pausieren» und «Aufnahme fortsetzen» bei sichtbarem Status, nie Freigabe oder Senden.

<a id="o-wg-09"></a>
**O-WG-09 – Start und Zähler.** Soll die IT die App beim Anmelden öffnen lassen, und darf die Zahl offener Einträge am App-Symbol erscheinen? Empfehlung: Start bei der Anmeldung nur für Schreibbüro-Arbeitsplätze; Zähler ja, nur als Zahl.

## Geprüft, nicht vorgeschlagen

| Option | Grund |
|---|---|
| Browsererweiterung, Native Messaging, localhost-Dienst, Electron, Tauri, WPF | Harte Grenze in AGENTS.md und `clinic-spec/CLAUDE.md` §1 |
| Fenster-, Office- oder Hotkey-Funktionen im Import-Agenten | Agent nur für Import (`clinic-spec/CLAUDE.md` §1, WB-012) |
| Keyboard Lock im Vollbild (WG-OPS-003) | Wirkt nur, solange Ploudrli im Vollbild vorne ist, also keine globalen Hotkeys; Vollbild und Beenden per langem Esc sind für wenig technikerfahrene Nutzer verwirrend |
| `ms-word:`-Protokoll zum Öffnen einer Datei in Word (WG-EXP-004) | Öffnet ein neues Dokument, fügt nicht in ein geöffnetes ein; startet ein natives Programm aus dem Browser |
| Web Share oder `mailto:` mit Audio (WG-EXP-009) | OSD-Q-11: keine Mailintegration |
| Dokument hochladen und an Audio binden (WG-EXP-010) | OSD-Q-10 und OSD-Q-13 |
| WebHID-Schreibberichte an PocketMemo (WG-IMP-009, WG-IMP-010) | Kein geprüfter Herstellervertrag; unbekannte HID-Berichte sind verboten |
| Lokale Windows-Konten über Agent oder Browser (WG-ADM-009) | OSD-Q-14: kein SAM-Zugriff |
