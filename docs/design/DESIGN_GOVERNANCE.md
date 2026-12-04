# Ploudrli – Design-Governance für Coding-Agenten

**Stand:** 4. Dezember 2026  
**Version:** 1.1 – flache Zielgestaltung und getrennte Rollen für Navigation und operative Aktionen  
**Status:** Governance und Vorlagen vorbereitet; keine behauptete Repository-Integration, keine ausgeführten Browser-Audits, kein Push und keine Produktionseinführung  
**Vorgesehener Repository-Pfad:** `docs/design/DESIGN_GOVERNANCE.md`  
**Grundlage:** vollständig eingearbeitete Nutzervorlage «Design-Governance für Coding-Agenten: Design-Regeln, Prüf-Loops und Praxis-Muster», die vorliegenden Ploudrli-Ansichten, das Design-Manifest mit 22 DM-Regeln sowie der verifizierte Token- und Agentenbestand

## 0. Zweck, Geltung und Autorisierung

Dieses Dokument regelt, wie Coding-Agenten das vorhandene Ploudrli-Design umsetzen und prüfen. Es erhält das fünfstufige Modell der Nutzervorlage: verbindliche Quellen und Baselines, Prävention, deterministische Gates, unabhängiges visuelles Review sowie begrenzte Korrekturschleifen und Regression. Ziel ist eine nachvollziehbar konsistente Oberfläche, die im bestehenden Produktumfang zuverlässig funktioniert.

**Gestalterische Quellen sind ausschliesslich `docs/design/DESIGN_MANIFEST.md` und `static/css/tokens.css`.** Dieses Governance-Dokument definiert den Arbeits- und Prüfprozess. Es eröffnet keine zweite Palette, Typografieskala oder Sammlung konkurrierender Komponentenregeln. Die Anti-Slop-Liste und Prüfkriterien verweisen auf die DM-Regeln des Manifests. Neue gestalterische Entscheidungen werden zuerst dort und gegebenenfalls in der zentralen Tokenquelle integriert.

`clinic-spec/CLAUDE.md` bleibt fachlich übergeordnet. Root-`AGENTS.md`, der Worker-Vertrag und die bestehenden Release-Gates bleiben wirksam. Das Dokument ersetzt weder Architektur noch fachliche Zustände, Berechtigungen oder Release-Prozesse. Die aktuellen ausdrücklichen Nutzeranweisungen gelten innerhalb dieses Auftrags.

**Aktuelle Designentscheidung:** Der Nutzer wünscht die flache Gestaltung der ersten Polish-Runde mit durchdachterer Hierarchie. `docs/design/DESIGN_KORREKTUR.md` hält die Entscheidung fest. `docs/design/references/B1_Ziel_Flach.webp` ist die positive Referenz. `docs/design/references/B2_Verworfen_Kastenheader.webp` zeigt den verworfenen Entwurf und darf nicht als Ziel interpretiert werden. Die Marke steht frei; Hauptreiter sind flache Textnavigation mit aktiver Bordeaux-Unterlinie; Kontozugang erfolgt über den Avatar ohne zusätzliches Rechteck; Aufnahmetitel öffnen Datensätze ohne gerahmte Buttonfläche. Operative Aktionen behalten ihre sichtbare Buttonform. Alle bedienbaren Ziele behalten 44/48 px und sichtbaren Fokus. Eine native Buttonsemantik erzwingt keine rechteckige Buttonoptik.

### 0.1 Bereits beauftragte Einrichtung

Der aktuelle Nutzerauftrag autorisiert, die Governance einzufügen, die Designsprache verbindlich zu verankern, die vorgesehenen Manifest-/Tokenpräzisierungen umzusetzen und die notwendigen Agenten-Einstiege, Prüfstruktur und Baselinevorbereitung anzulegen. Dafür ist keine erneute routinemässige Zustimmung erforderlich. Unvermeidbare lokale Implementierungsdetails innerhalb dieses Umfangs werden begründet entschieden und dokumentiert.

Diese Autorisierung ist auf den aktuellen Auftrag bezogen. Ein späterer gewöhnlicher UI-Auftrag erlaubt nicht, Regeln abzusenken, Assertions zu entfernen, problematische Prüffälle auszuschliessen oder Baselines stillschweigend zu ersetzen, nur damit die Prüfung besteht. Ein tatsächlich neuer fachlicher Umfang, eine nicht autorisierte externe Aktion oder ein unauflösbarer Vorgabenkonflikt wird konkret benannt. Unabhängige Arbeiten laufen weiter. Es gibt keinen zusätzlichen allgemeinen Freigabeprozess für jede Komponente oder jeden CSS-Wert.

Eine Integrationsdatei oder ein Patch bedeutet noch nicht, dass das Repository geändert oder die Regeln von späteren Agenten gelesen wurden. Die Übergabe an Claude Code erfolgt als eigener konkreter Arbeitsauftrag. Vorlagen werden erst nach ihrer Anpassung und überprüfbarer Ausführung zu belastbaren Gates.

### 0.2 Produktumfang

Ploudrli ist die vorhandene webbasierte Diktier- und Schreibanwendung. **Das Handy bleibt Aufnahmebegleiter, der Desktop bleibt Schreibarbeitsplatz.** Die vorliegenden Arbeiten betreffen Aufnahmen, Arbeitsliste, Aufnahme-Detail mit Quelle und Dokument, Aufnahme auf dem Handy sowie den bestehenden Ablageanschluss.

Die generische Nutzervorlage erwähnte Chat zum Transkript, Sprechererkennung, Sprecher-Chips, Streaming und bestimmte Uploadfunktionen. Diese Erwähnung erweitert Ploudrli nicht. Solche Komponenten und Prüffälle werden nur aufgenommen, wenn ihre tatsächliche Existenz und Relevanz im bestehenden beauftragten Umfang nachgewiesen ist. Andernfalls stehen sie im Inventar als **nicht anwendbar – kein neuer Produktumfang**. Gleiches gilt für angenommene Routen, APIs, Bibliotheksversionen und `data-testid`-Selektoren.

### 0.3 Geltungsbereich und Nachweisstatus

Der Prozess gilt für Änderungen an Produkt-Templates, Komponenten, Styles, Icons, UI-Texten und ihrem sichtbaren Verhalten. Reine Backend-Änderungen ohne Auswirkung auf diese Bereiche benötigen keinen visuellen Durchgang; ihre bestehenden fachlichen Tests bleiben erforderlich. Geteilte Tokens oder Komponenten können mehrere Ansichten betreffen und erweitern deshalb den prüfrelevanten Umfang.

| Status | Bedeutung |
|---|---|
| `passed` | Der benannte Check wurde tatsächlich ausgeführt und seine festgelegten Bedingungen sind erfüllt. |
| `failed` | Der Check wurde ausgeführt und hat eine Verletzung festgestellt. |
| `not_run` | Der Check wurde nicht ausgeführt. |
| `blocked` | Eine konkrete notwendige Voraussetzung fehlt. |
| `not_applicable` | Der Check betrifft den belegten Änderungsumfang nicht; Grund ist angegeben. |
| `partial` | Nur ein ausdrücklich benannter Teil ist implementiert oder geprüft; kein vollständiges Gate-PASS. |

Leere Auswahl, fehlender Browser, fehlende Fixture, fehlender Selektor oder ein nicht eingebundenes Skript ergibt niemals `passed`. Konzeptbilder sind Designillustrationen. Gerenderte Screenshots belegen eine Ansicht, aber weder Backend- noch Geräte-, Rechte- oder Speicherfunktionen.

## 1. Typische Ursachen für Gestaltungsabweichungen

Die folgende Tabelle beschreibt praktische Fehlermuster und Gegenmassnahmen. Sie ist eine Arbeitsheuristik, keine gemessene Aussage über die Zuverlässigkeit bestimmter Modelle.

| Ursache | Typisches Symptom | Gegenmassnahme |
|---|---|---|
| Zu viele freie Einzelentscheidungen | Neue Hexwerte, Abstände wie 13 px, zusätzliche Kartenvarianten. | Zentrale Tokens als Schnittstelle; Prüfung neuer Rohwerte im tatsächlichen Codekontext. |
| Vage Stilvorgaben | Beliebige dekorative Gestaltung ohne Bezug zum vorhandenen Produkt. | Manifest mit konkreten DM-Regeln, Anti-Slop-Liste und sichtbaren Alternativen. |
| Kein eindeutiger Sollstand | Änderungen nach Geschmack; Vergleich mit fremden Produkten. | Manifest, Tokens und eigene freigegebene Baselines pro Ansicht und Zustand. |
| Eigenbewertung durch den Ersteller | Der Builder nennt seine Umsetzung gelungen, ohne unabhängigen Abgleich. | Maker-Checker-Trennung mit frischem Review-Kontext. |
| Nur Normalfall geprüft | Kurzer Text funktioniert, lange deutsche Titel oder Fehler nicht. | Tatsächlich unterstützte Zustands-, Viewport- und Theme-Matrix. |
| Nur Bild geprüft | Optisch plausibel, aber Fokus, Rücksprung oder Speicherung falsch. | Verhaltensprüfungen mit festen Erwartungen und realen Ergebnissen. |

## 2. Das Modell mit fünf Schichten

Die Nummerierung 0–4 wird aus der Vorlage beibehalten. Sie beschreibt fünf Schichten. Messbare Bedingungen werden vor dem visuellen Urteil geprüft.

| Schicht | Inhalt | Ergebnis |
|---|---|---|
| **0 – Regeln und Baseline** | Design-Manifest DM-01…DM-22, zentrale Tokens, belegter Produktbestand und Vergleichsbilder. | Klare Referenz und dokumentierter Umfang. |
| **1 – Prävention** | Tokenvertrag, Komponenten-Inventar, Anti-Slop-Liste und kurzer UI-Plan. | Umsetzungsentscheidung ohne zusätzliche beliebige Designlogik. |
| **2 – Deterministische Gates** | Diff-Lint, Computed Styles, Geometrie, Accessibility und Verhaltenstests. | Echte technische Nachweise mit vollständiger Prüfabdeckung. |
| **3 – Isoliertes Vision-Review** | Frischer Checker bewertet standardisierte Bilder gegen Rubrik und Referenz. | Höchstens fünf priorisierte Findings als validiertes JSON. |
| **4 – Begrenzte Korrektur und Regression** | Höchstens drei Vision-Durchläufe, nachvollziehbare Eskalation, eigene Baselines. | Abgeschlossener Nachweis oder präziser Bericht über offene Punkte. |

Die reale Ausführungsdauer eines Reviews ist kein Qualitätsmass. Ein deterministischer Fehler wird an seiner Ursache korrigiert; ein Vision-Modell ersetzt diesen Nachweis nicht.

## 3. Schicht 0 – Regeln, Vorrang und Baseline

### 3.1 Quellen und Repository-Pfade

| Pfad | Rolle und Status |
|---|---|
| `clinic-spec/CLAUDE.md` | Vorhandener, fachlich übergeordneter Arbeitsauftrag. |
| `AGENTS.md` und passende `clinic-spec`-Einstiege | Vorhandener Agenten-, Worker- und Gate-Vertrag; um verbindliche Designverweise zu ergänzen. |
| `docs/design/DESIGN_MANIFEST.md` | Einzige gestalterische Regelquelle, DM-01…DM-22; Teil des vorbereiteten Integrationspakets. |
| `static/css/tokens.css` | Vorhandene kanonische Tokenquelle; helle und dunkle Palette sind belegt. Geometrie-/Typografiepräzisierungen gehören zum aktuellen Integrationsauftrag. |
| `docs/design/DESIGN_GOVERNANCE.md` | Dieses Prozessdokument; neu zu integrieren. |
| `docs/design/AGENT_DESIGN_CHECKLIST.md` | Gemeinsame operative Übergabecheckliste des Integrationspakets. |
| `docs/design/DESIGN_KORREKTUR.md`, `docs/design/references/B1_Ziel_Flach.webp`, `docs/design/references/B2_Verworfen_Kastenheader.webp` | Aktuelle Nutzerentscheidung sowie ausdrücklich positive und negative Referenz; im Repository vorhanden (Herkunft: Übergabepaket `REFERENZEN/`), in den konkreten Arbeitskontext übernehmen und eindeutig kennzeichnen. |
| `docs/design/COMPONENT_INVENTORY.md` | Vorgesehener neuer Inventarnachweis; konkrete Komponentenpfade aus dem Repository ermitteln. |
| `docs/design/DESIGN_DEBT.md` | Vorgesehene Liste bestehender Abweichungen, mit Fundstelle und Umfang. |
| `docs/design/design-exceptions.json` | Vorgesehenes nachvollziehbares Register enger technischer Ausnahmen; keine pauschale Umgehung. |
| `design/baseline/<screen>__<fixture>__<viewport>__<theme>.png` | Vorgesehene eigene Vergleichsbilder. Existenz und Freigabestand werden beim Setup ermittelt. |
| `design/counterexamples/` | Vorgesehene erläuterte Gegenbeispiele, wenn sie ein wiederkehrendes Problem verständlich machen. |
| `scripts/design/design_audit.py` und `scripts/design/design-lint.mjs` | Umsetzung der Vorlagen C (Browser-Audit, Python mit Playwright, Konfiguration `scripts/design/audit.config.json`) und D (Diff-Lint). Die JavaScript-Grundgerüste weiter unten sind die ursprünglichen Vorlagen und werden nicht ausgeführt. |
| `artifacts/design-audit/` | Vorgesehener Ausgabebereich für Berichte und Bilder; keine Baseline und kein Produktcode. |

Die Root-Einstiege für andere Agenten, etwa `CLAUDE.md`, `GEMINI.md` oder ein kompatibler `DESIGN.md`-Verweis, dürfen kurze Weiterleitungen enthalten. Sie kopieren nicht das Manifest und eröffnen keine neue Quelle. Ein neu angelegter Forwarder ersetzt keinen bereits vorhandenen fachlichen Vertrag.

### 3.2 Baselines und Änderungsbefugnis

Manifest und Tokens gehen bei der Gestaltung vor einer Baseline. Eine Baseline zeigt den bisherigen Vergleichsstand, darf aber keinen bekannten Regelverstoss festschreiben. Bereits vorhandene Abweichungen werden in `DESIGN_DEBT.md` dokumentiert und im beauftragten Umfang abgebaut. Neuer Code übernimmt sie nicht als Vorbild.

