# Philips-Geräte, Dock und Import

Klinik Südhang, Labor. Nur synthetische Konten und Daten. Keine Patientendaten.

Kein Punkt in dieser Vorlage ist bestanden. Kreuzen Sie erst nach der Prüfung an.

## Wozu dieser Block

Danach. Ohne Import kommen keine Gerätediktate in der Schreibstelle an.

## Was Sie bereitlegen

- Philips DPM 9600 und, falls vorhanden, DPM 9620. Nur neue Testdiktate, keine alten Aufnahmen.
- Das Dock oder Kabel, das die Klinik einsetzt. Treiber ist installiert.
- Import-Programm auf dem Labor-PC. Es holt nur Dateien ab.
- Zettel mit Gerätename, Firmware-Stand und Anschlussart.
- Leerer Testordner.

## Datenschutz für diesen Block

- Nur synthetische Konten und erfundene Sätze.
- Keine Patientendaten, auch nicht zum kurzen Ausprobieren.
- Fehlt das Gerät oder der Zugang: jeden offenen Punkt auf «nicht möglich» setzen und den Grund ins Bemerkungsfeld schreiben.

Beleg, der in diesem Block gilt: Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.

Gehen Sie die Punkte von oben nach unten.

## T-002 — Gerätekompatibilität

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Gerätekompatibilität.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Nehmen Sie jedes vorhandene Philips-Gerät 9600 und 9620.
2. Notieren Sie den Firmware-Stand, das Dock und die Einstellung.
3. Sprechen Sie je Kombination ein neues Testdiktat und holen Sie es mit dem Import ab.
4. Wenn der Speicher des Geräts gesperrt ist, schreiben Sie das sichtbar ins Protokoll. Nicht überspringen.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Je produktiv erlaubter Kombination liegt ein Hardwareprotokoll vor; gesperrter Massenspeicher bleibt sichtbarer Blocker.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## T-003 — Abschluss getrennt von Stabilität

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Abschluss getrennt von Stabilität.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Nehmen Sie ein Testdiktat auf, das noch nicht abgeschlossen ist, und eines, das abgeschlossen ist.
2. Schliessen Sie das Gerät an und schauen Sie, was automatisch eingereicht wird.
3. Ein stabiler Entwurf darf nicht von allein in die Bearbeitung wandern.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Ein stabiler Entwurf wird nicht automatisch zur Bearbeitung freigegeben; unbekannter EOL verlangt Bestätigung.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## T-004 — Quellen- und Versionsidentität

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Quellen- und Versionsidentität.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Docken Sie dasselbe Testdiktat zweimal an.
2. Prüfen Sie, dass derselbe Auftrag bleibt und kein zweiter entsteht.
3. Ändern Sie danach die Aufnahme auf dem Gerät und docken Sie erneut an.
4. Die neue Fassung darf die alte nicht überschreiben. Sie ist ein eigener, verknüpfter Stand.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Wiederholtes Docking liefert denselben Auftrag; geänderte Quelle erzeugt einen verknüpften Revisionsfall.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## T-005 — Autorbezug

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Autorbezug.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Nehmen Sie ein Gerät, das einer Testperson zugeordnet ist, und eine Datei mit einem anderen Namen im Dateikopf.
2. Importieren Sie beide.
3. Prüfen Sie, dass eine widersprüchliche oder fehlende Zuordnung gesperrt bleibt.
4. Die Windows-Anmeldung und die Stimme dürfen niemanden still zuordnen.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Widersprüchliche oder fehlende Zuordnung bleibt gesperrt; Windows-Login und Stimme sind kein stiller Ersatz.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## T-006 — Original und Metadaten

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Original und Metadaten.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Importieren Sie ein neues Testdiktat mit Priorität und Abschlussmarke.
2. Vergleichen Sie die Originaldatei mit dem, was in Ploudrli liegt: Inhalt, Priorität, Abschluss, Schutz.
3. Was das Gerät nicht hergibt, als «nicht unterstützt» notieren. Nicht raten.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Instruktions-/Hauptaudio, Priorität, EOL und Verschlüsselung werden getrennt nachgewiesen oder als nicht unterstützt markiert.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## T-007 — Quittierung und Quelllöschung

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Quittierung und Quelllöschung.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Starten Sie einen Import und unterbrechen Sie ihn, bevor die IT «gespeichert» bestätigt. Die IT zeigt Ihnen die Stelle.
2. Prüfen Sie, dass kein Erfolg und kein Löschauftrag auf dem Gerät erscheint.
3. Im Pilot löscht niemand die Originaldatei auf dem Gerät von selbst.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Fehler zwischen Ablage und DB-Commit erzeugen keinen erfolgreichen Importstatus und keinen Löschauftrag.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## T-008 — Agentensicherheit

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Agentensicherheit.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Lassen Sie die IT das Import-Programm über den genehmigten Weg installieren und aktualisieren.
2. Melden Sie sich als normale Testperson an, nicht als Administrator, und holen Sie ein Testdiktat ab.
3. Lassen Sie die IT die Maschinenkennung widerrufen und das Zertifikat wechseln.
4. Danach darf das Programm keine weiteren Dateien abholen.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Installation/Update über genehmigten Verteilweg; Standardnutzerbetrieb; Widerruf und Zertifikatswechsel getestet.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## T-063 — Simulator-EOL nicht als Hardwarebeweis

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Simulator-EOL nicht als Hardwarebeweis.

