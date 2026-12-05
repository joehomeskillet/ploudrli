# WPS – Arbeitspakete für den Admin-Polish

**Version:** 1.0 · **Stand:** 4. Dezember 2026  
**Ziel:** alle 21 bestehenden Admin-Ziele in eine gemeinsame flache Administration überführen und verbindliche Blueprints für spätere Erweiterungen verankern.  
**Führende Spezifikation:** `ADMIN_BLUEPRINTS.md`, ergänzt durch `SDD_ADMIN.md`. Die bestehenden Projektregeln behalten ihren Vorrang.

## 1. Reihenfolge und Abhängigkeiten

| Paket | Ergebnis | Abhängigkeit |
|---|---|---|
| AWP-01 | aktuelles Inventar und fachliche Erhaltungszuordnung | keine |
| AWP-02 | verbindliche Regeln, Register und technische Prüfanbindung | AWP-01 |
| AWP-03 | gemeinsame Shell, Navigation, Header und Zustandsbausteine | AWP-02 |
| AWP-04 | einheitliche Listen, zuerst Wortschatz | AWP-03 |
| AWP-05 | Formulare und versionierte Diktatvorlagen | AWP-03 |
| AWP-06 | Regeln, Integrationen und Monitore | AWP-03 |
| AWP-07 | unabhängiger Polish-/Persona-/Zugänglichkeitslauf | AWP-04 bis AWP-06 |
| AWP-08 | vollständige Regression, Integrationsnachweise und Übergabe | AWP-07 |

AWP-04 bis AWP-06 können in getrennten Worktrees parallel bearbeitet werden, nachdem die Schnittstellen aus AWP-03 feststehen. Gemeinsame Komponenten werden durch eine verantwortliche Person integriert; jeder Worker darf nicht seine eigene Shellvariante anlegen. Eine neue Fachfunktion wird nicht zwischen die optischen Arbeiten geschoben.

## AWP-01 – Bestand und Verträge sichern

**Zweck:** Die neue Struktur muss jede bisherige Funktion wiederfinden lassen.

**Arbeit:**

1. Aktuellen `dev`-Stand feststellen und gegen die gepinnte Paketbasis abgleichen. Bereits integrierte Änderungen bewahren. Den älteren allgemeinen Designpatch gegen `6ef965…` nicht erneut anwenden.
2. Die 21 Routen aus dem echten Router prüfen, einschliesslich zwei Mount-Wege, Aliase, Queryparameter und versteckte Unteransichten.
3. Pro Seite vorhandene Lese-/Schreibfähigkeiten, API-Verträge, Speichergrenzen und relevante Tests erfassen.
4. Die Funktionslisten in `ADMIN_REGISTRY.json` mit tatsächlich vorhandenen Unterfunktionen ergänzen, besonders Vorgaben, Wortschatz, Ressourcen, Import und Abnahme.
5. Ausdrückliche Anschlusslücken separat registrieren: Baustein-UI trotz vorhandenem Textblock-Backend und Personenquelle für Abnahme. Bei Vorgaben den tatsächlichen Admin-Mount von weiteren, dort nicht gemounteten Modulkontexten unterscheiden.

**Ergebnis:** aktualisiertes Register, Baselinequellen, kurze fachliche Zuordnung, bekannte offene Punkte. Keine neue API.

**Abnahme:** Jeder bekannte Navigationsweg hat genau einen Zielort. Niemand verliert eine Funktion durch Umbenennung. Abnahme bleibt je Diktat; Systemstatistik, Systemprotokoll und Diktatverlauf bleiben berechtigungsbezogen getrennt.

## AWP-02 – Blueprints verbindlich in das Projekt bringen

**Zweck:** Die Regeln werden tatsächlich gelesen und geprüft.

**Arbeit:**

1. Den Dokumentations-Patch prüfen und gegen den aktuellen Branch adaptieren. Er ergänzt bestehende Regeln; er ersetzt sie nicht.
2. `ADMIN_BLUEPRINTS.md`, `ADMIN_REGISTRY.json`, SDD und Abnahmefälle unter `docs/design/admin/` beziehungsweise den im Patch ausgewiesenen Pfaden integrieren.
3. Die Root-`AGENTS.md` und Designeinstiege auf den einzigen Admin-Vertrag verweisen lassen. Root `CLAUDE.md`/`GEMINI.md` bleiben Verweiser; keine kopierten konkurrierenden Regeltexte.
4. Den Vertragsvalidator samt negativen Tests in die vorhandene Projektprüfung integrieren. Pfade und `rtk`-Aufrufkonvention beachten.
5. Bestehende Design-Lint-/Token-/Audit-Gates um die Admin-Seiten und die gemeinsame Shell ergänzen. Noch nicht bestehende npm-Skriptnamen erst nach realer Definition als vorhanden dokumentieren.
6. Den Implementierungsmodus an reale Commit-gebundene Testausgaben koppeln. Dateiexistenz allein reicht als CI-Nachweis nicht.

