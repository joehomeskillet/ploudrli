# Word, Writer und Dokumente

Klinik Südhang, Labor. Nur synthetische Konten und Daten. Keine Patientendaten.

Kein Punkt in dieser Vorlage ist bestanden. Kreuzen Sie erst nach der Prüfung an.

## Wozu dieser Block

Wenn der Text stimmt, muss er im Dokument an der richtigen Stelle stehen.

## Was Sie bereitlegen

- Microsoft Word in der Version der Schreibstelle.
- LibreOffice Writer in der Version, die die IT nennt.
- Leere Testvorlage mit Kopfzeile, Fusszeile und der Marke DIKTAT_TEXT.
- Synthetisches Schreibkonto. Keine echten Briefe.

## Datenschutz für diesen Block

- Nur synthetische Konten und erfundene Sätze.
- Keine Patientendaten, auch nicht zum kurzen Ausprobieren.
- Fehlt das Gerät oder der Zugang: jeden offenen Punkt auf «nicht möglich» setzen und den Grund ins Bemerkungsfeld schreiben.

Beleg, der in diesem Block gilt: Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.

Gehen Sie die Punkte von oben nach unten.

## T-021 — Manueller Export

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Manueller Export.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Öffnen Sie an einem verwalteten Arbeitsplatz ein freigegebenes Testdiktat.
2. Erzeugen Sie ein Word-Dokument und kopieren Sie den Text.
3. Prüfen Sie, dass Vorlage, Entwurfskennzeichnung, Ziel und Versionsnummer sichtbar sind.
4. Ein Download ist nicht dasselbe wie «in der Akte angekommen».
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Vorlage, Entwurfskennzeichnung, Zielkontext und Versions-ID sind sichtbar; Download ist nicht gleich KIS-Empfang.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## BT-CFG-002 — Synthetische DOCX- und ODT-Vorlagen mit markierter Einfügestelle.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 42, 43, 44, 145, 155.

Vorbedingung:

- Synthetische DOCX- und ODT-Vorlagen mit markierter Einfügestelle.

Schritte:

1. Vorlage nur Alpha, zweite Vorlage Pool A zuordnen.
2. Ursprungsdateien im Testordner umbenennen.
3. Als Alpha und Beta Vorlage auswählen; eine Vorlage entfernen.

Erwartetes Ergebnis:

- Zuordnung und Anzeigename stimmen.
- Gespeicherte Kopie ist weiter verwendbar.
- Text landet an der definierten Marke beziehungsweise dokumentierten Ersatzposition.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## BT-EXP-001 — Korrigierter Fall; Clipboard und RTF ausgewählt.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 149, 150, 151, 158.

Vorbedingung:

- Korrigierter Fall; Clipboard und RTF ausgewählt.

Schritte:

1. Fertigstellen und beide Ergebnisse prüfen.
2. Neu starten, Optionen wieder öffnen; Exportziel eines Adapters unbeschreibbar machen.

Erwartetes Ergebnis:

- Gewählte Wege und nutzerspezifische Einstellungen bleiben erhalten.
- Fehler eines Adapters wird im Neubau separat ausgewiesen; erfolgreicher anderer Export ist nachvollziehbar.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## BT-EXP-002 — Text enthält Fettformatierung und mehrere Absätze.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 149.

Vorbedingung:

- Text enthält Fettformatierung und mehrere Absätze.

Schritte:

1. Als reinen Text kopieren und in Labortarget einfügen.
2. Als formatierten Text wiederholen.

Erwartetes Ergebnis:

- Reiner Text enthält keine Formatierungsartefakte.
- Formatierter Inhalt erhält unterstützte Formatierung und Textinhalt.
- Clipboardinhalt gehört zum bestätigten Fall.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## BT-EXP-003 — Synthetischer Richtext und Grafik; leeres Ausgabeziel.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 150, 151, 152.

Vorbedingung:

- Synthetischer Richtext und Grafik; leeres Ausgabeziel.

Schritte:

1. RTF erzeugen und mit unabhängiger Anwendung öffnen.
2. Öffnen-nach-Export aktivieren/deaktivieren.

Erwartetes Ergebnis:

- RTF ist syntaktisch lesbar und enthält richtigen Text, Absätze und unterstützte Grafik.
- Autoöffnen folgt Option und meldet fehlende Zielanwendung.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## BT-EXP-004 — Word im Labor; Vorlage mit Kopf-/Fusszeile und Textmarke DIKTAT_TEXT.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 150, 153, 154, 155.

Vorbedingung:

- Word im Labor; Vorlage mit Kopf-/Fusszeile und Textmarke DIKTAT_TEXT.

Schritte:

1. In Vorlage an Textmarke exportieren.
2. In eines von zwei geöffneten Testdokumenten exportieren.
3. Ohne geöffnetes Dokument den dafür vorgesehenen Modus testen.

Erwartetes Ergebnis:

- Text erscheint am gewählten Ziel; Kopf-/Fusszeile bleiben erhalten.
- Mehrdeutige Zielauswahl wird aufgelöst.
- Fehlendes geöffnetes Dokument erzeugt einen nachvollziehbaren Fehler.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## BT-EXP-005 — Dokumentierte unterstützte Writer-Version im Labor; synthetische ODT-Vorlage.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 150, 153, 154, 155.

Vorbedingung:

- Dokumentierte unterstützte Writer-Version im Labor; synthetische ODT-Vorlage.

Schritte:

1. An vorgesehene Textposition exportieren und unabhängig neu öffnen.
2. Mehrere offene Writer-Dokumente als Ziel prüfen.

