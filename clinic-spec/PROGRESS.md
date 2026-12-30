# Fortschritt V4

## Bereinigung der Laufzeitabhängigkeiten vom 30. Dezember 2026

Die Aufnahme-API liefert Notizen und Zusammenfassungen als gespeicherten Markdown-Text. Die ungenutzten HTML-Felder und ihre Konvertierung wurden entfernt. `bleach` und `markdown` entfallen aus `requirements.txt`. Die vorhandenen Lockdateien müssen für den CI-Abhängigkeitsaudit neu erzeugt werden.

## CI-Korrektur vom 29. Dezember 2026

Die Speicherbestätigung und die Arbeitslistentabelle bleiben mit breiteren Systemschriften im verfügbaren Platz. Die Browserprüfungen für Abmeldung verwenden eigene Sitzungen. Der Entra-Loopback-Test verwendet die Browserauflösung von Playwright. Die ASR-Tests stellen ihren globalen Connector wieder her, damit nachfolgende Uploadtests Remux und Kompression prüfen können.

Die gemeldeten Fehler wurden lokal vor der Korrektur nachgestellt. Die gezielten Prüfungen liefen danach grün, einschliesslich der Uploadfälle auf PostgreSQL 16. Der Lauf auf GitHub Actions steht aus.

## Batch 3 – Browserabnahme und Auditkatalog