Die aktuelle ausdrückliche Nutzerentscheidung bestimmt, welche Referenz das Ziel ist. B1 ist die gewünschte flache Gestaltung, B2 der verworfene Kastenheader. Ein Screenshot mit gerahmtem Logo, gefüllten Navigationskacheln oder zusätzlichem Kontorechteck wird dadurch nicht zum Sollstand. Diese Korrektur wird in Manifest, Komponenten und Prüfklassifikation übernommen; sie ist keine Erlaubnis, fachliche Tests zu entfernen.

Der aktuelle Einrichtungsauftrag umfasst das Vorbereiten und Einrichten dieser Baselines. Eine Baseline wird erst als gültig geführt, wenn Herkunft, Commit/Stand, Fixture, Viewport, Theme, Zeitpunkt und Ergebnis der relevanten Gates dokumentiert sind. Generierte Designbilder werden nicht zu Regression-Baselines erklärt. Fehlende Browsernachweise bleiben offen, statt durch Illustrationen ersetzt zu werden.

In späteren Aufgaben wird eine Baseline nach einer beabsichtigten und geprüften UI-Änderung aktualisiert, wenn dieser Umfang vom Auftrag gedeckt ist. Sie darf nicht allein deshalb geändert werden, weil der Bildvergleich fehlgeschlagen ist. Nicht beauftragte Design- oder Prozessänderungen werden als Vorschlag getrennt benannt. Eine konkrete, bereits erteilte Autorisierung wird nicht erneut abgefragt.

### 3.3 Regeländerungen und Änderungsprotokoll

Bei einer begründeten autorisierten Designänderung gilt die Reihenfolge: Manifest/Tokenentscheidung dokumentieren, Komponenten anpassen, notwendige Nachweise erbringen, Baseline nachvollziehbar aktualisieren. Das Änderungsprotokoll nennt Datum, Anlass, betroffene DM-Regeln, Token-/Komponentenauswirkung, Auftrag und Nachweise.

Ein laufender Builder darf keine Regel nachträglich abschwächen, um den eigenen Test oder Review zu bestehen. Ein unvermeidbares Detail innerhalb der bereits geltenden Regeln ist dagegen eine Implementierungsentscheidung, keine neue Freigabeanforderung. Konkrete Widersprüche werden mit beiden Quellen und der minimal betroffenen Arbeit benannt; unabhängige Arbeit wird nicht blockiert.

## 4. Schicht 1 – Design als maschinenlesbarer Vertrag

### 4.1 Kanonische Tokens

Der Bestand verwendet `--brand-*` und `--ui-*`. Neue generische Familien wie `--surface-*`, `--text-*` oder `--speaker-*` werden nicht parallel eingeführt. Wichtige Rollen sind bereits vorhanden beziehungsweise im Integrationspatch festgelegt:

- Fläche und Text: `--brand-canvas`, `--ui-surface`, `--ui-text`, `--ui-text-muted`, `--ui-border`, `--ui-input-border-strong`, `--ui-hover`.
- Aktion und Fokus: `--brand-accent`, `--ui-on-accent`, `--ui-focus`. Der Markenakzent wechselt entsprechend dem vorhandenen Theme zwischen Bordeaux und Rosé.
- Bedeutung: `--ui-success`, `--ui-warning`, `--ui-danger`, `--ui-info` und ihre `-bg`-Gegenstücke. Technische Verarbeitung und fachlicher Arbeitsstand bleiben getrennt; Farben erfinden keine Zustandsübergänge.
- Raum: vorhandene `--ui-space-1/2/3/4/6/8` und ergänzte `--ui-space-10/12/16`; ihr Suffix bezeichnet das Vielfache von 4 px.
- Geometrie: `--ui-radius-xs/sm/md`, `--ui-control-min`, `--ui-target-min`, `--ui-touch-min`, `--ui-header-min`, `--ui-row-min`, Fokus- und Rahmenwerte.
- Typografie: `--ui-font-sans`, `--ui-font-body`, `--ui-font-control`, `--ui-font-meta`, `--ui-font-h1/h2`, Zeilenhöhen und Gewichte.

Die im isolierten Mockup verwendeten `--pl-*`-Namen sind Adapter auf diese Quelle. Im Produkt entstehen daraus keine unabhängig veränderlichen Werte. Tailwind bleibt im vorhandenen Stack; semantische Utilities werden auf dieselben Tokens abgebildet. Kein Frameworkwechsel gehört zu diesem Auftrag.

**Grössen und Gewichte:** Operative Aktionen haben eine sichtbare Buttonfläche. Branding, Seitennavigation und das Öffnen einer Aufnahme besitzen die im Manifest festgelegte flache Navigationsdarstellung; Link- oder Buttonsemantik richtet sich nach dem tatsächlichen Verhalten. Der Kontozugang ist über den Avatar erkennbar und erhält keine zusätzliche Box. Die projektbezogene Zielgrösse beträgt für alle bedienbaren Ziele 44 px auf Desktop und 48 px bei Touch; sichtbarer Fokus ist für alle erforderlich. Operative Labels und Metadaten sind mindestens 14 px, längerer Lesetext 16 px. `--ui-label-min: 12px` dient nur verzichtbaren Vorschau-/Versionsangaben. Pro Produktansicht sind ausschliesslich die beiden Schriftgewichte **400 und 600** zulässig; `--ui-weight-medium`, `--ui-weight-semibold` und `--ui-weight-heading` verweisen im abgestimmten Integrationsstand auf 600. Original-Logos behalten ihre unveränderte Gestaltung und zählen nicht als neu gesetzte UI-Typografie.

### 4.2 Anti-Slop-Liste als prüfbare Anwendung des Manifests

Die Liste konkretisiert das Manifest im Prüfprozess. Ihre Punkte sind mit DM-Regeln verbunden und erhalten keine abweichenden Werte. Neue gestalterische Ausnahmen oder Änderungen werden in der kanonischen Quelle behandelt, nicht nur hier versteckt.

| ID | Regel | Verwendete Alternative | Bezug |
|---|---|---|---|
| AS-01 | Keine neu eingeführten dekorativen Gradients auf Flächen, Buttons oder Text. | Vorhandene flache Flächen und semantischer Markenakzent. | DM-01, DM-07, DM-08 |
| AS-02 | Keine zwecklosen verschachtelten Karten. | Abschnitte, 8-px-Rhythmus und ruhige Trennlinien. | DM-03, DM-07 |
| AS-03 | Keine freien Radien oder Schatten. | Kanonische Radien; vorhandener Schatten gezielt für echte Überlagerung. | DM-01, DM-07 |
| AS-04 | Kein dekorativer Blur, Glow, Neonrand oder Glas-Effekt. | Klare Kontur, geeignete Flächenstufe und lesbarer Kontrast. | DM-07, DM-08 |
| AS-05 | Keine dekorativen farbigen Balken an jeder Karte oder Listenzeile. | Benannter Zustand in der gemeinsamen Statusdarstellung. | DM-08, DM-09 |
| AS-06 | Keine besondere «KI-Optik» für Zusammenfassungen oder automatisch erzeugte Inhalte. | Dieselben Titel-, Text-, Flächen- und Zustandskomponenten wie im übrigen Produkt. | DM-07, DM-08, DM-12 |
| AS-07 | Keine Emojis als Produkt-Icons und keine bunten Iconkacheln. | Vorhandenes Iconset, normalerweise einfarbig über `currentColor`. Original-Logos bleiben erhalten. | DM-01, DM-08 |
| AS-08 | Farbe erhält eine feste Bedeutung. | Akzent für Hauptaktion/aktive Auswahl; Statusfarben für den zutreffenden Zustand. Keine neuen Sprecherfarben ohne belegten Bestand und Auftrag. | DM-08, DM-09 |
| AS-09 | Keine dekorativen Pill-Badges. | Badge nur für einen benannten Status beziehungsweise tatsächlich vorhandene Tags, in der zentralen Variante. | DM-07, DM-08 |
| AS-10 | Höchstens eine dominante Hauptaktion pro Produktansicht. Operative Aktionen bleiben als Buttons erkennbar. | Branding und Datensatzöffnung ohne Buttonrahmen; Hauptnavigation flach mit aktiver Unterlinie; Kontozugang über Avatar ohne zusätzliche Box. Semantik und Optik sind getrennt; alle Ziele behalten 44/48 px und Fokus. | DM-06, DM-17 |
| AS-11 | Keine Marketing-Heros, beliebigen Featurekarten oder auftragslosen Kennzahlkacheln in Arbeitsansichten. | Breite Listen und klar gegliederte Schreibflächen. Freie Fläche darf frei bleiben. | DM-02, DM-10 |
| AS-12 | Nur definierte Typografiestufen, ausschliesslich die beiden zulässigen Gewichte 400/600; keine gesperrten Versalien als Dekoration. | Hierarchie aus Grösse, Gewicht, Position und Gruppierung. | DM-04, DM-05 |
| AS-13 | Kein beliebiger zusätzlicher Weissraum allein für einen gefälligen Bildeindruck. | Gemeinsame Abstände und nachvollziehbare Aufgaben- beziehungsweise Lesebreite. | DM-02, DM-03, DM-10 |
| AS-14 | Keine erfundenen Untertitel, Begrüssungsfloskeln, Zahlen oder Fülltexte. | Vorhandene fachliche Strings oder ausdrücklich beauftragte, zutreffende Mikrocopy; klar synthetische Beispiele. | DM-13, DM-14, DM-21 |
| AS-15 | Keine Zieranimation, kein Hover-Scale, Bounce oder dekoratives Einblenden. | Nur notwendige Zustandsübergänge, unter Beachtung vorhandener Bewegungspräferenzen. | DM-15, DM-16 |
| AS-16 | Kein neues CSS oder UI-Bauteil ohne Inventarprüfung. | Bestehende Komponenten erweitern; unvermeidbare neue Variante begründen. | DM-01, DM-22 |
| AS-17 | Keine unkontrollierten `!important`-Regeln oder Produkt-Inline-Styles. | Gemeinsame Klassen/Tokens; eng begründete dynamische Werte und technisch notwendige Ausnahmen nachvollziehbar registrieren. | DM-01, DM-15 |
| AS-18 | Kein Nachbauen oder Ersetzen der vorhandenen Wort-/Bildmarke durch ähnliche CSS- oder KI-Grafiken. Keine zusätzliche Logo-Schaltflächenbox. | Unveränderte originale Markenassets mit belegter Herkunft frei im Header platzieren. | DM-01, DM-21, DM-22 |

Originale Markenassets werden nicht zur Erfüllung eines generischen Farb-Lints umgefärbt. Generierte Styles, Frameworkcode und Prüfharness-Annotationen benötigen einen engen technisch belegten Prüfumfang. Das ist keine pauschale Freistellung beliebiger Produktdateien.

### 4.3 Komponenten-Inventar

Vor dem Einbau wird das tatsächliche Repository durchsucht. Der Inventareintrag enthält Komponente, Quellpfad, bestehende Varianten, Zustände, Tokenrollen, erlaubte Aktionen, Verwendung, Prüffälle und bekannte Designschulden. Eine Route oder ein Selektor wird erst nach Beobachtung eingetragen. Jedes bedienbare Prüfziel wird anhand seines tatsächlichen Verhaltens als operative Aktion, Navigation, Kontosteuerung oder Eingabefeld klassifiziert. Ein HTML-Tagname genügt dafür nicht: Ein Button kann einen Reiter wechseln; das Öffnen einer Aufnahme ist Navigation. Ein Kontomenü ist eine eigene Avatarsteuerung.

| Komponente / Bereich | Relevante Zustände | Umgang mit dem Bestand |
|---|---|---|
| Aufnahmeeintrag / Tabelle | Normal, Fokus, ausgewählt sofern vorhanden, Verarbeitung, Fehler, langer Titel, unbekannte Dauer. | In den gelieferten Desktop-Ansichten sichtbar; tatsächliche Komponentenpfade ermitteln. Das Öffnen über den Titel ist flache Datensatznavigation ohne Buttonrahmen. |
| Marke / Hauptnavigation / Kontozugang | Normal, aktiver Reiter, Fokus, geöffnetes Kontomenü. | Marke frei, Reiter mit Unterlinie, Avatar ohne zusätzliche Box. Hitflächen und Fokus unabhängig von der sichtbaren Grafik prüfen. |
| Arbeitsliste | Normal, unzugeteilt, zugeordnet, Bearbeitung, Nulltreffer, Fehler. | Sichtbarer Bestand; Zuständigkeit und Zugriff nicht pauschal koppeln. |
| Statusdarstellung | Tatsächlich vorhandene Bearbeitungs- und Verarbeitungszustände, neutrale unbekannte Werte. | Keine generischen `queued/done`-Zustände erfinden. |
| Aufnahme-Steuerung | Bereit, läuft, pausiert, Mikrofonzugriff fehlt, unterbrochen, gesichert. | Mobile Aufnahme bleibt konzentrierte Aufgabe. |
| Audioplayer | Pausiert, spielt, lädt, Fehler; relevante Dateilängen. | Das tatsächlich unterstützte Verhalten prüfen; Mockup ohne Ton beweist keine Audiofunktion. |
| Quelle / Transkription | Vorhanden, kurz, lang, in Erstellung, fehlgeschlagen. | Segmentklick und aktive Zeitmarkierung nur prüfen, wenn im Ist unterstützt. |
| Zusammenfassung | Leer/zu kurze Quelle, wird erstellt, vorhanden, Fehler, nicht mehr zur Quelle passend sofern unterstützt. | Fehlende Erwähnung nicht als fachliche Negativaussage ausgeben. |
| Dokument | Entwurf, Bearbeiten, ungespeicherte Änderung, Speichern, bestätigt, Fehler/unklarer Ausgang. | Original, Ableitung und Bearbeitung bleiben unterscheidbar. |
| OpenCloud-Ablage | Arbeitsbereichwahl, Ordnerwahl, ungültiges Ziel, Speichern, Erfolg, Fehler. | Bestehender Anschluss; keine nicht belegte Schnittstelle behaupten. |
| Login/Konto | Bestehende Anmeldung, Aktivierung, Fehler, Identität. | Nur soweit beauftragte Ansicht betroffen; kein neuer Authentisierungsablauf. |
| Dialog, Dropdown, Hinweis, Formular | Normal, Fokus, deaktiviert, beschäftigt, Fehler und Rückkehr. | Bestehende Primitive wiederverwenden. |
| Upload, Tags, Sprecher-Chips, Chat, Streaming, Settings/Admin | Nur tatsächlich vorhandene Varianten im relevanten Auftrag. | Ohne Bestandsnachweis nicht anwendbar; keine Erweiterung durch dieses Dokument. |

### 4.4 UI-Plan vor dem ersten Code

Der Builder nennt kurz:

