# Claude-Code-Auftrag – Ploudrli Administration vereinheitlichen

**Auftrag:** Die bestehenden Admin-Seiten in eine einheitliche, flache Oberfläche überführen. Alle 21 bekannten Hauptziele und ihre vorhandenen Unterfunktionen erhalten. Verbindliche Blueprints in Agentenregeln und technische Prüfungen einbinden.  
**Stand:** 4. Dezember 2026 · **Paketversion:** 1.0  
**Repository:** <https://github.com/joehomeskillet/ploudrli>  
**Geprüfte Ausgangsbasis:** `dev`, Commit `f943a2a85269fc877cda3d261aa0aa392f357a33`.

## 1. Verbindliche Designentscheidung

Die gewünschte Richtung ist **flach wie in der ersten Polish-Runde, mit durchdachterer Struktur**. Die zuvor abgelehnten Kästen um Logo, Navigation und Konto werden nicht wieder eingeführt. Original-Logo frei stehend; Textnavigation mit aktiver Unterlinie; erkennbare operative Buttons; ruhige Arbeitsflächen, gemeinsame Abstände und klare Zustände. Ein anderer Card-/Dashboard-Stil ist kein Ergebnis dieses Auftrags.

Die bestehenden DM-01 bis DM-22 bleiben inhaltlich erhalten. Der beigefügte Dokumentationspatch hebt das Manifest von 1.1 auf **1.2** und ergänzt den Admin-Vertrag **Version 1.0**. Die Versionsänderung kennzeichnet die zusätzliche Geltung, keine neue Farbpalette. Vor Beginn sind die aktuellen Repositoryregeln und der neue Vertrag zu lesen.

## 2. Zuerst lesen und den echten Checkout prüfen

1. Aktuelle Root-`AGENTS.md` und `clinic-spec/CLAUDE.md` vollständig lesen; ihre Architektur-, Arbeits-, Berechtigungs- und Releasevorgaben bewahren.
2. `docs/design/DESIGN_MANIFEST.md`, `DESIGN_GOVERNANCE.md`, `AGENT_DESIGN_CHECKLIST.md` und `static/css/tokens.css` lesen.
3. Dieses Paket in der Reihenfolge `IST_ANALYSE_ADMIN.md`, `ADMIN_BLUEPRINTS.md`, `SDD_ADMIN.md`, `ADMIN_REGISTRY.json`, `ADMIN_PAGE_CONTENT.json`, `WPS_ADMIN.md` und `ABNAHME_ADMIN.md` lesen.
4. `Ploudrli_Admin_Blueprints.html` als Entwurf öffnen und alle Navigationsbereiche betrachten. Keine Mockup-Daten oder Demoaktionen in Produktivcode übernehmen.
5. Den tatsächlichen Branch und Commit feststellen. Neue Änderungen gegenüber der gepinnten Ausgangsbasis bewahren. Der frühere allgemeine Designpatch gegen `6ef965…` ist für diesen Auftrag überholt.

Das Quellarchiv in `SOURCE_SNAPSHOT/` ist Beleg und Ausgangsinventar, kein Ersatz für den aktuellen Checkout. Die vorhandene Shell enthält 15 Klinik- und sechs Systemziele; neue inzwischen hinzugekommene Ziele werden in denselben Vertrag aufgenommen.

## 3. Regeln als ersten Umsetzungsschritt integrieren

`PATCH_ADMIN_BLUEPRINTS.diff` ist ein überprüfbarer Dokumentationspatch gegen den genannten Commit. `PATCH_BASIS.json` hält Basis- und Zielidentitäten fest. Vor Anwendung den Diff und den aktuellen Projektstand vergleichen. Bei Abweichungen gezielt adaptieren; keine vorhandene Datei blind durch eine ältere vollständige Kopie ersetzen.

Der Patch ergänzt:

- Root-`AGENTS.md` um die Admin-Lesepflicht und den Register-/Nachweisvertrag;
- Root-`DESIGN.md` als Einstieg zum zentralen Admin-Vertrag;
- Manifest 1.2 und Agentencheckliste um die Admin-Geltung;
- `docs/design/admin/` um Blueprints, Register, SDD, WPS, Quellenzuordnung und Abnahmefälle.

Root-`CLAUDE.md` und `GEMINI.md` bleiben Einstiege zur Root-`AGENTS.md`. Keine konkurrierenden Regelkopien. Laufenden Workern die neue Referenz und die relevanten `ADM-xx`/`ABP-xx` mitteilen.

