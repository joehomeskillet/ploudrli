# Abnahme – alle Admin-Seiten und verbindliche Blueprints

**Version:** 1.0 · **Stand:** 4. Dezember 2026  
**Status:** Aufgaben und Abnahmekriterien. Die unten beschriebenen Produkttests wurden in diesem Entwurfspaket nicht ausgeführt. Tatsächliche Paketprüfungen stehen separat in `PRUEFPROTOKOLL_ADMIN.md`.

## 1. Was ein bestandenes Ergebnis bedeutet

Ein schöner Screenshot genügt nicht. Die Abnahme trennt:

1. richtige fachliche Zuordnung und vollständiges Inventar;
2. korrekt gerenderte Oberfläche;
3. funktionierende Interaktion und Wiederaufnahme;
4. reale Speicherung, Rechte und vorhandene API-Verträge.

Ein HTML-Mockup kann den Entwurf zeigen und lokale Bedienung simulieren. Es beweist keine der serverseitigen Eigenschaften. Alle Beispiele und Testkonten sind synthetisch.

## 2. Prüfperspektiven

Die folgenden Perspektiven sind synthetische Rollen für eine strukturierte Beurteilung, keine Behauptungen über konkrete Mitarbeitende.

| Perspektive | Aufgabe | Was sie beurteilt |
|---|---|---|
| IT Service Manager / Support | Störung zuordnen, erlaubten Zustand feststellen, richtige Stelle finden | klare Navigation, verständliche Fehlertypen, Datenstand, sichere Diagnose |
| Applikationsverantwortung | Modelle, Vorlagen und fachliche Vorgaben ändern | Geltungsbereich, Speichergrenze, Version, Rückkehr nach Unterbruch |
| Sekretariatsleitung mit begrenzten Rechten | berechtigte Zuordnungen und Ressourcen verwalten | keine unnötigen Systemziele, gleichartige Listen, erkennbare Berechtigung |
| Qualität / Fachverantwortung | Aufnahmeart-Vorlage und Abnahmeablauf prüfen | Dokument/Zusammenfassung getrennt sichtbar, kein unbeabsichtigter globaler Effekt |
| Neue administrative Stellvertretung | Aufgabe ohne Kenntnis historischer Menünamen wiederfinden | Begriffe, Suchsynonyme, stabiles Seitenmuster |
| Tastaturnutzende Person | alle Aufgaben ohne Maus durchlaufen | Reihenfolge, Fokus, Dialogrückkehr, keine versteckten Pflichtaktionen |

Das vorhandene Persona-Panel des Repositories bleibt nach dessen Regeln zusätzlich auszuführen. Diese Tabelle ersetzt kein tatsächlich ausgeführtes Panel.

## 3. Ein konkreter Prüffall pro Hauptseite

