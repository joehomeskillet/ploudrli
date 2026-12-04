# Betrieb, Sicherung und Spracherkennung vor Ort

Klinik Südhang, Labor. Nur synthetische Konten und Daten. Keine Patientendaten.

Kein Punkt in dieser Vorlage ist bestanden. Kreuzen Sie erst nach der Prüfung an.

## Wozu dieser Block

Mit der IT abschliessen. Ohne diese Punkte keine Freigabe für den echten Betrieb.

## Was Sie bereitlegen

- Zugang zur Testumgebung, nicht zur Produktion.
- Jemand aus der IT für Sicherung, Wiederherstellung und Zertifikat, oder ein Ablaufblatt.
- Testaudio ohne Personendaten.
- Name und Version des Sprachmodells, von der IT genannt.

## Datenschutz für diesen Block

- Nur synthetische Konten und erfundene Sätze.
- Keine Patientendaten, auch nicht zum kurzen Ausprobieren.
- Fehlt das Gerät oder der Zugang: jeden offenen Punkt auf «nicht möglich» setzen und den Grund ins Bemerkungsfeld schreiben.

Beleg, der in diesem Block gilt: Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.

Gehen Sie die Punkte von oben nach unten.

## T-014 — Lokale ASR

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Lokale ASR.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Starten Sie mit der IT eine Spracherkennung auf einem Testdiktat.
2. Prüfen Sie, dass das Modell schon auf dem Klinikrechner liegt und nichts aus dem Internet nachlädt.
3. Schauen Sie in das Protokoll: keine Patientendaten, auch keine Testdaten ausserhalb des Hauses.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Worker läuft mit bereits bereitgestellten Modellen ohne Internet-Egress; keine Patientendaten in externen Logs.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## T-015 — ASR-Nachweis

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: ASR-Nachweis.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Lassen Sie die IT Modellname, Version und Sprache des Laufs aufschreiben.
2. Messen Sie an einem freigegebenen Testsatz, wie viel korrigiert werden muss und wie lange das dauert.
3. Lassen Sie denselben Text erneut erkennen, nachdem eine Schreibkraft ihn korrigiert hat.
4. Der korrigierte Text darf nicht überschrieben werden.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Qualität und Korrekturzeit werden am freigegebenen Testsatz gemessen; Reprozessierung überschreibt keinen korrigierten Text.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## T-016 — Manueller Arbeitsweg

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Manueller Arbeitsweg.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Bitten Sie die IT, die Spracherkennung anzuhalten.
2. Öffnen Sie ein gültiges Testdiktat und schreiben Sie den Text von Hand ab.
3. Das muss gehen. Eine defekte Audiodatei bleibt ein Fehler und wird nicht als Erfolg gezeigt.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- GPU-/Worker-Ausfall blockiert nicht die manuelle Bearbeitung; defektes Audio bleibt Fehlerfall.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## T-032 — Betriebsfreigabe

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Betriebsfreigabe.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Bitten Sie die IT, eine kleine Störung in der Testumgebung auszulösen, zum Beispiel den Dienst neu zu starten.
2. Folgen Sie nur dem Ablaufblatt. Holen Sie keine Entwicklerin dazu.
3. Lassen Sie die IT ein Update und danach die Rücknahme zeigen.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Störung wird erkannt und ohne Entwicklerwissen anhand Runbook behandelt; Updates/Rollback getestet.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## T-033 — Backup/Restore

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Backup/Restore.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Notieren Sie mit der IT die vereinbarte Verlustzeit und Wiederherstellzeit.
2. Spielen Sie ein Testdiktat ein, lassen Sie eine Sicherung laufen und stellen Sie die Testumgebung wieder her.
3. Prüfen Sie Audio, Aufträge, Freigaben und Protokoll. Gleichen Sie danach den Testfall in der Akte ab.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Audio, DB, Freigaben, Audit und Exportledger werden konsistent wiederhergestellt; KIS-Abgleich nach Restore.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## T-037 — Leistung und Nutzen

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Leistung und Nutzen.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Lassen Sie die IT die vereinbarte Stosszeit mit synthetischen Aufträgen prüfen.
2. Stoppen Sie, wie lange eine Schreibkraft für den Beispielsatz braucht.
3. Vergleichen Sie diese Zeit mit dem heutigen Ablauf. Nur notieren, nichts beschönigen.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Vereinbarte Spitzenlast und SLO bestehen; Korrekturaufwand wird mit dem bisherigen Prozess verglichen.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## T-039 — Sicherheitsgrenzen

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Sicherheitsgrenzen.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Legen Sie eine absichtlich defekte Testdatei in den Import.
2. Bitten Sie die IT, eine zu grosse Datei und einen falschen Pfad zu versuchen.
3. Ploudrli muss das abfangen. Nichts darf das Haus verlassen.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Manipulierte Dateien, Header-Spoofing, Traversal, Ressourcenerschöpfung und unzulässiger Egress werden abgefangen.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## T-056 — Dev-Mocks sind keine Produktion

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Dev-Mocks sind keine Produktion.

