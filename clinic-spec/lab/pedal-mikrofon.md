# Fuss-Pedal, Mikrofon und Tastatur am Arbeitsplatz

Klinik Südhang, Labor. Nur synthetische Konten und Daten. Keine Patientendaten.

Kein Punkt in dieser Vorlage ist bestanden. Kreuzen Sie erst nach der Prüfung an.

## Wozu dieser Block

Gleich danach. Die Schreibstelle steuert das Abhören mit dem Pedal.

## Was Sie bereitlegen

- Das Fuss-Pedal der Schreibstelle, am Labor-PC.
- Zwei Mikrofone oder Audiogeräte mit klarem Namen.
- Kopfhörer und ein synthetisches Schreibkonto.
- Die Testaufnahme mit dem Beispielsatz aus der Übersicht.

## Datenschutz für diesen Block

- Nur synthetische Konten und erfundene Sätze.
- Keine Patientendaten, auch nicht zum kurzen Ausprobieren.
- Fehlt das Gerät oder der Zugang: jeden offenen Punkt auf «nicht möglich» setzen und den Grund ins Bemerkungsfeld schreiben.

Beleg, der in diesem Block gilt: Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.

Gehen Sie die Punkte von oben nach unten.

## T-018 — Arbeitsplatzergonomie

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Arbeitsplatzergonomie.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Schliessen Sie das Fuss-Pedal und das Mikrofon an, das die Schreibstelle wirklich benutzt.
2. Steuern Sie Abspielen, Rücklauf und Stopp über das Pedal. Danach über die Tastatur im Browser.
3. Was im Browser nicht geht und früher am Pedal ging, als offen notieren. Nicht als bestanden werten.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- V4-Webgrenzen und zugeordnete Tests nachgewiesen; offene Browser-/Hersteller-/Paritätskonflikte nicht als bestanden darstellen.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________


## BT-REC-001 — Autor Alpha; ausgewähltes Testmikrofon.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 128, 129, 130, 131.

Vorbedingung:

- Autor Alpha; ausgewähltes Testmikrofon.

Schritte:

1. Neues Diktat starten, Titel Labor-Recorder vergeben und bekannten Text aufnehmen.
2. Zur Versandseite wechseln, Titel ändern und absenden.

Erwartetes Ergebnis:

- Aufnahme bleibt beim Seitenwechsel erhalten.
- Diktat erscheint mit bestätigtem Titel, Autor und spielbarem Audio im Workflow.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________


## BT-REC-004 — Mikrofon mit definierten Sprach- und Ruheabschnitten; ruhige Laborsituation.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 130, 133.

Vorbedingung:

- Mikrofon mit definierten Sprach- und Ruheabschnitten; ruhige Laborsituation.

Schritte:

1. Gleichen Test einmal mit und einmal ohne Stimmsteuerung aufnehmen.
2. Modus während einer pausierten Sitzung umschalten.

Erwartetes Ergebnis:

- Aktiver Modus ist sichtbar und wirkt auf folgende Aufnahme.
- Sprachabschnitte bleiben vollständig; Ruhephasen werden entsprechend Referenzverhalten behandelt.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________


## BT-REC-005 — Zwei eindeutig benannte Audiogeräte; nur eines erhält Testsignal.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 131, 132, 167.

Vorbedingung:

- Zwei eindeutig benannte Audiogeräte; nur eines erhält Testsignal.

Schritte:

1. Eingang und Ausgang wechseln und kurze Probe aufnehmen/abspielen.
2. Gewähltes Gerät abziehen; mit erneut angeschlossenem Gerät fortsetzen.

Erwartetes Ergebnis:

- Verwendetes Gerät entspricht der Auswahl.
- Fehlendes Gerät ist sichtbar; es wird keine leere Aufnahme als Erfolg gemeldet.
- Pegeländerung wirkt nur dort, wo Hardware sie unterstützt.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________


## BT-COR-004 — Aufnahme mit gemessener Dauer und hörbaren Marken.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 140, 144, 147.

Vorbedingung:

- Aufnahme mit gemessener Dauer und hörbaren Marken.

Schritte:

1. Bei 0.5x, 1x und 2x wiedergeben, Tempo zurücksetzen und spulen.

Erwartetes Ergebnis:

- Ausgabe bleibt verständlich und Position im Text/Audio konsistent.
- Normalstellung entspricht 1x.
- Zeit-/Positionsanzeige verwendet nachvollziehbare Audiozeit statt vermischter Wandzeit.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________


## BT-OPS-001 — Ein realer dokumentierter Fussschalter; Datei mit hörbaren Marken.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 103, 104, 105, 167, 168, 200.