| ID | Seite | Aufgabe mit synthetischen Daten | Erwartetes Ergebnis |
|---|---|---|---|
| A01 | Benutzer | Konto suchen, Anlage öffnen, abbrechen, Fachrechte ansehen | Liste und Anlage klar getrennt; Berechtigungen nicht mit Diktatzugriff verwechseln |
| A02 | Sekretariate | Demo-Sekretariat öffnen und vorhandene Mitgliedschafts-/Zuordnungswege finden | gemeinsame Liste; Schreibpool bleibt von Autorenressourcenpool getrennt |
| A03 | Diktierende | Demo-Diktierende und zugehörigen Autorenpool prüfen | vorhandene Profile und Mitgliedschaften erreichbar, Scope sichtbar |
| A04 | Verzeichnisabgleich | Zustand nicht aktiviert und anschliessend Abruffehler beurteilen | verschiedene Meldung; vorhandener lokaler Kontenweg; kein erfundener Setupdialog |
| A05 | Kategorien | Kategoriegruppe anlegen und darin Kategorien bearbeiten | gemeinsame Speicherung der Gruppe inklusive Pflichtstatus, Zielfeld und Geltungsbereich; Kategorie hinzufügen bleibt Teil des Entwurfs |
| A06 | Regeln | Demo-Diktat und Beispieltext wählen, Vorschau erstellen, Text ändern | Metadatenvorschlag noch nicht übernommen; alter Vorschlag danach ungültig |
| A07 | Spalten | Metadatenfeld und Anzeigekonfiguration prüfen | Felddefinition und Darstellung bleiben erkennbar, keine implizite Datenlöschung |
| A08 | Abnahme je Diktat | Testdiktat laden, Verantwortliche/Ausnahmen prüfen | Scope genau dieses Diktat, vorhandener Versionsschutz und Entscheidungen erhalten |
| A09 | Wortschatz | Demo-Wortliste wählen, suchen, Wort hinzufügen | Erstellaktion am Header; gespeicherter Demo-/Serverstand korrekt gekennzeichnet |
| A10 | Befehle und Vorlagen | Befehl und Ressourcen-Vorlage finden; Bausteinstatus prüfen | drei Ressourcenarten klar, Diktatvorlagen nicht verschmolzen, Anschlusslücke ehrlich |
| A11 | Diktatvorlagen | Dokument ändern, Zusammenfassung ändern, Briefkopf wählen, speichern | ein gemeinsamer Aufnahmeart-Entwurf/eine neue Version; globaler Prompt unabhängig |
| A12 | Sprachprofile | Profil und vorhandene Trainingsplanung prüfen | Profile/Training nicht als Modellwahl umetikettiert; echte Verfügbarkeit korrekt |
| A13 | Verarbeitung | Jobfehler öffnen und erlaubten Wiederholungsweg prüfen | Fehlerdaten vorhanden; Wiederholung nur mit bestehendem Recht und klarer Wirkung |
| A14 | Systemeinstellungen | einen vorhandenen Systemwert im Einzeleditor ändern und Modellkatalog prüfen | genau ein Schlüssel pro Save; Typ/Umgebungsvorgabe erkennbar; Katalog bleibt lesend |
| A15 | Modellwahl | CPU-/GPU-/Textmodell ändern; 409 auslösen | Entwurf bleibt erhalten, kein stilles Überschreiben; gespeichert ist nicht gleich aktiv |
| A16 | Vorgaben | zentrale Presets und zentrale Arbeitsplatzsperren unterscheiden | tatsächlicher Admin-Scope; keine persönliche Empfänger- oder Arbeitsplatzbearbeitung behaupten |
| A17 | Import | vorhandene Importquelle und Importzustand prüfen | Importgrenzen/Webgrenzen verständlich; kein Aufnahme-/Officeclient erfunden |
| A18 | Andere Dienste | vorhandene OpenCloud-/Identitätsdienst-Kontexte prüfen | Dienststatus, Konfiguration und effektive Verbindung getrennt; keine Secrets in Beispielen |
| A19 | Systemstatistik | Zustand ohne Erhebung sowie «Stimmprofile prüfen» und «Referenz neu setzen» prüfen | unbekannt ist nicht 0; Prüfen und irreversible Referenzänderung getrennt; Bestätigung nennt konkrete Auswirkung |
| A20 | Diktatverlauf | Verlauf öffnen und Erhebungseinstellung je Art ändern | Lesepfad und Speichergrenze pro Erfassungsart bleiben getrennt erhalten |
| A21 | Systemprotokoll | Konto-Filter aus Benutzeransicht öffnen; Detail ansehen; Hinweis schliessen | Queryparameter bleibt erhalten; Protokolldaten lesend, Hinweispräferenz separat installationsweit gespeichert; keine neuen Diktatrechte |

Das Mockup stellt alle 21 Hauptseiten konkret dar; es bildet exemplarische Inhalte und lokale Interaktionen ab. Vollständige Backend-Verarbeitung jedes Unterdialogs wird nicht behauptet. Das zusätzliche `ADMIN_PAGE_CONTENT.json` beschreibt die quellenbasiert erhobenen Unteransichten und vorhandenen Aktionen.

## 4. Sechs zentrale Vergleichsaufgaben für den Polish-Lauf

### P1 – Wortschatz als Listenstandard

1. Wortschatz öffnen und Hauptaktion finden, ohne die Filter zu lesen.
2. Eine bestimmte synthetische Wortliste wählen; den Geltungsbereich benennen.
3. Nach einem nicht vorhandenen Wort suchen und die Filter zurücksetzen.
4. Ein leeres und ein doppeltes Wort eingeben; verständliche Rückmeldung prüfen.
5. Wort hinzufügen beziehungsweise ändern; die Demo darf nur eine flüchtige Speicherung bestätigen.
6. Leere Liste, Ladefehler und Nur-lesen-Zustand vergleichen.

**Abnahme:** Kein Zustand wird als falscher leerer Bestand verkauft; «Wort hinzufügen» bleibt dieselbe klar erkennbare Handlung.

### P2 – Modellwahl als Formularstandard

1. Aus «System & Verarbeitung» direkt zur Modellwahl wechseln.
2. Prozessor-, Grafikkarten- und Textmodell sowie wirksame Werte unterscheiden.
3. Ändern und eine andere Seite wählen; weiterbearbeiten beziehungsweise verwerfen.
4. Konflikt simulieren beziehungsweise im echten Test injizieren.
5. Geänderte lokale Werte vor bewusstem Neuladen vergleichen.

**Abnahme:** Keine fremde Version überschrieben, kein angeblich aktives Modell allein durch Auswahl. Der echte Rollen-/API-Test für Teamleitung bleibt obligatorisch.

### P3 – Diktatvorlagen als Editorstandard

1. Aufnahmeart Bericht wählen; Dokument bearbeiten.
2. Zur Zusammenfassung wechseln und diese bearbeiten; zurück zum Dokument.
3. Nachweisen, dass beide lokalen Entwürfe erhalten bleiben; Briefkopf berücksichtigen.
4. Als neue Version speichern.
5. Globale Anweisung separat öffnen; Wirkung auf alle betreffenden Zusammenfassungen verstehen.
6. Leere Zusammenfassung/Anweisung und die 8000-Zeichen-Grenze prüfen.
7. Kontextwechsel mit ungespeicherten Änderungen sowie Konflikt prüfen.