**Ergebnis:** Agenten lesen die Pflichtregeln; neue Admin-Ziele ohne Register/Blueprint fallen auf. Der volle Implementierungsgate bleibt während der dokumentierten Migration offen und muss vor Abschluss bestanden sein.

**Abnahme:** Eine absichtlich hinzugefügte, unregistrierte reale Route scheitert. Ein fehlender Pflichtzustand, unbekannter Blueprint, verwaister Eintrag oder `passed` ohne Evidenz scheitert. Regeln und Baselines werden nicht zur kosmetischen Grünfärbung gelockert.

## AWP-03 – Shell und Navigation vereinheitlichen

**Zweck:** Eine gemeinsame Orientierung vor dem Umbau einzelner Seiten.

**Arbeit:**

1. Vorhandene Shellkomponenten prüfen, einschliesslich der im Projekt genannten Wiederverwendungsquelle.
2. Sechs Gruppen aus dem Register erzeugen. Einheitliche aufklappbare Gruppen statt Sonderkästen für «Weitere Einstellungen» und «Protokolle».
3. Gemeinsamen PageHeader, Feedback und SaveBar bereitstellen. Ein H1 je Seite; alte innere Überschriften passend einordnen.
4. Original-Logo und Konto flach lassen; aktive Navigation mit Linie markieren. «Neue Aufnahme» im Admin-Kontext sekundär.
5. Suchfeld für Admin-Ziele mit erlaubten Synonymen; Tastatur, Nulltreffer, Rücksetzen und DirtyGuard.
6. Beide Mount-Wege über Layoutadapter einbinden. URL, History, Queryparameter und Capabilities bewahren.

**Abnahme:** Gleiche Titelflucht und Aktionsposition auf Verzeichnis, Wortschatz, Regeln, Modellwahl und Vorlagen. Ein aktives Ziel. Direktaufruf öffnet die passende Gruppe. Netzwerkfehler versteckt keine Seite. Bei 1024/768 und Zoom bleibt die Navigation erreichbar.

## AWP-04 – Verwaltungsliste als wiederverwendbaren Standard bauen

**Priorität:** Wortschatz zuerst, danach Benutzer, Sekretariate, Diktierende, Kategorien, Spalten, Ressourcen und Sprachprofile.

**Arbeit:**

- Hauptaktion im PageHeader; Kontext und Filter zusammenführen.
- Einheitliche Tabellen-/Listenstruktur, Objektöffnung und Zeilenaktionen.
- Nulltreffer, leere Liste, Ladefehler, nur lesen und lange Inhalte als echte Zustände.
- Wortschatz-Unteransichten und Ressourcen-Scope erhalten.
- Benutzeranlage bleibt gemäss bestehendem Vertrag eine eigene Arbeitsansicht, nicht beliebig unter die Liste gehängt.
- Refresh und Rücksprung bewahren Filter sowie Bearbeitungszustand.

**Abnahme:** Eine Person kann in einer bestimmten synthetischen Wortliste suchen, einen Begriff anlegen, Nulltreffer korrigieren und einen Fehler nachvollziehen. Benutzerrechte und Poolmitgliedschaften bleiben fachlich unverändert. Alle migrierten Seiten nutzen ABP-01; kein kopiertes seitenlokales CSS-Raster.

## AWP-05 – Formulare und Vorlagen konsistent bearbeiten

**Arbeit:**

1. Modellwahl als Referenz für ABP-02: CPU/GPU/Textmodell, aktueller Override und tatsächlich wirksamer Zustand, Konflikt und Read-only.
2. Systemeinstellungen und Vorgaben mit benannten Abschnitten sowie korrekten getrennten Speichergrenzen übernehmen.
3. Abnahme als Formular «Abnahme je Diktat» mit erforderlichem Diktatkontext, unveränderten Verantwortlichen-/Pool-/Ausnahme-/Entscheidungsfunktionen.
4. Diktatvorlagen als ABP-03: vier Aufnahmearten flach, Dokument/Zusammenfassung als Entwurfs-Unteransichten, Briefkopf, Vorschau und Versionsverlauf.
5. Globale Zusammenfassungsanweisung in eigenem Bearbeitungskontext, klarer Geltungsbereich und separater Save.
6. DirtyGuard und Fehler-/Unklar-/Konfliktzustände mit bestehenden API-Verträgen verbinden.

**Abnahme:** Ein Wechsel von Dokument zu Zusammenfassung erhält beide Entwürfe; ein Save erzeugt die richtige gemeinsame Aufnahmeart-Version. Die globale Anweisung ist davon unabhängig. Ein 409 überschreibt keine fremde Fassung. Neu laden verwirft Eingaben nicht ohne Entscheidung. Die Teamleitung erhält keinen Modellwahlzugriff.