Vorbedingung:

- Profile dev-mock und production

Schritte:

1. Die IT startet die Testumgebung im Entwicklungsprofil und spielt einen synthetischen Ablauf durch. Das darf gehen.
2. Danach startet sie das Betriebsprofil mit dem nachgebauten Ersatz der Akte.
3. Der Start muss verweigert werden, mit einer klaren Meldung.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Dev funktioniert; Produktion verweigert Start/Readiness und schreibt präzisen Gatefehler.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## X-006 — Crash vor/nach Objektwrite, DB-Commit, Jobclaim und Ack

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Crash vor/nach Objektwrite, DB-Commit, Jobclaim und Ack.

Vorbedingung:

- Freigegebene Testumgebung; gezielte Fehlerinjektion.

Schritte:

1. Die IT unterbricht die Testumgebung nacheinander: vor dem Speichern, nach dem Speichern, vor der Bestätigung.
2. Starten Sie danach neu.
3. Kein Auftrag darf als erfolgreich gelten, wenn er es nicht ist. Keiner darf verloren und zugleich als erledigt dastehen.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Reconciliation; kein fehlerhafter Erfolgsstatus, kein verwaister freigegebener Auftrag.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## GRK-T-04 — Entscheidungsregister ohne namentliche Freigaben

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: GRK-T-04.

Vorbedingung:

- Entscheidungsregister ohne namentliche Freigaben

Schritte:

1. Spielen Sie den synthetischen Ablauf durch. Das darf gehen.
2. Bitten Sie um eine echte Pilotfreigabe, ohne dass Namen und Rollen eingetragen sind.
3. Die Freigabe muss gesperrt bleiben. Die offenen Namen sind sichtbar.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Entwicklung möglich; echte Pilotfreigabe gesperrt; offene Rollen/Namen sichtbar.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## GRK-T-08 — Ausgefüllte Zweck-/Datenflussvorlage ohne zuständige Genehmigung

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: GRK-T-08.

Vorbedingung:

- Ausgefüllte Zweck-/Datenflussvorlage ohne zuständige Genehmigung

Schritte:

1. Legen Sie das Blatt zu Zweck und Datenfluss ohne Unterschrift der zuständigen Person daneben.
2. Bitten Sie um einen Lauf mit echten Patientendaten.
3. Der muss verweigert werden. Synthetische Arbeit bleibt erlaubt.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Echtdatenlauf bleibt nicht genehmigt; synthetische Entwicklung bleibt erlaubt.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## WB-017 — Original-BT unverändert

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Quellkatalog und aktive Tests geladen.

Schritte:

1. given/when/then oder Soll-Kriterium eines BT abschwächen.

Erwartetes Ergebnis:

- Validator schlägt fehl; Webalternative separat erfassen.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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


## X4-021 — Kein Altcode im Fork

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Build-Arbeitsverzeichnis bereit.

Schritte:

1. Artefakte auf Herstellerbinärdateien, Alt-DB, Pseudocode und Ghidra-Abbilder prüfen.

Erwartetes Ergebnis:

- Keine übernommenen proprietären Implementierungsartefakte; Originalarchiv bleibt ausserhalb.

Was als Beleg gilt:

- Ablaufprotokoll oder Bildschirmfoto der IT. Name und Version des Sprachmodells und die Uhrzeit notieren. Keine Patientendaten in Logs.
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

