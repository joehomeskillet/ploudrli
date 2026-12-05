# SDD – Einheitliche Administration für Ploudrli

**Version:** 1.0 · **Stand:** 4. Dezember 2026  
**Art:** ergänzende Software- und Designspezifikation, keine Änderung klinischer Fachverträge.  
**Bezugsstand:** `joehomeskillet/ploudrli@f943a2a85269fc877cda3d261aa0aa392f357a33` (`dev`).

## 1. Problem und gewünschtes Ergebnis

Die Administration enthält bereits eine gemeinsame Navigation, aber zwei unterschiedliche Mount-Wege und verschieden aufgebaute Inhaltsseiten. Gleiche Tätigkeiten beginnen an verschiedenen Stellen. Primäraktionen wechseln Position, Form und Farbe. «Weitere Einstellungen» dient sowohl als Navigationssammelstelle als auch als Abschnittstitel. Die Diktatvorlagenansicht mischt eine globale Anweisung mit der Bearbeitung einer einzelnen Aufnahmeart. [S1–S3]

Das Ergebnis ist eine ruhige, flache Administration mit einem wiedererkennbaren Seitenvertrag. Die Benutzerin erkennt auf jeder Seite: Wo bin ich? Welches Objekt oder welcher Geltungsbereich ist betroffen? Was ist gespeichert beziehungsweise wirksam? Was ist meine nächste erlaubte Handlung?

Die Umsetzung folgt `ADMIN_BLUEPRINTS.md` und erhält alle 21 bestehenden Ziele. Eine optische Neuordnung ist keine funktionale Zusammenlegung.

## 2. Umfang und Grenzen

### Im Auftrag

- gemeinsame AdminShell und Navigation aus einem Register;
- sechs Navigationsbereiche, höchstens zwei seitliche Ebenen;
- sechs wiederverwendbare Haupt-Blueprints;
- vereinheitlichte Header, Aktionsgruppen, Feedback- und Speicherzustände;
- konkrete Mockups für alle 21 Hauptseiten sowie ihre wesentlichen Unteransichten;
- Integration der verbindlichen Regeln in die vorhandenen Agenteneinstiege;
- Vertragsgate und Erweiterung der bestehenden gerenderten Design-/Funktionstests;
- schrittweise Migration aller Seiten mit dokumentierter Funktionsabdeckung.

### Erhaltungsvertrag

Bestehende Flask-/SQLAlchemy-/Vue-/Tailwind-Architektur, bestehende API-Clients, Tokens und Original-Assets bleiben die Grundlage. Keine Framework-Neuschreibung. Die zwei Mount-Wege können zunächst hinter einem gemeinsamen Layout weiterbestehen. Fachlogik, Rechte, Versionierung, Datenschutzgrenzen und bestehende Web-Paritätslücken behalten ihre Bedeutung.

Die mobile Aufnahme bleibt unverändert. Responsive Admin-Darstellung sichert Erreichbarkeit bei schmalen Fenstern und Zoom; sie erweitert nicht den mobilen Produktumfang. Mockups speichern ausschliesslich flüchtigen Demonstrationszustand und enthalten keine echte Konto-, Verzeichnis-, Diktat- oder Modellkonfiguration.

## 3. Informationsarchitektur

Die Reihenfolge und alle Routen sind in `ADMIN_REGISTRY.json` führend. Beschriftungen werden von Navigation, Breadcrumb und PageHeader gemeinsam abgeleitet. Die Inhalte werden weiterhin von ihren bestehenden Komponenten und serverseitigen Fähigkeiten geliefert.

| Bereich-ID | Sichtbarer Bereich | Zahl der bisherigen Ziele |
|---|---|---:|
| people | Personen & Zugriff | 4 |
| workflow | Diktat & Workflow | 4 |
| language | Sprache & Vorlagen | 4 |
| system | System & Verarbeitung | 4 |
| integrations | Integrationen | 2 |
| reports | Protokolle & Auswertungen | 3 |

