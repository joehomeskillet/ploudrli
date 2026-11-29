# Fortschritt V4

## SA-26 – Klinikverarbeitung und Aufbewahrung

Die Queue startet mit Leases und übernimmt verwaiste Aufträge. ASR bewahrt bereits angenommene Korrekturen. Titel und Zusammenfassung laufen über die lokale Modellkonfiguration in der Summary-Queue. Die Aufbewahrungsfrist beginnt mit der aktuellen klinischen Freigabe. Staging-Abnahme und Persona-Panel folgen nach Integration.

## P-243 – Bestätigtes Kopieren aus Live (PAR-LIVE-005)
Die freigegebene Fassung lässt sich als reiner Text oder mit Formatierung kopieren. Die gewählte Nachaktion setzt eine passende Kopierbestätigung voraus. Leeren blendet die lokale Ansicht aus, Schliessen kehrt zur Diktatauswahl zurück. Gespeicherte Originale bleiben erhalten. Staging und der Originaltest BT-LIVE-005 bleiben offen.
## FX-037474 – Hover und Fokus für Hinweise
Hover und Tastaturfokus verwenden wieder denselben Pausen-Handler. Der Browser berechnet das Layout vor dem Einblenden, damit Hinweise unter einem ruhenden Mauszeiger weiter ablaufen.

## SA-09 – Webhook-Auslöser im Aufnahme-Lebenszyklus stilllegen
Aufnahme, Bearbeitung, Löschung und Verarbeitung erzeugen keine Webhook-Aufträge mehr. Lokale Tests prüfen Cursor, Löschmarkierungen, Queue-Abschluss und In-App-Meldungen. Chromium bestätigt mit synthetischen Daten die Statusaktualisierung in der Aufnahmeliste und die Navigation aus In-App-Meldungen. Die Staging-Prüfung steht aus.

## SA-14 – Automatischen Dateiexport stilllegen
Der ASR-Abschluss schreibt auch mit alter Exportkonfiguration keine unversionierte Datei. Chromium hat einen synthetischen Bericht freigegeben und als TXT, DOCX, RTF und ODT heruntergeladen. Die lokalen API-Tests prüfen zusätzlich Originalaudio, Revisionsbindung und Zielberechtigungen. Staging-Prüfung und Referenzabnahme stehen aus.
## FX-116b0b – Pausenhinweis auf schmalen Bildschirmen
Ein Hinweis, der unter einem ruhenden Mauszeiger erscheint, läuft automatisch ab. Gezieltes Hover und Tastaturfokus halten den Hinweis offen.
## SA-20 – Konto und Anmeldung
Ploudrli verwendet durchgehend die Klinikansichten für Konto und Anmeldung. Im Konto bleiben Anzeige, Sprache, Schlagwörter, Ordner und Vorlagen erreichbar. Auf Geräten mit reiner Aufnahme führt der Kontohinweis zurück zur Aufnahme. Die Staging-Abnahme steht aus.

## LY-08 – Audiodatei am Desktop bestätigen
Die Aufnahmeansicht zeigt vor der Übertragung den Dateinamen und das aufgelöste Standardziel. Abbrechen leert die Dateiauswahl. Bestätigen speichert die Aufnahme. Das Einreichen eines Berichts bleibt ein eigener Schritt. Die Prüfung auf der integrierten Staging-Version steht aus.
## P-238 – Bewusste Ausgabe aus Live (PAR-LIVE-002 / PAR-EXP-007)
Aus Live kann die freigegebene Textfassung ausdrücklich kopiert oder als Datei heruntergeladen werden. Arbeitsstand, interne Übergabe und Freigabe bleiben getrennt. Der Empfang in einer anderen Anwendung bleibt unbekannt; WG-LIVE-002 und WG-EXP-007 bleiben offen. Native Abnahme und Staging bleiben ausstehend.
## LY-16 – Von Aufnahmen zum Eintrag in der Arbeitsliste
Die Aufnahmekarte kann den berechtigten Arbeitslisteneintrag per Tastatur öffnen und fokussieren. Die Arbeitsliste prüft den aktuellen Zugriff erneut. Beim Wechsel zur normalen Liste bleiben Filter, Suche, Seite und Mehrfachauswahl erhalten. Staging und Persona-Panel folgen nach Integration.
## SA-09 – Webhook-Auslöser im Aufnahme-Lebenszyklus stilllegen
Aufnahme, Bearbeitung, Löschung und Verarbeitung erzeugen keine Webhook-Aufträge mehr. Lokale Tests prüfen Cursor, Löschmarkierungen, Queue-Abschluss und In-App-Meldungen. Chromium bestätigt mit synthetischen Daten die Statusaktualisierung in der Aufnahmeliste und die Navigation aus In-App-Meldungen. Die Staging-Prüfung steht aus.