1. Ansicht, Aufgabe, einschlägige Persona-Situation und Baseline oder deren Fehlen.
2. Manifestversion und umgesetzte DM-Regeln.
3. Wiederverwendete Komponenten und originale Assets.
4. Kanonische Tokenrollen.
5. Unvermeidbare neue Styles oder Varianten samt konkretem Grund.
6. Betroffene Zustände, Viewports, Themes und Verhaltensprüfungen.
7. Tatsächliche Integrationsbasis, relevante Bestandsrisiken und nachweisbare Einschränkungen.

Der Plan ist verpflichtende Vorbereitung, kein routinemässiges Stoppsignal. Neue lokale Varianten im beauftragten Umfang dürfen nach Inventarprüfung begründet umgesetzt werden. Ein fachlich neuer Umfang oder eine echte Änderung der verbindlichen Regeln wird anhand der bestehenden Autorisierung behandelt.

## 5. Zustands-, Viewport- und Theme-Matrix

### 5.1 Tatsächlich unterstützte Ansichten

Das Inventar verwendet verständliche Prüf-IDs, beispielsweise `recordings`, `worklist`, `recording-detail`, `mobile-recording` und `opencloud-save`. Diese Namen sind Prüflabels, keine Behauptung vorhandener URLs. Der jeweilige tatsächliche Hash-Pfad, die Route, der Bereitschaftsselektor und der Nachweis der geladenen Fixture werden aus dem Projekt ermittelt.

Login, Einstellungen, Administration, Upload oder weitere vorhandene Ansichten werden nur aufgenommen, wenn die Änderung sie tatsächlich berührt. Ein reines Backendpaket wird nicht künstlich zu einer vollständigen UI-Prüfung erweitert.

### 5.2 Fixtures

Fixtures enthalten ausschliesslich synthetische Daten. Sie sind reproduzierbar auswählbar und weisen nach, dass wirklich der angeforderte Zustand geladen ist. Ein beliebiger Queryparameter `?fixture=…` wird nicht vorausgesetzt. Seed-Skript, bestehender Testadapter oder eine isolierte Vorschau werden an den tatsächlichen Stack angepasst.

| Fixture | Vorgesehener Inhalt im bestehenden Umfang |
|---|---|
| `default` | Realistische kurze Liste mit verschiedenen Aufnahmearten, zwei nachvollziehbaren Arbeitsaufträgen, Quelle und Dokument. Personen und Fälle erfunden. |
| `empty` | Echte leere Liste beziehungsweise fehlender Inhalt; von Nulltreffern unterschieden. |
| `no-results` | Geladene Liste mit Filtern ohne Treffer, aktive Kriterien sichtbar und entfernbar. |
| `processing` | Vom Produkt unterstützte Stufen laufender Text-/Zusammenfassungserstellung. Speicherung und Verarbeitung bleiben getrennt. |
| `failed` | Mehrzeiliger technischer Fehler, Wiederholung soweit zulässig, vorhandener Inhalt bleibt erhalten. |
| `short-source` | Sehr kurze Quelle wie eine kurze Bestätigung, die keine ausführliche fachliche Zusammenfassung trägt. |
| `stress` | Lange deutsche Titel, lange Teamnamen, untrennbarer Titel mit 140 Zeichen, lange Quelle, viele synthetische Listeneinträge innerhalb der tatsächlichen Produktgrenzen. 300 Einträge sind ein mögliches Testvolumen, kein behauptetes Produktlimit. |
| `edit-unsaved` | Belegte Bearbeitungsfunktion mit ungespeicherten Änderungen und Rückkehr/Abbruch. |
| `recording-interrupted` | Unterbrechung der mobilen Aufnahme, soweit im vorhandenen Testsystem reproduzierbar. |
| `streaming` | Nur falls bereits unterstützt; eingefrorener Zwischenstand. Sonst begründet nicht anwendbar. |

Deutsche Stresstexte bleiben Bestandteil: «Benachrichtigungseinstellungen», «Transkriptionswarteschlange», «Zwischenspeichern», «Zusammenfassungsvorlagenverwaltung» und lange zusammengesetzte Team-/Dokumentbezeichnungen. Der in der generischen Vorlage genannte Begriff «Sprecherzuordnungsvorschläge» ist höchstens ein synthetischer Belastungstext, kein Beleg für eine Sprecherfunktion.

### 5.3 Viewports und Themes

| Prüf-ID | CSS-Viewport | Eingabemodus / Zweck |
|---|---:|---|
| `desktop-1440` | 1440 × 900 | Regulärer Desktop, Pointer/Tastatur. |
| `desktop-1920` | 1920 × 1080 | Breite Arbeitsfläche; keine unbeabsichtigte schmale Zentrierung. |
| `tablet-820` | 820 × 1180 | Touch; 48-px-Projektgrenze. |
| `mobile-390` | 390 × 844 | Touch und konzentrierter Aufnahmeablauf. |

Jeder einschlägige Fall wird in `light` und `dark` erfasst. Die vorhandene Theme-Steuerung über die realen Produktmechanismen wird verwendet; `colorScheme` allein setzt bei Klassen-/Attributsteuerung das Theme nicht zuverlässig.

Der Builder prüft die betroffenen Ansichten mindestens mit `default` und `stress` in den einschlägigen Viewports/Themes. Dazu kommen die durch die Änderung berührten besonderen Zustände. Vor dem abschliessenden Integrationsgate läuft die vollständige **anwendbare** Matrix des betroffenen gemeinsamen Bausteins beziehungsweise Auftrags. Inkompatible Kombinationen werden im Inventar begründet ausgeschlossen, nicht stillschweigend übersprungen. Eine Nullauswahl ist ein Konfigurationsfehler.

## 6. Schicht 2 – deterministische Prüfung vor dem Vision-Review

Die Gates 1–3 werden ausgeführt, bevor das isolierte Vision-Review beginnt. Ein technisch fehlgeschlagener oder blockierter Check wird nicht durch ein gefälliges Bild ersetzt. Bestehende Projekt- und Release-Gates bleiben zusätzlich bestehen.

### 6.1 Gate 1 – Static Checks auf dem tatsächlichen Diff

Der Linter prüft neue beziehungsweise geänderte UI-Inhalte. Er erkennt rohe Farben ausserhalb der kanonischen Quelle, nicht erlaubte Tailwind-Paletten beziehungsweise freie Stylewerte, dekorative Effekte, unbegründete Inline-Styles/`!important`, neue komponentenartige Dateien ohne Inventarbezug sowie Abweichungen vom gemeinsamen Typografie-/Raumvertrag.

Die Integrationbasis wird ausdrücklich angegeben und im Bericht als Commit plus `git merge-base` mit dem Arbeitsstand festgehalten. Aktuell ist `dev` der Entwicklungs-/Integrationszweig. `origin` bezeichnet historisch das upstream Speakr-Repository; `origin/main` ist deshalb kein pauschaler Vergleichsdefault. Remote- und Zweigbezeichnungen werden zuerst im vorhandenen Arbeitsstand geprüft. Kein Merge/Rebase/Cherry-Pick vom historischen Upstream wird dadurch autorisiert.

**Pflichtanforderungen für die Anpassung von Vorlage D:**

- Syntaxkontext berücksichtigen: CSS-Wert, HTML-Fragment-ID, SVG-Originalasset, Codebeispiel und Kommentar sind verschieden. Eine Zeile mit `href` darf nicht pauschal von allen Farbfunden ausgenommen werden.
- Mehrzeilige Deklarationen und Vue-/Template-/JS-Kontexte über geeignete bestehende Parser oder eine begründet begrenzte, nachgewiesene Abdeckung behandeln. Die Regex-Vorlage ist keine vollständige Syntaxanalyse.
- Diff-Kontextzeilen in der neuen Zeilennummer mitzählen; Löschzeilen nicht. Umbenennungen, neue unversionierte Dateien, Staging und Working Tree nachvollziehbar abdecken.
- Alle `design-lint-ignore`-Angaben protokollieren. Jeder unterdrückte Befund braucht eine enge Regel-ID, Fundstelle, Grund und nachvollziehbare Quelle der Ausnahme. Ein beliebiger Kommentar schaltet keine ganze Datei aus.
- Original-Logoausnahmen über tatsächlich inventarisierte Assetpfade und bei Bedarf Hashes belegen. Keine freie Freistellung ganzer neuer Assetverzeichnisse.
- Zulässige dynamische Werte wie ein tatsächlicher Fortschritt werden semantisch geprüft und begrenzt; ein Inline-Style darf dadurch nicht beliebige zusätzliche Rohfarben enthalten.
- Tokenänderungen werden separat gelistet und gegen Manifest sowie Auftrag geprüft. Die kanonische Datei ist für Farbdeklarationen zulässig, aber kein ungeprüftes Schlupfloch für Regeländerungen.
- Keine passenden Dateien oder keine hinzugefügten prüfbaren Zeilen ergibt `not_applicable` mit Grund, kein unbelegtes UI-Gate-PASS.

### 6.2 Gate 2 – Computed Styles, Geometrie und Accessibility

CSS-Quellwerte allein belegen nicht die gerenderte Darstellung. Das Audit prüft tatsächliche DOM-Zustände, den angewendeten Theme-Vertrag und Computed Styles.

| Prüfung | Verbindliche Erwartung |
|---|---|
| Horizontales Overflow | Kein unbeabsichtigter Seitenoverflow. Fachlich erforderliche innere Scrollbereiche sind ausdrücklich begründet. |
| Text-Clipping | Operative Titel, Labels, Aktionen und Status bleiben zugänglich. Bewusstes Ellipsis braucht eine zugängliche vollständige Bezeichnung und darf nicht pauschal jeden Clip freistellen. Vertikale Clips und Zeilenbegrenzung mitprüfen. |
| Überlappung | Relevante interaktive Ziele, feste Leisten, Dialoge und Menüs verdecken einander nicht unzulässig. Sichtbarkeit, Stapelkontext und absichtliche Überlagerungen berücksichtigen. |
| Aktionsdarstellung und Klassifikation | Nur operative Aktionen benötigen Buttonrahmen oder Füllung. Branding und Datensatzöffnung bleiben ohne Buttonrahmen; Hauptreiter flach mit Unterlinie; Kontozugang über Avatar ohne zusätzliche Box. Native Buttonsemantik bestimmt die Optik nicht. Das Inventar und getrennte Prüfselektoren verhindern Fehlklassifikation. |
| Zielgrösse | Unter 44 px Desktop beziehungsweise 48 px Touch ist für bedienbare Prüfziele ein Projektfehler. Das gilt auch für Navigation, Datensatzöffnung und Kontozugang. Keine Vermischung der sichtbaren Icon-/Avatargrösse mit der tatsächlichen Trefferfläche. |
| Schriftgrösse/Gewicht | Operative Metadaten/Labels mindestens 14 px; Lesetext 16 px; ausschliesslich 400/600. Originale Wortmarken bleiben unverändert. |
| Fontstrategie | Inter, Segoe UI, system-ui und sans-serif sind zugelassen. Kein externer Fontload für diesen Feinschliff; kein automatischer Fehler allein wegen zugelassenem Fallback. |
| Tokenwerte | Repräsentative, tatsächlich vorhandene Elemente werden gegen ihre semantischen Tokens geprüft. Kein Match ist Fehler, nicht bestandene Assertion. |
| Fokus | Sichtbar, vollständig erkennbar, sinnvolle Reihenfolge und Rückkehr. Keine verdeckte Fokusaktion hinter festen Leisten. |
| Accessibility | `axe-core` nach installiertem Regelbestand und vereinbartem WCAG-Prüfumfang; serious/critical sind Fehler, übrige Befunde nachvollziehbar bewerten. Automatisierung ersetzt keine vollständige Konformitätsprüfung. |

**Zusätzliche Pflichtanforderungen für Vorlage C:**

- Ohne gültige Konfiguration, passende Auswahl, geladene Fixture, eindeutige Bereitschafts-/Rootselektoren und echte Prüffälle endet das Audit fail-closed. Null Kombinationen können kein PASS ergeben.
- `targetSelector` erfasst alle bedienbaren Prüfziele, `actionSelector` ausschliesslich operative Aktionen und `navigationSelector` Navigation einschliesslich Branding und Datensatzöffnung. Die tatsächlich beobachteten Selektoren werden je Prüffall inventarisiert, nicht aus pauschalen Taglisten abgeleitet. Ein `targetInventory` nennt für jedes Ziel Rolle, Darstellung und Beleg; Doppelklassifikation, nicht erfasste oder widersprüchlich zugeordnete Ziele sind Fehler.
- Kontosteuerung und Eingabefelder sind eigene Inventarrollen. Für den Kontozugang benennt `visualSelector` das tatsächliche Avatar-Element. Die Vorlage verlangt dort keine weitere rechteckige Buttonfläche. Alle Rollen erhalten die Grössenprüfung; sichtbarer Fokus und reale Bedienpfade bleiben für alle zu belegen. Das Rollen-Inventar ist zusätzlich gegen das tatsächliche Verhalten zu prüfen; eine selbst gewählte Rollenbezeichnung allein beweist es nicht.
- Die flache Referenz wird auch an Wrappern und Pseudoelementen geprüft. Ein Rahmen am Elterncontainer darf die Logo-, Navigations- oder Avatar-Regel nicht umgehen. Das generische Grundgerüst deckt diese Fälle noch nicht vollständig ab und bleibt deshalb `partial`.
- Die tatsächlich geladene Fixture muss nachweisbar sein. Ein geänderter URL-Parameter allein belegt keinen Zustandswechsel.
- Font-Family im CSS und `document.fonts.check()` beweisen nicht, welcher Font einzelne Glyphen rendert. Die Prüfung bewertet den zugelassenen Stack und ergänzt nötigenfalls browserspezifische Evidenz. Sie behandelt zugelassenes Segoe UI/system-ui nicht als Fehler.
- `axe`-Tags werden gegen die installierte Version und den gewünschten Regelumfang inventarisiert. Nur `wcag2a`/`wcag2aa` zu wählen beweist keine Prüfung aller neueren Kriterien. Fehlende Tags oder Regeln werden als Abdeckungslücke benannt.
- Alle vorgesehenen Fälle und Assertions müssen tatsächlich durchlaufen. Unerreichbare Selektoren, fehlende Regionen, ausgelassene Fälle und vorzeitig abgebrochene Audits werden im Bericht sichtbar.
- Die einfache Überlappungsheuristik der Ursprungsquelle wird nicht blind verwendet: Rechtecke können sich legitim überlagern, unsichtbare Ziele können trotz Fläche existieren, Portal-/Modalzustände benötigen eigene Prüflogik.
- Screenshots werden stabilisiert: relevante Zustandsanimationen für die Aufnahme deaktivieren, Uhr bei Bedarf mit belegter Bibliotheksfunktion fixieren, tatsächliche Bereitschaft und Fonts abwarten. Nicht pauschal auf `networkidle` verlassen.
- Der Prüfharness darf für Annotationen eigene Rahmenfarben und Inlinepositionen verwenden. Diese Werkzeugdarstellung wird nicht als Produktcode in das Design übernommen.