**Bezeichnungsänderungen:** «Verzeichnis» → «Verzeichnisabgleich»; «Abnahme» → «Abnahme je Diktat»; «Diktatverlauf und Statistik» → kurzer Navigationstitel «Diktatverlauf», mit bestehender Statistik weiterhin im Inhalt. Die bestehenden Hash-Routen bleiben unverändert. Eine neue Admin-Landingpage mit Kennzahlkarten ist nicht nötig; das bisherige erlaubte Standardziel wird beibehalten.

Eine Suche nach Menüzielen ist eine zusätzliche Navigationserleichterung, keine Suche in klinischen Daten. Sie nutzt Labels und freigegebene Synonyme aus dem Register. Sie öffnet nur erlaubte Ziele und verändert keinen Bearbeitungsentwurf ohne DirtyGuard.

## 4. Architektur der Oberfläche

### 4.1 Gemeinsame Rollen

`AdminShell` enthält Header, Navigation und den Slot für die aktive Seite. `AdminPageHeader` wird von jeder Seite verwendet und zeigt einen identischen Titel-/Aktionsaufbau. `AdminFeedback` und `AdminSaveBar` bilden gemeinsame Zustandskonventionen. Die sechs Hauptbausteine heissen fachlich Liste, Formular, versionierter Editor, Integration, Regeltest und Monitor.

Diese Namen sind Rollen im Entwurf. Claude prüft zuerst vorhandene Komponenten und das im Projekt erwähnte `../flask-tabler-starter`. Wiederverwendung erfolgt innerhalb des bestehenden Ploudrli-Stacks; kein Import eines fremden vollständigen Designs und kein zweites Tokensystem.

### 4.2 Zwei Mount-Wege erhalten

Die aktuelle `templates/admin.html` definiert 15 Klinik-Ziele in `defs`, `v8defs` und `policyDefs`. Sechs Systemziele kommen aus `clinic_system_sections` und werden per Teleport in die gemeinsame Umgebung gemountet. [S2]

Die neue Shell darf beide Adapter zunächst behalten. Ein stabiler Admin-Seitenvertrag vereinheitlicht Navigation, Header und Zustände; die Fachkomponente muss dafür nicht neu geschrieben werden. Keine doppelten H1 durch gleichzeitige alte und neue Header. Ein Wrapper entfernt nicht blind semantische Überschriften; er weist der existierenden Komponente die passende innere Ebene zu.

### 4.3 Register und technische Wahrheit

Das Register beschreibt ID, Route, Gruppe, Blueprint, Komponentenreferenz, bestehende Capability-Referenz, Speichergrenze, Hauptaktion, Funktionsinventar und Zustandsnachweise. Es ist kein Berechtigungssystem und enthält keine Secrets. Die Anzeige wird aus dem Register erzeugt; APIs prüfen weiterhin unabhängig serverseitig.

Ein unabhängiges Inventar des echten Routers wird gegen das Register geprüft. Die gelieferte Vertragsprüfung liest die heutigen Deklarationen ohne Codeausführung. Bei einer späteren Zentralisierung muss die Extraktion angepasst und um weitere Routingorte erweitert werden. Eine Liste, die nur aus dem Register selbst exportiert wird, ist kein unabhängiger Vollständigkeitsnachweis.

## 5. Funktionale Anforderungen

