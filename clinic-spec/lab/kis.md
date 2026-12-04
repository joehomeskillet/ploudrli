# Patientenakte (KIS) und eingebettetes Fenster

Klinik Südhang, Labor. Nur synthetische Konten und Daten. Keine Patientendaten.

Kein Punkt in dieser Vorlage ist bestanden. Kreuzen Sie erst nach der Prüfung an.

## Wozu dieser Block

Danach. Ein Diktat am falschen Fall wäre der schwerste Fehler. Ohne Testakte jeden Punkt auf «nicht möglich» setzen.

## Was Sie bereitlegen

- Testzugang zur Patientenakte. Nur synthetische Fälle.
- Zwei klar beschriftete Fälle: Fall A und Fall B.
- Das eingebettete Fenster, falls die IT die Diktatseite in der Akte zeigt.
- Ein Schreibkonto und ein Konto ohne Freigaberecht.

## Datenschutz für diesen Block

- Nur synthetische Konten und erfundene Sätze.
- Keine Patientendaten, auch nicht zum kurzen Ausprobieren.
- Fehlt das Gerät oder der Zugang: jeden offenen Punkt auf «nicht möglich» setzen und den Grund ins Bemerkungsfeld schreiben.

Beleg, der in diesem Block gilt: Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.

Gehen Sie die Punkte von oben nach unten.

## T-019 — Freigabeverantwortung

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Freigabeverantwortung.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Lassen Sie Schreib1 einen Text korrigieren, aber nicht freigeben.
2. Prüfen Sie, dass dieser Text nicht als endgültiges Dokument hinausgeht.
3. Eine fachliche Freigabe und eine Signatur in der Patientenakte sind zwei verschiedene Knöpfe mit zwei verschiedenen Rollen.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Unreviewter Text ist nicht final exportierbar; KIS-Entwurfsweg bleibt eindeutig als solcher gekennzeichnet.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## T-026 — Edge-WebView-Vertrag

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Edge-WebView-Vertrag.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Öffnen Sie die Diktatseite so, wie die Patientenakte sie einbettet. Die IT stellt den Testzugang.
2. Prüfen Sie Anmeldung, Wechsel der Person, Ton und die erlaubten Meldungen zwischen Akte und Seite.
3. Ohne diese Abnahme mit dem Hersteller «nicht möglich» ankreuzen.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Testclient zeigt die Plattform im vereinbarten Host und besteht Benutzerwechsel-/Navigationstests.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## T-027 — KIS-Kontext

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: KIS-Kontext.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Öffnen Sie Fall A über den vorgesehenen Weg aus der Testakte.
2. Prüfen Sie, dass Person, Fall und Zweck zur Testperson passen.
3. Lassen Sie die IT eine falsche Person, einen falschen Fall und eine abgelaufene Meldung versuchen.
4. Das muss scheitern. Der Fallname darf nicht in der Adresszeile stehen.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Falscher Benutzer/Fall, Replay, falsche Audience und fehlende Rechte sind blockiert; kein Patient im URL-/Accesslog.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## T-028 — KIS-Ausgabe

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: KIS-Ausgabe.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Geben Sie ein synthetisches Dokument an Fall A aus, einmal als Entwurf, einmal als endgültig, wenn die Rolle das darf.
2. Öffnen Sie Fall A in der Akte und prüfen Sie, dass das Dokument dort sichtbar ist.
3. Notieren Sie die Dokumentnummer und die Version.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Dokument ist im richtigen Fall sichtbar und über externe Dokument-ID sowie Version/Inhalt nachvollziehbar.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## T-029 — Unklarer KIS-Ausgang

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Unklarer KIS-Ausgang.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Lassen Sie die IT die Antwort der Akte nach dem Speichern verschlucken.
2. Schauen Sie, ob Ploudrli «unklar» zeigt statt erneut zu senden.
3. Es darf kein zweites Dokument in Fall A entstehen.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Simulierter Timeout nach KIS-Speicherung erzeugt kein zweites Dokument.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## T-030 — Kontextwechsel und Korrektur

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Kontextwechsel und Korrektur.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Starten Sie ein Diktat an Fall A.
2. Wechseln Sie in der Akte zu Fall B, ohne das Diktat neu zu öffnen.
3. Speichern Sie. Fall A muss bleiben. Für Fall B braucht es einen eigenen, geprüften Start.
4. Ein blosses Umhängen über den Fensternamen ist nicht erlaubt.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- V4-Webgrenzen und zugeordnete Tests nachgewiesen; offene Browser-/Hersteller-/Paritätskonflikte nicht als bestanden darstellen.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## X-003 — Patient A aufgenommen; ines wechselt zu B; alter Tab speichert/versendet

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Patient A aufgenommen; ines wechselt zu B; alter Tab speichert/versendet.