## AWP-06 – Regeln, Integrationen und Betrieb angleichen

**Arbeit:**

- Regeln: zwei flache Unterreiter, Verwaltung versus Testen; benötigter Diktatkontext und Beispieltext, Metadatenvorschlag, bestehender Regelversions-/Digestvertrag, separate explizite Übernahme.
- Verzeichnis: kompakter Zustand, verständlicher nächster vorhandener Schritt, keine erfundene Aktivierungsoberfläche.
- Import/Andere Dienste: vorhandene Konfigurationen und Zustände im Integrations-Blueprint, getrennte Speichergrenzen je Gegenstand.
- Verarbeitung/Statistik/Verlauf/Systemprotokoll: gemeinsame Filter-/Datenstand-/Detailstruktur; bisherige Rechte und Diagnosefunktionen bewahren.
- Fehlende oder nicht erhobene Werte ausdrücklich darstellen. Abruffehler machen den letzten Stand nicht zu einer leeren Liste.

**Abnahme:** Die Vorschau ändert keine Metadaten; Übernahme ist eine konkrete separate Handlung. Der Verzeichnisstatus unterscheidet Deaktivierung und Fehler. Ein Monitor zeigt bei Fehler den korrekten bekannten beziehungsweise unbekannten Datenstand. Systemprotokoll gewährt keinen pauschalen Diktatinhaltzugriff.

## AWP-07 – Polish und unabhängige Prüfung

**Zweck:** Die gemeinsame Struktur auch im wirklichen Browser zuverlässig machen.

**Arbeit:**

1. Gleiche Beispieldaten über alle Seiten verwenden; nur synthetische Daten.
2. Die Aufgaben aus `ABNAHME_ADMIN.md` vollständig durchgehen.
3. 1440, 1024, 768 und Reflow 320 px, 200%-Zoom, Light/Dark, Maus, Tastatur und Touchziele prüfen.
4. Typografie, Kontrollhöhen, Abstände, Fokus, Überlauf und dominante Aktionen an den tatsächlichen Elementen messen.
5. Relevante Persona-Prüfung gemäss bestehender Projektanweisung durchführen. Das im Paket enthaltene Rollenreview ersetzt den bestehenden Persona-Panel-Befehl nicht.
6. Unabhängiger Reviewer prüft maximal fünf priorisierte Befunde je Runde, höchstens drei Runden gemäss Governance. Materielle offene Befunde bleiben dokumentiert.

**Abnahme:** Kein seitenweiser Sonderaufbau; jede tatsächliche Funktion bleibt erreichbar. Sichtbarer Fokus wird nicht durch Sticky-Elemente verdeckt. Es liegt konkrete Browser- und Interaktionsevidenz vor, keine reine Quelltextbehauptung.

## AWP-08 – Regression und Übergabe

**Arbeit:**

- Alle relevanten bestehenden Tests und die aktuellen Release-/Design-Gates aus `AGENTS.md` wirklich ausführen.
- Teständerungen, die durch bewusst geänderte Labels oder Navigation entstehen, einzeln erklären. Bestehende fachliche Zusicherungen gleichwertig erhalten.
- Register auf implementierten Stand bringen; Pflichtzustände mit tatsächlichen commitbezogenen Belegen versehen.
- `--phase implementation` ausführen und das Ergebnis korrekt einordnen: Vertragsbelege plus separate echte Produktabnahme, kein Ersatz dafür.
- Restfälle, bekannte Webgrenzen und Anschlusslücken in bestehendem Backlog belassen.
- Änderungsbericht mit Regel-IDs, betroffenen Personas, tatsächlicher Evidenz, verbleibenden Abweichungen und dem projektspezifischen `WP-REPORT` abschliessen.

**Abnahme:** 21/21 Ziele vollständig zugeordnet und migriert, keine fehlenden Funktionen, reale Regressionsnachweise vorhanden. Integrator meldet den tatsächlichen Commit. Push, Merge und Produktivdeploy erfolgen nur innerhalb der bestehenden ausdrücklichen Autorisierung; dieser Designauftrag erzeugt keine neue solche Freigabe.

## 2. Rückkehr und Änderungsrisiko

Die Pakete verändern zunächst UI und Dokumentation. Sie benötigen keine Datenlöschung. Rückkehr erfolgt über den betroffenen lokalen Commit/Slice und die Wiederprüfung der erhaltenen Routen. Konfigurationswerte, Diktate und Versionen werden nicht zur optischen Rückkehr zurückgesetzt.

Risiken sind die zwei Mount-Wege, versehentlich zusammengelegte Speichergrenzen, verlorene Deep-Link-Parameter und geänderte Rollenfilter. Diese Risiken werden durch Inventar, Adapter, gezielte Tests und unabhängigen Review adressiert; ein pauschaler Neuaufbau würde sie nicht beseitigen.
