# Ploudrli – Designauftrag und Abnahme für Agenten

**Manifestversion:** 1.2 · **Stand:** 4. Dezember 2026  
**Gilt für:** jede neue oder geänderte sichtbare UI, Komponente, Beschriftung und jeden betroffenen Ablauf.

Diese Checkliste ist der Arbeitsnachweis zum [Design-Manifest](DESIGN_MANIFEST.md) und zur [Design-Governance](DESIGN_GOVERNANCE.md). Sie erfindet keine zusätzliche Farb- oder Fachlogik. Die Werte stammen aus `static/css/tokens.css`. `clinic-spec/CLAUDE.md`, aktuelle Nutzeranweisungen und die übrigen Projektgrenzen bleiben massgebend.

## 1. Vor dem Delegieren

Der Orchestrator trägt folgende Angaben in jedes betroffene Arbeitspaket ein. Ein vager Auftrag wie «mach es moderner» genügt nicht.

```text
Designbasis: docs/design/DESIGN_MANIFEST.md, Version 1.2
Designrichtung: flach wie erste Polish-Runde; B1 Ziel, B2 verworfener Kastenheader
Governance: docs/design/DESIGN_GOVERNANCE.md, tatsächlich gelesene Version / Revision
Tokenquelle: static/css/tokens.css
Regeln: DM-xx, DM-yy, …
Ansichten / Komponenten: …
Aufgabe der Persona: …
Unveränderte Fachverträge und vorhandene Funktionen: …
Zu betrachtende Zustände: Standard, lange Inhalte, leer, Laden, Fehler, Fokus
Erwartete Artefakte / konkrete Abnahme: …
Technische Gates und unabhängiger Reviewer: …
```

Ein zusätzlich gestarteter Agent erhält dieselbe Referenz. Bereits laufende Agenten erhalten eine Nachricht mit der neuen Manifestversion und den betroffenen Regeln; blosses Ändern einer Datei aktualisiert ihren bereits gelesenen Kontext nicht. Relevante Regeländerungen werden vor dem Zusammenführen der Arbeit berücksichtigt.

## 2. Vor der Umsetzung

- [ ] Aktuelle `AGENTS.md`, `clinic-spec/CLAUDE.md`, Manifest, Governance und Tokens gelesen; gelesenen Versionsstand festgehalten.
- [ ] Vorhandene Komponenten, Icons, Theme-Steuerung und Begriffe erfasst.
- [ ] Die gewünschte Aufgabe einer bis drei relevanten synthetischen Personas benannt. Das im Repository verlangte Persona-Panel bleibt zusätzlich massgebend.
- [ ] Aktuelle Hauptaktion und erlaubte Folgeaktionen festgelegt.
- [ ] Bestehender Fachumfang erhalten; eine neue Darstellung entfernt keine Filter, Statuswerte, Rechteprüfung oder Funktion.
- [ ] Original-Logos aus `static/img/brand/` wiederverwendet.

## 3. Während des Polish-Laufs

| Prüffrage | Regeln | Abnahme am geänderten Bereich |
|---|---|---|
| Ist die Aufgabe zuerst erkennbar? | DM-02, DM-04–DM-07 | Breite Arbeitsfläche, klare Titelstufen, höchstens eine dominante Aktion; kein zusätzliches Karten- oder Kennzahlraster. |
| Bleiben Elemente wiedererkennbar? | DM-01, DM-03, DM-08, DM-18 | Gleiche Tokens, Radien, Abstände, Zustandsfarben und beide Themes. |
| Ist eine operative Aktion als Aktion erkennbar? | DM-06, DM-10, DM-17 | Sichtbarer Button mit Rahmen oder Füllung; mindestens 44 px, Touch 48 px. |
| Bleibt die bestätigte flache Gestaltung erhalten? | DM-01, DM-06, DM-10, DM-17 | Freies Logo, Textreiter mit aktiver Unterlinie, Kontozugang über Avatar, Aufnahmetitel ohne Kästen. Alle Ziele weiterhin ausreichend gross, benannt und fokussierbar; Rolle getrennt vom HTML-Tag prüfen. |
| Sind operative Texte lesbar? | DM-04, DM-05, DM-17 | Mindestens 14 px für Labels, Konto, Zeit, Status und Zuständigkeit; längere Texte 16 px. |
| Sind die Zustände eindeutig? | DM-09, DM-12–DM-15, DM-20 | Zugriff, Zuständigkeit, Verarbeitung und Arbeitsstand getrennt; Quelle und Bearbeitung benannt; kein unbelegter Erfolg. |
| Funktioniert die Wiederaufnahme? | DM-11, DM-15, DM-16 | Filter und Rücksprung erhalten; Fokus nachvollziehbar; Fehler zerstören keine vorhandenen Inhalte. |
| Bleibt der Umfang richtig? | DM-19, DM-21 | Handy-Aufnahme und Desktop-Schreibplatz getrennt; nur synthetische Beispiele. |
| Stimmt der Nachweis? | DM-22 | Statische Prüfung, Sichtprüfung, Interaktion und Produktintegration getrennt dokumentiert. |