Vorbedingung:

- Freigegebene Testumgebung; gezielte Fehlerinjektion.

Schritte:

1. Starten Sie ein Diktat an Fall A.
2. Wechseln Sie in der Akte zu Fall B und lassen Sie den alten Tab offen.
3. Speichern Sie im alten Tab. Das Diktat bleibt an Fall A.
4. Für Fall B müssen Sie neu und geprüft starten.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- A bleibt gebunden; neue Aktion für B verlangt eigenen verifizierten Kontext.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## X-004 — KIS speichert; Antwort geht verloren; danach Plattformrestore

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: KIS speichert; Antwort geht verloren; danach Plattformrestore.

Vorbedingung:

- Freigegebene Testumgebung; gezielte Fehlerinjektion.

Schritte:

1. Geben Sie ein Testdokument an die Akte aus.
2. Die IT sorgt dafür, dass die Akte speichert, die Antwort aber verloren geht.
3. Stellen Sie danach die Testumgebung aus der Sicherung wieder her.
4. Es darf nicht blind ein zweites Mal versendet werden. Die Nummer in der Akte wird abgeglichen.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Kein blinder Neuversand; externe Referenz wird abgeglichen.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## X-007 — WebView/RDS-Benutzerwechsel mit bestehenden Cookies

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: WebView/RDS-Benutzerwechsel mit bestehenden Cookies.

Vorbedingung:

- Freigegebene Testumgebung; gezielte Fehlerinjektion.

Schritte:

1. Person A ist im eingebetteten Fenster angemeldet.
2. Wechseln Sie auf Person B, ohne den Browser ganz zu schliessen.
3. Person B darf nichts von Person A sehen. Oben steht B, nicht A.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Keine Einsicht in Vorbenutzerinhalte; korrekte neue Identität.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## X-010 — Schreibkraft korrigiert, hat aber keine klinische Freigaberolle

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Schreibkraft korrigiert, hat aber keine klinische Freigaberolle.

Vorbedingung:

- Freigegebene Testumgebung; gezielte Fehlerinjektion.

Schritte:

1. Schreib1 korrigiert einen Text, hat aber kein Freigaberecht.
2. Prüfen Sie, dass nur ein Entwurf an die Akte gehen kann oder dass eine zweite Person freigeben muss.
3. Nicht als endgültig hinauslassen.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Nur zulässiger KIS-Entwurfsweg oder zusätzliche fachliche Freigabe; nie unzulässig final.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## T-065 — Timeout nach tatsächlicher Mock-Speicherung

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Timeout nach tatsächlicher Mock-Speicherung.

Vorbedingung:

- Stateful MockKIS speichert dann trennt Antwort

Schritte:

1. Geben Sie ein Testdokument an die Testakte aus.
2. Die IT trennt die Antwort, nachdem die Akte gespeichert hat.
3. Ploudrli darf nicht automatisch ein zweites Mal senden.
4. Die Nachfrage findet genau ein Dokument.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- UNKNOWN blockiert Automatik; lookup findet genau ein Dokument.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## T-069 — Kontextwechsel im Mehrfensterbetrieb

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Kontextwechsel im Mehrfensterbetrieb.

