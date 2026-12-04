# Konten, Pools und Rechte im Labor

Klinik Südhang, Labor. Nur synthetische Konten und Daten. Keine Patientendaten.

Kein Punkt in dieser Vorlage ist bestanden. Kreuzen Sie erst nach der Prüfung an.

## Wozu dieser Block

Sobald die Testumgebung läuft. Falsche Rechte verfälschen alle späteren Prüfungen.

## Was Sie bereitlegen

- Synthetische Konten: Alpha, Beta, Gamma, Schreib1, Schreib2 und ein Admin-Konto.
- Browser am Labor-PC.
- Keine echten Mitarbeitenden-Konten.

## Datenschutz für diesen Block

- Nur synthetische Konten und erfundene Sätze.
- Keine Patientendaten, auch nicht zum kurzen Ausprobieren.
- Fehlt das Gerät oder der Zugang: jeden offenen Punkt auf «nicht möglich» setzen und den Grund ins Bemerkungsfeld schreiben.

Beleg, der in diesem Block gilt: Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.

Gehen Sie die Punkte von oben nach unten.

## BT-ADM-001 — Leere Laborkonfiguration; Administrator angemeldet.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 4, 5, 6, 7, 18, 19, 20.

Vorbedingung:

- Leere Laborkonfiguration; Administrator angemeldet.

Schritte:

1. Zwei Autoren und zwei Schreibkräfte über die Oberfläche anlegen.
2. Eine Anmerkung ändern; Dialog einmal abbrechen und einmal bestätigen.
3. Neu starten und einen nur für diesen Fall angelegten Benutzer entfernen.

Erwartetes Ergebnis:

- Bestätigte Einträge sind wieder vorhanden; abgebrochene Änderung nicht.
- Autoren und Schreibkräfte erscheinen in den passenden Auswahllisten.
- Ein ungültiger oder entfernter Nutzer führt nicht zur stillen Anmeldung als anderer Nutzer.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## BT-ADM-002 — Autoren Alpha und Beta sowie Autorenpools A und B vorhanden.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 9, 16, 17.

Vorbedingung:

- Autoren Alpha und Beta sowie Autorenpools A und B vorhanden.

Schritte:

1. Alpha beiden Pools, Beta nur A zuordnen.
2. In A eine Testphrase hinterlegen; jeweils mit Pool A und B starten.
3. Alpha aus A entfernen und neu starten.

Erwartetes Ergebnis:

- Mitgliedschaften und Poolauswahl entsprechen der Konfiguration.
- Ressource aus A wird nicht allein wegen Namensgleichheit in B freigegeben.
- Entfernte Mitgliedschaft ist beim nächsten Laden berücksichtigt.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## BT-ADM-003 — Autorenpool A und Schreibkräfte Schreib1 und Schreib2 angelegt.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 21, 22.

Vorbedingung:

- Autorenpool A und Schreibkräfte Schreib1 und Schreib2 angelegt.

Schritte:

1. Schreibpool Pool-Nord anlegen und beide Schreibkräfte aufnehmen.
2. Eine Schreibkraft entfernen; Autor und Autorenpool unverändert lassen.

Erwartetes Ergebnis:

- Schreibpool-Mitgliedschaft beeinflusst die Empfängerauswahl.
- Autorenpool-Mitgliedschaften werden nicht verändert.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## BT-ADM-004 — Alpha und Beta in Autorenpool A, Gamma in B; je ein frisches Testdiktat.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 38.

Vorbedingung:

- Alpha und Beta in Autorenpool A, Gamma in B; je ein frisches Testdiktat.

Schritte:

1. Schreib1 nur A mit Ausnahme Beta berechtigen.
2. Liste, Suche und direktes Öffnen aller drei Diktate versuchen.
3. Auf Autorenberechtigung Alpha umstellen.

Erwartetes Ergebnis:

- Nur Alpha ist für Schreib1 zugänglich.
- Liste, Suche und Öffnen setzen dieselbe Regel durch.
- Zugriff auf Gamma wird nicht aus einer Schreibpoolmitgliedschaft abgeleitet.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## BT-ADM-005 — Schreib1 darf lesen und schreiben; Testdiktat besitzt bereits eine Priorität.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 34, 35, 36, 37, 38.

Vorbedingung:

- Schreib1 darf lesen und schreiben; Testdiktat besitzt bereits eine Priorität.

Schritte:

1. Jede zusätzliche Aktion einzeln verweigern und anschliessend einzeln erlauben.
2. Aktionen per Menü und Tastenkürzel auslösen.

Erwartetes Ergebnis:

- Verweigerte Aktion verändert weder Diktat noch Exportdateien.
- Nur das jeweils gesetzte Recht wird wirksam.
- Eine ausgeblendete Schaltfläche ist nicht der einzige Zugriffsschutz.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## BT-ADM-006 — Alpha, Beta und Gamma besitzen Diktate; zwei Autorenpools und ein Schreibpool vorhanden.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 35, 36.

Vorbedingung:

- Alpha, Beta und Gamma besitzen Diktate; zwei Autorenpools und ein Schreibpool vorhanden.

Schritte:

1. Sichtbereich nacheinander auf eigen, Pool und alle setzen.
2. Recht zur Empfängerwahl deaktivieren und danach auf nur Schreibpools begrenzen.

Erwartetes Ergebnis:

- Sichtbare Diktate folgen dem jeweiligen Bereich.
- Ohne Wahlrecht bleibt die Voreinstellung massgeblich.
- Bei Nur-Pools werden einzelne Schreibkräfte nicht als auswählbare Alternative angeboten.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## BT-ADM-007 — Alpha hat zwei berechtigte Schreibkräfte.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 5, 18, 28.

Vorbedingung:

- Alpha hat zwei berechtigte Schreibkräfte.

Schritte:

1. Je ein Diktat mit Default alle, Person Schreib1 und Pool-Nord versenden.
2. In einer zweiten frischen Konfiguration ohne Schreibkräfte ein Diktat versenden und als Autor korrigieren.

Erwartetes Ergebnis:

- Zuweisung stimmt in jedem Fall mit dem gewählten Default überein.
- Die Konfiguration ohne Schreibkräfte bleibt nutzbar.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## BT-ADM-008 — Ein Statistiknutzer, ein Administrator und ein gewöhnlicher Autor existieren.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 5, 72, 184.

Vorbedingung:

- Ein Statistiknutzer, ein Administrator und ein gewöhnlicher Autor existieren.

Schritte:

1. Mit jedem Konto Administration und Statistik öffnen.
2. Mit Statistiknutzer einen vorhandenen Bericht ansehen und eine Konfiguration zu ändern versuchen.

Erwartetes Ergebnis:

- Nur berechtigte Konten erhalten die jeweilige Funktion.
- Statistikberechtigung gewährt nicht automatisch administrative Änderungen.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## BT-ADM-011 — Zwei neue Benutzer und ein ungesicherter synthetischer Entwurf.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 76, 77, 79, 119, 120.

Vorbedingung:

- Zwei neue Benutzer und ein ungesicherter synthetischer Entwurf.

Schritte:

1. Benutzerwahl öffnen, Beta starten und neu starten.
2. Über Verknüpfung Alpha starten; laufenden Wechsel mit Änderungen abbrechen und bestätigen.

Erwartetes Ergebnis:

- Letzte Auswahl wird angeboten, ohne Rechte zu erweitern.
- Abgebrochener Wechsel erhält den alten Kontext.
- Bestätigter Wechsel vermischt keine Entwürfe, Wörter oder Audiozuordnungen.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## BT-CFG-003 — Kategorieset Testbereich mit Werten Rot/Blau und Pflichtmarkierung.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 57, 58.