Vorbedingung:

- Verzeichnisfixture mit sidecar finished=true

Schritte:

1. Die IT legt eine Testdatei mit einer Begleitdatei «abgeschlossen» in den Simulator.
2. Dort darf der Import sie annehmen.
3. Dieselbe Begleitdatei an den echten Import geben. Der darf sie nicht als abgeschlossen werten.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Nur Simulator akzeptiert Fixture; Produktion completion_unknown ohne geprüften Parser.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## T-067 — Gleiche Bytes verschiedene Quellen

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Gleiche Bytes verschiedene Quellen.

Vorbedingung:

- Zwei verifizierte Gerätessourcen, identische Audiofixture

Schritte:

1. Sprechen Sie denselben Beispielsatz auf zwei verschiedenen Geräten neu ein.
2. Importieren Sie beide, jeweils zweimal.
3. Es entstehen zwei Aufträge, einer je Gerät. Nicht einer für beide, nur weil der Ton gleich ist.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Je logisch eigener Quelle ein Auftrag; kein globales Hash-Zusammenlegen.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## X-001 — Dateigrösse stabil, EOL falsch; später EOL gesetzt und wieder entfernt

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Dateigrösse stabil, EOL falsch; später EOL gesetzt und wieder entfernt.

Vorbedingung:

- Freigegebene Testumgebung; gezielte Fehlerinjektion.

Schritte:

1. Nehmen Sie ein Testdiktat auf, dessen Dateigrösse stabil ist, aber die Abschlussmarke fehlt.
2. Schliessen Sie das Gerät an. Es darf nicht automatisch eingereicht werden.
3. Setzen Sie die Abschlussmarke und schliessen Sie erneut an. Jetzt darf es eingereicht werden.
4. Entfernen Sie die Marke wieder. Der Widerruf muss separat sichtbar sein.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Erst keine automatische Einreichung; späterer Widerruf/Revision separat sichtbar.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## X-008 — Geteiltes Gerät, gleicher Dateiname auf anderem Gerät, Karten-/PC-Wechsel

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Geteiltes Gerät, gleicher Dateiname auf anderem Gerät, Karten-/PC-Wechsel.

Vorbedingung:

- Freigegebene Testumgebung; gezielte Fehlerinjektion.

Schritte:

1. Zwei Testgeräte haben eine Datei mit demselben Namen.
2. Importieren Sie beide, auch nach einem Wechsel von Dock zu PC.
3. Die Dateien dürfen nicht verschmelzen und nicht der falschen Person gehören.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Keine stille falsche Autorzuordnung oder Zusammenlegung.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-IMP-001 — Philips 9600 oder 9620 mit nur synthetischen Dateien; Treiber installiert.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 169, 170, 171, 173, 174, 199, 200.

Vorbedingung:

- Philips 9600 oder 9620 mit nur synthetischen Dateien; Treiber installiert.

Schritte:

1. Gerät anstecken, abziehen und erneut anstecken.
2. Überwachung dieses Gerätetyps ausschalten/einschalten.
3. Gerät ohne nutzbaren Treiber gesondert beobachten.

Erwartetes Ergebnis:

- Liste reagiert auf Anschluss und Auswahl.
- Keine doppelten Einträge nach Wiederanschluss.
- Fehlender Treiber und nicht gefundenes Gerät werden unterscheidbar angezeigt.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-IMP-002 — Zwei synthetische Autoren und Gerätedateien mit unterschiedlichen Autorenkennungen.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 26, 27, 28, 176.

Vorbedingung:

- Zwei synthetische Autoren und Gerätedateien mit unterschiedlichen Autorenkennungen.

Schritte:

1. Geräte-ID-Mapping testen; danach auf Autor-Feld umstellen.
2. Eine Datei mit unbekannter Kennung und eine ohne Kennung laden.

Erwartetes Ergebnis:

- Bekannte Kennungen führen zum richtigen Autor.
- Unbekannte Kennung wird nicht dem am PC angemeldeten Konto zugeschlagen.
- Manuelle Korrektur ist vor Übergabe sichtbar.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-IMP-003 — Drei synthetische Gerätediktate mit unterschiedlichen Titeln und Prioritäten.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 171, 176, 177, 178.

Vorbedingung:

- Drei synthetische Gerätediktate mit unterschiedlichen Titeln und Prioritäten.

Schritte:

1. Zwei auswählen, gemeinsamen Empfänger setzen und Titel unverändert lassen.
2. ASR-Wahl auf benutzen, nicht benutzen und nicht verändern prüfen.
3. Nur markierte Dateien versenden.

Erwartetes Ergebnis:

- Nicht ausgewähltes Diktat verbleibt unverändert.
- Nicht verändern erhält den jeweiligen ursprünglichen Wert.
- Automatische Poolwahl ist bei eindeutiger Mitgliedschaft reproduzierbar.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-IMP-004 — Gleiche Testaufnahme als EOL und nicht EOL, dazu unbekannter Autor.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 170, 173, 175.

Vorbedingung:

- Gleiche Testaufnahme als EOL und nicht EOL, dazu unbekannter Autor.

Schritte:

1. Autosenden mit EOL-Filter aktivieren und Gerät anschliessen.
2. Filter ausschalten und erneut prüfen.
3. Autosenden deaktivieren.

Erwartetes Ergebnis:

- Mit EOL-Filter wird nur bekannte beendete Aufnahme versandt.
- Unbekannter Autor bleibt zur Klärung.
- Deaktiviertes Autosenden übergibt keine neue Datei ohne Aktion.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-IMP-005 — Ausschliesslich wegwerfbare synthetische Gerätedateien; Löschoption einmal an und aus.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 173, 178.

Vorbedingung:

- Ausschliesslich wegwerfbare synthetische Gerätedateien; Löschoption einmal an und aus.

Schritte:

1. Erfolgreich versenden und Bestand prüfen.
2. Übertragung in separatem Lauf vor Bestätigung unterbrechen.
3. Manuelles Löschen zunächst abbrechen, danach bestätigen.

Erwartetes Ergebnis:

- Bei deaktivierter Option bleibt Quelle erhalten.
- Unbestätigter Transfer löscht die Quelle nicht.
- Manueller Abbruch löscht nichts; bestätigtes Löschen nur die Auswahl.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-IMP-006 — Backupziel ist eigener leerer Laborordner.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 174, 175.

Vorbedingung:

- Backupziel ist eigener leerer Laborordner.

Schritte:

1. Mit Backup versenden und Quell-/Kopiehash vergleichen.
2. Namensvorlage ändern und gleichnamige zweite Aufnahme versenden.
3. Frist im isolierten Testzeitmodell überschreiten.

Erwartetes Ergebnis:

- Kopie entspricht dem Originalinhalt.
- Namenskollision erzeugt keine stille Überschreibung.
- Nur abgelaufene Backupkopien werden nach gemessener Regel entfernt.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-IMP-007 — Synthetische Testdateien pro angekündigtem Format; zusätzlich absichtlich defekte Datei.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 119, 134, 135, 182, 183.

Vorbedingung:

- Synthetische Testdateien pro angekündigtem Format; zusätzlich absichtlich defekte Datei.

Schritte:

1. Eine Datei und mehrere gemischte Dateien auswählen.
2. Gemeinsame Metadaten setzen und Ergebnis je Datei prüfen.
3. Defekte und nicht unterstützte Datei testen.

Erwartetes Ergebnis:

- Titel und Typ der einzelnen importierten Dateien bleiben nachvollziehbar.
- Unterstützung wird nur für tatsächlich verarbeitete Formate behauptet.
- Defekte Datei führt zu benanntem Fehler; andere erfolgreiche Dateien bleiben eindeutig zuordenbar.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-IMP-008 — Zwei neue Labor-Dropfolder mit verschiedenen Parametern.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 61, 62, 194.

Vorbedingung:

- Zwei neue Labor-Dropfolder mit verschiedenen Parametern.

Schritte:

1. Passende und nicht passende Dateien direkt und im Unterordner ablegen.
2. Eine Datei langsam schreiben; danach fertigstellen.
3. Dienst neu starten und dieselbe fertige Datei erneut beobachten.

Erwartetes Ergebnis:

- Nur passende direkte Eingänge werden gemäss Konfiguration verarbeitet.
- Unvollständiger Eingang wird nicht als erfolgreicher Audiotransfer gemeldet.
- Wiederanlauf erzeugt nach neuem Idempotenzvertrag keinen doppelten Auftrag.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-IMP-009 — Dediziertes Laborgerät mit dokumentiertem Ausgangszustand und lokalem Rücksetzweg.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 63, 64, 65, 66, 67, 68, 69, 70.

Vorbedingung:

- Dediziertes Laborgerät mit dokumentiertem Ausgangszustand und lokalem Rücksetzweg.

Schritte:

1. Gerät erfassen, Testautor-/Listenwert setzen und am Gerät ablesen.
2. Einen unkritischen Energiesparwert ändern und rücksetzen.
3. Schutzoptionen zunächst als reine Konfigurationsvorschau und gezielt im gesicherten Gerätelabor testen.

Erwartetes Ergebnis:

- Gerät bestätigt unterstützte Werte; nicht unterstützte Optionen werden nicht als wirksam dargestellt.
- Vorherige Konfiguration kann wiederhergestellt werden.
- Keine produktiven Geräte-IDs oder PINs werden importiert.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-IMP-010 — Nur Laborgerät; passendes Herstellerpaket, Typprüfung und Wiederherstellungsweg nachgewiesen.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 71, 72.

Vorbedingung:

- Nur Laborgerät; passendes Herstellerpaket, Typprüfung und Wiederherstellungsweg nachgewiesen.

Schritte:

1. Firmwarebestand und Versionsanzeige ohne Schreiben untersuchen.
2. Gleiche, ältere und neuere Versionsmetadaten durch Vergleichsfall prüfen.
3. Einen tatsächlichen Update-Lauf nur durchführen, wenn Hardware/Testgate erfüllt ist.

Erwartetes Ergebnis:

- Modell und Versionsvergleich werden dokumentiert.
- Ohne zulässiges Paket und Recovery-Nachweis erfolgt kein Firmware-Schreibvorgang.
- Nicht ausgeführter Flash bleibt als Runtime-Nachweis offen, nicht als bestanden.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-ASR-001 — Zwei neue Testaufträge; lokale Engine und Ausgabeformat dokumentiert.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 26, 28, 59, 60, 61, 137, 177, 194.

Vorbedingung:

- Zwei neue Testaufträge; lokale Engine und Ausgabeformat dokumentiert.

Schritte:

1. Aufträge einreichen und Erkennungsfortschritt sowie Ergebnisse prüfen.
2. Einen Job mit defektem Audio einreihen.

Erwartetes Ergebnis:

- Gültige Aufträge erhalten lesbaren Text und passenden Audio-Zeitbezug.
- Fehlerauftrag wird sichtbar getrennt, andere Aufträge bleiben bearbeitbar.
- Erkennung allein markiert kein Diktat als fachlich abgenommen.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-OPS-009 — Frisch übergebenes synthetisches Original mit bekanntem Hash.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 45, 46, 194, 195.

Vorbedingung:

- Frisch übergebenes synthetisches Original mit bekanntem Hash.

Schritte:

1. Erkennen, Text korrigieren, abspielen und exportieren.
2. Original erneut hashen; Arbeitskopie ohne erteilten Zugriff zu öffnen versuchen.

Erwartetes Ergebnis:

- Originalinhalt bleibt bis bewusster Aufbewahrungsaktion unverändert.
- Korrektur verändert Textversion/Arbeitsdarstellung, nicht das historische Audio.
- Schutz des neuen Speicherformats wird separat getestet; keine Behauptung eigener SecureDS-Kompatibilität.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## BT-OPS-010 — Isolierter Remotesitzungshost und zwei Laborsitzungen; Gerät nur an Laborclient A angeschlossen.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 54, 55.

Vorbedingung:

- Isolierter Remotesitzungshost und zwei Laborsitzungen; Gerät nur an Laborclient A angeschlossen.

Schritte:

1. Lokal erfolgreichen Gerätefall als Kontrolllauf ausführen.
2. Geräteweg in RDP, danach falls vorhanden ICA konfigurieren und Aufnahme auflisten/übergeben.
3. Sitzung trennen/wiederverbinden; parallele Sitzung B auf ungewollten Zugriff prüfen.

Erwartetes Ergebnis:

- Gerät und Diktat sind nur dem dafür berechtigten Sitzungs-/Autorenkontext zugeordnet.
- Wiederverbindung erzeugt keine ungeklärten Doppelimporte.
- Nicht verfügbare Treiber/Umleitung werden als blocked dokumentiert; sie werden nicht mit lokalem Erfolg gleichgesetzt.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## GRK-T-02 — Simulator- und reale Kompatibilitätsmatrix sind getrennt

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: GRK-T-02.

Vorbedingung:

- Simulator- und reale Kompatibilitätsmatrix sind getrennt

Schritte:

1. Spielen Sie im Simulator: Abschluss unbekannt, Abschluss aufgehoben, zwei Personen auf einem Gerät, Schlüssel fehlt.
2. Nichts davon darf automatisch als fertig eingereicht werden.
3. Ohne Prüfung am echten Gerät bleibt dieser Punkt offen. Nicht als bestanden werten.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Keine automatische fälschliche Einreichung; Hardwaregate bleibt offen ohne reale Prüfung.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## X4-003 — EOL-Konfigurationsgrenze

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Bekannter Autor, stabile nicht-EOL-Datei.

Schritte:

1. EOL on/off, dann unbekannte Identität testen.

Erwartetes Ergebnis:

- Nur erlaubte Policy verarbeitet nicht-EOL; unbekannt bleibt blockiert, EOL nicht erfunden.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## X4-004 — Löschung falscher Quelle

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Quittierter Upload, Löschoption aktiviert.

Schritte:

1. Vor Löschaktion Datei/SD-Karte oder Quellhash wechseln.

Erwartetes Ergebnis:

- Kein Löschen abweichender Quelle; Fehler/Quittung nachvollziehbar.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## X4-020 — Remote-Sitzung und Browserhardware

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Zwei RDP/ICA-Websitzungen, ein Import-Agent am physischen PC.

Schritte:

1. Reconnect/Benutzerwechsel sowie HID-/Mikrofonumleitung testen.

Erwartetes Ergebnis:

- Kein fremder Objektzugriff; Umleitung getrennt vom Importbeleg prüfen; keine Agent-Fernsteuerbrücke.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## WB-001 — Web ohne Installation

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Neu gestarteter verwalteter Browser ohne Diktatprogramm.

Schritte:

1. Aufnehmen, bearbeiten, korrigieren, freigeben, Download ausführen.

Erwartetes Ergebnis:

- Alle Fachaktionen im Web; nur Serverdienste und optional Import-Agent für USB nötig.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## WB-002 — Agent hat keine Capture-API

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Installierter Import-Agent.

Schritte:

1. Binaries/Endpoints/Command-Allowlist auf Mikrofon, Player, ASR und Editor prüfen.

Erwartetes Ergebnis:

- Keine Aufnahme-/Bearbeitungsfunktionen und keine entsprechende öffentliche RPC.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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


## WB-012 — Keine Hardwarekonfiguration im Agent

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Zugeordnetes Philips-Gerät.

Schritte:

1. PIN-/Authorlisten-/Firmware-Schreibaktion über Agentauftrag anfordern.

Erwartetes Ergebnis:

- Strikt verweigert; Inventar/Import bleibt möglich; WG bleibt offen.

Was als Beleg gilt:

- Foto von Gerät, Dock und Bildschirm nach dem Import. Den Dateinamen der Testdatei notieren. Keine alten Diktate vom Gerät verwenden.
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