| ID | Verbindliche Anforderung | Abnahme |
|---|---|---|
| ADM-F01 | Alle 21 bekannten Ziele erhalten eine eindeutige Gruppe und Blueprint-Zuordnung | Vertragsgate plus Funktionsinventar |
| ADM-F02 | Bestehende kanonische Routen und Legacy-Weiterleitungen bleiben erreichbar | Direktaufruf, Reload, Back/Forward, Queryparameter |
| ADM-F03 | Aktive Seite und Gruppe sind aus demselben Navigationszustand abgeleitet | Genau eine aktive Seite; korrekter Breadcrumb |
| ADM-F04 | Jede Seite nutzt ABP-00 und genau einen obersten ABP-01 bis ABP-06 | Komponentenprüfung und gerenderte Abnahme |
| ADM-F05 | Hauptaktion steht an derselben kontextabhängigen Stelle; höchstens eine Primärbetonung | Liste, Editieren, Dialog und Testmodus prüfen |
| ADM-F06 | Aktionen und reine Navigation sind optisch und semantisch unterschieden | Flat-Navigation, erkennbare operative Buttons |
| ADM-F07 | Ladefehler, Nulltreffer, leerer Bestand, deaktiviert, unbekannt und verboten sind getrennt | Definierte Fixtures je Blueprint |
| ADM-F08 | Filter ändern keine Daten und bleiben bei Rückkehr/Refresh erhalten | Such-/Filter-/Detailpfad |
| ADM-F09 | DirtyGuard schützt Seite, Objekt, Aufnahmeart, Version, Scope und destruktiven Refresh | Entwurf bleibt bis bewusster Entscheidung erhalten |
| ADM-F10 | Erfolgsanzeige folgt bestätigter Speicherung; unklarer Ausgang ist kein Erfolg | bestätigte Antwort, Fehler, Timeout, Konflikt |
| ADM-F11 | Vorgaben zeigen den tatsächlich gemounteten zentralen Geltungsbereich: Presets und zentrale Arbeitsplatzsperren | pro ausgewähltem Schlüssel speichern; keine persönliche Empfänger-/Arbeitsplatzbearbeitung als vorhandene Adminfunktion erfinden |
| ADM-F12 | Diktatvorlage speichert Dokument, Zusammenfassung und Briefkopf als eine Aufnahmeart-Version | ein bestätigter Save, erwartete Version, historische Wiederübernahme |
| ADM-F13 | Globale Zusammenfassungsanweisung hat separate Geltung und Speicheroperation | Wechsel, DirtyGuard, separater Save/Restore |
| ADM-F14 | Regeln bleiben Metadatenregeln; Vorschau und Übernahme bleiben getrennt | Diktatkontext, Regelversion, Digest, stale-preview |
| ADM-F15 | Modellwahl erhält CPU/GPU/Textmodell, Override, wirksame Werte und Konfliktschutz | bestehende Task-Models-Tests plus Layoutfälle |
| ADM-F16 | Verzeichnis erhält Capability-/Reviewzustände und den bestehenden lokalen Kontenweg | deaktiviert, verfügbar, verboten, Abruffehler |
| ADM-F17 | Systemprotokoll, Systemstatistik und Diktatverlauf/Statistik bleiben fachlich und bezüglich Rechten getrennt | lesende Daten, separate Hinweispräferenz, Erhebung je Art und Stimmprofilaktionen einzeln prüfen |
| ADM-F18 | Fehlende Messwerte werden nicht als 0 dargestellt; Refresh bewahrt bekannten Stand | stale/error/unknown-Fixtures |
| ADM-F19 | Neue Seite ohne vollständigen Vertrag kann nicht integriert werden | absichtliche neue Route ohne Register scheitert |
| ADM-F20 | Bestehende fachliche und Sicherheitsassertions werden nicht abgeschwächt | Review des Testdiffs und echte Gateausgaben |
| ADM-F21 | Systemeinstellungen erhalten Einzeleditor und Speicherung pro Schlüssel | lesender Modellkatalog; keine erfundene globale Sammeltransaktion |

## 6. Rechte und Datenfluss

Es gibt keine neue pauschale Rolle «Admin kann alles». Die bestehende Implementierung besitzt unterschiedliche Capability-Probes und Site-/Team-Grenzen. Administrationsrechte bedeuten weiterhin keinen allgemeinen Zugriff auf Diktatinhalte.