Die Prüfung T-055 wartet nach der Abmeldung auf das Anmeldedokument und danach auf die Browserbereinigung. Eine verzögert ausgelieferte Anmeldeseite reproduzierte den bisherigen Testfehler. Der [Auditkatalog](../docs/admin-guide/audit-log.md#clinic-events) dokumentiert angenommene Aufnahmen älterer Webrecorder ohne Prüfangaben.

Eine separate Chromium-Probe bestätigt für X4-024 normalisierten Bundle-Text (NFC) und den Erhalt des gültigen Audioankers nach dem erneuten Öffnen. Die Änderung der bisherigen Testannahme steht zur Entscheidung aus.
## FX-ASR-SILENCE – Stille und Geräusche im Diktat

Die lokale Erkennung verwirft Segmente mit hoher Wahrscheinlichkeit für fehlende Sprache und zugleich geringer Textsicherheit. Bei digitaler Stille wird auch Text ohne solche Messwerte verworfen. Die beobachtete Floskel «Bis zum nächsten Mal.» zählt nur zusammen mit einem gleichförmigen Geräusch oder Ton in einer kurzen Aufnahme. Leise Sprache und diese Formulierung in diktiertem Text bleiben erhalten, wenn die Signale keinen Ausschluss begründen.

Ohne erkannte Sprache zeigt Ploudrli «Keine Sprache erkannt». Die Aufnahme bleibt abspielbar. Der Lauf legt keine Textfassung und keinen Auftrag für eine Zusammenfassung an. Synthetische Upload-Tests decken Stille, Rauschen, Ton und leise Sprache ab. [Regressionstests](../tests/clinic/test_asr_silence.py)

Bei unklarer Akustik bleibt der Text erhalten, wenn die Antwort keine Segmentliste mit gültigen numerischen Messwerten enthält. Das gilt auch für die Modellreferenz der daraus erstellten ASR-Fassung.

## GRK-T-05 – Gesamtkosten prüfen

Für die Kostenplanung eine Kopie der [JSON-Vorlage](supplements/grok-review/planning/tco-inputs.json) bearbeiten. Das Skript liest die Datei und gibt den Bericht als JSON aus. Die Vorlage bleibt unverändert.

```text
venv/bin/python scripts/clinic_tco_report.py pfad/zur/kostenvorlage.json
```

Unbekannte Pflichtpositionen bleiben `null`. Der Bericht nennt die fehlenden Felder je Szenario. `0` steht für ausdrücklich bestätigte Nullkosten. Die Rechnung verwendet einmalige Kosten, monatliche Kosten und anteilige Jahreskosten über den gemeinsamen Zeitraum. Arbeitsstunden und genehmigter Stundensatz bleiben Pflichtangaben. Sind die Personalkosten bereits erfasst, benennt `labor_input.included_in_cost_items` die betroffenen Felder als `Gruppe.Position`. Das Skript zählt den Stundenbetrag dann kein zweites Mal.

Für Testdaten auf oberster Ebene `"synthetic": true` setzen. Der Bericht kennzeichnet die Testkosten und gibt vollständige Summen als CHF-Dezimaltext mit zwei Nachkommastellen aus. Unvollständige Berichte haben `status` gleich `unvollständig` und `total_chf` gleich `null` für die betroffenen Szenarien. Fehlerhafte Eingaben brechen mit Exit-Code 2 ab. Echte Kosteneingaben und die Budgetfreigabe stehen aus. [Abnahmetest GRK-T-05](../tests/clinic/test_d_grk_t_05.py)
## 2026-12-04

### Stand und Geltung

Dieser Eintrag beschreibt den Stand der Abnahmewelle um `probe/b2-plus` (Commit `b1ff67e24`) vom 4. Dezember 2026. Spätere Deploys vom 4./5. Dezember haben diesen Stand erweitert; die Klinik-Release-Notiz dazu ist ein eigenes Paket (siehe Offene Grenzen). Die drei schweren Upload-Integritätsbefunde aus diesem Eintrag sind mit `502c25f83` behoben. Weitere Arbeitspakete können auf eigenen Branches liegen.

Alle Nachweise stammen aus lokalen Läufen mit synthetischen Konten und Daten. Die Zahlen gelten für den jeweiligen Paketstand. `tests/acceptance.json` bleibt bei 247 Tests `not_run` und 5 `passed`; ein grüner Pytest-Knoten ändert diesen Status nicht. Dieser Eintrag ist keine Produktivfreigabe und behauptet keine 1:1-Parität. Die 13 offenen Webkonflikte (WG) bleiben offen.

Gates der Integrationsstapel nach dem Arbeitsstand von 08:07 UTC: Stapel 1 (`6ef965f9e`) meldete in der vollen Suite 13’214 bestanden, 135 übersprungen und 12 erwartete Fehler sowie 3236 Frontendtests; ein Ergebnis der seriellen Klinik-Suite ist dort nicht eingetragen. Für Stapel 2 (`263e65339`) waren 3239 Frontendtests grün, volle und serielle Suite liefen noch. Korrekturen aus Stapel 2 liegen auf `fix/fx-b2-session`, `fix/fx-b2-ui` und `fix/fx-b2-ingest` und sind in `probe/b2-plus` nicht enthalten. Für `b1ff67e24` ist kein voller Suitenlauf belegt.

### Abnahmewelle in Software (in `probe/b2-plus`)

| Paket | Umfang | Belegtes Ergebnis |
|---|---|---|
| ACC-01 | T-009, T-071, WB-006: lokale Abläufe ohne Identitätsanbieter | 3 bestanden |
| ACC-02 | T-073, T-074, T-078, T-079: Erstkonto, letzter Admin, Passwort | 11 bestanden |
| ACC-03 | T-075 bis T-077: Aktivierung, Reset, Richtliniensperren | 6 bestanden |
| ACC-04 | T-080, T-081, T-093, T-094: Sitzungssicherheit | 9 Tests der Paketdatei grün, zusätzlich sieben rote Befundproben ausserhalb des Commits. Korrekturen mit eigenen Tests; die Paketdatei bestand danach erneut mit 9 Tests |
| ACC-05 | ACL und Pools | 8 bestanden, 4 erwartete Fehler (Befunde X4-002 und T-092) |
| ACC-06 | T-039, T-058, X4-012, T-060: Angriffsschutz und PIN-Vorrang | 16 bestanden, 5 erwartete Fehler (T-060, offen) |
| ACC-07 | T-020, T-061, T-062, X-002, X-009, X4-007: Freigabebindung und Revisionen | 9 bestanden |
| ACC-08 | T-016, T-017, T-036, T-054, X-006: Ausfälle und Bearbeitungssperre | Zuerst 5 bestanden, 1 Befund; nach der Korrektur 6 bestanden |
| ACC-09 | Exportintegrität im Browser | 5 bestanden, 2 erwartete Fehler (X4-015 und WB-014, Korrekturen auf Branches) |
| ACC-10 | T-012, T-013, T-069, X4-011, X4-019, WB-001: Pool, Fall, Statistik | 6 bestanden |
| ACC-11 | Importidentität und Aufnahmeende | Zuerst 4 Befunde; nach der Korrektur bestanden 21 gezielte Tests, davon die unveränderte Abnahmedatei |
| ACC-12 | Importagent: Wiederanlauf und Grenzen | 9 bestanden, 1 erwarteter Fehler (T-068, danach korrigiert: 116 gezielte Tests bestanden) |
| ACC-14 | X4-005, X4-008, X4-024, WB-008, WB-009, WB-015: Offline-Profil, Live-Fencing, Textanker | 6 bestanden; zusätzlicher Befund zu X4-024, danach korrigiert |
| ACC-17 | T-035, T-056, T-057, T-059, T-098, X4-021, X4-022, WB-018: Lieferkette, Startsperren, Trainingssperre | Zuerst 14 bestanden, 4 erwartete Fehler; die vier Markierungen sind nach den Korrekturen entfernt |
| ACC-18 | GRK-T-02, -04, -06, -08, -09: Freigabesperren | 9 bestanden; GRK-T-04, -06, -08, -09 im Softwareteil bestanden, GRK-T-02 mit zwei Befunden `failed` |

Die Zeilen nennen Softwarebelege. Wo eine Abnahme Philips, Entra, KIS, Pedal, Office, ein echtes Handy oder PostgreSQL im Betrieb verlangt, bleibt dieser Teil offen. Zu GRK-T-02 betreffen die Korrekturen aus ACC-11 den Widerruf des Aufnahmeendes und das Simulator-Ende im Produktionsprofil; die beiden Proben aus ACC-18 wurden danach nicht belegt wiederholt. Ausserdem wertet der Paketvalidator den Inhalt von `planning/blockers.json` nicht aus (offene Härtungslücke).

### Gefundene und behobene Produktbefunde (in `probe/b2-plus`)

| Befund | Korrektur | Nachweis des Korrekturpakets |
|---|---|---|
| X4-002: Fallansicht ignorierte ausdrückliche Sichtbereiche | `1d4510206` | 608 bestanden, 2 erwartete Fehler |
| T-036/X-006: Absturz zwischen Speichern und Erkennungsauftrag | `aca2a72c3`, `b1ff67e24` | 138 gezielte Python- und Browsertests bestanden |
| T-064/WB-010: Abschluss ohne Manifestprüfung, gekürzte Datei erhielt Quittung | `ca5499b34`, `b1ff67e24`, `502c25f83` | 12 Fälle zu T-064/WB-010 bestanden, 258 gezielte Tests bestanden. Die drei schweren Reviewbefunde zum Wiederholungs- und Stitch-Weg sind mit `502c25f83` behoben (siehe Offene Grenzen) |
| ORIG-BYTES: umgewandelte Bytes als Original gespeichert | `ca5499b34` | in denselben Läufen belegt |
| T-068: Agent brach nach unklarem Abschluss ab | `66524c0fb` | 116 bestanden |
| T-056: Dev-Mock scheiterte an komprimierten WAV-Uploads | `240b8a3ff` | Paket ACC17-Korrektur, siehe unten |
| T-057: Quelllink ohne Commitbindung (AGPL §13); offene Pins sperrten `production` nicht | `31b736251`, `63a8d5fab` | Paket ACC17-Korrektur |
| X4-021: Originalartefakte nicht vom Docker-Buildkontext ausgeschlossen | `4ea0e0288` | Paket ACC17-Korrektur |
| T-020-extra: zweite Freigabe bei wartendem Abschlussauftrag mit HTTP 500 | `c054418d6` | 241 bestanden |
| X4-024: `.sdict`-Roundtrip verlor Audioanker | `72f0eb086` | 5 und 240 bestanden; weiterer Lauf 54 bestanden, 7 erwartete Fehler |
| T-080, T-093, T-094: fremde Proxy-Header, fehlendes `no-store`, Sitzungsgrenzen, Abmelden ohne Serverwirkung | `464b7c168`, `510be47b3`, `f71ff819f`, `7540d746e` | 1463 bestanden, 3 übersprungen; ACC-04 9 bestanden |
| T-081: laufender Audiostream nach Kontodeaktivierung | `184ffdb42` | 757 bestanden |
| T-004, T-006, X-001, T-063: Folgefassung, Instruktionsaudio, Widerruf, Simulator-Ende im Produktionsprofil | `15a4923a6` | 21 und 588 bestanden; 36 auf PostgreSQL 16 |

Paket ACC17-Korrektur: gezielte Läufe mit 99 bestandenen Tests und 1 erwarteten Fehler sowie 240, 222 und 61 bestandenen Tests. T-006 bedeutet nur, dass Instruktionsaudio sichtbar als nicht unterstützt gilt; es wird nicht importiert.

Bewusste Abweichung T-092: Ein Site-Admin ohne Fachrolle kann fremdes Audio und Transkript öffnen. Das folgt dem Owner-Entscheid W12 vom 18.11.2026; die Zugriffe werden wie andere protokolliert. Es ist kein behobener Befund.

Die Sitzungshärtung hat Betriebsfolgen: Staging braucht `TRUSTED_PROXIES` mit der Adresse des Reverse-Proxys, und angemeldete Personen müssen sich nach dem Einspielen neu anmelden.

### Oberfläche (in `probe/b2-plus`)

- Knöpfe, Reiter, Aufklapper, Admin-Aktionen und Hauptaktionen nach der Knopfregel: nach `a98b8159b` 8812 Klinik-Tests bestanden (29 übersprungen) und 3208 Frontendtests. Die weiteren Pakete zu Admin-Knöpfen, Hauptaktion und Aufklappern belegen 3201 bis 3203 Frontendtests und gezielte Python-Tests.
- Handyaufnahme: Entwürfe, Versandstatus, Einstellknöpfe, fehlendes Sekretariat, leere Sitzungsrubriken und die iOS-Bildschirmwarnung sind korrigiert; je nach Teilpaket bis 3207 Frontendtests, im ersten Teilpaket 198 Python- und Browsertests. Die Prüfungen M3 bis M5 und alle weiteren M-Prüfungen auf echtem iPhone bleiben offen.
- OpenCloud-Speicherdialog: siehe den eigenen Abschnitt weiter unten.
- Audit-Schreiber: `flush` unterbricht die Wartezeit nach einem Fehler (`8eaba5911`).

### Pakete auf eigenen Branches (noch nicht integriert)

| Branch | Umfang | Belegt | Offen |
|---|---|---|---|
| `fix/x4-015-file-export-unknown` | X4-015: Datei-Export antwortet 409, solange ein Ausgabeversuch unklar ist | 744 bestanden, 9 übersprungen, 1 erwarteter Fehler; 3202 Frontendtests | Markierungen in ACC-09 beim Zusammenführen mit WB-014 abgleichen |
| `fix/recorder-browser-stop` | WB-005: vom Browser beendete Aufnahme gilt nicht mehr als laufend | 177 gezielte und 3239 Frontendtests | Browserfall aus ACC-13 mit dieser Korrektur nicht belegt wiederholt |
| `fix/ui-fix-08` | Knopfregel für Kopfzeile, Menü, Reiter, Aufklapper | 3238 Frontendtests; 436 bestanden, 2 Fehler durch eine Log-Option, deren Datei ohne die Option mit 33 Tests bestand | «Datei» bleibt ein als Knopf gestalteter Link |
| `fix/ui-fix-04` | Benutzermenü und deutsche Konto-Rückfalltexte | 161 und 5 bestanden; 3236 Frontendtests | – |
| `fix/ui-fix-03` | Listenaktionen als Rahmenknöpfe | 117 gezielte und 3237 Frontendtests | – |
| `fix/audio-german-fallbacks` | deutsche Rückfalltexte der Aufnahme; enthält auch WB-005 | 81 bestanden; 3243 Frontendtests | – |
| `test/wp-acc-13` | T-055, T-064, WB-005, WB-007, WB-010 | Ursprünglich 12 bestanden, 7 rot. Mit der Chunk-Korrektur 18 bestanden, 1 rot (WB-005) | Erst zusammen mit der WB-005-Korrektur integrieren und neu fahren |
| `test/wp-acc-15` | T-053, T-082 bis T-087: Entra-Verknüpfung | 9 bestanden | echter Entra-Tenant |
| `test/wp-acc-16` | T-088 bis T-091, T-095, T-097, X4-017, X4-018 | 8 bestanden | echter Entra-Tenant, Windows-Domäne, lokale Windows-Konten (WG-ADM-009) |
| `feat/wb014-save-picker` | WB-014: Speicherdialog des Browsers | 79 bestanden, 1 erwarteter Fehler; 5 Browserabläufe; 3242 Frontendtests | Dateidialog nur simuliert |
| `feat/d-t031-audit-append-only` | T-031: Auditprotokoll nur ergänzbar | 9 Tests auf SQLite, 3 auf PostgreSQL 16 | Voller Lauf vor der Korrektur mit 21 Fehlern; die betroffenen Dateien bestanden danach mit 116 Tests, kein neuer voller Lauf. Eigentümer-Skript erst nach geprüfter Datenbanksicherung auf Staging anwenden |
| `feat/d-grk-t03-benchmark-runner` | GRK-T-03: lokaler ASR-Messlauf mit gesperrten Grenzwerten | 29 bestanden | keine freigegebenen Grenzwerte, kein freigegebener Testsatz |
| `feat/d-grk-t05-tco-check` | GRK-T-05: unvollständige Kostensummen gesperrt | 4 bestanden | echte Kosten und Budgetfreigabe |
| `feat/wg-docx-format` | freigegebene Textformatierung in DOCX-Vorlagen | 43 bestanden; 3240 Frontendtests | Schrift, Grösse, Ausrichtung und Abstand werden nicht übernommen |
| `feat/wg-pwa-job-nachweis` | Serverauftrag läuft nach Schliessen des Tabs weiter | 16 bestanden | WG-OPS-004; installierte App am Arbeitsplatz |
| `feat/wg-wp-09-autostart-badge` | Verwalteter Edge-Anmeldestart und persönlicher Arbeitslistenzähler am App-Symbol | 72 gezielte Python- und 3327 Frontendtests bestanden; 83 Import-Agent-Tests unter Linux bestanden | WG-OPS-004 offen; Windows-Anmeldestart, Dienststart und Anzeige am installierten Symbol im Labor prüfen |
| `feat/wg-original-speichern` | Originalaufnahme am Diktat herunterladen | 20 bestanden | WG-EXP-009 |
| `feat/wg-tasten-live` | Tastenkürzel «Bindung lösen» im Live-Diktat | auf `92d17244d` 89 bestanden, 1 Fehler in der Aktionsliste; Liste in `607e1cb9f` ergänzt | Nachlauf nicht belegt; WG zu PAR-LIVE-006 und PAR-OPS-003 |
| `feat/wg-wp-01-bindung-fokus` | WG-WP-01: Webbindung im Browser | Bei aktivem Tab B speichert nur Entwurf A den synthetischen Audioclip und Text. Tastenkürzel, Neubindung und Schliessen geprüft. | WG-LIVE-006: Bindung an fremde Betriebssystemfenster |
| `feat/wg-firmware-anzeige` | Vergleich nennt «Gleich», «Älter», «Neuer», «Unbekannt» | 48 gezielte Frontendtests, 5 Browser- und 14 API-Tests | `test_p09_firmware` erwartet noch «Aktuell»; WG-IMP-010 |
| `feat/par-imp-007-name` | Dateiname bleibt beim Stapelimport erhalten | 137 bestanden | Gesamtfunktion Stapelimport |
| `feat/par-imp-007-amr` | AMR nur bei passendem Dateikopf | 51 bestanden | Gesamtfunktion Stapelimport |
| `feat/par-cor-005` | Rücksprung um Wörter nur mit belegten Ankern | 60 bestanden, 1 übersprungen; 3245 Frontendtests | physisches Pedal, Referenzvergleich, Persona-Panel |
| `feat/par-live-005` | Live-Ausgabe kopiert nur Text | 5 Browsertests; 3240 Frontendtests | bei 390 × 844 und 200 % Schrift liegt «Text kopieren» teilweise unter dem ersten Bildschirm |
| `feat/acc-evidence-tool` | Abnahmebelege per Skript erzeugen | 5 bestanden | noch nicht gegen das echte `acceptance.json` ausgeführt |
| `docs/handbook-20261204` | Handbuch Deutsch und Englisch | `mkdocs build --strict` erfolgreich; 3240 Frontendtests | – |
| `docs/lab-protocols-20261204` | 174 Laborprüfpunkte in neun Blöcken | Paketvalidator bestanden; kein Punkt angekreuzt | alle Laborprüfungen |

Die Pakete liefen ohne gemeinsamen vollen Suitenlauf. Wo keine Prüfung auf echtem Gerät genannt ist, wurde keine ausgeführt.

### Offene Grenzen

- Upload-Integrität: Die drei schweren Reviewbefunde auf `b1ff67e24` (wiederholter Abschluss vergleicht nur die Manifest-Angabe; Zusammenbau schreibt ersetzte Bytes und löscht die Prüfsumme; Aufnahme ohne Manifest wird vor dem Speichern gekürzt) sind mit `502c25f83` (`fix(clinic): verify and preserve recording upload bytes`) behoben und in diesem Stand enthalten. Gezielte Läufe: `tests/test_recording_stitch.py`, `tests/test_recording_sessions.py`, `tests/clinic/test_wp_v8_web_ingest.py` (55 bestanden).
- Laborlücken: echtes iPhone (M-Prüfungen), Philips-Geräte und Importagent am Gerät, Pedal und Mikrofone, Entra-Tenant, Windows-Domäne, KIS, Word und Writer, Referenzvergleich mit DNS Comfort, ASR-Qualität und Betrieb vor Ort.
- Geräteverwaltung (DM-11 / NS-14): Die Owner-Entscheide vom 4. Dezember 2026 zu OQ-1 bis OQ-9 stehen im [Geräteplan](planning/device-management-plan.md); PIN und Aufnahmeverschlüsselung sind als [Scope-Abweichungen](planning/owner-scope-deviations.json) eingetragen. Die Planabschnitte zu Kennwort, `clinic_device_secret` und Vorgabe «Aufnahmen verschlüsseln» sind an OQ-5 (nie) angepasst. WG-IMP-009/010 bleiben `open`, ohne Gerätenachweis.
- Weblücken: Die 13 WG bleiben `open`. Der AD-Abgleich braucht lesenden Zugriff auf eine Testdomäne, die Philips-Schreibwege brauchen einen geprüften Gerätevertrag, PAR-EXP-010 braucht eine ausdrückliche Entscheidung im Verhältnis zu OSD-Q-10 und OSD-Q-13.
- Klinik-Release-Notiz: Der Stand der Deploys vom 4./5. Dezember 2026 für Mitarbeitende ist als separates Paket `docs/release-notiz-2026-12-05` vorgesehen (`docs/de/release-notes/2026-12-05.md`). HANDOFF bleibt unberührt.

### Fragen an den Owner

- T-060: Welche Admin-Einstellungen erhalten eine feste Klinik-Obergrenze? Kandidaten sind `user_search_scope=everyone`, `enable_auto_deletion`, `global_retention_days`, `auto_export_delete_with_recording` und `opencloud_enabled`.
- PAR-COR-001: Soll eine Schreibkraft eine DOCX-Datei von der Festplatte in den Schreibplatz laden? Empfehlung: nein, weil OSD-Q-13 den Dokumentimport ausschliesst.
- PAR-WF-012, PAR-WF-014, PAR-ADM-010, PAR-EXP-008, PAR-OPS-010: Diese Zeilen stehen im Fragenregister ohne ausformulierte Frage. Die Planung baut dazu nichts, weil Owner-Entscheide vorliegen: KIS-Nachtrag (OSD-Q-05) und Postversand (OSD-Q-07) bleiben als Teilklauseln offen; Windows-SSO (OSD-Q-15), Kopie des geschriebenen Dokuments (OSD-Q-10) sowie Citrix und RDP (OSD-Q-21) sind als ganze Zeilen gestrichen. Die zugehörigen Verhaltenstests werden nicht `passed`.

## OpenCloud – Desktop-Speicherdialog

Die Vorlage «Ploudrli OpenCloud Mockups v2» konkretisiert den bestehenden Speicherdialog. Der Ausgangstitel und die Angaben zur gespeicherten Dokumentfassung stammen aus der Dokumentkarte. Die Person wählt einen Arbeitsbereich und einen Ordner und prüft Dateiname und Format vor dem Speichern. Die Bestätigung zeigt die Kopie am gewählten Ziel. Markdown und Word verwenden weiterhin die vorhandenen Exportwege.

Ein Namenskonflikt gilt für die Kombination aus Zielordner und Dateiname. Nach einem Ladefehler lässt sich derselbe Ordner erneut abrufen. Bei unklarem Speicherstatus bleibt die Statusabfrage an den ursprünglichen Auftrag gebunden. Die [Zustandstests](../tests/clinic/ui/opencloud-save.test.js) prüfen die Anfragen und Zustandswechsel. Der [Browsertest](../tests/clinic/browser/test_opencloud_save_dialog.py) bedient den Dialog über die Dokumentkarte.

## Sekretariate – Auswahl beim Nachladen

Wenn beim Erstellen eines Sekretariats die aktualisierte Liste verspätet eintraf, konnten die aktive Auswahl und die laufende Mitgliedersuche verloren gehen. Der Fix erhält die letzte bewusste Auswahl. Drei synthetische Chromium-Proben verzögerten die echte Listenantwort. Geprüft wurden das neue Sekretariat, ein inzwischen gewähltes anderes Sekretariat und der Wechsel A → B → A. In allen drei Fällen blieb der Suchbegriff erhalten. Genau ein erfolgreicher Schreibzugriff fügte das Mitglied dem gewählten Sekretariat hinzu. Eine separate API-Lesung bestätigte die Zuordnung. [Verspätete Listenantworten im Komponententest](../tests/clinic/ui/compose-admin-pools.test.js) · [Browsertest für die Mitgliedschaft](../tests/clinic/test_wp_v8_142_clients.py)

Zwei weitere Browserprüfungen warten auf den sichtbaren Zielzustand. Nach dem Öffnen eines Manifest-Kurzbefehls muss der abgemeldete Browser auf der erfolgreichen Anmeldeseite genau ein sichtbares Passwortfeld vorfinden. In der Berechtigungsmatrix muss die tatsächliche Entscheidungsvorgabe geladen sein. Beide Prüfungen bestanden auch bei gezielter Verzögerung. [Manifest-Kurzbefehle](../tests/clinic/test_wp_clinic_manifest.py) · [Berechtigungsmatrix](../tests/clinic/browser/test_adm_action_matrix.py)
## Arbeitsstand nach der Spracherkennung

Wenn die Spracherkennung während des Ladens einer Aufnahmeliste fertig wurde, konnte die Anzeige «Text erstellt» und «In Vorbereitung» zusammen stehen bleiben. Die Liste liest jetzt den Arbeitsstand und das Erkennungsergebnis mit derselben Datenbankabfrage. Solange die Erkennung läuft, aktualisiert der Browser die Anzeige weiter. Eine frühere Textversion bleibt auch dann sichtbar, wenn das Diktat wieder in Vorbereitung ist.

Auf SQLite und PostgreSQL 16 prüften sechs Browserläufe den Abschluss der Erkennung zu drei verschiedenen Zeitpunkten. Sechs weitere Prüfungen bestätigten unter anderem den Erhalt der laufenden Datenbanktransaktion, die Protokollierung eines berechtigten Fremdzugriffs und die Anzeige fehlgeschlagener Erkennungen. [Regressionstests](../tests/clinic/test_wp_v8_recordings_asr_snapshot.py)

## Mobile Aufnahme – Symbole

Vier diktierende TinyTroupe-Personas beurteilten synthetische Handyansichten. Alle vier erkannten die Pausenbalken und den Pfeil zurück zur Dokumentauswahl. Drei wünschten eine kurze Beschriftung für die Pause. Zwei hielten das alleinstehende Kreuz für eine mögliche Löschaktion. Der Zielname des Kopfpfeils blieb unklar.

Der Kopfknopf zeigt «← Aufnahmen», die Aufnahmesteuerung zeigt Pausenbalken mit «Pause», und die Dokumentauswahl zeigt das Kreuz mit «Schliessen». Im geöffneten Dokument genügt der Zurück-Pfeil. Er führt zur zuvor gewählten Zeile und setzt den Tastaturfokus dorthin. Der [Browsertest](../tests/clinic/browser/test_mobile_recorder_only.py) prüft die sichtbaren Texte, zugänglichen Namen, Touchflächen, Fokusrückgabe und Aufnahmezustände.

Im zweiten simulierten Bilddurchlauf ordneten Pflege und ambulanter Arzt alle vier Bedienelemente dem richtigen Folgezustand zu. Beide bewerteten den gezeigten Gesamtablauf mit 5 von 10 Punkten. Offen blieb für sie, wann ihr Diktat sicher gespeichert ist und was «Senden» ohne hinterlegtes Sekretariat bewirkt. Die zwei Befragungen verbrauchten zusammen 43’065 Abo-Tokens. [Vier Erstinterviews](evidence/mobile-aufnahme-symbole/erster-durchlauf) · [Zwei Nachinterviews mit Originalantworten](evidence/mobile-aufnahme-symbole/nachpruefung)

Auf 390 Pixel breiten Chromium-Testansichten blieben die Schaltflächen bei 16, 18 und 32 Pixel Grundschrift vollständig sichtbar. Beide synthetischen Testkonten konnten pausieren, fortsetzen, speichern und zu den Listen zurückkehren. Die Bilder dienten der simulierten Verständlichkeitsprüfung. Eine Prüfung auf einem physischen iPhone steht aus.

## OpenCloud – freiwilliger Export

Der lokale Auslieferungsstand enthält die [Spezifikation](docs/21_OpenCloud_Testumgebung_und_Export.md), die [einzeln ausführbaren Arbeitspakete](planning/OpenCloud_Arbeitspakete.md), den [Testbetrieb mit 33 Persona-Konten](../deployment/opencloud-test/README.md) und die [geprüften Gestaltungsvorlagen](planning/OpenCloud_Gestaltungsvorlagen.md).

Am 3. Dezember 2026 hat die synthetische Sozialarbeitsperson im Chromium-Browser eine gespeicherte Ploudrli-Version exportiert. Markdown lag im gewählten Klinik-Unterordner, Word im persönlichen Hauptverzeichnis. Beide Dateien öffneten sich im OpenCloud-Webinterface unter demselben Konto. Vor der Bestätigung und beim Abbruch gab es keinen Upload. Der mobile Einstieg erreichte denselben tiefen Klinikordner. Der Ploudrli-Kandidat lief mit eigener PostgreSQL-Testdatenbank; das Test-AD, Keycloak und OpenCloud liefen auf dem Testhost. [Browserprotokoll](evidence/opencloud-product-browser.json)

Am 3. Dezember bestanden alle sechs Repository-Gates auf Produktcommit `48b9b53d2`. Nach 139,8 Sekunden mit dem Kandidaten lief wieder die ursprüngliche Staging-Route. Alle zwölf Originalpersonas beurteilten ihre eigenen freigegebenen Staging-Aufnahmen. Der [Abnahmestand und die Beobachtungen](docs/21_OpenCloud_Testumgebung_und_Export.md#technische-abnahme-am-3-dezember-2026) trennen Browserbelege, simulierte Antworten und optionale Verständnistests.

## S00 – Herkunft und Wiederverwendung (T-051)

Der lokale Tag `v0.11.1` entspricht dem Lock und ist Vorfahr des geprüften Klinikstands. Die bestehende Verwaltungsoberfläche hat in Chromium einen fehlgeschlagenen Verarbeitungsauftrag erneut eingereiht. Vier Tests belegen die Verarbeitung über dieselben Benutzenden-, Aufnahme- und Jobtabellen sowie die bestehende Warteschlange. Der Lauf mit 14 bestandenen Tests deckt T-051 und das zugehörige Kriterium R-041 ab. T-035, T-057 und die Gesamtabnahme von S00 bleiben offen. [Laufmanifest](evidence/s00-t051-2026-12-02.json)

## UX-LOGIN – Anmelden und Konto aktivieren

Der Gestaltungsvorschlag für 390 und 1440 px zeigt die Anmeldung als Hauptaktion. Personen mit einem Einmalcode können ihr Konto in einem eigenen Formular aktivieren. Beide Ansichten verwenden auch bei englischer Browsersprache Deutsch (Q-51). Der Auftraggeber hat den Entwurf am 2. Dezember 2026 für Staging freigegeben und eine gezielte Prüfung des Loginpakets gewünscht. Die bestehende Markenfusszeile bleibt sichtbar. Das Persona-Panel lieferte wegen HTTP 429 keine Rückmeldung.

Der Login wurde lokal mit 120 gezielten Tests geprüft und am 2. Dezember 2026 auf Staging ausgeliefert (Commit `9ac40a8ca`). Der öffentliche Nachtest bei 390 und 1440 px bestätigte die beiden deutschen Ansichten im englischen Browser, die Tab-Reihenfolge und die Markenfusszeile.

## B1 – Korrektur zur Abnahme einreichen

Eine zugewiesene Schreibkraft mit Bearbeitungsrecht kann einen korrigierten Bericht ihres Sekretariats unter «Details» zur Abnahme einreichen. Die Abnahme und das Fertigstellen benötigen weiterhin das Freigaberecht. Auf Staging reichte eine Schreibkraft den korrigierten Bericht ein. Eine zweite Person gab die aktuelle Revision frei und exportierte sie als Word-Dokument. Die frühere Revision wurde abgewiesen. [Rollenfix auf Staging](https://github.com/joehomeskillet/ploudrli/pull/179)
## UX-PRIVAT-BREITE – Ergebnis einer privaten Aufnahme

Die Ergebnisansicht von Notizen und Sitzungen nutzt die verfügbare Inhaltsbreite. Ab 1024 px stehen Transkription und Zusammenfassung links und das Word-Dokument rechts. In schmaleren Desktopfenstern erscheinen die Karten untereinander. Der Browsertest prüft die Anordnung mit synthetischen Daten bei 820, 1280 und 1440 px. Die Staging-Abnahme vom 2. Dezember bestand bei 390, 820 und 1440 px ohne horizontalen Überlauf. [Messwerte der privaten Ansicht](../clinic-evidence/staging-acceptance-2026-12-02.md#ux-privat-breite)
## C8-MIN – Korrekturen aus der Staging-Abnahme

Die Arbeitsliste der Schreibkraft führt zum Diktat, der Zurück-Pfeil zeigt nach links und der Avatar verwendet Buchstaben. Bei der KI-Dokumenterstellung erscheint die erwartete Wartezeit. Der Schreibplatz lädt Vorlagen beim Öffnen der Auswahl. Die Staging-Abnahme steht aus.

Die Fachrechte- und Poolansichten verwenden ihre deutschen Klinikbeschriftungen direkt. Der Browsernachtest prüft auch ein Konto mit einer Ziffer im Namen.
## C8-BUTTON – Weitere Einstellungen als Schaltfläche

Auf «Neue Aufnahme» verwendet der Aufklappbereich «Weitere Einstellungen» die vorhandene Klinik-Schaltflächengestaltung mit Rahmen und Fläche. Das native `details/summary` bleibt erhalten und öffnet per Enter und Leertaste. Vier lokale Chromium-Fälle bei 390 und 1440 Pixeln in heller und dunkler Darstellung belegen 71 Pixel Höhe, sichtbaren Fokus und die Tastaturbedienung. Die 38 Tests der Aufnahme-Browserdatei und 3158 Frontendtests bestanden mit synthetischen Daten. Die Staging-Abnahme steht aus.

## C8-M6 – Sekretariat in allen Ansichten

Aufnahmen, Arbeitsliste, Archiv, Diktatdetails, Schreibplatz und Verwaltung verwenden «Sekretariat» oder «Sekretariate» für Empfängergruppen. Gespeicherte Namen bleiben erhalten. Die Staging-Abnahme steht aus.

## C8-M12 – Gesendete Berichte ansehen

Eigene Berichte mit gespeichertem Versandziel beim Sekretariat öffnen aus «Aufnahmen» als lesbare Karten, ohne die Bearbeitung zu übernehmen. Versandziele erscheinen mit Namen; technische Diktatkennungen in den Details und im Schreibplatz bleiben der Administration vorbehalten.
## SUM-04 – Globale Anweisung für Zusammenfassungen

Die Administration kann unter «Diktatvorlagen» die Anweisung für alle Zusammenfassungen bearbeiten oder den deutschen Standard wiederherstellen. Lokale Prüfungen mit synthetischen Daten belegen Speichern, Wiederherstellen und die Übernahme in den nächsten Zusammenfassungsauftrag. Die Staging-Abnahme mit dem lokalen Sprachmodell und das Persona-Panel stehen aus.

## SUM-03 – Persönliche Zusammenfassungsvorlagen

In den Einstellungen kann jede Person pro Aufnahmeart die eigene Vorlage anpassen oder wieder die Klinik-Vorlage wählen. Berichte für das Sekretariat verwenden die Klinik-Vorlage. Falls bereits eine persönliche Zusammenfassung besteht, wird sie beim Senden mit der Klinik-Vorlage neu erstellt. Auf Staging verwendete die private Notiz die eigene Vorlage und der gesendete Bericht alle sieben Überschriften der Klinik-Vorlage. Die ursprünglichen Kontoeinstellungen wurden wiederhergestellt. Das Persona-Panel steht noch aus. [Wirkungsnachweis vom 2. Dezember](../clinic-evidence/staging-acceptance-2026-12-02.md#sum-03)

## SUM-02 – Zusammenfassung nach Aufnahmeart

Bericht, Sitzung, Patientengespräch und persönliche Notizen haben eigene Zusammenfassungsvorlagen. Die Administration kann die Vorlage je Aufnahmeart bearbeiten oder als neue Version auf den Standard zurücksetzen. Die Staging-Abnahme mit dem lokalen Modell steht aus.

## SET-03 – Sekretariat als Empfängergruppe

Empfängerwahl, Arbeitsliste, Aufnahmen und Teamübersicht verwenden «Sekretariat» oder «Sekretariate». Die Staging-Abnahme und das Persona-Panel stehen aus.

## SET-02 – Einstellungen in Karten

Die Einstellungen zeigen vier Karten für Personen mit Autorenpool und drei für den Schreibdienst ohne Autorenpool. Jeweils ein Bereich ist offen. Lokale Chromium-Prüfungen mit synthetischen Konten decken die Reihenfolge, Tastaturbedienung und Einstellungszustände in heller und dunkler Darstellung ab. Die Staging-Abnahme und das Persona-Panel stehen aus.

## FX-cd9ace – Mit der Tastatur zur Arbeitsliste

Wechselt der Schreibplatz zu den Diktatdetails, wartet eine ausstehende automatische Lock-Anforderung bis zur Rückkehr zum Schreibplatz. Die Arbeitslistensuche aus den Details kann dadurch keinen neuen Bearbeitungslock auslösen.

## SA-43 – Klinikressourcen und ASR-Administration
Neun HTTP-Adapter prüfen Sitzungen und Berechtigungen unabhängig vom bisherigen Modusschalter. Die Freigabe für echtes ASR-Training und die Prüfung auf Staging bleiben offen.
## SA-44 – Ausgabe und Statistik ohne Modusschalter
Die Adapter für Diktatpakete, Zwischenablage, Dateiausgabe und Statistik prüfen den Zugriff unabhängig vom bisherigen Modusschalter. Ausgaben bleiben an die berechtigte Fassung gebunden. Berichte bleiben auf die explizit gewährten Autorinnen, Autoren und Autorenpools begrenzt. Staging-Abnahme am 30.11.2026 bestanden (clinic-evidence/staging-acceptance-2026-11-30.md).

## SA-40 – Identitäts-, Pool- und Importadapter
Registrierte Klinikadapter prüfen die Maschinenidentität, Rollen, Anbieterfreigaben und Einstellungsbereiche unabhängig vom alten Modusschalter. Lesezugriff auf Diktatinhalte in der Administration setzt einen gespeicherten Audit-Eintrag voraus. Die Staging-Prüfung der Simulatorregistrierung und des Imports steht aus.

## SA-27 – Klinikstandards für Sprache, Transkript und Audit
Deutsch ist der Standard ohne Sprachwahl. Bestehende Einstellungen bleiben erhalten. Der einfache Transkriptexport verwendet Zeitstempel. Die Anwendung löscht keine Audit-Einträge. Historische Ereignisse bleiben filterbar. Staging-Abnahme am 30.11.2026 bestanden (clinic-evidence/staging-acceptance-2026-11-30.md).

## SA-20 – Konto und Anmeldung
Ploudrli verwendet durchgehend die Klinikansichten für Konto und Anmeldung. Im Konto bleiben Anzeige, Sprache, Schlagwörter, Ordner und Vorlagen erreichbar. Auf Geräten mit reiner Aufnahme führt der Kontohinweis zurück zur Aufnahme. Staging-Abnahme am 30.11.2026 bestanden (clinic-evidence/staging-acceptance-2026-11-30.md).

## SA-26 – Klinikverarbeitung und Aufbewahrung

Die Queue startet mit Leases und übernimmt verwaiste Aufträge. ASR bewahrt bereits angenommene Korrekturen. Titel und Zusammenfassung laufen über die lokale Modellkonfiguration in der Summary-Queue. Die Aufbewahrungsfrist beginnt mit der aktuellen klinischen Freigabe. Staging-Abnahme und Persona-Panel folgen nach Integration.

## SA-09 – Webhook-Auslöser im Aufnahme-Lebenszyklus stilllegen
Aufnahme, Bearbeitung, Löschung und Verarbeitung erzeugen keine Webhook-Aufträge mehr. Lokale Tests prüfen Cursor, Löschmarkierungen, Queue-Abschluss und In-App-Meldungen. Chromium bestätigt mit synthetischen Daten die Statusaktualisierung in der Aufnahmeliste und die Navigation aus In-App-Meldungen. Die Staging-Prüfung steht aus.

## SA-14 – Automatischen Dateiexport stilllegen
Der ASR-Abschluss schreibt auch mit alter Exportkonfiguration keine unversionierte Datei. Chromium hat einen synthetischen Bericht freigegeben und als TXT, DOCX, RTF und ODT heruntergeladen. Die lokalen API-Tests prüfen zusätzlich Originalaudio, Revisionsbindung und Zielberechtigungen. Staging-Prüfung und Referenzabnahme stehen aus.
## FX-rta93 – Typfilter in Aufnahmen

Die Aufnahmen-API filtert nach Typ, bevor sie offene Sendungen zählt und Seiten bildet. Ein unbekannter gespeicherter Typ erscheint in der ungefilterten Liste nur für die Person, die das Diktat erstellt hat.
## SA-56 – Assistent und semantischer Index

Ploudrli entfernt den Aufnahmechat, die Assistentenseite und deren Suchindex. Die Stichwortsuche und die Bereinigung historischer Sprecherlabels bleiben verfügbar. Staging-Abnahme am 30.11.2026 bestanden (clinic-evidence/staging-acceptance-2026-11-30.md).

## SA-46 – Unbenutzte Oberflächenbausteine

Das Sammelmodul der Composables, das ungenutzte Aufnahme-Panel und die vier abgekoppelten Theme-Slots für Seitenleiste, Kopfzeile und Metadaten sind entfernt. Alle sechs gespeicherten Theme-IDs und die aktiven Theme-Slots bleiben verfügbar. Staging-Abnahme am 30.11.2026 bestanden (clinic-evidence/staging-acceptance-2026-11-30.md).

## SA-45 – Organizer- und System-API
Die ungenutzten Stock-Teamrouten und separaten Gruppenordner- und Gruppenschlagwort-Routen sind entfernt. Gruppen- und Pooldaten bleiben erhalten. Schlagwortrechte und Aufnahme-Routing gelten unabhängig vom früheren Modusschalter. Staging-Abnahme am 30.11.2026 bestanden (clinic-evidence/staging-acceptance-2026-11-30.md).

## P-243 – Bestätigtes Kopieren aus Live (PAR-LIVE-005)
Die freigegebene Fassung lässt sich als reiner Text oder mit Formatierung kopieren. Die gewählte Nachaktion setzt eine passende Kopierbestätigung voraus. Leeren blendet die lokale Ansicht aus, Schliessen kehrt zur Diktatauswahl zurück. Gespeicherte Originale bleiben erhalten. Staging und der Originaltest BT-LIVE-005 bleiben offen.
## FX-037474 – Hover und Fokus für Hinweise
Hover und Tastaturfokus verwenden wieder denselben Pausen-Handler. Der Browser berechnet das Layout vor dem Einblenden, damit Hinweise unter einem ruhenden Mauszeiger weiter ablaufen.

## FX-116b0b – Pausenhinweis auf schmalen Bildschirmen
Ein Hinweis, der unter einem ruhenden Mauszeiger erscheint, läuft automatisch ab. Gezieltes Hover und Tastaturfokus halten den Hinweis offen.

## LY-08 – Audiodatei am Desktop bestätigen
Die Aufnahmeansicht zeigt vor der Übertragung den Dateinamen und das aufgelöste Standardziel. Abbrechen leert die Dateiauswahl. Bestätigen speichert die Aufnahme. Das Einreichen eines Berichts bleibt ein eigener Schritt. Die Prüfung auf der integrierten Staging-Version steht aus.
## P-238 – Bewusste Ausgabe aus Live (PAR-LIVE-002 / PAR-EXP-007)
Aus Live kann die freigegebene Textfassung ausdrücklich kopiert oder als Datei heruntergeladen werden. Arbeitsstand, interne Übergabe und Freigabe bleiben getrennt. Der Empfang in einer anderen Anwendung bleibt unbekannt; WG-LIVE-002 und WG-EXP-007 bleiben offen. Native Abnahme und Staging bleiben ausstehend.
## LY-16 – Von Aufnahmen zum Eintrag in der Arbeitsliste
Die Aufnahmekarte kann den berechtigten Arbeitslisteneintrag per Tastatur öffnen und fokussieren. Die Arbeitsliste prüft den aktuellen Zugriff erneut. Beim Wechsel zur normalen Liste bleiben Filter, Suche, Seite und Mehrfachauswahl erhalten. Staging und Persona-Panel folgen nach Integration.

## P-159 – Recovery-API für PAR-LIVE-003
Die Klinik-API liefert bestätigte Phrasen seitenweise mit separatem Cursor, gebundenem Text und autorisiertem WAV-Abruf. Beendete Sitzungen sind lesbar, ohne ihren Sprecherlock zu reaktivieren. Synthetische HTTP-/DB-Tests decken 121 Phrasen und Wiedergabe per Range-Request ab. UI-Anschluss folgt in P-195 / NS-19a. Staging und der unveränderte BT-LIVE-003 stehen noch aus.

## NS-19a – Phrase-Recovery-UI (PAR-LIVE-003 Rest)
Die Live-Ansicht lädt nach Neustart bestätigte Phrasen und Originalaudio über die bestehende Resume-API. Ein benannter Entwurf ohne Sprecherbindung lädt weiterhin erst nach der Bindung; das Lesen ohne Bindung bleibt offen, weil es bestehende Bindungs-Browsertests bricht. Nach dem Speichern einer Phrase steht die Wiedergabe-URL sofort bereit. Der Browser-Test `test_audit_live_recovery_browser.py` und die Vitest-Fälle prüfen dies mit synthetischen Daten; ein verweigertes `audio_url: null` bleibt ohne Wiedergabe. Staging und der unveränderte BT-LIVE-003 bleiben ausstehend.

## NS-19k – Dateiname, Kollision, Workflowablage (PAR-EXP-006)
Platzhalter `%A`/`%T` positionsgetreu, sanitiserte Manualnamen, Kollisionsregeln und Workflow-Serveralias in pytest/Chromium belegt; Browser-Download quittiert kein Speichern auf dem Datenträger. Softwarebeleg `evidence/acceptance/BT-EXP-006-2026-12-06.json`; Original-BT und Referenzlabor bleiben `not_run`. WB-014 (Picker-Kollision) ist `passed`.

## Ursprünglicher Paketstand
## Tatsächlich erledigt in dieser Lieferung
## P-144: Browser-Aufnahmepegel (PAR-REC-005)
Die Aufnahmeansicht `#/neu` zeigt den Pegel des vom Browser erfassten Mikrofons an. Synthetische Chromium-Eingabe belegt Ausschlag bei Testton, Null bei digitaler Stille und beim Pausieren sowie keine Pegelübertragung. Die Prüfung mit zwei physischen Audiogeräten und der Referenzvergleich `BT-REC-005` bleiben `not_run`.

## Tatsächlich erledigt in der V4-Spezifikationslieferung
Spezifikationen konsolidiert, 101 Funktionen und Original-BT übernommen, Web-only-Grenze und 13 offene Teilkonflikte dokumentiert; Originalartefakte inventarisiert. Paketprüfungen separat unter evidence/package-checks.json.
## In der V4-Spezifikationslieferung nicht erledigt
Keine Anwendung implementiert; kein Speakr-Build oder Windows-/Browser-/Geräte-/KIS-/ASR-Test ausgeführt. Alle 252 Produkttests stehen auf not_run. Keine Produktivfreigabe und keine Scopeausnahme.
## Nächste Codearbeit
S00 Baseline prüfen; P00 Quell-/Paritätsvorrang; P03 Browserfähigkeit/Agentgrenze; lokales Identity-/ACL-Slice. Unabhängig P10 tatsächliche ASR-/Lexikon-/Trainingscapabilities prüfen.
## P-263 – Quelllöschung im Web
Die Importansicht zeigt die Löschfreigabe pro Quelle (standardmässig aus) und eine bestätigungspflichtige Löschanfrage für zulässige Dateien mit dauerhafter, gebundener Übernahmequittung. Synthetische API- und Browserprüfungen belegen Abbruch ohne Anfrage und Bestätigung mit Wiederholungsschutz. Die Webanfrage löscht keine Datei und löst keinen Agentenauftrag aus; die Geräteabnahme BT-IMP-005 bleibt `not_run`.

## Bei vorhandener Implementierung
Bestehenden Fortschritt nicht durch diese Anfangsnotiz löschen; versioniert zusammenführen und bereits belegte Tests mit realen Artefakten übernehmen.

## P-145 – PAR-COR-005
Zeitbasierter Rücksprung im Schreibplatz (Standard 2 s, 0 s ohne Rücksprung) lokal in Chromium mit synthetischem Audio geprüft: Tipp-Pause, Weiterlaufmodus, manuelle Pause/Neustart und Tastaturemulation der Pedalsteuerung. NS-17b: Wortzahl-Rücksprung nur bei belegten Wortankern (Lücke ohne Seek/Schätzung; Sekunden bleibt Alternative) in Unit- und Chromium-Tests belegt (`evidence/acceptance/BT-COR-005-2026-12-06.json`). Referenzlabor und physisches Pedal bleiben `not_run`.

## RT-03 – Aufnahmevorlagen vor dem Start

Auf «Neue Aufnahme» startet die gewählte Vorlage direkt das Mikrofon. Der Bericht verwendet den bestehenden Versandweg. Sitzung, Patientengespräch und persönliche Notizen werden nach bestätigtem Upload als gespeichert angezeigt. Die vier Vorlagen stehen auch beim Datei-Upload zur Auswahl. Vitest prüft die Typwahl, die Zuordnung der Uploads und den ausbleibenden Versand der drei privaten Typen. Die serverseitigen Privatregeln aus RT-02 sind integriert. Die Staging-Abnahme bleibt offen.
## P-162 – PAR-OPS-005
In der synthetischen Staging-Konfiguration können Standortadmins die Erfassung von Anwendungsnutzung und Diktatverlauf getrennt einstellen. Aktivität und Audit unterscheidet nicht erhobene Zeiträume von gemessener Nullaktivität. Kein Referenzvergleich und keine Produktivfreigabe.
## FX-ede3d7 – Browserregression P17
Die V8-Browsermatrix verwendet für das synthetische Diktat eine abgeschlossene Transkription mit gespeicherter Wortzuordnung. Alle sechs P17-Varianten und 32 benachbarte Prüfungen bestanden lokal; keine Änderung am Produktverhalten oder am Paritätsstatus.
## FX-b98788 – Browserregression Diktatdateien
Der Dateirundlauf prüft die Sichtbarkeit des wiederhergestellten wortbezogenen Editors statt des nicht mehr eingebundenen Rich-Text-Editors. Alle sieben Tests der Korrektur-Browserdatei bestanden lokal; Produktverhalten und Paritätsstatus bleiben unverändert.

## FX-27e10d – Browserregression beim erneuten Sichern einer Aufnahme

Der Chromium-Test mit synthetischem Ton prüft nach «Stopp» den lokalen Gerätehinweis. Die verfügbaren Schreibdienste erscheinen erst auf der Quittung nach «Einreichen». Vor dem Senden bestätigt der Test das vorgegebene Ziel. Beim Sichern des Entwurfs darf keine Versandquittung erscheinen. Die Wiederholung nach einem fehlgeschlagenen Upload darf kein Upload-Dialogfenster öffnen.

## FX-p05live – Browserregression P05
Der sichtbare Statusbereich im Live-Diktat bleibt während und nach der Wiederherstellung über denselben Testanker auffindbar. Alle sechs P05-Varianten sowie 63 benachbarte Prüfungen bestanden lokal. Keine Änderung am Ablauf oder Paritätsstatus; Staging-Prüfung ausstehend.

## LY-10 – Arbeitsliste und Schreibplatz
Ein Klick oder eine Tastaturaktivierung auf einer Diktatzeile öffnet am Computer den vorhandenen Schreibplatz. In der Tabellenansicht haben Vorschau und Mehrfachauswahl eigene Bedienelemente. Schutzcode und Rechte für das Anhören oder Übernehmen einer laufenden Bearbeitung werden weiterhin geprüft. Die lokalen Browsertests prüfen den bereits integrierten Öffnungsweg. Staging-Abnahme am 30.11.2026 bestanden (clinic-evidence/staging-acceptance-2026-11-30.md).

## LY-11 – Aufnahmen in der Arbeitsliste finden
Die Aufnahmen-API meldet die Zugehörigkeit zur Standard-Arbeitsliste für den angemeldeten Nutzer. Die vorhandene Arbeitslisten-API kann ein Diktat per UUID im aktuellen Rollen- und Fallkontext laden. Synthetische HTTP-Tests decken eigene, zugewiesene, private, archivierte und nicht zugängliche Diktate sowie Treffer auf späteren Seiten ab. Staging und der Referenzvergleich für BT-WF-001 stehen aus.
## FX-60267d – Theme-Standardwerte auf Fehlerseiten
Fehlerseiten stellen die gemeinsamen Theme-Standardwerte als Metadaten bereit und bleiben ohne JavaScript funktionsfähig. Die minimale Fehlerseite benötigt weiterhin keine App-Kontextprozessoren. Keine Änderung am Paritätsstatus.
## SA-07 – SMTP-Versand entfernt
Ploudrli verarbeitet keine SMTP-Einstellungen mehr. Die lokale Anmeldung, die Cookie-Warnung, absolute Dokumentlinks und In-App-Hinweise wurden mit synthetischen Daten geprüft. Der Staging-Durchlauf folgt nach der Integration.
## LY-10 – Arbeitsliste und Schreibplatz
Ein Klick auf eine Diktatzeile oder die Tastaturaktivierung ihres Titels öffnet am Computer den vorhandenen Schreibplatz. Vorschau und Mehrfachauswahl haben eigene Bedienelemente. Schutzcode und Rechte für das Anhören oder Übernehmen einer laufenden Bearbeitung werden weiterhin geprüft. Staging-Abnahme ausstehend.

## LY-15 – Rückkehr zur Arbeitsliste oder zu Aufnahmen

Nach dem Verlassen des Schreibplatzes stellt der Desktop Filter, Suche, Seitenstand, Scrollposition und den Auslöser wieder her. Ist die Zeile nicht mehr sichtbar, erhält die Listenüberschrift den Fokus. Die Fallbindung der Arbeitsliste und der Aufnahmemodus auf Mobilgeräten bleiben unverändert. Staging-Abnahme ausstehend.
## FX-4dbff8 – Wortvorschläge vor der Live-Übergabe
«Zurück zum Live-Diktat» zeigt nach bestätigter Freigabe der Korrektursperre offene Wortvorschläge. Andere Navigationsziele stellen die Vorschläge zurück. Die synthetische Chromium-Regression bestätigt die Übergabe der korrigierten Textrevision und die Audiowiedergabe im Schreibdienst.

## FX-rel64 – Gebundene Abnahmeregel im Diktatdetail
Die Aktionen im Diktatdetail warten auf den nach dem Lease-Wechsel geladenen Stand. Die Verlängerung derselben Sperre ersetzt die gebundenen Versionen nicht. Nach einem Revisionskonflikt kann die Schreibkraft den aktuellen Stand ausdrücklich laden und erneut einreichen.
## FX-063517 – Zugängliche Schreibweise im Wortschatz
Die Schreibweise benennt die Tabellenzelle auch in bearbeitbaren Listen. Das Auswahlkästchen behält seine eigene Beschriftung.

## SA-22 – Aufnahme und erneute Transkription
Lokale Audioablage und automatische Downloads erfordern eine ausdrückliche Gerätefreigabe. Neue Aufnahmen bleiben bis zur Übertragung im Arbeitsspeicher. Freigegebene, verschlüsselte Aufnahmen behalten bei unveränderter Wiederherstellung ihre Upload-ID und die gewählte Spracherkennung. Der Schreibplatz meldet eine Einreihung erst nach bestätigter Serverantwort und unterscheidet Fehler der Aufnahme von Fehlern der Bearbeitungssperre. Staging-Abnahme und Persona-Panel folgen nach Integration.
## FX-0ac108 – Tablet-Layout der Aufnahmeansicht
Der P04-Browsertest folgt der Vorlagenwahl gemäss Q-RD und öffnet die Aufnahmeeinstellungen. Er prüft den langen Text der Stimmsteuerung und die Kopfleiste bei geschlossenem und geöffnetem Seitenmenü, ohne eine Aufnahme zu starten.

## SA-16 – Lokale Anmeldung
Ploudrli verwendet die lokale Anmeldeseite mit Klinik-Kontorichtlinien. Der Passwortwechsel bestätigt die Änderung und beendet die anderen Sitzungen des Kontos. Die vorbereiteten Anbieter-Routen sind in der Standardanwendung nicht registriert. Die Prüfung mit einem echten Anbieter und der Staging-Durchlauf stehen aus.
## FX-4c70e5 – Synthetische ASR-HTTP-Tests
Die gemeinsame Loopback-Fixture setzt ihren eigenen Testschlüssel. Beide Fälle prüfen nach dem Zurücksetzen der Transkriptionsumgebung die Übereinstimmung von HTTP-Aufrufen, Job und Sprachprofil-API für GPU-Erfolg und CPU-Ausweichlösung.
## FX-f7da61 – Browserregression bei der Live-Übergabe
Die Test-Fixture legt die Autorenpool-Mitgliedschaft nur einmal an. Die Chromium-Tests zum leeren Live-Entwurf und zur Übergabe mit korrigiertem Text und Audio bestehen mit synthetischen Daten und unveränderten Assertions.

## RX-152 – Aufnahmeansicht nach Ploudrli 1.5.2

Bericht ist in der Aufnahmeansicht vorausgewählt. Vier Radiofelder mit Piktogrammen wählen den Aufnahmezweck. Die Aufnahme beginnt mit einer ausdrücklichen Startaktion. Die Mikrofonwahl und die weiteren Einstellungen stehen am Desktop neben dem Aufnahmebereich und auf dem Handy darunter. Die Prüfprotokolle stehen im Arbeitspaketbericht.
## SA-23 – Audio und Aufbewahrung
Neue Aufnahmen speichern Audio statt Video. Der Detailplayer spielt synthetische ältere MP4- und WebM-Aufnahmen über die Audioableitung ab; die Originaldateien bleiben unverändert. Die generischen Löschrouten entfallen. Klinikarchiv und privater Papierkorb wurden lokal mit synthetischen Daten geprüft. Staging-Abnahme ausstehend.

## SA-53 – Ungenutzte Speakr-Ansichten entfernt
Sechs alte Detail- und Dialogvorlagen sind entfernt. Die Sprechertests bleiben, da die Hilfsmodule weiterhin geladen werden. Synthetische Browser-Prüfungen bestätigen den Aufruf der Diktatdetails und die Wiedergabe; die Prüfung der Rollenaktionen auf Staging steht aus.

## FX-dev137 – Regressionen nach der Design-Integration

Die Browsermatrix verwendet wieder die Breite des gewählten Viewports. Q-MOBILE begrenzt Geräte mit grobem Zeiger auf die Aufnahme. Der Schreibplatz gibt die Bearbeitungssperre beim Schliessen frei. Die Live-Übergabe behält ihren Schutz beim Benutzerwechsel. Der Arbeitspaketbericht enthält die lokalen Prüfungen mit synthetischen Daten und die offenen Befunde.

Die mobile Startseite verwendet gemäss Q-MOBILE den Titel «Meine offenen Aufnahmen». Die Browserprüfungen folgen der automatischen Speicherung und dem Versand im Schreibplatz oder über das konfigurierte Standardziel auf Mobilgeräten. Die Schaltflächen für Abschluss und Versand erreichen die geforderte Höhe von 48 Pixeln.

## WAVE-TESTS – Abgleich mit dem aktuellen Klinikstand

Die Aufnahmenliste zeigt bei laufender Texterstellung auch, ob die Transkription wartet oder läuft. Der Schreibplatz fordert fehlende Wortzeiten erst an, wenn die aktuelle Audiofassung geladen ist. Die Browser-Fixture für die Live-Übergabe legt die Autorenpool-Mitgliedschaft einmal an. Paketentscheide und Prüfausgaben stehen in `.wp/REPORT.md`.
## WAVE-ARCH – Archiv, Import und Live-Diktat

P-110 gruppiert das Archiv nach Monat und diktierender Person. Berechtigte Personen können freigegebene Berichte mit Begründung erneut zur Bearbeitung öffnen. P-125 erfasst einen Löschantrag mit Auditnachweis. Aufnahmen, Revisionen und Archivstatus bleiben dabei erhalten.

P-140 ergänzt das vorhandene Importformular um die Sicherungseinstellungen für Administratoren. P-248 bindet Live-Diktate an den gewählten Entwurf und das Browserfenster. P-253 ergänzt eine optionale Bindungsregel und anheftbare Aufnahmebedienelemente. Die lokalen Prüfergebnisse stehen im Arbeitspaketbericht.
## SA-31 – Klinik-Intake und Workflow
Klinik-Intake, Fallbindung, Offline-Freigaben und Workflow-Dienste gelten unabhängig vom alten Modusschalter. Synthetische Tests prüfen Originale, Berechtigungen, Übergabe und Archiv. Staging-Abnahme ausstehend.

## SA-41 – Klinik-Routen für Arbeitsliste und Workflow

Elf HTTP-Adapter wenden die Klinikregeln unabhängig vom Modusschalter an. Die lokalen Tests prüfen Anmeldung, Objekt- und Feldrechte, Versionsbindung und Eingabevalidierung. Chromium hat mit synthetischen Konten die Arbeitslisten von Autor, Schreibkraft und Teamleitung sowie die Ablehnung fremder Pool-Diktate geprüft. Das flagfreie App-Startup und die Staging-Abnahme folgen separat.

## SA-55 – Betriebsdokumentation und Paketinventar
Das Administrationshandbuch, die Seiten zu Systemeinstellungen und Modellwahl sowie die Fehlersuche beschreiben Ploudrli ohne Modusschalter. `CLINIC_MODE` wirkt nicht mehr. Die Aufnahmemodellliste in den Systemeinstellungen ist nur lesbar, und das KIS erhält keine Lieferungen. Doppelte Einträge in dieser Datei sind zusammengeführt. Das Paketmanifest entspricht den geänderten Dateien. WG- und Hardwarestatus bleiben unverändert. Staging-Abnahme am 30.11.2026 bestanden (clinic-evidence/staging-acceptance-2026-11-30.md).