Eine sinnvolle, reversible Detailentscheidung wird selbstständig getroffen. Abweichungen von SOLL-Regeln erhalten Regel-ID und sachlichen Grund. Explizite Nutzergrenzen werden nicht unter dem Begriff «Polish» verändert. Das Manifest hebt weder Zugriffssperren noch Ausführungs- oder Veröffentlichungsgrenzen auf.

### Zusätzlicher Pflichtnachweis für Admin-Seiten

- [ ] `admin/ADMIN_BLUEPRINTS.md` Version 1.0, Register, Funktionsinventar und einschlägige Abnahmefälle gelesen.
- [ ] ADM-/ABP-IDs im Workerauftrag; ABP-00 und genau ein Haupt-Blueprint verwendet.
- [ ] Alle echten Ziele, Aliase, Unterfunktionen, Rechte und getrennten Speichergrenzen abgeglichen.
- [ ] Vertragsprüfung gegen den aktuellen Checkout (`npm run design:admin`); zusätzliche Routingorte unabhängig inventarisiert.
- [ ] Sämtliche deklarierten Zustände einschliesslich fachlicher Schreib-/Konfliktzustände mit tatsächlichen Nachweisen; `planned/not_run` nicht als Umsetzung ausgegeben.
- [ ] Bestehende gerenderte Design-/Funktionstests und unabhängiger Review mit Commitbindung ausgeführt oder konkret als offen ausgewiesen.

Verwende dazu [AGENT_ADMIN_AUFTRAG_VORLAGE.md](admin/AGENT_ADMIN_AUFTRAG_VORLAGE.md). Der Registertest ersetzt keine Rechte- oder Browserabnahme.

## 4. Prüfstatus ohne Vermischung

| Status | Zulässige Aussage |
|---|---|
| `passed` | Die benannte Prüfung wurde tatsächlich ausgeführt und ihre Evidenz liegt vor. |
| `failed` | Die Prüfung wurde ausgeführt und der erwartete Zustand nicht erreicht. |
| `partial` | Nur ein benannter Teilumfang ist geprüft; offene Anforderungen sind ausgewiesen. Kein Gesamt-PASS. |
| `not_run` | Keine Ausführung; ein Testskript oder eine Testbeschreibung allein ist kein Nachweis. |
| `blocked` | Eine konkrete fehlende Voraussetzung verhindert die Ausführung; Ursache und verbleibende Prüfung benennen. |
| `not_applicable` | Ein Kriterium ist für diesen eng beschriebenen Change nicht anwendbar; Grund angeben. Kein stiller Verzicht auf bestehende Pflichtprüfungen. |

Ein Screenshot belegt eine gerenderte Ansicht. Er belegt keine korrekte Speicherung, Berechtigung oder Hintergrundverarbeitung. Ein generiertes Designbild belegt weder Rendering noch Interaktion. Statische Kontrastberechnungen ersetzen die Prüfung der tatsächlichen zusammengesetzten Oberfläche nicht.

## 5. Pflichtteil im Abschlussbericht

```text
Manifest: 1.2
Designreferenz: B1 bestätigt; B2 ausdrücklich verworfen
Governance: Pfad, tatsächlich gelesene Version / Revision
Betroffene Regeln: DM-…
Geänderte Ansichten und Komponenten: …
Aufgaben der betrachteten Personas: …
Verwendete / zentral ergänzte Tokens: …
Erhaltene Fachfunktionen: …
Statische Prüfung: Status, Befehl/Artefakt, Ergebnis
Gerenderte Sichtprüfung: Status, Theme/Viewport/Artefakt
Interaktionsprüfung: Status, konkrete Abläufe/Artefakt
Produktintegration: Status, getesteter Commit/Umgebung
Unabhängiger Review: Status, Reviewer, Runde, Evidenz und offene Findings
Verbleibende Abweichungen: Regel-ID, Grund, Folgearbeit
```

Die bestehenden Repository-Gates und das geforderte `WP-REPORT` bleiben erhalten. Vor einer tatsächlichen Veröffentlichung muss der Integrator den Patch gegen den dann aktuellen Entwicklungsstand prüfen. Eine lokale Datei allein macht den Vertrag noch nicht in fremden Checkouts oder nicht eingebundenen Agentensystemen wirksam.