Vorbedingung:

- Kategorieset Testbereich mit Werten Rot/Blau und Pflichtmarkierung.

Schritte:

1. Neues Diktat ohne Auswahl zu versenden versuchen.
2. Kategorie wählen, versenden und Listeneintrag prüfen.
3. Pflicht abschalten und leere Eingabe testen.

Erwartetes Ergebnis:

- Pflichtkategorie wird vor Versand eingefordert.
- Gewählter Wert wird im Workflow nachvollziehbar gespeichert.
- Ohne Pflicht ist der bewusst leere Wert zulässig.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## BT-CFG-004 — Testtext enthält Projekt-ID 4711, Titel und einen ausdrücklich synthetischen Termin.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 47, 48, 49, 50, 51, 52.

Vorbedingung:

- Testtext enthält Projekt-ID 4711, Titel und einen ausdrücklich synthetischen Termin.

Schritte:

1. Regel mit benannten Testfällen anlegen, Vorschau prüfen.
2. Maximale Textmenge ändern; Treffer hinter der Grenze platzieren.
3. Ungültige RegEx und Text ohne Treffer testen.

Erwartetes Ergebnis:

- Vorschau und spätere Zuweisung stimmen überein.
- Textgrenze wird eingehalten.
- Ungültige Regel wird erkennbar abgelehnt; kein stilles Überschreiben mit Leerwerten.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## T-011 — Objektberechtigungen

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Objektberechtigungen.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Melden Sie sich als Autor Alpha an und öffnen Sie die Auftragsliste, die Suche und einen Export.
2. Melden Sie sich ab und als Schreib1 an.
3. Versuchen Sie, ein Diktat von Gamma zu öffnen, abzuspielen und zu exportieren.
4. Fremde Inhalte müssen gesperrt sein.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Direkte Objekt-, Audio-, Such-, Export- und Versionenzugriffe auf fremde Daten sind blockiert.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## T-012 — Routing

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Routing.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Notieren Sie den Standardpool von Alpha und eine erlaubte Ausnahme.
2. Ändern Sie die Regel und prüfen Sie, dass alte Aufträge nicht von allein woanders landen.
3. Leiten Sie einen Auftrag sichtbar um und prüfen Sie den Eintrag im Protokoll.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Regeländerungen routen bestehende Aufträge nicht unbemerkt um; Umverteilung wird protokolliert.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## T-072 — Lokale Nutzer und Pools

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Lokale Nutzer und Pools.

Vorbedingung:

- Identitäts-/Rollenadmin, zwei Autoren, zwei Staffpools.

Schritte:

1. Legen Sie als Verwaltung zwei Autoren und zwei Schreibpools an.
2. Setzen Sie einen Standardpool.
3. Melden Sie sich als Alpha an und versuchen Sie, ein Diktat von Beta zu öffnen.
4. Das muss scheitern, auch wenn beide im selben Standardpool sind.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Erlaubte Verwaltungsaktionen auditiert; Autor sieht trotz Standardpool keine fremden Diktate.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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


## T-092 — Administrative Rechte getrennt

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Administrative Rechte getrennt.

Vorbedingung:

- Benutzeradmin ohne klinische Staffrolle.

Schritte:

1. Melden Sie sich als Verwaltungskonto ohne Schreibrecht an.
2. Legen Sie ein Testkonto an und ändern Sie es.
3. Versuchen Sie, Audio einer anderen Person zu öffnen und sich selbst Schreibrecht zu geben.
4. Beides muss scheitern. Die Änderung am Konto steht im Protokoll.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Nur erlaubte Verwaltung; keine implizite Einsicht oder Selbsteskalation; Änderungen protokolliert.

Was als Beleg gilt:

- Foto vor und nach der Aktion. Die Namen Alpha, Beta, Gamma, Schreib1 oder Schreib2 müssen lesbar sein.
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