| Fall | Erwartetes Verhalten |
|---|---|
| Site-Admin öffnet Modellwahl | Vorhandene Seite/API im erlaubten Rahmen |
| Teamleitung öffnet Modellwahl direkt | Bestehende 403-Grenze bleibt erhalten |
| API liefert 403 | Eigener Verweigerungszustand, keine Mutation |
| API liefert 401 | Bestehender Wiederanmeldefluss, Entwurfsschutz soweit zulässig |
| API liefert 404 oder Netzwerkfehler | Keine Verwechslung mit fehlender Berechtigung; Ziel bleibt bekannt, Fehler im Inhalt |
| Nutzer verliert Schreibrecht bei offenem Formular | Kein erfolgreicher Save; eingetippte Werte soweit zulässig nicht still löschen |
| Suche oder Menü | Nur erlaubte Ziele; kein Abruf zusätzlicher klinischer Daten |

Für alle 21 Ziele sind die tatsächlichen Lese-/Schreibverträge vor der Migration im Checkout zu erfassen. Die enthaltenen Quellreferenzen dokumentieren die vorhandenen Anknüpfungspunkte, nicht eine vollständig ausgeführte Rechteprüfung. Die API-Tests werden gegen reale autorisierte Testumgebungen mit synthetischen Konten ausgeführt.

## 7. Speicher- und Wechselmodell

Der UI-Entwurf kennt getrennt den zuletzt bestätigten Serverstand, den lokalen Entwurf und – falls fachlich vorhanden – den tatsächlich wirksamen Zustand. Das ist bei Modellen wesentlich: Ein Name kann gespeichert sein, während kein Modell aktiv ist.

Bei 409 beziehungsweise dem vorhandenen Versionskonflikt wird der lokale Entwurf erhalten. Ein «Neu laden» verlangt bei Änderungen eine Entscheidung, statt den Konflikt durch Datenverlust zu beseitigen. Ein Kommunikationsabbruch während einer Mutation führt zu «Speicherstatus nicht bestätigt». Wiederholung erfolgt entsprechend dem bestehenden Idempotenz-/Abgleichvertrag, nicht blind.

Für Diktatvorlagen gilt:

- Dokument-Markdown, Zusammenfassungsvorlage und Briefkopf einer Aufnahmeart bilden zusammen den Aufnahmeart-Entwurf.
- Wechsel «Dokument»/«Zusammenfassung» zeigt dieselbe offene Transaktion aus zwei Blickwinkeln und verwirft keinen Teil.
- «Globale Anweisung» ist ein anderer Gegenstand und hat eine separate Operation.
- Eine historische Aufnahmeart-Version wird als neue Version übernommen; das bestehende `expected_version` bleibt erhalten.
- Eine Briefkopfquelle bleibt die vorhandene aktive System-DOCX-Ressource. Es wird kein zweiter Uploadspeicher erfunden.

Für Monitorseiten werden vorhandene operative Unterfunktionen nicht unter einem pauschalen «nur lesen» versteckt. Die Systemprotokoll-Hinweisbestätigung wirkt installationsweit; ihre Speicherung ist getrennt vom Ereignisabruf. Die Systemstatistik prüft Stimmprofile auf ausdrücklichen Auftrag und setzt eine Referenz nur nach der vorhandenen konkreten Bestätigung neu. Die Erhebungseinstellungen im Diktatverlauf bleiben je Art speicherbar. Diese drei Fälle werden mit eigenen Erfolgs-, Fehler- und unklaren Ausgängen abgenommen.

## 8. Darstellung, Bedienung und Zugänglichkeit

Die Regeln in ADM-03/04/07 und Manifest 1.1 gelten auch im Adminbereich. Gemeinsame Tokens führen Farbe, Schrift, Abstände und Geometrie. Abweichungen müssen begründet und im Review sichtbar sein.

Prüfbreiten: 1440 px als normaler Desktop, 1024 px als kompakter Arbeitsplatz, 768 px für schmale Fenster sowie 320 px CSS-Breite als Reflowfall. Hinzu kommen 200%-Zoom und der vorhandene Light-/Dark-Modus. Dies sind Projektprüffälle; die Ziele 44/48 px sind eine Projektvorgabe und werden nicht als angebliches WCAG-AA-Minimum bezeichnet.

