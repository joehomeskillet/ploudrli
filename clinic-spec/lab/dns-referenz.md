# Vergleich mit DNS Comfort

Klinik Südhang, Labor. Nur synthetische Konten und Daten. Keine Patientendaten.

Kein Punkt in dieser Vorlage ist bestanden. Kreuzen Sie erst nach der Prüfung an.

## Wozu dieser Block

Zum Schluss der Vergleich mit dem heutigen Programm. Fehlt es im Labor, jeden Punkt auf «nicht möglich» setzen.

## Was Sie bereitlegen

- DNS Comfort auf einem Laborrechner. Version notieren.
- Dieselbe Testaufnahme und dieselben synthetischen Namen wie in Ploudrli.
- Nichts aus dem Produktivbestand öffnen. Alles neu anlegen.

## Datenschutz für diesen Block

- Nur synthetische Konten und erfundene Sätze.
- Keine Patientendaten, auch nicht zum kurzen Ausprobieren.
- Fehlt das Gerät oder der Zugang: jeden offenen Punkt auf «nicht möglich» setzen und den Grund ins Bemerkungsfeld schreiben.

Beleg, der in diesem Block gilt: Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.

Gehen Sie die Punkte von oben nach unten.

## T-001 — Ist-Funktionsumfang

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Ist-Funktionsumfang.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Setzen Sie sich mit einer Autorin oder einem Autor, einer Schreibkraft und der IT an denselben Tisch.
2. Gehen Sie die Funktionen durch, die heute in DNS Comfort und SpeechExec wirklich benutzt werden.
3. Notieren Sie je Funktion: gibt es sie in Ploudrli, gibt es einen Ersatz, oder ist der Wegfall freigegeben.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Ein von Autoren, Schreibpool und ICT freigegebener Soll/Ist-Katalog liegt vor.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-REC-002 — Recorder enthält den Testtext mit drei eindeutig hörbaren Abschnitten.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 130, 131, 133.

Vorbedingung:

- Recorder enthält den Testtext mit drei eindeutig hörbaren Abschnitten.

Schritte:

1. Aufnehmen und stoppen; erste/letzte Position anspringen.
2. Per UI und Tastatur spulen; Wiedergabe mehrfach starten/stoppen.

Erwartetes Ergebnis:

- Position und hörbarer Abschnitt stimmen überein.
- Stop beendet Audioerfassung; ein reiner Wiedergabebefehl zeichnet nicht auf.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-REC-003 — Aufnahme besteht aus Abschnitten A, B und C; Sicherheitskopie nur der synthetischen Datei.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 130, 131, 133.

Vorbedingung:

- Aufnahme besteht aus Abschnitten A, B und C; Sicherheitskopie nur der synthetischen Datei.

Schritte:

1. Vor B neuen Abschnitt X einfügen, Ergebnis abhören.
2. Auf gleicher Position im Überschreibmodus Y aufnehmen.
3. Ab Cursor kürzen; mehrere Operationen bis zur Undo-Grenze zurücknehmen.

Erwartetes Ergebnis:

- Einfügen ergibt A-X-B-C ohne Verlust von B/C.
- Überschreiben ersetzt den zeitlich betroffenen Bereich.
- Kürzen und Undo erzeugen die jeweils erwarteten hörbaren Abschnitte.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-REC-006 — Diktat mit bekanntem Audio; zwei berechtigte Schreibkräfte.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 81, 82, 85, 131, 177, 178.

Vorbedingung:

- Diktat mit bekanntem Audio; zwei berechtigte Schreibkräfte.

Schritte:

1. Mit Dringlichkeit, Anmerkung und Abnahme versenden.
2. Separates Testdiktat mit nur lokal erzeugtem Passwort schützen und mit falschem/richtigem Passwort öffnen.

Erwartetes Ergebnis:

- Bestätigte Metadaten stehen im Workflow.
- Falsches Passwort liefert keinen Audio-/Textzugriff.
- Richtiges Passwort erlaubt Zugriff im zusätzlich geltenden Rollenrahmen.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-REC-007 — Neues lokales Diktat; Serververbindung im Labor getrennt.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 118, 131, 132.

Vorbedingung:

- Neues lokales Diktat; Serververbindung im Labor getrennt.

Schritte:

1. Im autarken Modus aufnehmen, speichern, schliessen und neu laden.
2. Workflowversand ohne Verbindung versuchen; Verbindung wiederherstellen.

Erwartetes Ergebnis:

- Lokale Aufnahme ist wieder spielbar.
- Fehlender Versand bleibt erkennbar und wiederholbar.
- Neubau hängt nicht von der historischen 30-Tage-Lizenzfrist ab.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-REC-008 — Neue eigene Sitzung mit Textformatierung und Audio-Zeitbezug.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 80, 83, 87, 112.

Vorbedingung:

- Neue eigene Sitzung mit Textformatierung und Audio-Zeitbezug.

Schritte:

1. Als eigenes Sitzungsformat speichern und neu öffnen.
2. Als RTF und TXT exportieren und wieder öffnen.

Erwartetes Ergebnis:

- Sitzungsformat erhält Audio, Text und Zeitbezug.
- RTF erhält unterstützte Formatierung; TXT ist bewusst unformatiert.
- Textdatei ohne Audio wird nicht als synchronisierte Sitzung ausgegeben.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-LIVE-001 — Lokale ASR-Engine bereit; frische Sitzung für Alpha.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 75, 79, 80, 84.

Vorbedingung:

- Lokale ASR-Engine bereit; frische Sitzung für Alpha.

Schritte:

1. Bekannten Testtext diktieren und sichtbare Zwischen-/Endergebnisse beobachten.
2. Eine Stelle ändern und Diktat versenden.
3. Am getrennten Schreibplatz öffnen.

Erwartetes Ergebnis:

- Text erscheint innerhalb der laufenden Sitzung.
- Bestätigte Korrektur und zugehöriges Audio stehen am Schreibplatz zur Verfügung.
- Ein reiner Upload nach Aufnahmeende erfüllt Live-Erkennung nicht.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-LIVE-002 — Zwei isolierte Testfenster A und B mit eindeutigem Inhalt.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 75, 79.

Vorbedingung:

- Zwei isolierte Testfenster A und B mit eindeutigem Inhalt.

Schritte:

1. Cursor in A setzen und Testphrase diktieren.
2. Cursor in B setzen und zweite Phrase diktieren.
3. Ein nicht unterstütztes Fenster verwenden.

Erwartetes Ergebnis:

- Unterstützte Ziele erhalten nur den für sie bestimmten Text.
- Nicht unterstütztes Ziel führt zu klar erkennbarem Verhalten, nicht zu Text an unbekannter Stelle.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-LIVE-003 — Leerer eigener Entwurf und sichtbare Speicheraktivität.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 82, 83, 86, 87.

Vorbedingung:

- Leerer eigener Entwurf und sichtbare Speicheraktivität.

Schritte:

1. Drei deutlich getrennte Phrasen diktieren.
2. Nach bestätigter Phrase nur den Laborclient beenden/abstürzen lassen.
3. Neu starten und Entwurf öffnen.

Erwartetes Ergebnis:

- Bereits dauerhaft bestätigte Phrasen und Audio sind wiederherstellbar.
- Keine Phantomsicherung: Wiederherstellung wird über Dateiinhalt und Wiedergabe belegt.
- Aktuell unbestätigter Audiopuffer wird im Ergebnis als eigene Messgrenze ausgewiesen.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-LIVE-006 — Testfenster A und B geöffnet; keine fremden Anwendungen mit Produktivdaten.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 98, 99, 110.

Vorbedingung:

- Testfenster A und B geöffnet; keine fremden Anwendungen mit Produktivdaten.

Schritte:

1. Fokusbindung für A aktivieren, B fokussieren und Phrase diktieren.
2. Bindung per Hotkey lösen; danach B binden.
3. Gebundenes Fenster schliessen.

Erwartetes Ergebnis:

- Während Bindung erhält A den Text und B nicht.
- Statuswechsel ist sichtbar.
- Schliessen oder Neubindung hebt die alte Bindung auf.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-LIVE-007 — Testfenster A als automatisch gebunden konfiguriert.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 99, 111, 112.

Vorbedingung:

- Testfenster A als automatisch gebunden konfiguriert.

Schritte:

1. A fokussieren, nach B wechseln und diktieren.
2. Immer-oben umschalten; globale Funktion deaktivieren.
3. A schliessen und neu öffnen.