**Zusätzlich verbindlich:** Den mitgelieferten Vertragsvalidator in die tatsächlichen Projektgates einbinden. Der Dokumentationspatch aktiviert kein CI. Die Integration des Validators und seiner Gegenbeispiele ist AWP-02; erst danach beginnt die Seitenmigration. Prüfpfade an das echte Repository anpassen, statt gegen den eingefrorenen Paket-Snapshot zu testen.

## 4. Zielstruktur

| Bereich | Seiten |
|---|---|
| Personen & Zugriff | Benutzer, Sekretariate, Diktierende, Verzeichnisabgleich |
| Diktat & Workflow | Kategorien, Regeln, Spalten, Abnahme je Diktat |
| Sprache & Vorlagen | Wortschatz, Befehle und Vorlagen, Diktatvorlagen, Sprachprofile |
| System & Verarbeitung | Verarbeitung, Systemeinstellungen, Modellwahl, Vorgaben |
| Integrationen | Import, Andere Dienste |
| Protokolle & Auswertungen | Systemstatistik, Diktatverlauf, Systemprotokoll |

Jede Seite verwendet ABP-00, die gemeinsame Shell, und genau einen der sechs Haupt-Blueprints. Unteransichten dürfen passende gemeinsame Bausteine ergänzen. Keine neue Seite ohne vollständige Registrierung, vorhandenen Rechtevertrag, benannte Speichergrenze und reale Zustandsnachweise.

Die bestehenden kanonischen Routen bleiben. `#/aktivitaet`, bekannte Verwaltungsweiterleitungen, Konto-Queryfilter, Reload und Browserhistorie bleiben funktionsfähig. Eine neue Navigation ist keine Berechtigungsquelle.

## 5. Fachliche Punkte, an denen der Polish nichts umdeuten darf

- **Abnahme je Diktat:** Policy und Entscheidungen für ein konkretes Diktat. Keine globale Freigabepolicy und keine KIS-Signatur daraus machen.
- **Regeln:** Metadatenregeln mit vorhandenem Diktatkontext, Snapshot, Regelversion und Input-Digest. UI-Zielfelder `title`, `notes`, `priority`, `deadline`; keine Kategoriezuweisung. Python-Ersetzung, beispielsweise `\1`, oder leer für die erste Capturegruppe. Testen und explizite Übernahme sind getrennte Aktionen.
- **Diktatvorlagen:** Dokument, Zusammenfassung und Briefkopf einer Aufnahmeart sind ein gemeinsamer Versionsentwurf. Globale Zusammenfassungsanweisung hat eine eigene Speicherung. Historische Version als neue übernehmen. Bestehende Dokumentvalidierung sowie nichtleere Zusammenfassung/Anweisung und 8000-Zeichen-Grenze erhalten.
- **Befehle und Ressourcen:** Unterschied zu den Diktatvorlagen erhalten. Textbaustein-Backend existiert, die zusammengesetzte UI ist noch nicht angebunden. Nicht als kosmetische Nebenarbeit einen weiteren Endpunkt erfinden.
- **Vorgaben:** Im aktuellen Admin-Mount zentrale Presets und zentrale Arbeitsplatzsperren. Kein `recipientTarget` und kein `workstationId`; persönliche Funktionen des gemeinsamen Moduls sind damit keine gemounteten Adminfunktionen.
- **Modellwahl:** CPU-/GPU-ASR und Textmodell, gespeicherter Override und wirksame Werte unterscheiden. Site-Admin-Grenze und Konfliktvertrag bewahren. Modellkatalog und Sprachprofile sind eigene Kontexte.
- **Andere Dienste:** OpenCloud und Identitätsintegration mit Keycloak/AD-Zuordnungen erhalten. Revisionen, Konflikte und unbekannte Verbindungszustände nicht durch statische Erfolgsanzeigen ersetzen.
- **Protokolle/Statistik:** Systemprotokolldaten lesend; «Hinweis schliessen» speichert eine separate Präferenz. Diktatverlauf besitzt Erhebungsvorgaben je Art. Systemstatistik enthält Stimmprofilprüfung und eine gesondert bestätigte Ersetzung der Referenz. Ein Reset ist kein Refresh.