### 6.3 Gate 3 – Verhaltenstests

Auswahl und Erwartungen folgen dem tatsächlichen vorhandenen Funktionsumfang. Relevante Beispiele für Ploudrli:

- Filter, Sortierung und Listenposition bleiben beim Öffnen und Zurückkehren erhalten.
- Zugriffshinweis, Zuständigkeit, Verarbeitung und Bearbeitung behalten ihre jeweiligen Bedeutungen.
- «Dokument bearbeiten» ändert das richtige Objekt; Quelle und manuelle Bearbeitung werden nicht unbemerkt überschrieben.
- Speichern zeigt nur bei belegtem Erfolg einen Erfolg. Fehler und unklarer Ausgang erhalten passende Folgen; wiederholtes Auslösen verursacht keinen unbeabsichtigten Doppelvorgang.
- Verarbeitung aktualisiert den vorgesehenen Bereich, ohne Fokus, Bearbeitungsstand oder Audioposition unbeabsichtigt zurückzusetzen.
- Tastaturbedienung, sichtbarer Fokus, Dialogabschluss und Fokus-Rückkehr funktionieren. Leertaste steuert den Player nur im vorgesehenen Fokuskontext, nicht beim Schreiben in einem Textfeld.
- Mobile Aufnahme zeigt ihren tatsächlichen Zustand und verarbeitet Pause, Beenden, fehlenden Mikrofonzugriff und unterstützte Unterbrechungsfälle nachvollziehbar.
- OpenCloud-Speichern verwendet das tatsächliche Ziel und erklärt die Zugriffsfolge einer Kopie.
- Themewechsel und seine Speicherung werden entsprechend dem vorhandenen Produktvertrag geprüft; keine neue Persistenzfunktion wird angenommen.

Die generischen Ausgangsbeispiele – Segmentklick setzt Audiozeit, aktive Segmente werden verfolgt, Sprecherumbenennung, Uploadabbruch und Streaming – bleiben als mögliche Prüfmuster erhalten, **soweit im Bestand unterstützt**. Sie sind ohne diesen Nachweis nicht Teil des Implementierungsauftrags. Geräte, Fusspedale und externe Integrationen benötigen weiterhin ihre vorhandenen realen Nachweise; ein Mockup beweist sie nicht.

## 7. Praxis-Muster für den visuellen Review-Loop

### Muster 1 – Nummerierte Markierungen

Je Kombination entstehen ein sauberer Screenshot für Gestaltung und ein annotierter Screenshot für eindeutige Fundstellen. Die Mapping-Datei verbindet höchstens 40 sichtbare Markierungen mit tatsächlichen Selektoren; Wiederholungen werden auf die ersten drei relevanten Beispiele begrenzt. Der Selektor muss im aufgenommenen Zustand eindeutig sein. Eine rein erfundene `data-testid`-Bezeichnung ist kein Nachweis.

Die Markierungen helfen der Verständigung. Sie sind kein Beleg für eine gemessene Verbesserung der Reviewqualität. Vor breiter Verwendung werden wenige echte Änderungsfälle beurteilt.

### Muster 2 – Baseline neben Ist und Diff

Ein Vergleichsbild zeigt links die gültige Baseline, in der Mitte den aktuellen Render und rechts eine Pixel-Diff-Ansicht. Die Diff-Fläche hilft, unbeabsichtigte Änderungen zu finden; sie bewertet weder fachliche Richtigkeit noch Ästhetik automatisch. Bei einer neuen Ansicht ohne Baseline prüft der Checker gegen Manifest, Tokens und Auftrag und vermerkt den fehlenden Vergleichsstand. Es wird keine künstliche Baseline erzeugt.

### Muster 3 – Ausschnitte statt unlesbarer Ganzseiten

Ein Viewportbild zeigt die Hierarchie. Relevante Ausschnitte zeigen Player, Quelle, Dokument, Filter oder Ablagedialog in lesbarer Auflösung. Regionen werden im Inventar auf tatsächliche Elemente abgebildet. Eine lange Textseite wird nicht allein als stark verkleinertes Ganzseitenbild beurteilt.

### Muster 4 – Deutscher Stressfall

Die Stress-Fixture läuft für betroffene Komponenten mit. Lange deutsche Wörter, mehrzeilige Fehlermeldungen, lange Titel und Teamnamen zeigen Platzprobleme. Der Test fügt keine produktiven Inhalte oder neuen Funktionen hinzu.

### Muster 5 – Isolierte Komponentenvorschau

Eine isolierte Entwicklungsansicht kann die vorhandenen Komponenten in ihren unterstützten Zuständen ohne Produktivdaten zeigen. Der tatsächliche Weg – vorhandene Vorschau, Testtemplate oder neue nur für Entwicklung verfügbare Route – wird im bestehenden Flask/Vue/Tailwind-Stack gewählt. `/dev/design-preview` aus der Ursprungsvorlage ist ein mögliches Konzept, keine zugesicherte vorhandene Route. Eine solche Ansicht wird in Produktion nicht unkontrolliert angeboten und umgeht keine bestehende Authentisierung von Produktdaten.

### Muster 6 – Begrenzte Korrekturschleife

- Höchstens **drei tatsächliche Aufrufe des Vision-Reviewers** pro Aufgabe.
- Höchstens **fünf aktive Findings** pro Review, priorisiert BLOCKER → MAJOR → MINOR.
- Nur BLOCKER und MAJOR lösen eine weitere Korrekturrunde aus. MINOR wird dokumentiert.
- Ab Runde 2 erhält der Reviewer seine früheren Findings und meldet zuerst deren Zustand.
- Eine frühere falsche Forderung wird ausdrücklich korrigiert und begründet. Kein stiller Richtungswechsel.
- Der Builder behebt die gemeldeten Findings und notwendige unmittelbare Ursachen. Kein zusätzlicher Stilumbau in der Korrekturrunde.
- Technische Gates zählen nicht als Vision-Runde. Sie dürfen trotzdem nicht endlos mit denselben Fehlern wiederholt werden; ein konkreter Blocker wird benannt.

### Muster 7 – Eskalationsbericht

Nach der dritten Vision-Runde mit offenen BLOCKER/MAJOR endet die Schleife. Der Bericht `artifacts/design-audit/design-review-report.html` enthält Auftrag, Referenzstand, Vergleichsbilder, Gate-Ergebnisse, offene Findings mit Regel-ID/Selektor, bereits versuchte Korrekturen und konkrete verbleibende Entscheidung. Ein fehlender Browser führt früher zu einem gezielten Blockerbericht, nicht zu drei fiktiven Reviews.

Der Bericht bereitet die notwendige Entscheidung vor. Er verlangt keine erneute Zustimmung zu bereits autorisiertem Setup und blockiert keine unabhängigen Aufgaben.

### Muster 8 – Nachvollziehbare Lernschleife

Eine wiederkehrende tatsächliche Korrektur wird als präzisierte Manifestregel, Linterprüfung oder erklärtes Gegenbeispiel behandelt. Eine Einzelpräferenz wird nicht ungeprüft zur globalen Norm. Die Änderung muss vom Auftrag gedeckt sein, zum vorhandenen Vertrag passen und im Änderungsprotokoll stehen. Während eines fehlgeschlagenen Loops wird keine Ausnahme erzeugt, die lediglich den Fehler unsichtbar macht.

## 8. Vorlagen für Builder, Reviewer und Prüfwerkzeuge

### 8.1 Status und Dateien

Die folgenden vier Dateien werden separat mitgeliefert. Die hier eingebetteten Inhalte entsprechen diesen Dateien.

| Vorlage | Mitgelieferte Datei | Vorgesehene Nutzung |
|---|---|---|
| A | `VORLAGEN/design-builder.prompt.md` | Auftragstext für den Builder; mit konkretem Umfang und Inventar füllen. |
| B | `VORLAGEN/design-reviewer.prompt.md` | Frischer Checker-Kontext, getrennt von der Selbstbegründung des Builders. |
| C | `VORLAGEN/design-audit.mjs` (umgesetzt als `scripts/design/design_audit.py`) | Grundgerüst für den deterministischen Browser-Audit und Screenshotexport. Das JavaScript-Grundgerüst ist **NICHT AUSGEFÜHRT**; ausgeführt wird `scripts/design/design_audit.py`. |
| D | `VORLAGEN/design-lint.mjs` | Grundgerüst für Diff-Lint, Basisnachweis und Unterdrückungsprotokoll. **ANZUPASSEN · NICHT AUSGEFÜHRT.** |

Für C/D wurden weder vorhandene Bibliotheksversionen noch konkrete Routen/Selektoren angenommen. Die Dateien verlangen eine explizite Konfiguration. Ohne sie enden sie mit Exit 2. Selbst mit passenden Angaben liefern noch unvollständige Vorprüfungen `partial`, bis die im Code und in Abschnitt 6 benannten Lücken tatsächlich implementiert und geprüft sind. Eine Syntaxprüfung allein macht daraus keinen ausgeführten Audit.

Voraussetzungen werden aus Lockfiles, Teststruktur und Bestandscode ermittelt. Es werden keine ungeprüften neuen Paketversionen oder Package-Scripts vorgegeben. Nach Integration können die tatsächlich eingerichteten Befehle beispielsweise über vorhandene npm- oder Projektskripte aufgerufen werden; deren Namen werden erst dann als verfügbar dokumentiert. Der vorhandene Shellvertrag mit `rtk` und einzelnen Aufrufen bleibt gültig.

### Vorlage A – Builder-Arbeitsvertrag

```markdown
# Ploudrli – Arbeitsvertrag für UI-Builder

**Status:** integrierte Promptvorlage; vor einem konkreten Auftrag mit dessen Umfang, Integrationsbasis und Prüfinventar ausfüllen. Kein neuer globaler Skill und keine eigenständige Erweiterung des Produktumfangs.

## Verbindliche Quellen

Lies zuerst die Root-`AGENTS.md`, `clinic-spec/CLAUDE.md` und den zum Auftrag gehörenden Einstieg unter `clinic-spec`. `clinic-spec/CLAUDE.md` behält seinen fachlichen Vorrang. Für Gestaltung sind `docs/design/DESIGN_MANIFEST.md` mit DM-01 bis DM-22 und `static/css/tokens.css` die einzige gemeinsame Grundlage. Lies zusätzlich `docs/design/DESIGN_GOVERNANCE.md` und `docs/design/AGENT_DESIGN_CHECKLIST.md` für den Prüfablauf. Bestehende Komponenten, Original-Logos und der tatsächlich inventarisierte Bestand werden wiederverwendet.

Lies die aktuelle Entscheidung in `docs/design/DESIGN_KORREKTUR.md`. Die positive Referenz ist `docs/design/references/B1_Ziel_Flach.webp`; `docs/design/references/B2_Verworfen_Kastenheader.webp` zeigt den ausdrücklich verworfenen Kastenheader. Ziel ist die flache erste Polish-Runde mit durchdachter Hierarchie, freien Markenflächen und flacher Navigation. Der negative Entwurf wird nicht als neue Designsprache übernommen.

## Regeln

1. Verwende die kanonischen Tokens und Komponenten. Keine unabhängigen Farb-, Typografie-, Abstands- oder Statusskalen.
2. Operative Aktionen wie Aufnahme starten, Speichern, Zuordnen oder Löschen sind erkennbare Buttons mit Rahmen oder Füllung. Branding, Seitennavigation und das Öffnen eines Datensatzes sind keine solchen operativen Aktionen. Die Marke steht frei, Hauptreiter erscheinen flach mit aktiver Bordeaux-Unterlinie, Aufnahmetitel ohne gerahmte Buttonfläche. Link- oder native Buttonsemantik richtet sich nach dem Verhalten und erzwingt keine Buttonoptik. Der Kontozugang bleibt über den Avatar erkennbar und erhält kein zusätzliches Rechteck. Alle bedienbaren Ziele behalten mindestens 44 px auf Desktop beziehungsweise 48 px bei Touch sowie sichtbaren Fokus; die sichtbare Grafik darf innerhalb einer ausreichend grossen Trefferfläche kleiner sein.
3. Pro Produktansicht höchstens eine dominante Hauptaktion im vorhandenen Markenakzent. Zulässig sind ausschliesslich die beiden Schriftgewichte 400 und 600. Operative Labels und Metadaten mindestens 14 px, Lesetext 16 px; 12 px nur für verzichtbare Vorschau-/Versionsangaben.
4. Nutze Original-Logos, das vorhandene Iconset und die zugelassene Schriftfamilie Inter, Segoe UI, system-ui, sans-serif. Lade für diesen Feinschliff keine externe Schrift nach. Ein zugelassener Systemfallback ist kein automatischer Fehler.
5. Halte Zugriff, Zuständigkeit, Verarbeitung und Bearbeitung getrennt. Erfinde keine Zustandsübergänge, Freigaben oder Integrationen.
6. Mobile bleibt Aufnahmebegleiter, Desktop der Schreibarbeitsplatz. Keine Erweiterung um Chat, Sprechererkennung oder neue Uploadfunktionen aufgrund generischer Beispiele.
7. Prüfe vor neuen Komponenten den tatsächlichen Bestand. Unvermeidbare lokale Details innerhalb des beauftragten Umfangs darfst du begründet umsetzen und dokumentieren. Fordere dafür keine routinemässige zusätzliche Zustimmung an.
8. Der aktuelle Setupauftrag autorisiert das Anlegen/Einbinden der Governance, die vorgesehenen Manifest-/Tokenpräzisierungen, die Prüfstruktur und die Baselinevorbereitung. Diese Autorisierung gilt für diesen Auftrag. Spätere UI-Aufträge erteilen keine Erlaubnis, Prüfregeln zum Bestehen eines Tests abzusenken oder Baselines ungeprüft zu überschreiben.
9. Bestehende Abweichungen sind Designschulden, keine Vorlage. Erhalte fachliche Funktionen und bestehende Release-Gates. Keine Tests abschwächen, um ein grünes Ergebnis zu erzeugen.
10. Keine Produktionseinführung, kein Push, kein Merge und keine Datenlöschung aus diesem Designauftrag ableiten. Halte den vorhandenen Worker- und Shellvertrag ein.

## Kurzer UI-Plan vor dem ersten Code

Nenne betroffene Ansicht und Aufgabe, Manifestversion/DM-Regeln, positive und negative Referenz, gültige Baseline oder deren Fehlen, wiederverwendete Komponenten, Tokenrollen, unvermeidbare neue Styles mit Grund, betroffene Fixtures/Viewports/Themes sowie Verhaltensprüfungen. Ordne Prüfziele im Inventar den Rollen operative Aktion, Navigation, Kontosteuerung oder Eingabefeld zu. Der Plan ist ein Arbeitsnachweis und kein automatischer Wartepunkt auf Bestätigung.

## Durchführung

1. Inventar und tatsächliche Integrationbasis prüfen; der Entwicklungszweig ist aktuell `dev`. `origin/main` ist kein zulässiger Default für dieses Projekt.
2. Umfang lokal umsetzen. Vorhandene Original-Assets erhalten.
3. Gate 1: angepassten Design-Linter auf dem tatsächlichen Diff ausführen; Basissha und Merge-Base protokollieren.
4. Gate 2: angepasste deterministische DOM-, Stil-, Geometrie- und Accessibility-Prüfungen der betroffenen Zustände ausführen.
5. Gate 3: relevante vorhandene beziehungsweise begründet nötige Verhaltensprüfungen ausführen.
6. Nur bei tatsächlichem Abschluss der Gates 1–3 ein isoliertes Vision-Review nach der Reviewer-Vorlage anfordern. Eine leere Auswahl, fehlende Fixture oder nicht ausgeführte Prüfung ist kein PASS.
7. Danach die im Inventar einschlägige Regression und die bestehenden Projekt-Gates durchführen, soweit für das Arbeitspaket verlangt. Screens ohne Produktunterstützung werden nicht erfunden, sondern als nicht anwendbar begründet.

Die mitgelieferten Audit-/Lintdateien sind **ANZUPASSEN · NICHT AUSGEFÜHRT**. Sie sind kein Nachweis dafür, dass die Befehle oder APIs im Repository bereits installiert und integriert sind. `partial`, `blocked`, `not_run` und `not_applicable` bleiben von `passed` getrennt.

## Im Vision-Fix-Loop

- Höchstens drei Aufrufe des Vision-Reviewers pro Aufgabe.
- Höchstens fünf aktive Findings je Review; BLOCKER vor MAJOR vor MINOR.
- Nur BLOCKER und MAJOR lösen einen weiteren Fix-Loop aus. MINOR wird erfasst.
- Behebe die gemeldeten Findings und ihre notwendigen direkten Ursachen. Keine zusätzlichen Stiländerungen.
- Ab Runde 2 zuerst den Stand der früheren Findings abgleichen. Keine widersprüchlichen neuen Anforderungen ohne Korrekturbegründung akzeptieren.
- Ist ein Finding innerhalb der geltenden Regeln nicht auflösbar, benenne den tatsächlichen Konflikt. Arbeite an unabhängigen Teilen weiter. Senke weder Regel noch Test, um PASS herzustellen.
- Nach Runde 3 mit offenen BLOCKER/MAJOR endet die Schleife mit einem nachvollziehbaren Bericht.

## Übergabe

Nenne Dateien, Regel-IDs, relevante synthetische Persona-Aufgaben, tatsächlich ausgeführte Befehle und Resultate, Baselineentscheidung und verbleibende Abweichungen. Verweise auf genaue Berichte und Bilder. Ein generiertes Konzeptbild ist kein Screenshot der implementierten Anwendung. Ein Screenshot beweist keine Backend-, Rechte-, Geräte- oder Speicherfunktion.

Unvermeidbare Rückfragen betreffen nur einen konkret verbleibenden Widerspruch, fehlende notwendige Information oder eine nicht autorisierte Erweiterung. Nenne die genaue Regel beziehungsweise Quelle, die daran hindert, fortzufahren. Erfinde keine zusätzliche Freigabestufe.
```