## SA-14 – Automatischen Dateiexport stilllegen
Der ASR-Abschluss schreibt auch mit alter Exportkonfiguration keine unversionierte Datei. Chromium hat einen synthetischen Bericht freigegeben und als TXT, DOCX, RTF und ODT heruntergeladen. Die lokalen API-Tests prüfen zusätzlich Originalaudio, Revisionsbindung und Zielberechtigungen. Staging-Prüfung und Referenzabnahme stehen aus.

## P-159 – Recovery-API für PAR-LIVE-003
Die Klinik-API liefert bestätigte Phrasen seitenweise mit separatem Cursor, gebundenem Text und autorisiertem WAV-Abruf. Beendete Sitzungen sind lesbar, ohne ihren Sprecherlock zu reaktivieren. Synthetische HTTP-/DB-Tests decken 121 Phrasen und Wiedergabe per Range-Request ab. UI-Anschluss, Staging und der unveränderte BT-LIVE-003 stehen noch aus.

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
Zeitbasierter Rücksprung im Schreibplatz (Standard 2 s, 0 s ohne Rücksprung) lokal in Chromium mit synthetischem Audio geprüft: Tipp-Pause, Weiterlaufmodus, manuelle Pause/Neustart und Tastaturemulation der Pedalsteuerung. Referenzvergleich, Wortzahl-Rücksprung und physisches Pedal bleiben `not_run`.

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

Auf «Neue Aufnahme» startet die gewählte Vorlage direkt das Mikrofon. Der Bericht verwendet den bestehenden Versandweg. Sitzung, Patientengespräch und persönliche Notizen werden nach bestätigtem Upload als gespeichert angezeigt. Die vier Vorlagen stehen auch beim Datei-Upload zur Auswahl. Vitest prüft die Typwahl, die Zuordnung der Uploads und den ausbleibenden Versand der drei privaten Typen. Die Abnahme nach Integration der serverseitigen Privatregeln aus RT-02 steht aus.

## LY-11 – Aufnahmen in der Arbeitsliste finden
Die Aufnahmen-API meldet die Zugehörigkeit zur Standard-Arbeitsliste für den angemeldeten Nutzer. Die vorhandene Arbeitslisten-API kann ein Diktat per UUID im aktuellen Rollen- und Fallkontext laden. Synthetische HTTP-Tests decken eigene, zugewiesene, private, archivierte und nicht zugängliche Diktate sowie Treffer auf späteren Seiten ab. Staging und der Referenzvergleich für BT-WF-001 stehen aus.

## LY-11 – Aufnahmen in der Arbeitsliste finden
Die Aufnahmen-API meldet die Zugehörigkeit zur Standard-Arbeitsliste für den angemeldeten Nutzer. Die vorhandene Arbeitslisten-API kann ein Diktat per UUID im aktuellen Rollen- und Fallkontext laden. Synthetische HTTP-Tests decken eigene, zugewiesene, private, archivierte und nicht zugängliche Diktate sowie Treffer auf späteren Seiten ab. Staging und der Referenzvergleich für BT-WF-001 stehen aus.
## FX-60267d – Theme-Standardwerte auf Fehlerseiten
Fehlerseiten stellen die gemeinsamen Theme-Standardwerte als Metadaten bereit und bleiben ohne JavaScript funktionsfähig. Die minimale Fehlerseite benötigt weiterhin keine App-Kontextprozessoren. Keine Änderung am Paritätsstatus.
## SA-07 – SMTP-Versand entfernt
Ploudrli verarbeitet keine SMTP-Einstellungen mehr. Die lokale Anmeldung, die Cookie-Warnung, absolute Dokumentlinks und In-App-Hinweise wurden mit synthetischen Daten geprüft. Der Staging-Durchlauf folgt nach der Integration.
## RT-03 – Aufnahmevorlagen vor dem Start

Auf «Neue Aufnahme» startet die gewählte Vorlage direkt das Mikrofon. Der Bericht verwendet den bestehenden Versandweg. Sitzung, Patientengespräch und persönliche Notizen werden nach bestätigtem Upload als gespeichert angezeigt. Die vier Vorlagen stehen auch beim Datei-Upload zur Auswahl. Vitest prüft die Typwahl, die Zuordnung der Uploads und den ausbleibenden Versand der drei privaten Typen. Die Abnahme nach Integration der serverseitigen Privatregeln aus RT-02 steht aus.

## FX-4dbff8 – Wortvorschläge vor der Live-Übergabe
«Zurück zum Live-Diktat» zeigt nach bestätigter Freigabe der Korrektursperre offene Wortvorschläge. Andere Navigationsziele stellen die Vorschläge zurück. Die synthetische Chromium-Regression bestätigt die Übergabe der korrigierten Textrevision und die Audiowiedergabe im Schreibdienst.
## LY-10 – Arbeitsliste und Schreibplatz
Ein Klick auf eine Diktatzeile oder die Tastaturaktivierung ihres Titels öffnet am Computer den vorhandenen Schreibplatz. Vorschau und Mehrfachauswahl haben eigene Bedienelemente. Schutzcode und Rechte für das Anhören oder Übernehmen einer laufenden Bearbeitung werden weiterhin geprüft. Staging-Abnahme ausstehend.