Erwartetes Ergebnis:

- Automatische Bindung und sichtbarer Zustand entsprechen der Konfiguration.
- Globale Deaktivierung unterbindet alte Bindungen.
- Neu geöffnete Fenster werden nur nach der gemessenen Zielregel wiedergebunden.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-LIVE-008 — Synthetischer Text mit drei Absätzen; lokale TTS-Stimme.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 81, 84, 108, 109.

Vorbedingung:

- Synthetischer Text mit drei Absätzen; lokale TTS-Stimme.

Schritte:

1. Zweiten Absatz markieren und vorlesen.
2. Markierung aufheben, Cursor versetzen und erneut vorlesen.
3. Stimme deaktivieren oder nicht vorhandene Stimme wählen.

Erwartetes Ergebnis:

- Nur der ausgewählte Bereich beziehungsweise Text ab Cursor wird gesprochen.
- Fehlende Stimme ist sichtbar.
- SAPI4-Binärkompatibilität ist kein Zwang; das beobachtbare Vorlesen bleibt erhalten.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-COR-002 — Erkanntes Diktat mit handprüfbar annotierten drei Audiosegmenten.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 137, 138, 139, 140.

Vorbedingung:

- Erkanntes Diktat mit handprüfbar annotierten drei Audiosegmenten.

Schritte:

1. Fehler übertippen; zweiten Absatz formatieren und verschieben.
2. An Wort/Phrase klicken und Wiedergabe auslösen.
3. Sichern, neu öffnen und Zuordnung wiederholen.

Erwartetes Ergebnis:

- Audio verweist weiterhin auf die zugehörigen gesprochenen Passagen.
- Neu rein getippter Text wird nicht mit erfundener Sprachausgabe als Originalaudio versehen.
- Zuordnungen bleiben nach Speichern nachvollziehbar.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-COR-003 — Testaudio mit Sprache, Pause und bewusst nicht erkennbarer Passage; Engine liefert definierte Metadaten.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 139, 140.

Vorbedingung:

- Testaudio mit Sprache, Pause und bewusst nicht erkennbarer Passage; Engine liefert definierte Metadaten.

Schritte:

1. Wellenform skalieren und ausblenden.
2. Wiedergabeposition über Verlauf versetzen und aktuelle Phrase ansehen.

Erwartetes Ergebnis:

- Visuelle Position entspricht hörbarem Audio.
- Vorhandene Unsicherheitsdaten werden unterscheidbar dargestellt.
- Fehlende Confidence-Werte werden als unbekannt behandelt, nicht automatisch als sicher.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-COR-008 — Synthetische Aufnahme mit leisem und lauterem Sprachabschnitt.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 86, 145.

Vorbedingung:

- Synthetische Aufnahme mit leisem und lauterem Sprachabschnitt.

Schritte:

1. Mit AGC aus und an wiedergeben.
2. Originalhash vor/nach vergleichen.

Erwartetes Ergebnis:

- Aktiver Modus ist sichtbar; Lautstärkeunterschied wird hörbar behandelt.
- Originaldatei bleibt unverändert.
- Keine behauptete Verbesserung der ASR-Genauigkeit ohne gesonderten Nachweis.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-VOC-003 — Testwort in Nutzer- und Poolwortschatz.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 39, 40, 90, 91, 95.

Vorbedingung:

- Testwort in Nutzer- und Poolwortschatz.

Schritte:

1. Wort nur für Alpha löschen und in neuer Sitzung prüfen.
2. Poollöschung testen; danach für Alpha und Pool gezielt reaktivieren.

Erwartetes Ergebnis:

- Löschbereich ist klar und wird beim Neustart berücksichtigt.
- Reaktivierung hebt nur den entsprechenden Bereich auf.
- Bei einer ASR-Engine ohne harte Lexikonsperre wird fehlende Funktion nicht mit einem leeren UI-Schalter verdeckt.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-VOC-007 — Referenzengine und tatsächliche Versionsfähigkeit dokumentiert; nur synthetische Phrase.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 91, 92, 93, 108, 109.

Vorbedingung:

- Referenzengine und tatsächliche Versionsfähigkeit dokumentiert; nur synthetische Phrase.

Schritte:

1. Verfügbarkeit von Trainieren, Aussprache bearbeiten und Vorlesen aufnehmen.
2. Wenn unterstützt eine Trainingsaufnahme durchführen und Form ändern.