### Vorlage B – Reviewer-Prompt

Der Checker erhält einen frischen Kontext ohne Implementierungsdialog und Selbstbewertung des Builders. Der konkrete Auftrag, Regeln, Referenzen, echte Gate-Ergebnisse und ab Runde 2 seine vorherigen Findings bleiben erhalten. Ein anderer Agent im selben vollen Baukontext erfüllt diese Trennung nicht automatisch.

```markdown
# Ploudrli – isolierter Design-Reviewer

Du prüfst den vorgelegten Änderungsumfang gegen `docs/design/DESIGN_MANIFEST.md` mit DM-01 bis DM-22 und die kanonische Tokenliste aus `static/css/tokens.css`. `clinic-spec/CLAUDE.md` bleibt fachlich übergeordnet. Der Auftrag erklärt, welche Änderungen beabsichtigt sind. Du schreibst keinen Produktcode und änderst weder Regeln noch Baselines.

Für diesen Korrekturstand gilt `docs/design/DESIGN_KORREKTUR.md`: `docs/design/references/B1_Ziel_Flach.webp` ist die positive flache Referenz. `docs/design/references/B2_Verworfen_Kastenheader.webp` ist ein verworfener Entwurf. Die erste Polish-Runde mit verbesserter Hierarchie ist das Ziel; der Kastenheader darf nicht als neue Designsprache gefordert werden.

## Eingangspaket

Du erhältst den konkreten Auftrag, die Manifestversion, relevante Tokenrollen und Komponenten, den einschlägigen Bestand, den Bericht der tatsächlich ausgeführten Gates 1–3, die erwartete Prüfkombinationsliste sowie pro Kombination saubere Screenshots, annotierte Screenshots mit eindeutiger Mapping-Datei, notwendige Bereichsausschnitte und die Baseline-neben-Ist-Montage, sofern eine gültige Baseline besteht. Ab Runde 2 erhältst du ausserdem deine früheren Findings. Du erhältst keine Selbstbewertung oder Rechtfertigung des Builders.

Fehlen notwendige Nachweise, lautet das Ergebnis BLOCKED mit präziser Angabe der Lücke. Eine fehlende Kombination, leere Auswahl, blosse Konzeptillustration oder nicht ausgeführte deterministische Prüfung kann kein PASS tragen. Neue Ansichten ohne Baseline dürfen gegen Manifest, Tokens und Auftrag geprüft werden; das Fehlen der Baseline wird ausdrücklich dokumentiert.

## Vorgehen

- Beurteile sichtbare Gestaltung; erfinde keine Aussagen über unsichtbaren Code oder Backendverhalten.
- Vergleiche Baseline und Ist. Gewollte Änderungen sind durch den Auftrag bestimmt. Eine ungewollte sichtbare Änderung ist ein Befund, wenn sie relevant oder regelwidrig ist; ein Pixelunterschied allein beweist keinen Fehler.
- Massstab sind Manifest und Tokens. Die Baseline konserviert keine bekannten Regelverstösse.
- Prüfe jede einschlägige Regel der Anti-Slop-Liste der Governance. Verweise auf DM-Regeln und tatsächliche Tokens.
- Operative Aktionen wie Aufnahme starten, Speichern und Löschen haben sichtbare Buttonflächen. Logo, Seitennavigation und das Öffnen einer Aufnahme werden nicht in dieselbe Optik gezwungen: Marke frei, Hauptreiter flach mit aktiver Unterlinie, Aufnahmetitel ohne Buttonrahmen. Ein natives Button-Element kann Navigationssemantik tragen; sein Tagname bestimmt nicht die Optik. Der Kontozugang ist über den Avatar erkennbar und besitzt kein zusätzliches umgebendes Rechteck. Grössen 44/48 px und sichtbarer Fokus sind für alle bedienbaren Ziele nachzuweisen, nicht aus Pixeln zu raten.
- Beachte höchstens eine Hauptaktion, ausschliesslich die zulässigen Gewichte 400/600, operative Lesbarkeit, Original-Logos und die gemeinsame helle/dunkle Palette.
- Inter, Segoe UI und system-ui sind genehmigte Bestandteile der Fontstrategie. Ein Systemfallback allein ist kein Fehler.
- Verwende Elementnummer und eindeutigen Selektor aus der Mapping-Datei. Beschreibe Beobachtung, Auswirkung und Soll-Zustand. Die technische Lösung bestimmt der Builder.
- Melde höchstens fünf aktive Findings, sortiert nach BLOCKER, MAJOR, MINOR. Nenne zusätzliche Befunde und insbesondere noch nicht einzeln berichtete BLOCKER/MAJOR im Zähler.
- Ab Runde 2 zuerst den Status früherer Findings nennen. Wenn eine frühere Forderung falsch war, korrigiere sie ausdrücklich und begründe die Korrektur; fordere nicht stillschweigend das Gegenteil.
- Erfinde keine Findings, um die Liste zu füllen. Kleine persönliche Vorlieben sind keine Norm.

## Rubrik

1. Auftrag und unveränderter Produktumfang.
2. Ausrichtung, Raster, Abstände und Nutzung der Desktopbreite.
3. Hierarchie, Hauptaktion und Typografie.
4. Kanonische Tokens, Original-Assets und Zustandsfarben; freistehende Marke, flache Hauptnavigation, Avatar ohne zusätzliche Box und Aufnahmetitel ohne Buttonrahmen gemäss positiver Referenz.
5. Einschlägige Anti-Slop-Regeln.
6. Lesbarkeit, lange deutsche Texte und sinnvolle Dichte.
7. Vorhandene Zustände: leer, lädt, Fehler, Verarbeitung, Bearbeitung, Zuordnung.
8. Heller/dunkler Modus und der tatsächlich unterstützte mobile Aufnahmeablauf.

Sprecher-Chips, Chat, Streaming und andere allgemeine Beispiele sind nur dann Gegenstand einer Prüfung, wenn ihre Existenz im Ploudrli-Bestand für den beauftragten Umfang nachgewiesen ist. Dieses Review führt sie nicht neu ein.

## Schweregrade und Ergebnis

- **BLOCKER:** Eine notwendige Aufgabe ist unbenutzbar, wesentliche Information/Aktion verdeckt, ein zwingender Zustand nicht darstellbar oder eine harte Projektregel eindeutig verletzt.
- **MAJOR:** Deutliche relevante Abweichung von Manifest, Tokens, Hierarchie, Ausrichtung oder Komponente.
- **MINOR:** Kleine Unsauberkeit ohne wesentliche Folge für Nutzung oder Gesamtbild. Kein weiterer Loop allein dafür.
- **PASS:** Prüfung vollständig, keine offenen oder unberichteten BLOCKER/MAJOR; MINOR dürfen offen dokumentiert bleiben.
- **FAIL:** Mindestens ein BLOCKER/MAJOR offen.
- **BLOCKED:** Erforderliche Bilder, eindeutige Referenzen, Gate-Ergebnisse oder sonstige notwendige Informationen fehlen.

Gib ausschliesslich gültiges JSON aus. Es muss `verdict`, `iteration`, `summary`, `visual_review_complete`, `expected_combinations`, `reviewed_combinations`, `missing_evidence`, `previous_findings`, `unreported_blocker_or_major_count` und `findings` enthalten. `iteration` liegt zwischen 1 und 3; `findings` enthält höchstens fünf Einträge. Ein Finding enthält eine stabile `id`, `severity`, `screen`, `fixture`, `viewport`, `theme`, `element_ref`, `criterion`, `rule`, `observation`, `impact` und `expected`. Frühere Findings haben `resolved`, `open` oder begründet `superseded` als Status.

Der Orchestrator validiert diese Struktur und die PASS-Bedingungen vor der nächsten Phase. Ungültiges JSON oder fehlende Pflichtfelder sind ein unvollständiger Review, kein PASS. Nach drei Vision-Aufrufen endet die Schleife; ein vierter wird nicht durch neue IDs oder Umbenennung derselben Aufgabe legitimiert.
```

#### Beispielausgabe und Schemaanforderungen

Das folgende JSON ist ein **synthetisches Formatbeispiel, kein ausgeführter Review**. Die enthaltenen Elementreferenzen sind ausdrücklich Beispielwerte; sie werden im echten Review ausschliesslich aus der tatsächlichen Mapping-Datei übernommen.

```json
{
  "verdict": "FAIL",
  "iteration": 2,
  "summary": "Die gemeldete Filterüberlappung ist behoben; eine operative Statusangabe ist weiterhin zu klein.",
  "visual_review_complete": true,
  "expected_combinations": 2,
  "reviewed_combinations": 2,
  "missing_evidence": [],
  "previous_findings": [
    { "id": "F1", "status": "resolved" },
    { "id": "F2", "status": "open" }
  ],
  "unreported_blocker_or_major_count": 0,
  "findings": [
    {
      "id": "F2",
      "severity": "MAJOR",
      "screen": "worklist",
      "fixture": "stress",
      "viewport": "desktop-1440",
      "theme": "dark",
      "element_ref": "[7] BEISPIELREFERENZ – durch tatsächliches Mapping zu ersetzen",
      "criterion": "Text und Dichte",
      "rule": "DM-04 – operative Statusangaben mindestens 14 px",
      "observation": "Die operative Statusangabe ist gegenüber den übrigen Metadaten deutlich verkleinert; der Gate-Bericht bestätigt 12 px.",
      "impact": "Der Arbeitsstand wird beim Überfliegen schlechter erkennbar.",
      "expected": "Statusdarstellung mit dem kanonischen operativen Metadatenwert von mindestens 14 px."
    }
  ]
}
```

Der Orchestrator validiert Struktur und Semantik: `verdict` ist PASS, FAIL oder BLOCKED; Runde 1–3; höchstens fünf Findings; eindeutige IDs; bekannte Schweregrade; keine fehlenden Pflichtfelder; keine zusätzlichen offenen BLOCKER/MAJOR hinter einem PASS. `expected_combinations` und `reviewed_combinations` sind positive Ganzzahlen, bei PASS identisch. `visual_review_complete` muss bei PASS wahr und `missing_evidence` leer sein. Ein MINOR darf offen bleiben. Eine Rückfrage oder fehlendes Bild wird als BLOCKED ausgewiesen.

### Vorlage C – Browser-Audit