Reale Tests prüfen Tastaturreihenfolge, sichtbaren Fokus, zugängliche Feldnamen, Statusausgaben, Trefferflächen, nicht verdeckte Aktionen und fehlenden Seitenüberlauf. Accordion-Gruppen verwenden ein einheitliches Verhalten. Flache Unterreiter folgen ihrer tatsächlichen Semantik: Seitennavigation als Link, lokale Tabs nur mit korrekt implementierter Tab-Tastaturbedienung; keine aufgeklebten ARIA-Rollen ohne Verhalten.

## 9. Nicht als Designkorrektur zu erledigende Anschlusslücken

1. **Textbausteine:** Die zusammengesetzte Adminseite zeigt sie noch nicht verfügbar, obwohl im Backend bereits Textblock-Routen existieren. Erst vorhandene Scope-/Rechte-/UI-Anbindung prüfen; kein weiterer Endpunkt als kosmetischer Teil dieses Auftrags.
2. **Abnahmepersonen:** Der heutige Host verwendet IDs. Ein Suchpicker braucht eine erlaubte, geeignete Personenquelle. Der Blueprint darf einen nicht vorhandenen Livesuchdienst nicht behaupten.
3. **Vorgaben:** Der aktuelle Admin-Mount übergibt weder `recipientTarget` noch `workstationId`. Er zeigt zentrale Presets und zentrale Arbeitsplatzsperren. Wiederverwendbare Funktionen im Modul belegen allein keine persönliche Empfänger- oder Arbeitsplatzbearbeitung auf dieser Adminseite.
4. **Modellinstallation:** Das Fehlen eingerichteter Modelle ist kein Auftrag für einen neuen Installer. Modellkatalog, Auswahl und tatsächlich aktive Modelle bleiben unterschieden.

Diese Punkte werden im Backlog mit Quellverweis geführt; sie blockieren nicht den gemeinsamen Header-/Navigations-/Layoutaufbau.

## 10. Migration, Verifikation und Rückkehr

Die Migration beginnt mit Inventar und Shell, danach Wortschatz/Listen, Formulare, Vorlagen, Regeln, Integrationen und Monitore. Jeder Slice enthält vor/nach-Funktionszuordnung, relevante vorhandene Tests und denselben Blueprint-Bericht. Die technische Aktivierung des Vertragsgates erfolgt früh; Vollabnahme erst nach allen Seiten und realen Nachweisen.

Keine Datenbankmigration ist für die visuelle Struktur vorgesehen. Falls eine Datenänderung fachlich erforderlich wird, wird sie separat begründet. Rückkehr bedeutet Zurücknehmen des betroffenen lokalen UI-Slices und erneute Verifikation der bestehenden Ziele; keine Datenlöschung und kein automatisches Rückspielen alter Konfigurationswerte.

Das hier gelieferte HTML ist ein überprüfbarer Interaktionsentwurf. Es ist kein Nachweis von Serveroperationen, echten Rechten oder einer Browserabnahme der Anwendung. Die aktuellen Release- und Design-Gates aus `AGENTS.md` bleiben verbindlich. Sie wurden für dieses Entwurfspaket nicht als erfolgreich ausgeführt behauptet.

## 11. Zugehörige Unterlagen

- `ADMIN_BLUEPRINTS.md`: normative Gestaltung und Seitentypen.
- `ADMIN_REGISTRY.json`: vollständige Zuordnung, bewusst mit `planned`/`not_run`.
- `IST_ANALYSE_ADMIN.md`: belegter Bestand, Quellen, Risiken einer falschen Zusammenlegung.
- `WPS_ADMIN.md`: umsetzbare Arbeitspakete und Reihenfolge.
- `ABNAHME_ADMIN.md`: Persona-Aufgaben und konkrete Nachweise.
- `CLAUDE_CODE_ADMIN_AUFTRAG.md`: Einstieg, Regelnintegration, Gateauftrag.
- `PRUEFPROTOKOLL_ADMIN.md`: tatsächlich ausgeführte Paketprüfungen und offene Abnahmen.