Vorbedingung:

- KIS Mock Fenster A/Fall A und B/Fall B

Schritte:

1. Öffnen Sie zwei Fenster: Fenster A mit Fall A, Fenster B mit Fall B.
2. Diktieren Sie in A und speichern Sie, während B den anderen Fall zeigt.
3. Das Diktat bleibt an Fall A. Es hängt sich nicht still an Fall B.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- V4-Webgrenzen und zugeordnete Tests nachgewiesen; offene Browser-/Hersteller-/Paritätskonflikte nicht als bestanden darstellen.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## BT-CFG-005 — Ein neues synthetisches Diktat besitzt XML-Feld Station=Lab-A, eines besitzt kein Feld.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 55, 56, 57.

Vorbedingung:

- Ein neues synthetisches Diktat besitzt XML-Feld Station=Lab-A, eines besitzt kein Feld.

Schritte:

1. Spalte Station konfigurieren und beide Diktate anzeigen.
2. Zeit-/Namensformat ändern und Konfiguration zurücksetzen.

Erwartetes Ergebnis:

- Zusatzwert erscheint in eigener Spalte, fehlender Wert bleibt verständlich leer.
- Formatänderungen betreffen Anzeige, nicht gespeicherte Identität oder Zeit.
- Zurücksetzen stellt nachvollziehbare Standardspalten her.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## GRK-T-01 — Mock speichert mit Antwortverlust; realer Adapter ist deaktiviert

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: GRK-T-01.

Vorbedingung:

- Mock speichert mit Antwortverlust; realer Adapter ist deaktiviert

Schritte:

1. Die IT spielt den Fall mit dem nachgebauten Ersatz: die Akte speichert, die Antwort geht verloren.
2. Ploudrli zeigt «unklar» und findet das eine Dokument bei der Nachfrage.
3. Schalten Sie die echte Akte ohne Vertrag ein. Das muss gesperrt bleiben.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Mockfachkette testbar; echte Ausgabe ohne Nachweis gesperrt.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## GRK-T-06 — Kernworkflow funktioniert; BYOD/KIS noch nicht abgenommen

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: GRK-T-06.

Vorbedingung:

- Kernworkflow funktioniert; BYOD/KIS noch nicht abgenommen

Schritte:

1. Der Kernablauf mit synthetischen Daten funktioniert.
2. Bitten Sie trotzdem um die Aussage «DNS Comfort ist abgelöst», obwohl Handy und Akte noch nicht abgenommen sind.
3. Diese Aussage darf nicht fallen. Der offene Punkt bleibt stehen.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Keine vollständige Ablösung behauptet; bewusste Teilentscheidung bzw. Blocker bleibt erforderlich.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## X4-011 — Keine KIS-Automation

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- KIS-WebView mit unverifiziertem Kontext.

Schritte:

1. Titel/DOM/Clipboard zur Fallbindung oder zum ungeprüften Schreibtransfer verwenden.

Erwartetes Ergebnis:

- Keine automatische Zuordnung/Übergabe; dokumentierten Kontextvertrag verlangen.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## X4-015 — Mehrkanal-Timeout

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Zwei ausgewählte Ziele, eines speichert vor Timeout.

Schritte:

1. Retry und neuen Kanal ohne Klärung anfordern.

Erwartetes Ergebnis:

- Unknown-Ziel abgeglichen, kein Dubletteneffekt; bekannte andere Erfolge bleiben protokolliert.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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


## X4-016 — Arbeitsstand vs. final

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Web-Liveentwurf mit ungeprüftem Text.

Schritte:

1. Bewusst einen Arbeitsstand kopieren; finale KIS-Übergabe versuchen.

Erwartetes Ergebnis:

- Arbeitsstand bleibt als solcher sichtbar; keine finale Ausgabe ohne Freigabevertrag.

Was als Beleg gilt:

- Foto der Akte mit der synthetischen Fallbezeichnung und der Diktatseite. Der Fallname muss auf beiden Seiten derselbe sein.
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