**Umgesetzt als `scripts/design/design_audit.py`** (Konfiguration `scripts/design/audit.config.json`, Aufruf `rtk npm run design:audit -- --views=<Ansichten>`). Das JavaScript-Grundgerüst unten ist die ursprüngliche Vorlage, **NICHT AUSGEFÜHRT** und nicht verbindlich; verbindlich sind die Prüfregeln in `design_audit.py`: operative Aktionen (`button`, `menu-item`) als sichtbarer Button; Navigation, Marke und Konto flach; Reiter nur am aktiven Reiter mit Unterlinie in `--brand-accent` (graue oder inaktive Unterlinien scheitern); Zeilentitel (`record-link`) mit Zeilenfläche ohne Kontrast zur Elternfläche (<= 1,05) und Zeilentrenner, Minibutton-Titel scheitern; Ziele 44/48 px, Fokus, Text >= 14 px. Zustandsansichten entstehen über `steps` in der Konfiguration.

Die Konfiguration nennt die tatsächliche Basis-URL, Umgebung, synthetische Datenart, Inventarnachweis, reale Theme-Steuerung, vorhandene Viewports und explizite Prüffälle. Jeder Fall braucht beobachtete Root-/Bereitschafts-/Annotationsselektoren sowie getrennte `targetSelector`, `actionSelector` und `navigationSelector`, einen prüfbaren Fixture-Nachweis und relevante Tokenassertionen. `targetInventory` ordnet beobachtete Selektoren den Rollen `operation`, `navigation`, `account` oder `field` zu und nennt jeweils `appearance` und `evidence`. Navigationsdarstellungen sind `brand`, `tab`, `record-link` oder `plain`; operative Aktionen verwenden `button`, Kontosteuerung `avatar` mit tatsächlichem `visualSelector`, Felder `field`. Unbekannte oder widersprüchliche Zuordnung wird abgewiesen. Die Konfiguration wird nicht aus generischen Beispielen blind erzeugt. `storageState` ist optional und darf keine produktiven Geheimnisse in Berichte oder das öffentliche Paket bringen.