Vorbedingung:

- Ein realer dokumentierter Fussschalter; Datei mit hörbaren Marken.

Schritte:

1. Tasten im Toggle- und Haltemodus betätigen.
2. Zuordnung ändern und Anwendung neu starten; Gerät abziehen.

Erwartetes Ergebnis:

- Funktion, Halten/Loslassen und Status stimmen mit Konfiguration.
- Geräteverlust führt nicht zu unkontrolliert laufender Aufnahme.
- Aufnahme-/Korrekturkontext darf unterschiedliche dokumentierte Aktionen besitzen.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________


## BT-OPS-002 — Je vereinbartem Gerätemodell ein realer Labornachweis.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 105, 106, 107, 108, 129, 200.

Vorbedingung:

- Je vereinbartem Gerätemodell ein realer Labornachweis.

Schritte:

1. Aufnahme/Standby/Stop mit Hardware auslösen, LED/UI vergleichen.
2. EOL und Navigation im Recorder sowie Livekontext prüfen.
3. Benutzerzuordnung ändern und erneut starten.

Erwartetes Ergebnis:

- UI- und Gerätezustand stimmen überein.
- Kontextspezifische EOL-Funktion ist nachvollziehbar.
- Nicht vorhandene LED/Funktion wird nicht simuliert als tatsächliche Gerätefähigkeit ausgegeben.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________


## BT-OPS-003 — Labor mit bekannten freien Tastenkombinationen.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 109, 110, 111, 132, 133, 142, 147, 166.

Vorbedingung:

- Labor mit bekannten freien Tastenkombinationen.

Schritte:

1. Wiedergabe, Fertigstellen und Fokusbindung neu belegen.
2. Editor fokussieren und danach anderes Fenster fokussieren.
3. Nur ein Kommando auf Standard zurücksetzen.

Erwartetes Ergebnis:

- Hotkeys wirken in ihrem vorgesehenen Geltungsbereich.
- Zurücksetzen verändert nur die gewählte Belegung.
- Konflikt oder fehlgeschlagene globale Registrierung wird sichtbar.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________


## GRK-T-07 — Vorhandener Player/Editor; Hardwaremodell noch ungeprüft

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: GRK-T-07.

Vorbedingung:

- Vorhandener Player/Editor; Hardwaremodell noch ungeprüft

Schritte:

1. Prüfen Sie Abspielen, Pause und Export mit der Tastatur. Das ist die Softwareprüfung.
2. Prüfen Sie danach dasselbe mit dem echten Fuss-Pedal.
3. Schreiben Sie beide Ergebnisse getrennt auf. Nicht «Pedal geht», wenn nur die Tastatur ging.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Softwaretests getrennt von echter Hardware-/Nutzerabnahme; keine pauschale Pedalunterstützung behauptet.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________


## WB-005 — Browserfokus verlieren

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Aufnahme im Web, Ziel ist ein fremdes Windowsprogramm.

Schritte:

1. Tab wechseln/minimieren und Tastenkombination auslösen.

Erwartetes Ergebnis:

- Kein globaler Hook; Aufnahmestatus und Browserunterbrechung wahrheitsgemäss.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________


## WB-011 — Geprüfter Pedalweg

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Bekanntes Pedal, Browser-/Geräteprofil.

Schritte:

1. Tastaturmodus/WebHID, Berechtigungsentzug, Reconnect testen.

Erwartetes Ergebnis:

- Nur tatsächlich erfolgreicher Modus unterstützt; kein Clienthelper als stiller Fallback.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________


## X4-009 — Keine fremde Fensterbindung

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Webentwurf A; fremdes Desktopprogramm im Vordergrund.

Schritte:

1. Diktat starten und native Fensterausgabe anfordern.

Erwartetes Ergebnis:

- Keine OS-Tastensimulation; Funktion mit WG-Bezug als nicht verfügbar ausgeben.

Was als Beleg gilt:

- Kurzes Video von Pedal oder Mikrofon und von der Reaktion auf dem Bildschirm. Bei zwei Geräten beide Namen im Bild.
- Ein Häkchen ohne Dateiname gilt nicht.
- Diese Vorlage kreuzt nichts an. «Bestanden» setzt nur die Person im Labor, wenn der Beleg zum erwarteten Ergebnis passt.

Ergebnis (genau eines ankreuzen):

- [ ] bestanden
- [ ] nicht bestanden
- [ ] nicht möglich

Bemerkung:

________________________________________________________________

________________________________________________________________

Belegdatei (Foto, Video oder Log; Dateiname):

________________________________________________________________

Name, Datum:

________________________________________________________________