Weitere Funktionen, Felder und Aktionen stehen je Seite in `ADMIN_PAGE_CONTENT.json`. Das Mockup zeigt konkrete Beispielansichten; das Inventar ist für den Funktionserhalt verbindlicher als die Zahl der sichtbaren Demodatensätze.

## 6. Umsetzung in Arbeitspaketen

AWP-01 bis AWP-08 aus `WPS_ADMIN.md` abarbeiten. Die Architektur bleibt Flask, SQLAlchemy, Vue und Tailwind. Vorhandene Komponenten und die im Repository genannte Referenz `../flask-tabler-starter` auf geeignete Wiederverwendung prüfen, ohne deren vollständige Formensprache zu importieren.

Shell, Header, Navigation, Statusbausteine und Speicherleiste zuerst gemeinsam festlegen. Erst danach Seiten parallel migrieren. Jeder Worker erhält eine begrenzte Seitenliste, die relevanten Vertrags-IDs und `AGENT_ADMIN_AUFTRAG_VORLAGE.md`. Ein Worker legt keine eigene Shell-/Token-/Buttonvariante an.

Keine pauschale Umstellung sämtlicher Speicheroperationen auf eine globale SaveBar. Eine gemeinsame visuelle Konvention darf getrennte Transaktionen nicht zusammenziehen. Erfolgszustände entstehen erst nach bestätigter Antwort. 409, Timeout mit unklarem Ausgang und verlorenes Schreibrecht erhalten eigene Zustände.

## 7. Verifikation und verbindliche Abschlussgrenze

Für den gelieferten Paketvertrag können die drei Aufrufe aus `TOOLS/README.md` nachvollzogen werden. Innerhalb des tatsächlichen Repositories gelten dessen `rtk`- und Einzelbefehl-Konventionen; Pfade vor Ausführung anpassen.

Das Vertragsgate muss auf dem **aktuellen** Routerinventar laufen. Die Implementierungsphase muss alle deklarierten Zustände, einschliesslich zusätzlicher Schreib-/Konfliktzustände, prüfen. `planned`, `not_run`, `blocked` oder leere Evidenz sind kein fertiger Seitenstatus. Evidenzdateien müssen zusätzlich an den wirklich geprüften Commit gebunden und inhaltlich bewertet werden.

Die vorhandenen Release- und Design-Gates bleiben massgebend. Im geprüften Repository sind unter anderem `npm run test:design`, `npm run design:tokens`, `npm run design:lint -- --base=fork/dev` und `npm run design:audit -- --views=<betroffene konfigurierte Ansichten>` beschrieben. Den tatsächlichen aktuellen Skriptstand lesen; Admin-Ansichten ordnungsgemäss zur Auditkonfiguration ergänzen. Keine erfundenen npm-Skripte als bereits verfügbar ausgeben.

Zusätzlich sind die Fälle aus `ABNAHME_ADMIN.md` gegen die gerenderte Anwendung auszuführen: beide Themes, lange Texte, normale und schmale Fenster, Zoom, Tastatur, Direktzugriff, Entwurfsschutz, API-Fehler und Rollenunterschiede. Der unabhängige Reviewer prüft dieselben konkreten Aufgaben; Befunde bleiben priorisiert und begrenzt.

Das beiliegende Paket besitzt statische Quellen- und Vertragsprüfungen. Es enthält keine behauptete gerenderte Browser- oder Produktabnahme. Diese Nachweise sind Teil dieses Umsetzungsauftrags.

## 8. Erwartete Übergabe

1. Umgesetzte gemeinsame AdminShell und alle vorhandenen Admin-Ziele mit nachvollziehbarem Funktionsvergleich.
2. Integrierte, verbindliche Regeln mit den Versionen und Nachweisen für alle betroffenen Worker.
3. Vertragsgate sowie tatsächliche UI-/Funktionstests im bestehenden Prüfablauf.
4. Vollständiger Bericht je Seite: Route, Blueprint, erhaltene Unterfunktionen, Speichergrenzen, Rechte, Szenarien und Evidenz.
5. Lokale Commits/Worktrees gemäss Projektvertrag, Gateausgaben, verbleibende Blockaden und vorhandene `WP-REPORT`-Abschlusszeile.

Dieser Auftrag umfasst die Umsetzung und prüfbare lokale Übergabe. Für Push, Merge, produktive Konfiguration oder Deployment gelten die bestehenden expliziten Autorisierungsgrenzen; der öffentliche Übergabeordner ist kein Deploymentauftrag.