```javascript
/**
 * PLOUDRLI-VORLAGE C — ANZUPASSEN · NICHT AUSGEFÜHRT.
 * Keine vorhandenen Routen, Selektoren, Fixtures oder Abhängigkeiten behauptet.
 * Ohne explizite, validierte Konfiguration endet diese Vorlage mit Exit 2.
 * Ein Konfigurationsflag ersetzt weder Inventarprüfung noch Testnachweise.
 */
import fs from 'node:fs/promises';
import path from 'node:path';

const CONTRACT = {
  manifest: 'docs/design/DESIGN_MANIFEST.md',
  tokens: 'static/css/tokens.css',
  desktopTarget: 44,
  touchTarget: 48,
  maxMarks: 40,
};

function option(name) {
  const hits = process.argv.slice(2).filter(v => v.startsWith(`--${name}=`));
  if (hits.length > 1) throw new Error(`Option mehrfach angegeben: ${name}`);
  return hits.length ? hits[0].slice(name.length + 3) : undefined;
}

function requireValue(test, message) {
  if (!test) throw new Error(message);
}

function selectCases(cases) {
  const fields = { screens: 'screen', fixtures: 'fixture', viewports: 'viewport', themes: 'theme' };
  let selected = cases;
  for (const [optionName, field] of Object.entries(fields)) {
    const raw = option(optionName);
    if (raw === undefined) continue;
    const values = raw.split(',').map(v => v.trim());
    requireValue(values.length > 0 && values.every(Boolean), `Leere Auswahl: ${optionName}`);
    const known = new Set(cases.map(c => c[field]));
    requireValue(values.every(v => known.has(v)), `Unbekannte Auswahl: ${optionName}=${raw}`);
    selected = selected.filter(c => values.includes(c[field]));
  }
  requireValue(selected.length > 0, 'Keine Prüfkombination ausgewählt; PASS ist unzulässig.');
  return selected;
}

async function readConfiguration() {
  const configPath = option('config');
  requireValue(configPath, 'ANZUPASSEN: --config=<geprüfte Inventar-Konfiguration.json> ist Pflicht.');
  const cfg = JSON.parse(await fs.readFile(path.resolve(configPath), 'utf8'));
  requireValue(cfg.version === 1 && cfg.readyForExecution === true,
    'Konfiguration nicht bereit. Inventar und Anpassungen zuerst nachvollziehbar abschliessen.');
  requireValue(cfg.manifest === CONTRACT.manifest && cfg.tokens === CONTRACT.tokens,
    'Konfiguration verweist nicht auf die verbindlichen Designquellen.');
  requireValue(['local', 'staging'].includes(cfg.environment) && cfg.dataMode === 'synthetic',
    'Nur ausdrücklich konfigurierte lokale/Staging-Prüfung mit synthetischen Daten.');
  requireValue(typeof cfg.inventoryEvidence === 'string' && cfg.inventoryEvidence.trim(),
    'Inventar-/Abhängigkeitsnachweis fehlt.');
  requireValue(typeof cfg.baseUrl === 'string' && /^https?:\/\//.test(cfg.baseUrl),
    'Tatsächlich ermittelte Basis-URL fehlt; es gibt keinen localhost-Default.');
  requireValue(typeof cfg.outDir === 'string' && cfg.outDir.trim(), 'Ausgabepfad fehlt.');
  requireValue(Array.isArray(cfg.axeTags) && cfg.axeTags.length > 0,
    'axe-Tags nach installiertem Regelbestand und vereinbartem Prüfumfang angeben.');
  requireValue(cfg.fontPolicy === 'approved-stack', 'Genehmigte Font-Fallback-Policy angeben.');
  requireValue(cfg.theme && ['class', 'attribute'].includes(cfg.theme.mode)
    && cfg.theme.selector, 'Tatsächlich verwendete Theme-Steuerung konfigurieren.');
  requireValue(cfg.viewports && typeof cfg.viewports === 'object', 'Viewport-Inventar fehlt.');
  requireValue(Array.isArray(cfg.cases) && cfg.cases.length > 0, 'Keine inventarisierten Prüffälle.');
  const ids = new Set();
  for (const c of cfg.cases) {
    requireValue(c.id && !ids.has(c.id), 'Prüffall-IDs fehlen oder sind doppelt.');
    ids.add(c.id);
    requireValue(c.screen && c.fixture && ['light', 'dark'].includes(c.theme), `Unvollständig: ${c.id}`);
    const vp = cfg.viewports[c.viewport];
    requireValue(vp && vp.width > 0 && vp.height > 0 && typeof vp.touch === 'boolean',
      `Viewport/Touch-Modus fehlt: ${c.id}`);
    requireValue(c.path && c.readySelector && c.appRootSelector && c.targetSelector
      && c.actionSelector && c.navigationSelector && c.annotationSelector,
      `Beobachtete Route/Selektoren fehlen: ${c.id}`);
    requireValue(Array.isArray(c.targetInventory) && c.targetInventory.length > 0,
      `Rolleninventar der Prüfziele fehlt: ${c.id}`);
    for (const target of c.targetInventory) {
      requireValue(typeof target.selector === 'string' && target.selector.trim()
        && ['operation', 'navigation', 'account', 'field'].includes(target.kind)
        && typeof target.evidence === 'string' && target.evidence.trim(),
      `Selektor, Rolle oder tatsächlicher Inventarnachweis fehlt: ${c.id}`);
      const appearances = { operation: ['button'], navigation: ['brand', 'tab', 'record-link', 'plain'],
        account: ['avatar'], field: ['field'] };
      requireValue(appearances[target.kind].includes(target.appearance),
        `Darstellung widerspricht der inventarisierten Rolle: ${c.id}`);
      if (target.kind === 'account') requireValue(typeof target.visualSelector === 'string'
        && target.visualSelector.trim(), `Tatsächliches Avatar-Element fehlt: ${c.id}`);
    }
    requireValue(c.fixtureProof && c.fixtureProof.selector && c.fixtureProof.attribute
      && typeof c.fixtureProof.value === 'string', `Nachweis der geladenen Fixture fehlt: ${c.id}`);
    requireValue(Array.isArray(c.tokenAssertions) && c.tokenAssertions.length > 0,
      `Keine relevanten Computed-Style-Assertions definiert: ${c.id}`);
    requireValue(new URL(c.path, cfg.baseUrl).origin === new URL(cfg.baseUrl).origin,
      `Prüffall verlässt die konfigurierte Origin: ${c.id}`);
  }
  return cfg;
}

// Generische DOM-Heuristiken; vor Übernahme an die inventarisierten Komponenten anpassen.
function inspectDOM({ appRootSelector, targetSelector, actionSelector, navigationSelector,
  targetInventory, touch, tokenAssertions }) {
  const issues = [];
  const roots = document.querySelectorAll(appRootSelector);
  if (roots.length !== 1) return [{ level: 'error', type: 'APP_ROOT_COUNT', count: roots.length }];
  const root = roots[0];
  const visible = el => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.display !== 'none' && s.visibility !== 'hidden';
  };
  const name = el => el.id ? `#${CSS.escape(el.id)}` : el.getAttribute('data-testid') || el.tagName;
  const painted = color => color !== 'transparent' && !/rgba\([^)]*,\s*0(?:\.0+)?\)$/.test(color);
  const page = document.documentElement;
  if (page.scrollWidth > page.clientWidth + 1) issues.push({ level: 'error', type: 'PAGE_OVERFLOW' });

  // Die drei Selektoren stammen aus dem tatsächlichen Komponenten-Inventar.
  // Ein <button> kann Navigation sein; sein Tag ist kein Beleg für eine operative Aktion.
  const targets = [...root.querySelectorAll(targetSelector)].filter(visible);
  const actions = [...root.querySelectorAll(actionSelector)].filter(visible);
  const navigations = [...root.querySelectorAll(navigationSelector)].filter(visible);
  const targetSet = new Set(targets), actionSet = new Set(actions), navigationSet = new Set(navigations);
  const roleMap = new Map();
  if (!targets.length) issues.push({ level: 'error', type: 'NO_TARGETS_MATCHED' });
  for (const entry of targetInventory) {
    const matches = [...root.querySelectorAll(entry.selector)].filter(visible);
    if (!matches.length) issues.push({ level: 'error', type: 'INVENTORY_NO_MATCH', selector: entry.selector });
    for (const el of matches) {
      if (!targetSet.has(el)) issues.push({ level: 'error', type: 'INVENTORY_OUTSIDE_TARGET_SET', selector: name(el) });
      if (roleMap.has(el)) issues.push({ level: 'error', type: 'AMBIGUOUS_TARGET_CLASSIFICATION', selector: name(el) });
      else roleMap.set(el, entry);
    }
  }
  for (const [set, expectedKind, label] of [[actionSet, 'operation', 'actionSelector'],
    [navigationSet, 'navigation', 'navigationSelector']]) {
    for (const el of set) {
      if (!targetSet.has(el) || roleMap.get(el)?.kind !== expectedKind) {
        issues.push({ level: 'error', type: 'WRONG_TARGET_CLASSIFICATION', selector: name(el), inventorySelector: label });
      }
    }
  }
  const sidePainted = (s, side) => parseFloat(s[`border${side}Width`]) > 0
    && s[`border${side}Style`] !== 'none' && painted(s[`border${side}Color`]);
  const hasShadow = s => s.boxShadow && s.boxShadow !== 'none';
  const flatShell = (el, allowUnderline, code) => {
    const s = getComputedStyle(el);
    const sides = allowUnderline ? ['Top', 'Right', 'Left'] : ['Top', 'Right', 'Bottom', 'Left'];
    if (painted(s.backgroundColor) || s.backgroundImage !== 'none' || hasShadow(s)
      || sides.some(side => sidePainted(s, side))) {
      issues.push({ level: 'error', type: code, selector: name(el) });
    }
    // Focus outline is deliberately not rejected; real focus paths remain a required behaviour check.
  };
  const minimum = touch ? 48 : 44;
  const targetEvidence = [];
  for (const el of targets) {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    const entry = roleMap.get(el);
    if (r.height + 0.25 < minimum || r.width + 0.25 < minimum) {
      issues.push({ level: 'error', type: 'PROJECT_TARGET_SIZE', selector: name(el), minimum,
        actual: { width: r.width, height: r.height } });
    }
    if (!entry) {
      issues.push({ level: 'error', type: 'UNCLASSIFIED_TARGET', selector: name(el) });
      continue;
    }
    targetEvidence.push({ selector: name(el), kind: entry.kind, appearance: entry.appearance,
      inventoryEvidence: entry.evidence, width: r.width, height: r.height, focusCheck: 'not_run' });
    if ((entry.kind === 'operation') !== actionSet.has(el)
      || (entry.kind === 'navigation') !== navigationSet.has(el)) {
      issues.push({ level: 'error', type: 'TARGET_SET_MISMATCH', selector: name(el), expectedKind: entry.kind });
      continue;
    }
    if (entry.kind === 'operation') {
      const border = ['Top', 'Right', 'Bottom', 'Left'].some(side => sidePainted(s, side));
      if (!painted(s.backgroundColor) && !border) {
        issues.push({ level: 'error', type: 'ACTION_WITHOUT_VISIBLE_BUTTON', selector: name(el) });
      }
    } else if (entry.kind === 'navigation') {
      flatShell(el, entry.appearance === 'tab', 'NAVIGATION_WITH_BUTTON_CHROME');
    } else if (entry.kind === 'account') {
      const avatars = el.matches(entry.visualSelector) ? [el]
        : [...el.querySelectorAll(entry.visualSelector)].filter(visible);
      if (avatars.length !== 1) {
        issues.push({ level: 'error', type: 'AVATAR_COUNT', selector: name(el), count: avatars.length });
      } else {
        const avatar = avatars[0], ar = avatar.getBoundingClientRect(), as = getComputedStyle(avatar);
        if (avatar !== el) flatShell(el, false, 'ACCOUNT_WITH_EXTRA_BOX');
        const circular = ['TopLeft', 'TopRight', 'BottomLeft', 'BottomRight'].every(corner => {
          const value = as[`border${corner}Radius`].trim();
          return value.endsWith('%') ? parseFloat(value) >= 50
            : parseFloat(value) >= Math.min(ar.width, ar.height) / 2 - 0.25;
        });
        if (!circular || Math.abs(ar.width - ar.height) > 1 || hasShadow(as)) {
          issues.push({ level: 'error', type: 'AVATAR_APPEARANCE_MISMATCH', selector: name(avatar) });
        }
      }
    }
  }

  for (const el of root.querySelectorAll('h1,h2,h3,label,button,[role="button"],[role="tab"]')) {
    if (!visible(el)) continue;
    const s = getComputedStyle(el);
    if (s.display === 'inline' || s.textOverflow === 'ellipsis') continue;
    if (['hidden', 'clip'].includes(s.overflowX) && el.scrollWidth > el.clientWidth + 1) {
      issues.push({ level: 'error', type: 'TEXT_CLIPPED', selector: name(el) });
    }
  }

  for (const a of tokenAssertions) {
    const matches = [...root.querySelectorAll(a.selector)].filter(visible);
    if (!matches.length) { issues.push({ level: 'error', type: 'ASSERTION_NO_MATCH', selector: a.selector }); continue; }
    for (const el of matches) {
      const token = getComputedStyle(el).getPropertyValue(a.token).trim();
      if (!token) { issues.push({ level: 'error', type: 'TOKEN_MISSING', token: a.token }); continue; }
      const probe = document.createElement('span');
      probe.style.setProperty(a.property, token);
      root.appendChild(probe);
      const expected = getComputedStyle(probe).getPropertyValue(a.property).trim();
      probe.remove();
      const actual = getComputedStyle(el).getPropertyValue(a.property).trim();
      if (actual !== expected) issues.push({ level: 'error', type: 'TOKEN_STYLE_MISMATCH',
        selector: a.selector, property: a.property, token: a.token, expected, actual });
    }
  }

  const stack = getComputedStyle(root).fontFamily.split(',').map(v => v.replace(/["']/g, '').trim().toLowerCase());
  const allowed = new Set(['inter', 'segoe ui', 'system-ui', 'sans-serif']);
  if (!stack.length || stack.some(v => !allowed.has(v))) {
    issues.push({ level: 'error', type: 'UNAPPROVED_FONT_STACK', stack });
  }
  // Kein FONT_FALLBACK-Fehler für genehmigtes Segoe UI/system-ui.
  // document.fonts.check beweist nicht, welcher Font jedes Zeichen tatsächlich rendert.
  return { issues, fontEvidence: { declaredStack: stack, fontSetStatus: document.fonts.status },
    targetCount: targets.length, actionCount: actions.length, navigationCount: navigations.length,
    targetEvidence, focusCoverage: 'not_run — all inventarised targets require real focus-path checks' };
}

function addMarks({ appRootSelector, annotationSelector, maxMarks }) {
  const root = document.querySelector(appRootSelector);
  if (!root) throw new Error('Keine App-Wurzel für Markierungen.');
  const selectorFor = el => {
    if (el.id) return `#${CSS.escape(el.id)}`;
    const parts = [];
    let node = el;
    while (node && node.nodeType === 1) {
      if (node.id) { parts.unshift(`#${CSS.escape(node.id)}`); break; }
      let part = node.tagName.toLowerCase();
      const parent = node.parentElement;
      if (parent) {
        const peers = [...parent.children].filter(c => c.tagName === node.tagName);
        if (peers.length > 1) part += `:nth-of-type(${peers.indexOf(node) + 1})`;
      }
      parts.unshift(part);
      node = parent;
    }
    return parts.join(' > ');
  };
  const repetitions = new Map(), mapping = [];
  for (const el of root.querySelectorAll(annotationSelector)) {
    if (mapping.length >= maxMarks) break;
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    if (r.width <= 0 || r.height <= 0 || s.visibility === 'hidden' || s.display === 'none') continue;
    if (r.bottom <= 0 || r.right <= 0 || r.top >= innerHeight || r.left >= innerWidth) continue;
    const repeatKey = el.getAttribute('data-testid');
    if (repeatKey) {
      const count = (repetitions.get(repeatKey) || 0) + 1;
      repetitions.set(repeatKey, count);
      if (count > 3) continue;
    }
    const selector = selectorFor(el), ref = `[${mapping.length + 1}]`;
    if (document.querySelectorAll(selector).length !== 1) throw new Error(`Mapping nicht eindeutig: ${selector}`);
    const mark = document.createElement('div');
    mark.dataset.designAuditMark = 'true';
    // Reine Werkzeug-Annotation; diese Farben/Inlinewerte sind kein Produktdesign.
    Object.assign(mark.style, { position: 'fixed', left: `${r.left}px`, top: `${r.top}px`,
      width: `${r.width}px`, height: `${r.height}px`, border: '1px solid #A12A3A',
      pointerEvents: 'none', boxSizing: 'border-box', zIndex: '2147483647' });
    const label = document.createElement('span');
    label.textContent = ref;
    Object.assign(label.style, { background: '#A12A3A', color: '#FFFFFF', font: '12px/16px monospace',
      position: 'absolute', top: '0', left: '0', padding: '0 4px' });
    mark.appendChild(label);
    document.body.appendChild(mark);
    mapping.push({ ref, selector, box: { x: r.x, y: r.y, width: r.width, height: r.height } });
  }
  if (!mapping.length) throw new Error('Keine sichtbare Markierung; Vision-Mapping fehlt.');
  return mapping;
}

async function setTheme(page, theme, config) {
  const target = page.locator(config.selector);
  requireValue(await target.count() === 1, 'Theme-Ziel fehlt oder ist nicht eindeutig.');
  await target.evaluate((el, input) => {
    if (input.config.mode === 'class') {
      if (!input.config.darkClass) throw new Error('darkClass konfigurieren.');
      el.classList.toggle(input.config.darkClass, input.theme === 'dark');
    } else {
      if (!input.config.attribute) throw new Error('Theme-Attribut konfigurieren.');
      el.setAttribute(input.config.attribute, input.theme);
    }
  }, { theme, config });
}

async function auditOne(browser, AxeBuilder, cfg, c) {
  const vp = cfg.viewports[c.viewport];
  const context = await browser.newContext({ viewport: { width: vp.width, height: vp.height },
    hasTouch: vp.touch, deviceScaleFactor: 1, colorScheme: c.theme, reducedMotion: 'reduce',
    locale: 'de-CH', timezoneId: 'Europe/Zurich', storageState: cfg.storageState || undefined });
  const page = await context.newPage();
  const result = { id: c.id, status: 'not_run', issues: [] };
  try {
    if (cfg.fixedTime) {
      requireValue(page.clock && typeof page.clock.setFixedTime === 'function',
        'Installierte Playwright-Version unterstützt die konfigurierte Uhr nicht.');
      await page.clock.setFixedTime(new Date(cfg.fixedTime));
    }
    await page.goto(new URL(c.path, cfg.baseUrl).toString(), { waitUntil: 'domcontentloaded' });
    await page.locator(c.readySelector).waitFor({ state: 'visible', timeout: 15000 });
    const proof = page.locator(c.fixtureProof.selector);
    requireValue(await proof.count() === 1, 'Fixture-Nachweis ist nicht eindeutig.');
    requireValue(await proof.getAttribute(c.fixtureProof.attribute) === c.fixtureProof.value,
      'Geladene Fixture stimmt nicht mit dem angeforderten Fall überein.');
    await setTheme(page, c.theme, cfg.theme);
    // Ausschliesslich Screenshot-Harness, kein Produkt-CSS und keine neue Designausnahme.
    await page.addStyleTag({ content: '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}' });
    await page.evaluate(() => document.fonts.ready);
    const measurement = await page.evaluate(inspectDOM, { ...c, touch: vp.touch });
    if (Array.isArray(measurement)) result.issues.push(...measurement);
    else { result.issues.push(...measurement.issues); result.measurement = measurement; }
    const axe = await new AxeBuilder({ page }).withTags(cfg.axeTags).analyze();
    for (const item of axe.violations) result.issues.push({
      level: ['serious', 'critical'].includes(item.impact) ? 'error' : 'warn',
      type: `A11Y_${item.id}`, detail: item.help, nodes: item.nodes.map(n => n.target),
    });
    result.axeIncomplete = axe.incomplete.map(item => ({ id: item.id, help: item.help }));
    result.coverage = { axeTags: cfg.axeTags, inventoryEvidence: cfg.inventoryEvidence };
    const stem = c.id.replace(/[^a-zA-Z0-9_-]/g, '_');
    await page.screenshot({ path: path.join(cfg.outDir, `${stem}__clean.png`) });
    for (const region of c.regions || []) {
      const target = page.locator(region.selector);
      requireValue(await target.count() === 1, `Auditregion fehlt/mehrfach: ${region.name}`);
      requireValue(await target.isVisible(), `Auditregion nicht sichtbar: ${region.name}`);
      await target.screenshot({ path: path.join(cfg.outDir, `${stem}__region-${region.name.replace(/[^a-zA-Z0-9_-]/g, '_')}.png`) });
    }
    const mapping = await page.evaluate(addMarks, { appRootSelector: c.appRootSelector,
      annotationSelector: c.annotationSelector, maxMarks: CONTRACT.maxMarks });
    await page.screenshot({ path: path.join(cfg.outDir, `${stem}__annotated.png`) });
    await fs.writeFile(path.join(cfg.outDir, `${stem}__map.json`), JSON.stringify(mapping, null, 2));
    result.status = result.issues.some(i => i.level === 'error') ? 'failed' : 'passed';
  } catch (error) {
    result.status = 'failed';
    result.issues.push({ level: 'error', type: 'AUDIT_ERROR', detail: String(error.message || error) });
  } finally { await context.close(); }
  return result;
}

async function main() {
  const cfg = await readConfiguration();
  const selected = selectCases(cfg.cases);
  cfg.outDir = path.resolve(cfg.outDir);
  await fs.mkdir(cfg.outDir, { recursive: true });
  const { chromium } = await import('playwright');
  const axeModule = await import('@axe-core/playwright');
  const AxeBuilder = axeModule.AxeBuilder ?? axeModule.default;
  requireValue(typeof AxeBuilder === 'function', 'Import an installierte axe-Version anpassen.');
  const browser = await chromium.launch();
  const results = [];
  try { for (const c of selected) results.push(await auditOne(browser, AxeBuilder, cfg, c)); }
  finally { await browser.close(); }
  const complete = results.length === selected.length && results.length > 0;
  const passed = complete && results.every(r => r.status === 'passed');
  const report = { template: 'ANZUPASSEN', status: passed ? 'partial' : 'failed',
    scope: 'konfigurierte deterministische Teilprüfungen, keine Gesamt-Designfreigabe',
    expectedCombinations: selected.length, executedCombinations: results.length,
    openRequirements: ['Komponentenbezogene Overlap-Prüfung', 'vertikale Text-Clips',
      'Baseline-Montage', 'Inventarisierte Font-/Farbkontextprüfung',
      'Rolleninventar gegen tatsächliches Verhalten validieren',
      'Wrapper-/Pseudoelement-Chrome anhand positiver/negativer Referenz prüfen',
      'Fokus-/Verhaltensprüfungen für alle inventarisierten Ziele'], results };
  await fs.writeFile(path.join(cfg.outDir, 'audit-report.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ status: report.status, executed: results.length, total: selected.length,
    report: path.join(cfg.outDir, 'audit-report.json') }));
  // Erst nach tatsächlicher Implementierung/Prüfung der offenen Anforderungen darf daraus Gate-PASS werden.
  process.exitCode = passed ? 2 : 1;
}

main().catch(error => {
  console.error(JSON.stringify({ status: 'blocked', passed: false, detail: String(error.message || error) }));
  process.exitCode = 2;
});
```

Der verbindliche Aufruf lautet `rtk npm run design:audit -- --views=<Ansichten>` (entspricht `venv/bin/python scripts/design/design_audit.py --config=scripts/design/audit.config.json --views=<Ansichten>`; `--views=all` prüft jede inventarisierte Ansicht). Das Inventar in `audit.config.json` bestimmt erlaubte Ansichten, IDs und Selektoren.

### Vorlage D – Diff-Linter

**ANZUPASSEN · NICHT AUSGEFÜHRT.** Zielpfad nach Integration: `scripts/design/design-lint.mjs`.

Die Konfiguration nennt reale UI-Wurzeln und Dateitypen, den Inventarnachweis, die kanonische Tokenquelle, einen Berichtspfad und ein Ausnahmeregister. Ein leerer Registerinhalt `[]` ist möglich. Eine registrierte technische Ausnahme braucht eine eindeutige ID, Datei, Regel-IDs, Grund und die nachvollziehbare Entscheidung. Das Register wird nicht automatisch durch Kommentartexte erweitert.

```javascript
/**
 * PLOUDRLI-VORLAGE D — ANZUPASSEN · NICHT AUSGEFÜHRT.
 * Explizite Konfiguration und Integrationsbasis nötig; niemals origin/main als Default.
 * Regex-Grundgerüst, noch kein vollständiger Parser für Vue/HTML/CSS/JS-Kontexte.
 */
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

function option(name) {
  const values = process.argv.slice(2).filter(v => v.startsWith(`--${name}=`));
  if (values.length > 1) throw new Error(`Option mehrfach: ${name}`);
  return values.length ? values[0].slice(name.length + 3) : undefined;
}

function needed(test, message) { if (!test) throw new Error(message); }
function git(args) { return execFileSync('git', args, { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 }); }
function array(value) { return Array.isArray(value) && value.length > 0; }

const HUES = 'slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose';
const PREFIXES = 'bg|text|border|ring|fill|stroke|from|via|to|divide|outline|shadow|decoration|accent|caret|placeholder';
const RULES = [
  { id: 'raw-hex', re: /(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b/ },
  { id: 'raw-color-fn', re: /\b(?:rgba?|hsla?|oklch|oklab|lab|lch)\(/ },
  { id: 'tailwind-palette', re: new RegExp(`\\b(?:${PREFIXES})-(?:${HUES})-\\d{2,3}\\b`) },
  { id: 'tailwind-arbitrary', re: /\b[a-z-]+-\[[^\]]*(?:#|px|rem|em|rgb|hsl)[^\]]*\]/ },
  { id: 'important', re: /!important/ },
  { id: 'inline-style', re: /\bstyle\s*=\s*["'{]/ },
  { id: 'gradient', re: /\b(?:linear|radial|conic)-gradient\(|\bbg-gradient-to-/ },
  { id: 'backdrop-blur', re: /backdrop-filter|\bbackdrop-blur/ },
  { id: 'raw-layout-unit', re: /(?:padding|margin|gap|font-size|border-radius)\s*:[^;}]*\b\d+(?:\.\d+)?(?:px|rem|em)\b/ },
];

function main() {
  const configPath = option('config');
  const requestedBase = option('base') || process.env.DESIGN_INTEGRATION_BASE;
  needed(configPath, 'ANZUPASSEN: --config=<geprüfte Lint-Konfiguration.json> ist Pflicht.');
  needed(requestedBase, 'Explizite Integrationsbasis fehlt; aktuell dev prüfen, kein origin/main-Default.');
  const cfg = JSON.parse(fs.readFileSync(path.resolve(configPath), 'utf8'));
  needed(cfg.version === 1 && cfg.readyForExecution === true, 'Konfiguration noch nicht bereit.');
  needed(cfg.manifest === 'docs/design/DESIGN_MANIFEST.md', 'Falsche Manifestquelle.');
  needed(array(cfg.tokenFiles) && cfg.tokenFiles.length === 1
    && cfg.tokenFiles[0] === 'static/css/tokens.css', 'Keine parallele Tokenquelle zulässig.');
  needed(array(cfg.uiRoots) && array(cfg.extensions), 'Tatsächliche UI-Pfade/Dateitypen inventarisieren.');
  needed(typeof cfg.inventoryEvidence === 'string' && cfg.inventoryEvidence.trim(), 'Inventarnachweis fehlt.');
  needed(typeof cfg.outFile === 'string' && cfg.outFile, 'Ausgabepfad fehlt.');
  needed(typeof cfg.exceptionsFile === 'string' && fs.existsSync(cfg.exceptionsFile),
    'Nachvollziehbares Ausnahmeregister fehlt; leere Liste ist zulässig.');
  const exceptions = JSON.parse(fs.readFileSync(cfg.exceptionsFile, 'utf8'));
  needed(Array.isArray(exceptions), 'Ausnahmeregister muss eine Liste sein.');
  const baseCommit = git(['rev-parse', '--verify', `${requestedBase}^{commit}`]).trim();
  const mergeBase = git(['merge-base', baseCommit, 'HEAD']).trim();
  needed(mergeBase, 'Merge-Base nicht bestimmbar.');
  const root = git(['rev-parse', '--show-toplevel']).trim();
  needed(path.resolve(process.cwd()) === path.resolve(root), 'Aus der Worktree-Wurzel starten.');
  const inScope = file => cfg.uiRoots.some(p => file === p || file.startsWith(`${p.replace(/\/$/, '')}/`))
    && cfg.extensions.includes(path.extname(file));
  const tracked = git(['diff', '--name-only', '-z', '--diff-filter=ACMR', mergeBase, '--'])
    .split('\0').filter(Boolean).filter(inScope);
  const untracked = git(['ls-files', '--others', '--exclude-standard', '-z'])
    .split('\0').filter(Boolean).filter(inScope);
  const files = [...new Set([...tracked, ...untracked])];
  const findings = [], suppressions = [], tokenChanges = [];
  let scannedAddedLines = 0;

  const scan = (file, line, text) => {
    scannedAddedLines++;
    if (cfg.tokenFiles.includes(file)) { tokenChanges.push({ file, line }); return; }
    const ignore = text.match(/design-lint-ignore:\s*([A-Za-z0-9_-]+)\s*:\s*(.+)/);
    const matches = RULES.filter(rule => rule.re.test(text));
    const entry = ignore && exceptions.find(e => e.id === ignore[1] && e.file === file);
    if (text.includes('design-lint-ignore:')) {
      suppressions.push({ file, line, id: ignore?.[1] || null,
        reason: ignore?.[2] || '', registryMatched: Boolean(entry), matchedRules: matches.map(r => r.id) });
      if (!entry || !entry.reason || !entry.ruleIds || !entry.sourceDecision) {
        findings.push({ file, line, rule: 'unregistered-ignore', detail: 'Kein gültiger, nachvollziehbarer Registereintrag.' });
      }
    }
    for (const rule of matches) {
      if (entry && entry.reason && entry.sourceDecision && entry.ruleIds?.includes(rule.id)) continue;
      findings.push({ file, line, rule: rule.id, text: text.trim().slice(0, 180) });
    }
  };

  for (const file of files) {
    if (untracked.includes(file)) {
      fs.readFileSync(file, 'utf8').split(/\r?\n/).forEach((line, index) => scan(file, index + 1, line));
      continue;
    }
    const diff = git(['diff', '--no-ext-diff', '--no-color', '--unified=3', '--diff-filter=ACMR', mergeBase, '--', file]);
    let newLine = 0, inHunk = false;
    for (const row of diff.split('\n')) {
      const hunk = row.match(/^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@/);
      if (hunk) { newLine = Number(hunk[1]); inHunk = true; continue; }
      if (!inHunk || row.startsWith('\\ No newline')) continue;
      if (row.startsWith('+')) { scan(file, newLine, row.slice(1)); newLine++; }
      else if (row.startsWith(' ')) newLine++; // Kontextzeilen zählen zur neuen Datei.
      else if (row.startsWith('-')) { /* Löschung verändert die neue Zeilennummer nicht. */ }
      else if (row.startsWith('diff ') || row.startsWith('+++ ') || row.startsWith('--- ')) inHunk = false;
    }
  }

  const status = !files.length || !scannedAddedLines ? 'not_applicable' : findings.length ? 'failed' : 'partial';
  const report = { template: 'ANZUPASSEN', status,
    scope: 'konfigurierte zeilenbasierte Vorprüfung; kein vollständiger Kontext-/Komponentenparser',
    requestedBase, baseCommit, mergeBase, files, scannedAddedLines, findings, suppressions, tokenChanges,
    inventoryEvidence: cfg.inventoryEvidence,
    openRequirements: ['Syntax-/AST-Kontext pro verwendeter Sprache', 'mehrzeilige Deklarationen',
      'Original-Logo-Hashausnahmen', 'Komponenten-Inventarcheck', 'gebundene dynamische Stylewerte'] };
  fs.mkdirSync(path.dirname(path.resolve(cfg.outFile)), { recursive: true });
  fs.writeFileSync(cfg.outFile, JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ status, files: files.length, scannedAddedLines, findings: findings.length,
    trackedSuppressions: suppressions.length, report: cfg.outFile }));
  // Nicht anwendbar ist ausdrücklich kein PASS und darf im Orchestrator nicht als bestandener UI-Gate zählen.
  // Regex-Vorprüfung ohne Befund ist noch kein vollständig implementiertes Design-Lint-Gate.
  process.exitCode = status === 'failed' ? 1 : status === 'not_applicable' ? 3 : 2;
}

try { main(); }
catch (error) {
  console.error(JSON.stringify({ status: 'blocked', passed: false, detail: String(error.message || error) }));
  process.exitCode = 2;
}
```

Ein späterer Aufruf lautet nach tatsächlicher Einrichtung beispielsweise `rtk node scripts/design/design-lint.mjs --config=docs/design/lint-inventory.json --base=dev`. Vorher wird geprüft, ob dieser lokale Zweig die tatsächliche Integrationsbasis ist. Der Bericht hält die aufgelöste Basis und Merge-Base fest. Kein automatischer Fallback auf einen historischen Remotezweig.

## 9. Gesamtablauf und Gate-Entscheidungen

1. **Plan – Builder:** Fachvertrag, Manifest, Tokens, Governance, Komponenten und Baseline lesen; Umfang und UI-Plan dokumentieren.
2. **Umsetzung – Builder:** Lokale, auftragsbezogene Änderung mit vorhandenen Komponenten und Original-Assets.
3. **Gate 1 – Design-Lint:** Diff, Integrationsbasis, neue Werte, Kontext, Inventar und Unterdrückungen prüfen. Bei Fehler korrigieren; bei fehlender Voraussetzung Blocker benennen.
4. **Gate 2 – DOM-/Stil-/Geometrie-Audit:** Betroffene Ansichten in der anwendbaren Matrix mit echten Fixtures prüfen; Screenshots und Mapping erzeugen. Nur vollständiger Nachweis trägt `passed`.
5. **Gate 3 – Verhalten:** Relevante vorhandene Abläufe und durch die Änderung berührte Zustände überprüfen.
6. **Gate 4 – isolierter Vision-Reviewer:** Frischer Checker mit den tatsächlichen Bildern, Regeln, Auftrag und gültiger Baseline; validiertes JSON.
7. **Entscheidung:** Bei PASS die verbleibende anwendbare Regression und verlangten Projekt-Gates durchführen, Commit/Patch vorbereiten und autorisierte Baselineänderungen mit Evidenz dokumentieren. Bei FAIL vor Runde 3 die gemeldeten BLOCKER/MAJOR korrigieren und relevante Gates erneut ausführen. Bei FAIL in Runde 3 Bericht erstellen und Schleife beenden. Bei BLOCKED nur die konkrete fehlende Voraussetzung adressieren; keine erfundenen Nachweise.
8. **Übergabe:** Tatsächliche Ergebnisse, verbleibende MINOR/Designschulden, Regeln, Dateien und Zustände nennen. Ein vorbereitetes Paket ist keine Produktionseinführung oder gemergte Änderung.

Nur tatsächliche Vision-Aufrufe zählen zur Grenze von drei. Namen, neue Finding-IDs oder eine Umbenennung derselben Aufgabe setzen die Grenze nicht zurück. Deterministische Nachprüfungen werden auf relevante Änderungen und verbleibende Risiken begrenzt; bestehende vorgeschriebene Release-Gates bleiben vollständig.

Der Orchestrator akzeptiert eine Teilprüfung mit `partial`, eine übersprungene Prüfung oder eine Nullauswahl nicht als bestandene Phase. Der Builder darf diese Semantik nicht durch Exitcodes, leere Arrays, geänderte Filter oder reduzierte Regeln umgehen.

## 10. Einrichtung in vier Ausbaustufen

### Stufe 1 – gemeinsame Grundlage

- [ ] Vorhandenen Arbeitsstand, Fachvertrag, Tokenbestand, Original-Assets und Agenten-Einstiege erfassen.
- [ ] `DESIGN_MANIFEST.md` und dieses Governance-Dokument integrieren, alle Einstiegspunkte auf dieselben Quellen verweisen lassen.
- [ ] Tokenpräzisierungen im bestehenden `static/css/tokens.css` abgleichen; 400/600 und 44/48 konsistent halten.
- [ ] Komponenten-Inventar und konkrete Designschulden anlegen.
- [ ] Vorlage D an tatsächliche Syntax-/Diffkontexte anpassen; Ausnahmen nachvollziehbar registrieren und tatsächliche Prüfungen belegen.

### Stufe 2 – reproduzierbar sehen und messen

- [ ] Synthetische Fixtures `default`, `empty`, `stress` und tatsächliche Aufrufmechanismen einrichten beziehungsweise wiederverwenden.
- [ ] Reale Bereitschafts-, Root-, Regions- und Referenzselektoren inventarisieren; bei Bedarf begründete Testattribute ergänzen.
- [ ] Vorlage C an vorhandene Abhängigkeiten, Theme-Steuerung, Fontstrategie und axe-Regelbestand anpassen.
- [ ] Prüfauswahl, Anzahl der Fälle und Fixture-Nachweis fail-closed absichern.
- [ ] Reale Screenshots und gültige Baselines erzeugen, mit Herkunft und Nachweisen dokumentieren.

### Stufe 3 – unabhängig prüfen

- [ ] Maker und Checker trennen; Reviewer-Kontext mit Vorlage B und eindeutigen Referenzen vorbereiten.
- [ ] Saubere Bilder, annotierte Bilder, Bereiche und Vergleichsmontage bereitstellen.
- [ ] JSON-Struktur und PASS-Bedingungen maschinell validieren.
- [ ] Grenzen von drei Vision-Aufrufen und fünf Findings im Orchestrator durchsetzen.
- [ ] Eskalationsbericht mit tatsächlich offenen Ursachen erzeugen können.

### Stufe 4 – Regression und spätere Agenten absichern

- [ ] Relevante Verarbeitung-, Fehler-, kurze-Quelle-, Bearbeitungs- und Unterbrechungszustände ergänzen.
- [ ] Vorhandene Verhaltensprüfungen erhalten und gezielt um geänderte Risiken ergänzen.
- [ ] Eigene Visual-Regression gegen gültige Baselines einrichten; keine automatische Übernahme neuer Bilder nur wegen eines fehlgeschlagenen Vergleichs.
- [ ] Isolierte Entwicklungsansicht im vorhandenen Stack nutzen, sofern sie Aufwand und Reproduzierbarkeit verbessert.
- [ ] Manifestversion, DM-Regeln, Nachweise und bekannte Designschulden in jeden UI-Arbeitsauftrag und jede Übergabe aufnehmen.

## 11. Integrations- und Vollständigkeitsnachweis dieser Fassung

| Inhalt der gelieferten Ursprungsvorlage | Integration in dieser Fassung |
|---|---|
| Ursachenmatrix | Abschnitt 1, als Arbeitsheuristik eingeordnet. |
| Fünf Schichten 0–4 | Abschnitt 2 vollständig erhalten. |
| Regeln, Baseline, Altlasten und Änderungen | Abschnitt 3, mit bestehender Autorisierung und Fachvorrang. |
| Tokens und Anti-Slop-Liste | Abschnitt 4, auf kanonische Ploudrli-Quelle und DM-Regeln gebunden. |
| Komponenten-Inventar und UI-Plan | Abschnitt 4, tatsächlicher Bestand statt angenommener neuer Features. |
| Fixture-/Viewport-/Theme-Matrix | Abschnitt 5, mit anwendbarem Umfang und Nullauswahl-Fehlerschutz. |
| Lint, Computed Styles, Accessibility und Verhalten | Abschnitt 6, mit konkreten Robustheitsanforderungen. |
| Acht Praxis-Muster | Abschnitt 7 vollständig erhalten und auf Ploudrli angepasst. |
| Builder- und Reviewer-Vorlagen | Abschnitt 8 und identische separate Promptdateien. |
| JSON-Review-Ausgabe | Abschnitt 8, zusätzlich PASS-/Abdeckungsschutz. |
| Playwright- und Diff-Lint-Code | Abschnitt 8 und separate `.mjs`-Dateien, ausdrücklich anzupassen/nicht ausgeführt. |
| Gate-Gesamtablauf | Abschnitt 9; begrenzter Maker-Checker-Loop. |
| Vier Ausbaustufen | Abschnitt 10 vollständig erhalten. |

**Bewusst korrigierte generische Annahmen:** kein zweites `DESIGN.md` als eigene Quelle; kein historischer `origin/main`-Default; keine neue Chat-/Sprecher-/Uploadarchitektur; keine 24-px-Fehler-/44-px-Warnlogik für dieses Projekt; keine unsichtbaren Ghost-Aktionen; keine automatische Font-Fallback-Ablehnung; keine erneute allgemeine Freigabe für bereits beauftragte Einrichtung; keine Behauptung lauffähiger unveränderter Vorlagenskripte.

**Abschlussstatus:** Dieses Dokument und seine Vorlagendateien sind erstellt. Die daraus vorgesehenen Repository-Checks wurden hier nicht als Browser-/Integrationsprüfung ausgeführt. Der konkrete Claude-Code-Auftrag benennt die nächsten Implementierungsschritte und Nachweise. Er darf offene Templates und fehlende Baselines nicht als bereits bestandene Prüfung übernehmen.
