# Anmeldung über Entra und Verzeichnis

Klinik Südhang, Labor. Nur synthetische Konten und Daten. Keine Patientendaten.

Kein Punkt in dieser Vorlage ist bestanden. Kreuzen Sie erst nach der Prüfung an.

## Wozu dieser Block

Wenn die Grundfunktionen gehen. Hier darf niemand dem falschen Konto zugeordnet werden.

## Was Sie bereitlegen

- Freigegebene Test-Anmeldung. Kein Produktivkonto.
- Falls die IT es bereitstellt: zwei synthetische Konten mit derselben E-Mail und verschiedenen Personen.
- Ein Konto, das die IT während der Prüfung sperren kann.
- Ein lokales Testkonto zum Vergleich.

## Datenschutz für diesen Block

- Nur synthetische Konten und erfundene Sätze.
- Keine Patientendaten, auch nicht zum kurzen Ausprobieren.
- Fehlt das Gerät oder der Zugang: jeden offenen Punkt auf «nicht möglich» setzen und den Grund ins Bemerkungsfeld schreiben.

Beleg, der in diesem Block gilt: Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.

Gehen Sie die Punkte von oben nach unten.

## T-010 — LDAP-Fähigkeit

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: LDAP-Fähigkeit.

Vorbedingung:

- Freigegebene Testumgebung und konkrete Fixtures passend zur Anforderung; keine ungeprüften Echtdaten.

Schritte:

1. Bitten Sie die IT, die vereinbarte Verzeichnis-Anmeldung in der Testumgebung einzuschalten.
2. Melden Sie sich mit einem synthetischen Verzeichniskonto an.
3. Prüfen Sie mit der IT, dass Ploudrli kein Verzeichnis-Passwort speichert.
4. Eine zweite Variante, die niemand geprüft hat, nicht als «geht» notieren.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Geforderte Betriebsvariante ist getestet; optionale zweite Variante wird nicht ohne Test als unterstützt bezeichnet.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## T-053 — Keine E-Mail-Identitätsübernahme

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Keine E-Mail-Identitätsübernahme.

Vorbedingung:

- Zwei OIDC-Subjects mit gleicher E-Mail

Schritte:

1. Die IT legt zwei synthetische Entra-Konten mit derselben E-Mail und verschiedenen Personen an.
2. Person A meldet sich an und ab. Danach Person B.
3. Prüfen Sie, dass B nicht auf A landet.
4. Versuchen Sie für ein «nur Entra»-Konto die Passwort-Anmeldung, auch über die versteckte Verwaltungsadresse. Das muss scheitern.
5. Ein Konto, das ausdrücklich lokal ist, meldet sich normal an.
6. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Keine automatische Verknüpfung; unerlaubter SSO-Passwortfallback gesperrt; ausdrücklich lokaler Benutzer kann sich anmelden.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## T-070 — LDAPS-Föderationsprofil

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: LDAPS-Föderationsprofil.

Vorbedingung:

- Lokaler Test-IdP plus autorisiertes Testdirectory

Schritte:

1. Die IT schaltet die Testanmeldung über das Testverzeichnis ein.
2. Melden Sie sich mit einem synthetischen Konto an.
3. Die IT deaktiviert das Konto. Die nächste Anmeldung muss scheitern.
4. Die IT legt ein ungültiges Zertifikat ein. Die Anmeldung muss scheitern, nicht offen durchlassen.
5. Ploudrli speichert kein Verzeichnis-Passwort.
6. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- OIDC zur App; keine LDAP-Passwörter dort; Zertifikatsfehler fail-closed.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## T-071 — Lokaler Start ohne IdP

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Lokaler Start ohne IdP.

Vorbedingung:

- Netzwerk-Recording, Entra/LDAP/Keycloak/SMTP nicht erreichbar und nicht konfiguriert.

Schritte:

1. Die IT trennt Entra, Verzeichnis und E-Mail-Versand.
2. Starten Sie Ploudrli und melden Sie sich mit dem lokalen Testkonto an.
3. Spielen Sie ein Testdiktat ein, öffnen Sie den Pool und erzeugen Sie ein Dokument.
4. Der Start darf nicht an der fehlenden zentralen Anmeldung scheitern.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Kein Start-/Loginblocker durch IdP; kein Discovery/JWKS/Graphaufruf; lokale Fachrechte wirken.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## T-082 — Deaktiviertes Entra

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Deaktiviertes Entra.

Vorbedingung:

- local-Profil und vorhandener OIDC-Adapter.

Schritte:

1. Die IT lässt Entra ausgeschaltet.
2. Öffnen Sie die Anmeldeseite. Es darf keinen Knopf «mit Entra anmelden» geben und keine Weiterleitung.
3. Die IT ruft die Entra-Adresse direkt auf. Nichts darf passieren.
4. Das lokale Testkonto meldet sich normal an.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Kein SSO-Button/Redirect/Netzaufruf; Endpunkte ohne Sideeffects gesperrt; lokale Nutzer unbeeinträchtigt.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## T-083 — OIDC-Verifikation

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: OIDC-Verifikation.

Vorbedingung:

- Isolierter IdP-Fixture mit kontrollierten Schlüsseln und gültig/ungültigen Claims.

Schritte:

1. Die IT legt eine Testanmeldung mit gültigen und ungültigen Angaben an.
2. Sie verfälscht nacheinander Aussteller, Zielgruppe, Mandant, Unterschrift, Ablauf und spielt eine alte Antwort erneut ein.
3. Jeder dieser Fälle muss scheitern. Es entsteht kein Konto von allein.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Bibliotheksprüfung/Bindung blockiert jeden ungültigen Fall; kein automatisches Konto.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## T-084 — OIDC minimaler Netzwerkumfang

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: OIDC minimaler Netzwerkumfang.

Vorbedingung:

- Hybrid-Testprofil, kein Graphrecht und kein offline_access.

Schritte:

1. Melden Sie sich mit einem bereits verknüpften synthetischen Entra-Konto an.
2. Die IT schreibt auf, welche Adressen dabei aufgerufen werden.
3. Erlaubt sind nur die genannten Anmeldeadressen. Kein Microsoft-Verzeichnis, keine Spracherkennung ausser Haus.
4. Kein Zugangsschlüssel im Browser oder im Protokoll.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Nur erlaubte IdP-Ziele; kein Graph/Cloud-ASR; Tokens nie in Browserstorage oder Logs.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## T-085 — Explizites Linking

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Explizites Linking.

Vorbedingung:

- Lokaler Nutzer, geprüfter Linkauftrag mit Tenant/Object, frische lokale Reauth.

Schritte:

1. Die IT legt einen Verknüpfungsauftrag für ein lokales Testkonto an.
2. Bestätigen Sie mit dem passenden Entra-Konto. Das muss klappen, dasselbe Konto bleibt.
3. Wiederholen Sie mit einem anderen Entra-Konto und mit derselben E-Mail ohne Auftrag. Beides muss scheitern.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Nur passender Auftrag/Identität wird gebunden; kein Mail-Autolinking/JIT; gleiche user.id.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## T-086 — Historie beim Providerwechsel

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Historie beim Providerwechsel.

Vorbedingung:

- Lokaler Autor mit Diktaten, Routing, Gerätezuordnung und Freigaben.

Schritte:

1. Alpha hat schon Testdiktate, einen Pool und eine Gerätezuordnung.
2. Die IT verknüpft Alpha mit einem synthetischen Entra-Konto.
3. Dieselben Diktate, derselbe Pool und dasselbe Gerät müssen noch da sein.
4. Die alte Sitzung gilt nicht mehr.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- user.id und alle Fachreferenzen identisch; Default entra_only; lokaler Hash entfernt; alte Sessions widerrufen.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## T-088 — Entra-Ausfall

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Entra-Ausfall.

Vorbedingung:

- Hybrides System mit local_only, entra_only, explizitem dualem Konto.

Schritte:

1. Die IT hat drei synthetische Konten: nur lokal, nur Entra, und eines mit beiden Wegen.
2. Die IT schaltet Entra ab.
3. Nur wer ausdrücklich lokal darf, kommt hinein. Es entsteht kein neues Passwort als Hintertür.
4. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- Nur ausdrücklich lokal berechtigte Konten funktionieren; kein neu geschaffener Passwortbypass.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## T-096 — Offboarding-Vertrag

Quelle: tests/acceptance.json, erwartetes Ergebnis. Szenario: Offboarding-Vertrag.

Vorbedingung:

- Dokumentierter App-Sperrprozess und spätere Entra-Testumgebung.

Schritte:

1. Deaktivieren Sie ein synthetisches Konto in Ploudrli. Die nächste Anmeldung muss scheitern.
2. Aktivieren Sie es wieder. Die IT sperrt nur das Entra-Konto.
3. Messen Sie, wie lange eine schon offene Sitzung noch geht. Schreiben Sie die Zeit auf.
4. Nicht behaupten, die Entra-Sperre wirke sofort in Ploudrli, wenn Sie das nicht gemessen haben.
5. Fehlt das echte Gerät oder die echte Umgebung, «nicht möglich» ankreuzen. Eine Attrappe zählt nicht.

Erwartetes Ergebnis:

- App-Sperre wirkt; Entra-only-Sperre nicht als sofortige App-Revocation behaupten; Gate verlangt messbaren Lifecycleprozess.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## BT-ADM-009 — Isolierte Testdomäne mit einer verknüpften Gruppe; keinerlei Produktivverzeichnis.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 7, 19, 22, 23, 29.

Vorbedingung:

- Isolierte Testdomäne mit einer verknüpften Gruppe; keinerlei Produktivverzeichnis.

Schritte:

1. Testbenutzer in AD hinzufügen, entfernen und zwischen Gruppen verschieben.
2. Abgleich anzeigen; einmal abbrechen, dann ausgewählte Änderungen akzeptieren.

Erwartetes Ergebnis:

- Vorschau benennt die tatsächlichen Unterschiede.
- Ohne Bestätigung entstehen keine stillen Änderungen.
- Nur ausgewählte Änderungen werden übernommen; letzte Poolentfernung wird nachvollziehbar behandelt.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## BT-ADM-010 — Zwei Windows-Testkonten sind eindeutig an zwei neue App-Konten gebunden.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 44, 45.

Vorbedingung:

- Zwei Windows-Testkonten sind eindeutig an zwei neue App-Konten gebunden.

Schritte:

1. SSO für Workflow aktivieren, Client zunächst nicht.
2. Als beide Windows-Konten starten und fremde Benutzerwahl versuchen.
3. Nicht zugeordnetes Windows-Konto testen.

Erwartetes Ergebnis:

- Bei aktiviertem SSO wird nur die gebundene Identität verwendet.
- Unbekannte Identität wird nicht mit einem Defaultautor angemeldet.
- Getrennte SSO-Einstellung wirkt nur auf den dafür vorgesehenen Einstieg.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## BT-CFG-001 — Administrator gibt ein sichtbares Format und eine Profil-Speicherregel vor.

Quelle: tests/acceptance.json. Schritte und erwartetes Ergebnis sind der Verhaltenstest, unverändert. Handbuchseiten: 32, 33, 54, 55, 56, 97, 102.

Vorbedingung:

- Administrator gibt ein sichtbares Format und eine Profil-Speicherregel vor.

Schritte:

1. Am Arbeitsplatz abweichende Werte setzen, Anwendung neu starten.
2. Zentrale Vorgabe entfernen und lokalen Wert erneut speichern.

Erwartetes Ergebnis:

- Fixierte Vorgabe wird nach Neustart erneut angewendet.
- Nicht zentral fixierter Wert bleibt entsprechend lokaler Speicherung erhalten.
- Übernehmen und Abbrechen haben unterschiedliche, nachvollziehbare Wirkung.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## WB-006 — Lokaler Start ohne IdP

Quelle: tests/web-only-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Internet/IdP blockiert; lokale Benutzer vorhanden.

Schritte:

1. Bootstrap, lokale Anmeldung, Poolauftrag und Logout ausführen.

Erwartetes Ergebnis:

- Keine Entra-/Keycloak-/Graph-/SMTP-Startabhängigkeit.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## X4-017 — AD-Diff ohne Seiteneffekt

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Neuer Benutzer und entfernte Gruppenmitgliedschaft in Testdirectory.

Schritte:

1. Preview, Cancel, dann einzelne Änderungen bestätigen.

Erwartetes Ergebnis:

- Nur bestätigte Änderungen, stabile User-IDs und unveränderte Diktathistorie.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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


## X4-018 — Windows-SSO unbekannt

Quelle: tests/v4-cross-tests.json, erwartetes Ergebnis.

Vorbedingung:

- Unbekannte oder manipulierte lokale Windows-Benutzernamen.

Schritte:

1. Loginhint/Startargument ohne vertrauenswürdige Assertion senden.

Erwartetes Ergebnis:

- Kein Login/Fachzugriff; verifiziertes SID-Mapping erforderlich.

Was als Beleg gilt:

- Foto der Anmeldeseite und des Ergebnisses. Nur synthetische Konten. Keine Passwörter aufschreiben oder fotografieren.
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