Erwartetes Ergebnis:

- Tatsächlich vorhandene Fähigkeit ist versionsgebunden dokumentiert.
- Neubau stellt keine funktionslosen Trainings-/Phonetikschaltflächen dar.
- Fehlende Fähigkeit bleibt explizite Paritätslücke oder belegbar nicht anwendbar.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-ASR-002 — Neue Testprofile für Mikrofon und Diktiergerät; keine historischen Profilkopien.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 9, 24, 25, 26.

Vorbedingung:

- Neue Testprofile für Mikrofon und Diktiergerät; keine historischen Profilkopien.

Schritte:

1. Livequelle und Gerätequelle getrennt zuordnen, dann gemeinsame Zuordnung prüfen.
2. Profil über Administrationsfunktion neu bereitstellen und Arbeitsplatz erneut starten.

Erwartetes Ergebnis:

- Der gewählte Autoren-/Quellkontext wird an den richtigen Engineadapter übergeben.
- Gemeinsamer Modus verwendet bewusst dieselbe Konfiguration.
- Eine ASR-Engine ohne Sprecherprofile wird als solche ausgewiesen.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-ASR-004 — Frische Testengine mit belegter Adaptionsfunktion; korrekte und absichtlich abweichende Text-Audio-Paare.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 60, 61, 149.

Vorbedingung:

- Frische Testengine mit belegter Adaptionsfunktion; korrekte und absichtlich abweichende Text-Audio-Paare.

Schritte:

1. Nur Text versus Text+Audio wählen und daraus entstehende Jobs/Modelldaten beobachten.
2. Optimierung abwählen; abweichendes Paar nicht zum akustischen Training freigeben.

Erwartetes Ergebnis:

- Nur ausdrücklich ausgewählte, geprüfte Daten gelangen in Anpassung.
- Text- und akustische Anpassung werden getrennt ausgewiesen.
- Nicht verfügbare Anpassungsfähigkeit bleibt offene Lücke, kein behauptetes Lernen.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-ASR-005 — Testengine mit Optimierungsfunktion, definiertes Zeitfenster und zwei Datenmengen.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 59, 60, 61.

Vorbedingung:

- Testengine mit Optimierungsfunktion, definiertes Zeitfenster und zwei Datenmengen.

Schritte:

1. Optimierung ausserhalb/innerhalb des Fensters anstossen.
2. Unzureichende und ausreichende Menge prüfen; normale Erkennungsjobs parallel beobachten.

Erwartetes Ergebnis:

- Optimierung respektiert das konfigurierte Zeitfenster.
- Zu wenig Material erzeugt keinen falschen Optimierungserfolg.
- Erkennung und Optimierung bleiben unterschiedliche Jobarten.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-ASR-006 — Zwei Laborarbeitsplätze und frisches Testprofil einer adaptierbaren Engine.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 24, 25, 32, 33, 97, 99, 100, 102.

Vorbedingung:

- Zwei Laborarbeitsplätze und frisches Testprofil einer adaptierbaren Engine.

Schritte:

1. Jede Speicherregel bei geänderter Sitzung testen.
2. Gespeicherten zentralen Stand am zweiten Arbeitsplatz laden.
3. Lokale Erneuerung mit bewusstem Bestätigungsdialog prüfen.

Erwartetes Ergebnis:

- Speicherregel ist sichtbar wirksam.
- Zentrale und lokale Stände sind nicht still verwechselt.
- Erneuerung verwirft lokalen Stand nur nach eindeutigem Ablauf.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-ASR-007 — Zwei Quellen und mindestens ein tatsächlich unterstütztes komprimiertes Ausgabeformat.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 87, 100, 112, 113, 117, 118.

Vorbedingung:

- Zwei Quellen und mindestens ein tatsächlich unterstütztes komprimiertes Ausgabeformat.

Schritte:

1. Quelle wechseln und sichtbare Bestätigung prüfen.
2. Denselben Test als Standard und komprimiert versenden.
3. Nicht unterstütztes Format wählen.

Erwartetes Ergebnis:

- Folgeaufnahme stammt aus gewählter Quelle.
- Ausgabedatei hat tatsächlich angekündigten Codec und ist abspielbar.
- Nicht unterstütztes Format wird abgelehnt, nicht als umbenannte WAV-Datei ausgegeben.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-EXP-009 — Neuer synthetischer Audiofall; lokales Testmailprogramm ohne externe Zustellung.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 38, 162.

Vorbedingung:

- Neuer synthetischer Audiofall; lokales Testmailprogramm ohne externe Zustellung.

Schritte:

1. Als berechtigter Nutzer Aufnahme speichern und prüfen.
2. Mailfunktion öffnen; Entwurf und Anhang kontrollieren, dann verwerfen.
3. Ohne Exportrecht wiederholen.

Erwartetes Ergebnis:

- Gespeicherte Aufnahme ist der richtige Inhalt.
- Mailübergabe enthält richtigen Anhang und versendet nicht autonom an reale Personen.
- Ohne Recht wird Export verhindert.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## BT-OPS-004 — Frische Laborkonfiguration mit dokumentiertem Autostart.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 117, 118, 119, 120, 121, 164, 165, 168, 170, 171, 172, 179.

Vorbedingung:

- Frische Laborkonfiguration mit dokumentiertem Autostart.

Schritte:

1. Mit Benutzer-/Poolparametern starten; Tray-/Listenmodus vergleichen.
2. Listenfenster schliessen und Prozessstatus prüfen.
3. Explizit Beenden; danach Autostart bei neuer Testanmeldung prüfen.

Erwartetes Ergebnis:

- Hintergrundmodus und wirkliches Beenden sind unterscheidbar.
- Ungültiger Benutzerparameter umgeht keine Anmeldung.
- Startoptionen sind im Neubau dokumentiert; historische EXE-Namen müssen nicht übernommen werden.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## X4-013 — Modelltraining nur echt

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Adapter ohne train_capability.

Schritte:

1. Trainingsjob und Aussprachetraining starten.

Erwartetes Ergebnis:

- CAPABILITY_UNAVAILABLE / Gate offen; niemals Dummy-success oder Prompt als Trainingsbeleg.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## X4-014 — Negativlexikon

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Neustart und neu geladenes Profil, gelöschtes Wort.

Schritte:

1. Realaufnahme testen und scoped Reaktivierung anwenden.

Erwartetes Ergebnis:

- Geltungsbereich/Enginewirkung gemessen; UI-Speicherung allein kein passed.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## X4-022 — Vollständige Pflichtmenge

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Paritätsmatrix und Referenzkatalog geladen.

Schritte:

1. PAR-Funktion entfernen/downgraden oder ohne Evidenz passed markieren.

Erwartetes Ergebnis:

- Validator lehnt ab; Quellen- und Aktivreferenzmenge bleiben 101.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## WB-018 — ASR-Training keine Attrappe

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- ASR-Adapter ohne Akustiktraining.

Schritte:

1. Trainieren klicken, später Profil neu laden.

Erwartetes Ergebnis:

- CAPABILITY_UNAVAILABLE und offenes Gate statt Dummy-success.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## WB-019 — Webkonflikt bleibt Pflicht

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- WG enthält offenen globalen Hotkey-Konflikt.

Schritte:

1. MUST in optional/N_A ändern oder Vollparität ausgeben.

Erwartetes Ergebnis:

- Validierung/Gate verweigert; nur explizite neue Nutzerentscheidung kann Scope verändern.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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


## GRK-T-03 — Synthetischer Testsatz mit bekannten Referenzen; reale Werte noch offen

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: GRK-T-03.

Vorbedingung:

- Synthetischer Testsatz mit bekannten Referenzen; reale Werte noch offen

Schritte:

1. Die IT lässt die Messung einmal ohne Daten, einmal mit Fehlerdaten und einmal mit vollständigem Testsatz laufen.
2. Fehlende Daten dürfen nicht als Note 0 oder als bestanden erscheinen.
3. Ändern Sie danach die Messgrenze. Die Änderung braucht eine neue Freigabe.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Fehlende Daten nicht als 0/PASS; Messgrössen getrennt; Schwellenänderung versioniert und erneut freigabepflichtig.

Was als Beleg gilt:

- Zwei Fotos oder ein kurzes Video: zuerst DNS Comfort, dann Ploudrli, gleicher Testtext. Die Version von DNS Comfort im Bemerkungsfeld notieren.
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