**Abnahme:** Eine Aufnahmeart-Version enthält die zusammengehörigen Inhalte; globaler Prompt eigener Save; vorhandene Dokumentvalidierung bleibt erhalten. Kein Erfolg für nach bestehendem Vertrag ungültigen Inhalt.

### P4 – Verzeichnis als Statusstandard

1. «Nicht aktiviert» lesen und den nächsten verfügbaren Weg finden.
2. Abruffehler und unbekannten Zustand unterscheiden.
3. Browsergrenze für lokale Windows-Konten verstehen.

**Abnahme:** Kompakte, handlungsbezogene Erklärung ohne erfundene Aktivierung. Ein UI-Badge beweist keine Verbindung.

### P5 – Regeln als Teststandard

1. Zwischen «Regeln» und «Testen» wechseln.
2. Ohne Diktatkontext/Beispieltext keine gültige Vorschau erhalten.
3. Mit synthetischem Diktat und Text «Notiz: DEMO» einen Vorschlag für Anmerkungen (`notes`) erzeugen; leere Ersetzung beziehungsweise Python-Gruppenreferenz `\1` berücksichtigen.
4. Vor Übernahme benennen, welche Metadaten betroffen sind.
5. Text ändern; der bisherige Vorschlag darf nicht mehr übernommen werden.
6. Erneut testen und ausdrücklich übernehmen.

**Abnahme:** Demoänderung bleibt flüchtig; der echte Test prüft Snapshot, Regelversion und Input-Digest. Ein Test wird nicht automatisch zur Mutation.

### P6 – Systemprotokoll als Monitorstandard

1. Filtern, Detail öffnen und zur gleichen Liste zurückkehren.
2. Neuen Abruf, leeren Zeitraum und Abruffehler vergleichen.
3. Den letzten bekannten Zeitpunkt beziehungsweise unbekannten Stand benennen.

**Abnahme:** Filter bleiben erhalten, keine Daten werden durch Fehler als «keine Ereignisse» dargestellt. Protokolldaten bleiben lesend. «Hinweis schliessen» ist eine separate vorhandene Speicherung von `audit_log_notice_dismissed`; Erfolg und Fehler dieser Präferenz werden nicht mit dem Abrufstatus vermischt.

## 5. Gemeinsame technische Gegenbeispiele

| Gegenbeispiel | Erwartung |
|---|---|
| 22. echte Admin-Route ohne Registereintrag | Vertragsgate scheitert |
| Registry-Seite ohne tatsächliches Ziel | Vertragsgate scheitert |
| Unbekannter Blueprint / fehlender Pflichtzustand | Vertragsgate scheitert |
| Zusätzlich deklarierter Schreibzustand noch `not_run` | Implementierungsphase scheitert ebenfalls |
| `passed` mit fehlender/leerer Evidenzdatei | Vertragsgate scheitert; Inhalte zusätzlich separat bewerten |
| Routerstruktur nicht erkannt | expliziter Adapterfehler, kein leerer Pass |
| 403 auf direktes Ziel/API | keine unerlaubten Daten oder Mutation |
| 404/Netzfehler bei bekanntem Ziel | Ziel bleibt bekannt, eigener Fehlerzustand |
| Back/Forward/Reload plus `?konto=…` | Ziel und Kontext bleiben korrekt |
| Nur Tastatur | alle Navigation, Dialoge, Fehler und Aktionen erreichbar |
| 200%-Zoom / 320 px CSS-Breite | Hauptinhalt ohne Seitenüberlauf, kompakter Bereichswähler |
| Sehr lange deutsche Labels | Umbruch statt Mikroschrift oder abgeschnittener Bedeutung |
| Save-Timeout mit unbekanntem Ergebnis | kein grüner Erfolg, kein blindes Wiederholen |
| Gleichzeitige Änderung | vorhandener Versionskonflikt, Entwurf bleibt erhalten |

## 6. Pflichtnachweis je Seite

```text
Seiten-ID / Route:
Quellcommit / geprüfter Commit:
Blueprint und Version:
Erhaltene Unterfunktionen:
Tatsächliche Speichergrenzen:
Lese-/Schreibrollen und Direktzugriff:
Standard-/Leer-/Fehler-/Konfliktzustände:
Viewport / Theme / Eingabemethode:
Ausgeführte Befehle und Ergebnisse:
Evidenzdateien:
Nicht ausgeführt / blockiert:
Reviewer / maximal fünf priorisierte Befunde:
```

Der Abschlussbericht unterscheidet Paketprüfung, Mockupprüfung und echte Anwendung. Ein vollständiges Schema ist kein vollständiger Produktnachweis.