Erwartetes Ergebnis:

- ODT ist mit der vereinbarten Zielanwendung nutzbar.
- Nur ausgewähltes Dokument wird verändert.
- Kompatibilität mit LibreOffice wird erst nach Test behauptet.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## BT-EXP-006 — Titel/Autor enthalten Umlaute und Zeichen, die nicht in jeden Dateinamen passen.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 152, 153, 154, 159.

Vorbedingung:

- Titel/Autor enthalten Umlaute und Zeichen, die nicht in jeden Dateinamen passen.

Schritte:

1. Manuellen Namen und Namen aus Platzhaltern erzeugen.
2. Gleichnamigen zweiten Export sowie nicht beschreibbaren Pfad testen.

Erwartetes Ergebnis:

- Ergebnis ist am angezeigten Ort mit gültigem Namen auffindbar.
- Kollision und Schreibfehler bleiben erkennbar.
- Platzhaltersemantik wird aus Referenz geprüft; fehlerhafte Handbuchbeispiele werden nicht blind übernommen.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## BT-EXP-007 — Zwei gleichklassige Laborfenster mit unterscheidbaren Titeln.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 155, 156, 157.

Vorbedingung:

- Zwei gleichklassige Laborfenster mit unterscheidbaren Titeln.

Schritte:

1. Ziel per Titel/Klasse wählen; jede unterstützte Übertragungsmethode testen.
2. Ziel schliessen oder Titel vor Übergabe ändern; Transfer abbrechen.

Erwartetes Ergebnis:

- Text erreicht nur das bestätigte passende Ziel.
- Fehlendes/mehrdeutiges Ziel und Abbruch erzeugen keinen Erfolgseintrag.
- Tastensimulation wird nicht heimlich in ein anderes Fenster gesendet.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## BT-EXP-008 — Audiofall mit in eigener Vorlage geschriebenem Testdokument.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 158, 159.

Vorbedingung:

- Audiofall mit in eigener Vorlage geschriebenem Testdokument.

Schritte:

1. Kopie erstellen auswählen, fertigstellen und Kopie öffnen.
2. Ohne Kopie fertigstellen; Fehlziel testen.

Erwartetes Ergebnis:

- Kopie entspricht dem bestätigten Dokumentstand.
- Ohne Kopieroption entsteht keine zusätzliche Datei.
- Kopierfehler ist vom fachlichen Abschluss unterscheidbar.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## BT-EXP-010 — Word mit neuer Testvorlage; einmal mit und einmal ohne aktive Diktatsitzung.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 88, 180, 181.

Vorbedingung:

- Word mit neuer Testvorlage; einmal mit und einmal ohne aktive Diktatsitzung.

Schritte:

1. Alle anwendbaren Versandarten anhand desselben Testdokuments durchspielen.
2. Kopf-/Fusszeile, Formatierung und Audio am Schreibplatz prüfen.

Erwartetes Ergebnis:

- Versandart bestimmt tatsächlich enthaltene Bestandteile.
- Ohne Audio-/ASR-Sitzung wird kein erfundenes Audio beigefügt.
- Vorlagenvariante kann das Dokument nach Korrektur mit Kopf-/Fusszeile wiederherstellen.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## X4-010 — Keine lokale Brücke

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Webclient und Import-Agent installiert.

Schritte:

1. localhost-, Protokollhandler- oder Agentkommando für Aufnahme/Clipboard/Office anfordern.

Erwartetes Ergebnis:

- Keine solche Schnittstelle vorhanden; keine generische Command-RPC.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## X4-023 — Web-Dokument und Audio-Paketbindung

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Dokument A und Audio B unterschiedlicher Diktate.

Schritte:

1. Im Web ein kombiniertes Bundle anlegen.

Erwartetes Ergebnis:

- Fremde Bindung abgewiesen; Dokument-only erzeugt keine Audioquelle. Dieser Test ersetzt nicht den nativen Word-Add-in-BT.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## WB-004 — Agent-Credentials eng

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Gültiges Maschinenzertifikat.

Schritte:

1. Text lesen, Workflow ändern, Audio abspielen, Officeaktion und globalen Hotkey versuchen.

Erwartetes Ergebnis:

- Verweigert; Zertifikat besitzt nur geprüfte Import-/Statusrechte.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## WB-013 — Keine automatische Office-Parität

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- DOCX-Export erfolgreich.

Schritte:

1. Abnahme für offenes natives Word-Dokument ohne entsprechenden Nachweis anfordern.

Erwartetes Ergebnis:

- Exportbeleg erfüllt nur Exportteil; WG nicht geschlossen.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## WB-014 — Picker-Kollision

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Erlaubter Speicherdialog mit bestehender Datei.

Schritte:

1. Dialog abbrechen/Name kollidiert/Permission entzogen.

Erwartetes Ergebnis:

- Kein Speichererfolg erfunden; serverseitige Ausgabe und lokales Speichern getrennt.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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


## WB-016 — RTF/ODT/Richtext-Roundtrip

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Synthetisches Dokument mit Umlauten, Tabelle, Grafik und Audioankern.

Schritte:

1. Webbundle/RTF/ODT/DOCX exportieren und erneut laden.

Erwartetes Ergebnis:

- Dokumentierte Formattreue/Ankerprüfung; Verluste sichtbar, kein Makroimport.

Was als Beleg gilt:

- Die erzeugte Testdatei ablegen und den Dateinamen notieren. Ein Foto der Stelle, an der der Text in der Vorlage steht.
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