## LY-15 – Rückkehr zur Arbeitsliste oder zu Aufnahmen

Nach dem Verlassen des Schreibplatzes stellt der Desktop Filter, Suche, Seitenstand, Scrollposition und den Auslöser wieder her. Ist die Zeile nicht mehr sichtbar, erhält die Listenüberschrift den Fokus. Die Fallbindung der Arbeitsliste und der Aufnahmemodus auf Mobilgeräten bleiben unverändert. Staging-Abnahme ausstehend.
## SA-07 – SMTP-Versand entfernt
Ploudrli verarbeitet keine SMTP-Einstellungen mehr. Die lokale Anmeldung, die Cookie-Warnung, absolute Dokumentlinks und In-App-Hinweise wurden mit synthetischen Daten geprüft. Der Staging-Durchlauf folgt nach der Integration.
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

## FX-4c70e5 – Synthetische ASR-HTTP-Tests
Die gemeinsame Loopback-Fixture setzt ihren eigenen Testschlüssel. Beide Fälle prüfen nach dem Zurücksetzen der Transkriptionsumgebung die Übereinstimmung von HTTP-Aufrufen, Job und Sprachprofil-API für GPU-Erfolg und CPU-Ausweichlösung.
## FX-f7da61 – Browserregression bei der Live-Übergabe
Die Test-Fixture legt die Autorenpool-Mitgliedschaft nur einmal an. Die Chromium-Tests zum leeren Live-Entwurf und zur Übergabe mit korrigiertem Text und Audio bestehen mit synthetischen Daten und unveränderten Assertions.

## RX-152 – Aufnahmeansicht nach Ploudrli 1.5.2

Bericht ist in der Aufnahmeansicht vorausgewählt. Vier Radiofelder mit Piktogrammen wählen den Aufnahmezweck. Die Aufnahme beginnt mit einer ausdrücklichen Startaktion. Die Mikrofonwahl und die weiteren Einstellungen stehen am Desktop neben dem Aufnahmebereich und auf dem Handy darunter. Die Prüfprotokolle stehen im Arbeitspaketbericht.
## LY-10 – Arbeitsliste und Schreibplatz
Ein Klick auf eine Diktatzeile oder die Tastaturaktivierung ihres Titels öffnet am Computer den vorhandenen Schreibplatz. Vorschau und Mehrfachauswahl haben eigene Bedienelemente. Schutzcode und Rechte für das Anhören oder Übernehmen einer laufenden Bearbeitung werden weiterhin geprüft. Staging-Abnahme ausstehend.

## LY-15 – Rückkehr zur Arbeitsliste oder zu Aufnahmen

Nach dem Verlassen des Schreibplatzes stellt der Desktop Filter, Suche, Seitenstand, Scrollposition und den Auslöser wieder her. Ist die Zeile nicht mehr sichtbar, erhält die Listenüberschrift den Fokus. Die Fallbindung der Arbeitsliste und der Aufnahmemodus auf Mobilgeräten bleiben unverändert. Staging-Abnahme ausstehend.
## SA-16 – Lokale Anmeldung
Ploudrli verwendet die lokale Anmeldeseite mit Klinik-Kontorichtlinien. Der Passwortwechsel bestätigt die Änderung und beendet die anderen Sitzungen des Kontos. Die vorbereiteten Anbieter-Routen sind in der Standardanwendung nicht registriert. Die Prüfung mit einem echten Anbieter und der Staging-Durchlauf stehen aus.

## SA-23 – Audio und Aufbewahrung
Neue Aufnahmen speichern Audio statt Video. Der Detailplayer spielt synthetische ältere MP4- und WebM-Aufnahmen über die Audioableitung ab; die Originaldateien bleiben unverändert. Die generischen Löschrouten entfallen. Klinikarchiv und privater Papierkorb wurden lokal mit synthetischen Daten geprüft. Staging-Abnahme ausstehend.

## SA-31 – Klinik-Intake und Workflow
Klinik-Intake, Fallbindung, Offline-Freigaben und Workflow-Dienste gelten unabhängig vom alten Modusschalter. Synthetische Tests prüfen Originale, Berechtigungen, Übergabe und Archiv. Staging-Abnahme ausstehend.

## SA-41 – Klinik-Routen für Arbeitsliste und Workflow

Elf HTTP-Adapter wenden die Klinikregeln unabhängig vom Modusschalter an. Die lokalen Tests prüfen Anmeldung, Objekt- und Feldrechte, Versionsbindung und Eingabevalidierung. Chromium hat mit synthetischen Konten die Arbeitslisten von Autor, Schreibkraft und Teamleitung sowie die Ablehnung fremder Pool-Diktate geprüft. Das flagfreie App-Startup und die Staging-Abnahme folgen separat.
