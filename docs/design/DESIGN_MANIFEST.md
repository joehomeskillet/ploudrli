# Ploudrli Design-Manifest

**Version:** 1.2  
**Status:** verbindliche Gestaltungsgrundlage; Version 1.2 ergänzt den Admin-Vertrag 1.0, DM-01 bis DM-22 bleiben inhaltlich erhalten  
**Stand:** 4. Dezember 2026  
**Grundlage:** aktuelle Nutzerentscheidung «flach wie früher, aber durchdachter»; positive Referenz B1 und erste Polish-Runde, bereitgestellte Ansichten A1–A3, zwölf synthetische Personas und SDD v1. Der gerahmte Header B2 ist ausdrücklich verworfen.  
**Ziel:** eine gemeinsame, überprüfbare Designsprache für Aufnahme, Aufnahmenliste, Arbeitsliste, Dokumentbearbeitung, Ablage und Administration

## 1. Geltung und Entwurfscharakter

Manifest 1.1 ist im geprüften Repository `joehomeskillet/ploudrli` auf `dev` bereits integriert. Version 1.2 ergänzt die Administration auf der geprüften Basis `f943a2a85269fc877cda3d261aa0aa392f357a33`. Die bestätigte flache Designrichtung und DM-01 bis DM-22 bleiben erhalten. Owner-Vorgaben in `AGENTS.md`, die zentrale Tokenquelle `static/css/tokens.css` und der fachliche Vorrang von `clinic-spec/CLAUDE.md` gelten weiter. Der Admin-Vertrag wird über die tatsächlich eingelesene Root-`AGENTS.md` und die gemeinsamen Designeinstiege verbindlich eingebunden. Die Erweiterung verändert keine Architektur.

**MUSS** bezeichnet die überprüfbare Gestaltungsanforderung. **SOLL** bezeichnet die Voreinstellung, von der aus einem konkreten Aufgaben- oder Bediengrund abgewichen werden darf. Eine Abweichung wird mit betroffener Regel, Grund, Auswirkung und Prüfnachweis festgehalten. Sie löst keinen pauschalen zusätzlichen Freigabeprozess aus. Explizite aktuelle Nutzeranweisungen und bestehende höherrangige Projektvorgaben bleiben massgebend.

Die Persona-Review beschreibt plausible Nutzungssituationen. Sie ist kein Interview mit Mitarbeitenden und belegt keine gemessene Benutzerfreundlichkeit. Die Regeln adressieren Unterbrechungen, unterschiedliche Werkzeugroutine, geteilte Arbeitsplätze, lange Texte und wiederkehrende Schreibaufträge. Alter, Name, Geschlecht oder Berufsbezeichnung sind keine Stellvertreter für digitale Fähigkeiten. [Q1]

## 2. Gestalterischer Kern

**Ploudrli bleibt flach und wird durch Anordnung, Abstände, Ausrichtung und verständliche Zustände verfeinert.** Die erste Polish-Runde und die vom Nutzer bestätigte flache Ansicht B1 bestimmen die Formensprache. Das originale Logo steht frei, die Navigation hat schlichte Textreiter mit aktiver Unterlinie, das Konto einen erkennbaren Avatar. Aufnahmetitel bleiben Teil der ruhigen Tabellenzeile. Logo, Navigation, Konto und Titel erhalten keine zusätzlichen Controlkästen. Petrol gibt Texten und Struktur Gewicht; Bordeaux lenkt auf die jeweils wichtigste Handlung. Der warme helle Canvas und die abgestimmten dunklen Flächen bleiben erhalten.

Die Anwendung soll ihre Qualität durch lesbare Inhalte, stabile Ausrichtung, verständliche Zustände und verlässliche Bedienung zeigen. Gestaltung entscheidet, was als Erstes erfasst wird, was zusammengehört und welcher nächste Schritt möglich ist. Eine kurze Liste darf freie Fläche lassen. Ein langes Dokument erhält Platz. Eine Aufnahme auf dem Handy konzentriert sich auf Aufzeichnen, Pausieren und Beenden.

Die Leitfragen jeder Ansicht sind:

1. **Was sehe ich?** Objekt, Zweck und Arbeitskontext sind benannt.
2. **Was ist tatsächlich geschehen?** Speicherung, Verarbeitung, Bearbeitung und Weitergabe sind unterscheidbar.
3. **Was kann ich jetzt tun?** Eine Hauptaktion führt zur aktuellen Aufgabe.

## 3. Verbindliche Gestaltungsnormen

### DM-01 – Eine gemeinsame Designquelle

**MUSS:** Farben und semantische Zustandsfarben stammen aus `static/css/tokens.css`. Abstände, Schriftgrössen, Radien und Höhen verwenden die gemeinsame, im Projekt dokumentierte Tokenquelle. Neue Werte werden dort zentral ergänzt. Seiten dürfen keine eigene Palette oder leicht abweichende Kopie der Standardkomponenten anlegen. Die unveränderten Original-Logos aus `static/img/brand/` werden verwendet; Wortmarke und Symbol werden weder mit CSS nachgebaut noch neu gezeichnet. Bestehende Komponenten werden zuerst erweitert, bevor gleichartige neue entstehen. `docs/design/DESIGN_MANIFEST.md` ist die Gestaltungsreferenz für alle am Projekt arbeitenden Agenten.

**MUSS zur Marke:** Der Container des Original-Logos ist freistehend, ohne zusätzlichen Rahmen, Kachelfüllung, Erhöhung oder Schatten. Ein Navigationsziel am Logo erhält eine ausreichend grosse Trefferfläche und sichtbaren Fokus; daraus entsteht keine gerahmte Logo-Schaltfläche.

**SOLL:** Vorhandene CSS-Präfixe über eine einmalige Zuordnung an die gemeinsamen Tokens anbinden, falls eine sofortige Umbenennung unnötige Änderungen verursachen würde.

**Begründung:** Gleich aussehende Zustände müssen in Aufnahmen, Arbeitsliste, Detail und OpenCloud dieselbe Bedeutung behalten. Agenten dürfen die Designrichtung nicht bei jedem Auftrag neu interpretieren.

### DM-02 – Breite Arbeitsflächen und gezielte Lesebreite

**MUSS:** Desktop-Listen nutzen die verfügbare Breite innerhalb der gemeinsamen Seitenränder. Eine globale schmale Zentrierung oder ein pauschales `max-width: 1200px` für die Anwendung ist ausgeschlossen. Textabsätze erhalten dagegen eine begrenzte Lesebreite.

**SOLL:** Dokument- und Quelltextabsätze auf ungefähr 65–80 Zeichen pro Zeile begrenzen; die umgebenden Bereiche, Tabellen, Werkzeugleisten und Aktionen dürfen breiter sein. Bei einer Detailansicht mit Quelle und Dokument ist etwa 40:60 der Ausgangspunkt. Eine konkrete längere Quelle kann eine andere sinnvolle Gewichtung rechtfertigen.

**Begründung:** Schreibarbeit braucht gleichzeitig Kontext und nutzbare Textfläche. Ein grosser Bildschirm soll diese Arbeit erleichtern; kleine Textspalten und leere Seitenränder leisten das nicht.

### DM-03 – Ein klares Raster

**MUSS:** Normale Abstände folgen dem 8-px-Rhythmus; 4 px sind die Unterteilung für eng zusammengehörige Elemente. Die Skala lautet 4, 8, 12, 16, 24, 32, 40, 48 und 64 px. Rahmenbreiten, optische Symbolkorrekturen und Typografie sind davon ausgenommen. Die Ausnahme legitimiert keine beliebigen Containerabstände.

**SOLL:** Innenabstand von Bereichen 24 px, Abstand zwischen Arbeitsbereichen 24 px, zwischen Titelgruppe und Werkzeugleiste 24–32 px, innerhalb eng zusammengehöriger Controls 8–12 px. Seitenränder: 32 px auf breitem Desktop, 24 px im mittleren Layout, 16 px auf kleinen Ansichten.

**Begründung:** Ein wiedererkennbarer Abstandsrhythmus ersetzt die nahe beieinanderliegenden Einzelwerte der bisherigen Vorschau, etwa 13, 14, 17, 19 und 22 px.

### DM-04 – Lesbarkeit vor künstlicher Verdichtung

**MUSS:** Operative UI-Texte sind mindestens 14 px gross. Dazu zählen Feldlabels, Tabellenüberschriften, Zeitangaben, Status, Zuständigkeit, Zugriff, Konto, Hilfetext und Fehlermeldungen. Dokumenttext und längere Erklärungen verwenden 16 px. Eine Verkleinerung auf 11–12 px zum Einpassen einer Zeile ist ausgeschlossen.

**SOLL:** Aufnahmetitel in Tabellen und Lesetext 16 px, operative UI-Texte 14 px, Bereichstitel 18 px, Seitentitel 28 px. Zeilenhöhen folgen den gemeinsamen Tokens: normal `--ui-line-body: 1.5`, längerer Lesetext `--ui-line-reading: 1.6`, Überschriften `--ui-line-heading: 1.15`. Eine höhere lokale Zeilenhöhe ist bei langen mehrzeiligen Titeln zulässig, wenn dies die Lesbarkeit verbessert. 12 px bleibt auf entbehrliche technische Versionsangaben oder die ausserhalb der Produktoberfläche liegende Vorschaukennzeichnung beschränkt. Der Token `--ui-label-min: 12px` ist kein erlaubter Standard für operative Feldlabels; diese verwenden `--ui-font-control: 14px`, Metadaten `--ui-font-meta: 14px`.

**Begründung:** Zurückhaltende Hierarchie entsteht durch Gewicht, Position und Gruppierung. Informationen, die für die nächste Handlung notwendig sind, dürfen nicht optisch verschwinden.

### DM-05 – Wenige Gewichte, erkennbare Hierarchie

**MUSS:** Die Reihenfolge Seitentitel → Bereichstitel → Objekttitel → Metadaten bleibt visuell erkennbar. Gleiche Ebenen verwenden dieselbe Typografie. Fliesstext ist regulär, handlungsrelevante Titel und Controls sind semibold. Ganze Absätze werden nicht fett gesetzt.

**MUSS:** Pro Produktoberfläche genau die zwei kanonischen Gewichtsstufen verwenden: 400 für normalen Text und 600 für Hervorhebungen, Bedienelemente und Überschriften. Die Hierarchie entsteht zusätzlich durch Schriftgrösse, Abstand und Position; weitere Gewichtsstufen werden nicht lokal ergänzt. Bestehende verfügbare Schriften nutzen, ohne zur Laufzeit externe Schriftressourcen nachzuladen.

**Begründung:** Deutliche Gewichtung erlaubt eine ruhigere Oberfläche als ein gleichzeitiger Einsatz vieler Rahmen, Farben und Badges.

### DM-06 – Eine dominante Handlung je aktuelle Aufgabe

**MUSS:** Pro Ansicht ist höchstens eine operative Aktion im Markenakzent visuell dominant: Bordeaux im hellen Modus, die bereits vorhandene Rosévariante im dunklen Modus. Die Implementierung verwendet dafür `--brand-accent` und `--ui-on-accent`. Operative Aktionen wie Aufnahme starten, Speichern, Zuordnen, Filter anwenden/entfernen, Löschen und Dialogschliessen erscheinen als erkennbare Buttons mit Rahmen oder Füllung. Sekundäre Möglichkeiten bleiben zugänglich. In einem modalen Dialog übernimmt die Dialogaktion die Hauptrolle; Hintergrundaktionen treten visuell und funktional zurück.

**MUSS zur Navigation:** Branding, Hauptreiter, Aufnahmetitel als Datensatznavigation und Kontozugang sind eigene Komponentenrollen. Das Logo bleibt freistehend. Hauptreiter sind flache Textnavigation ohne umlaufenden Rahmen, abgerundete Kachel, dauerhafte Füllung oder Schatten. Nur der aktive Reiter erhält die gemeinsame Akzentunterlinie. Das Konto ist über Avatar und zugängliche Bezeichnung erkennbar und erhält keinen zusätzlichen Rechteckkasten. Aufnahmetitel werden nicht als umrandete Minibuttons dargestellt. Ein Link oder nativer Button folgt der tatsächlichen Interaktion; sein HTML-Tag erzwingt keine rechteckige Buttonoptik. Sichtbarer Fokus und ausreichende Trefferflächen gelten für alle Rollen. Diese ausdrückliche Nutzerpräzisierung ersetzt die vorherige pauschale Übertragung der Aktionsoptik auf Navigation und Marke.

**SOLL:** In der Liste ist «Neue Aufnahme» primär. In der Detailansicht ist «Dokument bearbeiten» beziehungsweise während der Bearbeitung «Änderungen speichern» primär; «Neue Aufnahme» im Header ist dort sekundär. Auf dem Handy ist während einer laufenden Aufnahme «Aufnahme beenden» primär und «Pausieren» sekundär.

**Begründung:** Zwei gleich starke Bordeaux-Schaltflächen für unterschiedliche Aufgaben erzeugen einen Entscheidungskonflikt. Nicht jede Seite benötigt eine künstlich hervorgehobene Aktion.

### DM-07 – Flächen gliedern, ohne Karten zu stapeln

**MUSS:** Eine Fläche bezeichnet eine sachliche Einheit. Zusätzliche Karten innerhalb einer bereits gerahmten Einheit brauchen einen funktionalen Grund. Tabellenzeilen sind Zeilen, keine voneinander schwebenden Kacheln. Schatten dürfen keine fehlende Struktur ersetzen.

**SOLL:** Warmer Canvas, weisse beziehungsweise dunkle Inhaltsflächen, ein ruhiger Trenner. Kontrollelemente haben 8 px Radius, grössere Bereiche und Dialoge 12 px, Badges 4 px. Schatten bleiben auf echte Überlagerungen wie Dialoge und Menüs begrenzt.

**Begründung:** Weniger Oberflächenwechsel geben Texten und Aufgaben mehr Gewicht. Die Anwendung bleibt fachlich und präzise.

### DM-08 – Farbe hat eine feste Aufgabe

**MUSS:** Petrol strukturiert und trägt Text; Bordeaux kennzeichnet die wichtigste Handlung beziehungsweise den aktiven Navigationsakzent. Erfolg, Warnung, Fehler und laufende Verarbeitung haben eigene semantische Tokens. Ein Zustand erhält nicht je Ansicht eine andere Farbe. Farbe vermittelt nie allein die Bedeutung.

**SOLL:** Mehrzahl der Oberfläche neutral halten. Badges verwenden einen zurückhaltenden farbigen Hintergrund und gut lesbaren Text. «Zu korrigieren» bleibt beispielsweise in Aufnahmen und Arbeitsliste identisch. Grüner Erfolg benötigt ein belegtes Ergebnis.

**Begründung:** Farbkonkurrenz und wechselnde Statusfarben erschweren das schnelle Erkennen wiederkehrender Aufgaben. [Q2]

### DM-09 – Vier unabhängige Aussagen

**MUSS:** Zugriff, Zuständigkeit, technische Verarbeitung und fachliche Bearbeitung werden weder begrifflich noch im Datenmodell pauschal zu einem Status zusammengezogen. Ihre Beziehung folgt dem bestätigten Fachprozess. Eine organisatorische Zuweisung darf nicht ohne erklärten Vertrag eine Berechtigungserweiterung suggerieren oder auslösen.

**SOLL:** «Nur für mich» als Zugriffshinweis bei den Metadaten; «Schreibdienst Hauptklinik» beziehungsweise «Zuordnung offen» in der Zuständigkeit; «Text wird erstellt» als Verarbeitung; «Zu korrigieren» als Arbeitsstand. Zusätzliche Zustände werden nur angeboten, wenn sie vom tatsächlichen System unterstützt werden.

**Begründung:** Gespeichert bedeutet weder gesendet noch geprüft. Eine fehlende Sekretariatszuordnung ist bei einer persönlichen Notiz kein Fehler. [Q1, Q2]

### DM-10 – Listen lassen sich überfliegen

**MUSS:** Aufnahmetitel, Zeitpunkt, relevante Zuständigkeit und Arbeitsstand bleiben in einer stabilen Spaltenordnung erkennbar. Der Titel ist eine benannte, tastaturbedienbare Datensatznavigation mit deutlichem Hover und Fokus. Er erhält keinen zusätzlichen umlaufenden Rahmen oder Kasten. Eine ausdrücklich beschriftete Öffnen-Schaltfläche kann ergänzend bestehen. Zeilen dürfen ihre Bedienbarkeit nicht ausschliesslich über einen unsichtbaren Klickbereich vermitteln.

**SOLL:** Titel flexibel breit, Zeiten und Dauer kompakt, Status und Zuständigkeit so breit, dass normale Begriffe lesbar sind. 80 px Mindestzeilenhöhe sind der Ausgangspunkt für Titel, eine Metadatenzeile und die notwendige Buttonfläche; die Höhe wächst bei Umbruch. Keine feste Höhe mit abgeschnittenem Inhalt. Dauern rechtsbündig, Zeitwerte mit gleich breiten Ziffern. Leere Fläche unter kurzen Listen bleibt leer.

**Begründung:** Die wichtigsten Wiedererkennungsmerkmale erhalten die meiste Breite. Ein langer Dateiname darf nicht das gesamte Tabellenraster bestimmen.

### DM-11 – Filter folgen ihrer Nutzungshäufigkeit

**MUSS:** Suche und die für die Aufgabe häufigen Kriterien sind direkt sichtbar; vorhandene fachliche Filter bleiben erhalten. Weitere Kriterien sind geordnet erreichbar. Jedes aktive Kriterium bleibt auch bei geschlossener Filterfläche erkennbar und einzeln entfernbar. Suche, Sortierung und Filter behalten beim Rücksprung ihre Wirkung, soweit noch gültig.

**SOLL:** «Suche», «Bearbeitung», «Weitere Filter» und eine zurückhaltende Sortierung bilden den Ausgangspunkt. In einer arbeitsteiligen Queue kann Zuständigkeit den wichtigsten direkten Filter darstellen. Gespeicherte Ansichten zeigen ihre tatsächlichen Kriterien, keine undurchsichtigen Namen allein.

**Begründung:** Sechs gleich gewichtete Dropdowns beanspruchen viel Aufmerksamkeit, bevor ein einziger Eintrag betrachtet wurde. [Q1, Q2]

### DM-12 – Quelle, Zusammenfassung und Dokument sind eigene Objekte

**MUSS:** Herkunft, Bearbeitbarkeit und Aktualisierungsbeziehung sind eindeutig. Aktionen nennen ihr Ziel: «Dokument bearbeiten», «Transkription herunterladen», «Zusammenfassung neu erstellen». Eine manuelle Dokumentänderung überschreibt nicht stillschweigend die Quelle; eine Neugenerierung darf keine manuelle Bearbeitung unbemerkt ersetzen.

**SOLL:** Dokument als Hauptarbeitsbereich, Quelle und abgeleitete Zusammenfassung in einer klar bezeichneten Begleitfläche. Version oder Zeitpunkt nur anzeigen, wenn das System sie verlässlich liefert. Relevante Unterschiede als Inhaltshinweis erklären, ohne technische Debug-Angaben im Alltag zu zeigen.

**Begründung:** Eine Datei «Word-Dokument» ist ein Ausgabeformat, noch keine Aussage über ihre fachliche Prüfung oder ihre Beziehung zur Transkription. [Q1, Q2]

### DM-13 – Leere Ergebnisse haben keine Scheininhalte

**MUSS:** Fehlende Erwähnungen in einer Quelle werden nicht als bestätigte fachliche Abwesenheit formuliert. Die Oberfläche unterscheidet «kein Inhalt vorhanden», «noch in Verarbeitung», «keine passenden Treffer» und «nicht geladen». Leere Überschriftenblöcke werden nicht zur Füllung einer Seite wiederholt.

**SOLL:** Bei sehr kurzer Quelle kompakt: «Für eine strukturierte Zusammenfassung liegen zu wenige Inhalte vor.» Darunter eine passende Aktion oder der verfügbare Quelltext. Wenn einzelne relevante Felder fehlen, «In der Quelle nicht genannt» statt «Keine». Ein fachlich erforderliches leeres Feld darf weiterhin ausdrücklich sichtbar sein.

**Begründung:** Aus «Vielen Dank.» folgt weder ein dokumentierter Gesprächsanlass noch eine bestätigte Abwesenheit von Anliegen, Vereinbarungen oder offenen Punkten. [Q1, Q2]

### DM-14 – Mikrocopy beschreibt die tatsächliche Wirkung

**MUSS:** Handlungen und Rückmeldungen nennen Objekt und Wirkung. «Neue Aufnahme» öffnet die Vorbereitung; «Aufnahme starten» startet tatsächlich die Aufnahme. «Gespeichert», «übergeben», «Text erstellt» und «fachlich geprüft» bleiben getrennte Aussagen. Begriffe, Perspektive und Schweizer Schreibweise bleiben konsistent.

**SOLL:** «Nur für mich» durchgängig für persönlichen Zugriff; «In OpenCloud speichern» für die konkrete Ablageaktion; «Kopie gespeichert» bei einer Kopie. Platzhalter ergänzen sichtbare Labels, ersetzen sie nicht. Technische Begriffe wie Staging, Job-ID und Modellversion erscheinen nur dort, wo sie für Diagnose oder eine informierte Entscheidung gebraucht werden.

**Begründung:** Verständlichkeit entsteht durch eine zutreffende Aussage. Eine freundlich klingende, aber zu weit gehende Erfolgsmeldung schafft falsche Erwartungen.

### DM-15 – Jeder Zustand gehört zur Komponente

**MUSS:** Komponenten sind für Standard, Hover, Fokus, Aktivierung, Auswahl, deaktiviert und beschäftigt spezifiziert, soweit diese Zustände vorkommen. Datenflächen unterscheiden Laden, vorhanden, leer und Fehler. Ein Fehlerzustand bietet eine passende nächste Handlung und erhält bereits vorhandene Inhalte.

**SOLL:** Laden innerhalb des betroffenen Bereichs anzeigen. Bereits geladene Tabellen bei einer Aktualisierung stehen lassen. Beschäftigte Aktionen gegen Doppelauslösung absichern, ihre Beschriftung konkretisieren und ihre Breite stabil halten. Keine fiktiven Prozentwerte oder garantiert wirkenden Restzeiten.

**Begründung:** Ein ruhiger Normalzustand reicht für eine Klinik-Arbeitsoberfläche nicht aus. Unterbrechungen und Wiederaufnahme sind reguläre Bedienfälle.

### DM-16 – Fokus und Tastatur sind sichtbar gestaltet

**MUSS:** Interaktive Elemente verwenden passende HTML-Semantik und sind in sinnvoller Reihenfolge erreichbar. Sichtbarer Fokus darf nicht entfernt oder durch feste Leisten verdeckt werden. Dialoge erhalten einen Namen, geregelten Eintritt, geregelte Rückkehr und einen erreichbaren Abschluss. Tabs und Menüs werden nicht nur optisch nachgebildet.

**SOLL:** Fokuslinie 3 px, Abstand 3 px, mit einem kontrastierenden fokusspezifischen Token. Nach einer Mutation zurück zur passenden Aktion; nach Entfernen einer Zeile zu einem sinnvollen verbleibenden Element. Schwebende Werkzeugleisten benötigen reservierten Platz und passende Scroll-Abstände.

**Begründung:** Tastaturarbeit ist für wiederkehrende Schreibaufträge relevant. WCAG 2.2 verlangt unter anderem sichtbaren und nicht vollständig durch selbst erzeugte Inhalte verdeckten Fokus; das Projektziel ist ein vollständig erkennbarer Fokus. [Q3]

### DM-17 – Bedienflächen und Text skalieren sinnvoll

**MUSS:** Bedienziele haben mindestens 44 px Höhe auf Desktop und mindestens 48 px bei Touchbedienung. Für reine Iconbuttons gilt dieselbe Mindestgrösse in beiden Dimensionen. Das gilt auch für flache Navigation, Logo-Ziel, Kontozugang und Aufnahmetitel. Ihre Trefferfläche benötigt keinen umlaufenden sichtbaren Rahmen. Operative Aktionsbuttons bleiben gemäss DM-06 erkennbar gefüllt oder umrandet. Standard-Formcontrols übernehmen mindestens 44 px Höhe, bei Touch mindestens 48 px. Textvergrösserung darf keine wesentlichen Informationen oder Aktionen unzugänglich machen. Ein Icon von 16 oder 20 px ist nicht zugleich die gesamte Trefferfläche.

**SOLL:** Mobile Formulare verwenden 16 px Text. Bei kleinen Breiten Bereiche stapeln, sekundäre Metadaten neu anordnen oder tabellarische Daten in verständliche Einheiten umsetzen. Kerninformationen bleiben erhalten. Die Reihenfolge im Dokument bleibt auch bei visueller Umstellung nachvollziehbar.

**Begründung:** 44/48 px sind verbindliche projektbezogene Mindestwerte. Sie werden nicht fälschlich als allgemeine WCAG-AA-Grenzwerte ausgegeben: SC 2.5.8 nennt 24 × 24 CSS px mit definierten Ausnahmen. [Q4]

### DM-18 – Heller und dunkler Modus sind vollständige Varianten

**MUSS:** Jeder verwendete semantische Farbtoken folgt der vorhandenen bewussten Theme-Zuordnung. Text, Grenzen, Fokus, Auswahl, Status und Dialoge werden in beiden Modi betrachtet. Ein globaler Invertierungsfilter oder alleinige Reduktion der Deckkraft ist kein Dunkelmodus. Die Theme-Steuerung folgt dem bestehenden Produktverhalten und wird durch diesen Feinschliff nicht eigenmächtig ersetzt.

**MUSS:** Normaler Text erreicht mindestens 4,5:1 zum tatsächlichen Hintergrund. Die sichtbare Implementierung und nicht nur ein isoliertes Tokenpaar wird geprüft. Die Einhaltung wird am gerenderten Element nachgewiesen; dieses Dokument behauptet keine bereits bestandene Konformitätsprüfung. Funktional notwendige Umrandungen werden getrennt von dekorativen Trennlinien behandelt. [Q5]

**Begründung:** Die exakte Markenfarbe bleibt als Markenwert erhalten. Für Interaktion auf dunklen Flächen darf eine ausdrücklich definierte, besser lesbare Variante verwendet werden.

### DM-19 – Aufnahme auf dem Handy bleibt eine konzentrierte Aufgabe

**MUSS:** Auf dem Handy bleibt der Produktumfang auf den bestätigten Aufnahmeablauf begrenzt. Der Desktop-Schreibplatz wird durch ein schmales Mockup nicht als neue mobile Bearbeitungsfunktion freigegeben. Mobile Aufnahmeansichten halten Aufnahmestatus, Dauer, Audioeingang und Beenden/Pausieren klar erkennbar. Die Oberfläche suggeriert keine laufende Aufnahme, wenn das System sie nicht bestätigt. Hinweise zu Mikrofonzugriff, Unterbrechung oder Gerätesperre erscheinen zu dem Zeitpunkt, an dem sie eine Handlung beeinflussen.

**SOLL:** Vorbereitung → Aufnahme → gesicherter Abschluss als klarer Ablauf. Erweiterte Audiooptionen bleiben erreichbar, treten aber während der Aufnahme zurück. Nach dem Abschluss werden Speicherausgang und Weiterverarbeitung getrennt gezeigt. Ein später Desktop-Schritt wird nur beschrieben, wenn er für die Aufgabe erforderlich ist.

**Begründung:** Die Handynutzung hat einen begrenzten Zweck. Desktop-Filter, Dateiformatwahl und lange technische Fussnoten dürfen diesen Aufnahmeablauf nicht übernehmen.

### DM-20 – Ablage und Weitergabe zeigen die tatsächliche Konsequenz

**MUSS:** Ein Ablagedialog benennt Zielordner, Dateiname, Format und relevante Zugriffsfolge. Eine gespeicherte Kopie ist vom Ursprung unterscheidbar. Gemeinsame Ablagen werden nicht mit einem pauschalen persönlichen Zugriffshinweis versehen. Erfolg erscheint erst nach bestätigtem Speichern.

**SOLL:** Zielwahl ist die Hauptaufgabe des Dialogs; bekannte Defaults reduzieren Aufwand. Der vollständige Zielpfad bleibt lesbar. «Speichern» wird erst aktiv, wenn ein gültiges Ziel besteht. Der Abschluss nennt die gespeicherte Datei und bietet «In OpenCloud öffnen» an, sofern eine tatsächlich nutzbare Zieladresse vorhanden ist.

**Begründung:** Ein bisher persönliches Dokument kann durch eine Kopie in einen gemeinsamen Bereich einen anderen Empfängerkreis erreichen. Diese Folge gehört an die Handlung, nicht in eine entfernte allgemeine Datenschutzseite.

### DM-21 – Beispiele sind realistisch, aber erkennbar synthetisch

**MUSS:** Mockups verwenden erfundene Inhalte und klare Kennzeichnung. Namen, Fallnummern und Konten sind keine tatsächlichen Personen- oder Patientendaten. Die Darstellung behauptet weder eine bestehende Integration noch echte Nutzerforschung.

**SOLL:** Beispiele decken kurze und lange Titel, bekannte und unbekannte Dauer, fehlende Zuordnung, kurze Quelle, laufende Verarbeitung, Nulltreffer, Verbindungsfehler und mobile Unterbrechung ab. Ein kurzer Datensatzsatz enthält verschiedene Aufgaben statt sechs nahezu identischer Zeilen.

**Begründung:** Ein Beispiel muss die relevanten Gestaltungsentscheidungen sichtbar machen und soll weder Sonderfälle verstecken noch ein ganzes produktives System vortäuschen.

### DM-22 – Nachweise entsprechen der tatsächlichen Prüfung

**MUSS:** Agenten unterscheiden Quellcodeprüfung, gerenderte Sichtprüfung, interaktive Prüfung und Prüfung am angebundenen System. Ein generiertes Bild ist eine Designillustration; es belegt weder ausführbaren HTML-Code noch korrekte Interaktion. Nicht ausführbare Prüfungen werden ausdrücklich als offen dokumentiert.

**SOLL:** Das Übergabepaket nennt geänderte Regeln, verwendete Tokens, betrachtete Personas, getestete Zustände und konkrete Einschränkungen. Designbilder werden aus demselben Gestaltungsbrief erzeugt, aber Manifest, Komponenten und Code bleiben die Referenz für Implementierung und Abnahme.

**Begründung:** Ein fertiges Erscheinungsbild und eine verlässliche Umsetzung sind unterschiedliche Nachweise. Beide sollen überprüfbar bleiben.

## 4. Gemeinsame Tokens

Die Farbquelle ist bereits vorhanden: `static/css/tokens.css`. Der letzte Abgleich dieses Entwurfs erfolgte direkt gegen die Dateien `BASE/static/css/tokens.css` und `REPO_OVERLAY/static/css/tokens.css` des Übergabepakets. Die Baseline enthält bereits die helle und dunkle Palette. Das Overlay erhält diese Farbwerte und ergänzt beziehungsweise präzisiert gemeinsame Geometrie- und Typografiewerte. Die einzige neue farbliche Rolle darin ist die starke Eingabegrenze im hellen Modus; ihr dunkles Gegenstück besteht bereits.

Die im Mockup genutzten `--pl-*`-Namen sind ausschliesslich eine Adapterebene zur isolierten Vorschau. Im Projekt werden bestehende Tokens direkt verwendet oder einmalig referenziert. Eine zweite Liste unabhängig veränderlicher Farbwerte ist ausgeschlossen. Die nachfolgenden Tabellen dokumentieren die geprüfte Quelle; sie ersetzen nicht die CSS-Datei.

### 4.1 Farbe

**Stabile Markenwerte:** `--brand-primary: #1C3D42`, `--brand-burgundy: #7A1C3E`, `--brand-cream: #F7F6F2`, `--brand-dark: #101C1F` und `--brand-accent-darkmode: #D18BA3`. Sie ändern sich zwischen den Themen nicht. Die semantischen Zuordnungen darunter wechseln bewusst. Die Tabelle zeigt aufgelöste Farbwerte; die Implementierung erhält die vorhandenen `var(...)`-Referenzen.

| Kanonischer Token | Hell | Dunkel | Verwendung |
|---|---|---|---|
| `--brand-accent` | `#7A1C3E` | `#D18BA3` | Dominante Aktion / aktiver Markenakzent |
| `--ui-on-accent` | `#FFFFFF` | `#101C1F` | Text und Symbol auf der dominanten Aktion |
| `--brand-canvas` | `#F7F6F2` | `#101C1F` | Anwendungsgrund |
| `--ui-surface` | `#FFFFFF` | `#17282C` | Inhaltsfläche, Dialog, Menü |
| `--ui-text` | `#183237` | `#F7F6F2` | Standardtext |
| `--ui-text-muted` | `#53666A` | `#A8BBBD` | Gut lesbare Nebenangabe |
| `--ui-border` | `#D5DDDA` | `#344B4F` | Trennlinie |
| `--ui-hover` | `#EDF0ED` | `#20363A` | Neutrale Hoverfläche |
| `--ui-primary` | `#1C3D42` | `#F7F6F2` | Vorhandene primäre Struktur-/Textrolle, kein zweiter CTA-Akzent |
| `--ui-on-primary` | `#FFFFFF` | `#1C3D42` | Gegenfarbe zur primären Strukturrolle |
| `--ui-focus` | `#7A1C3E` | `#D18BA3` | Fokus; Referenz auf `--brand-accent` |
| `--ui-input-border-strong` | `#73898C` – im Overlay ergänzt | `#CCD8D3` – bereits in der Baseline | Funktional starke Eingabegrenze |
| `--ui-success` | `#286345` | `#9AD7B0` | Bestätigter Erfolg |
| `--ui-success-bg` | `#E7F3EB` | `#203B30` | Erfolgsfläche |
| `--ui-warning` | `#80530B` | `#F1CD85` | Warnung / anstehender Schritt |
| `--ui-warning-bg` | `#FFF2D8` | `#43371F` | Warnungsfläche |
| `--ui-danger` | `#A12A3A` | `#FFABB5` | Fehler / destruktive Aktion |
| `--ui-danger-bg` | `#FCE8EB` | `#472932` | Fehlerfläche |
| `--ui-info` | `#285B84` | `#A3D0FF` | Information / Verarbeitung |
| `--ui-info-bg` | `#E7F1FA` | `#263D50` | Informationsfläche |

Der vorhandene Schatten ist im hellen Modus `--ui-shadow: 0 2px 10px #1C3D420A`, im dunklen Modus `none`. Der Dunkelmodus wird in der Baseline durch `.dark` beziehungsweise `[data-theme="dark"]` zugeordnet. Dieses Manifest führt keine abweichende automatische Theme-Mechanik ein. Eine Änderung der Theme-Steuerung wäre eine eigene, begründete Projektentscheidung.

Neue benötigte Rollen wie ein gesonderter Auswahlzustand werden in derselben Quelle ergänzt, falls die vorhandenen Tokens sie nicht abdecken. Vorhandene Farbwerte, Fokusfarben und Dunkelzuordnungen werden dafür nicht ersetzt. Der tatsächliche Kontrast im gerenderten Zustand bleibt zu prüfen; ein belegter Tokenbestand ist kein bereits bestandener Konformitätstest.

Die kanonische Schriftfamilie ist `--ui-font-sans: Inter, 'Segoe UI', system-ui, sans-serif`. Der bestehende Monospace-Token lautet `--ui-font-mono: 'JetBrains Mono', ui-monospace, monospace`. Neue externe Font-Abhängigkeiten sind für diesen Feinschliff nicht erforderlich.

### 4.2 Raum, Typografie und Form

Die Tabellen geben die tatsächlichen Namen und Werte der vorgeschlagenen Erweiterung in `REPO_OVERLAY/static/css/tokens.css` wieder. Die bestehende Nummerierung der Abstandstokens bleibt erhalten: Der numerische Suffix ist das Vielfache von 4 px, beispielsweise `--ui-space-6: 24px`. Er wird nicht auf eine neue fortlaufende Nummerierung umgestellt.

| Kanonischer Token | Wert | Bestand / Zweck |
|---|---:|---|
| `--ui-space-1` | 4 px | Bestehend; feine Zusammengehörigkeit |
| `--ui-space-2` | 8 px | Bestehend; Symbol/Text, enge Aktionsgruppe |
| `--ui-space-3` | 12 px | Bestehend; Control-Gruppe |
| `--ui-space-4` | 16 px | Bestehend; kleine Innenabstände |
| `--ui-space-6` | 24 px | Bestehend; Bereichsinnenraum und Spaltengap |
| `--ui-space-8` | 32 px | Bestehend; breiter Seitengutter |
| `--ui-space-10` | 40 px | Ergänzt; Abschnittswechsel |
| `--ui-space-12` | 48 px | Ergänzt; grössere Leerzustandsfläche |
| `--ui-space-16` | 64 px | Ergänzt; gezielt benötigter grosser Abstand |
| `--ui-radius-sm` | 8 px | Bestehend; Buttons und Eingaben |
| `--ui-radius-md` | 12 px | Bestehend; Bereiche und Dialoge |
| `--ui-radius-xs` | 4 px | Ergänzt; Badge / kompakte Markierung |
| `--ui-label-min` | 12 px | Von 11 auf 12 angehoben; nur entbehrliche Versions- und Vorschaumetadaten |
| `--ui-font-body` | 16 px | Ergänzt; Lesetext und Aufnahmetitel |
| `--ui-font-control` | 14 px | Ergänzt; Controls und operative Feldlabels |
| `--ui-font-meta` | 14 px | Ergänzt; operative Metadaten, Zeit, Zugriff, Status |
| `--ui-font-h1` | 28 px | Ergänzt; Seitentitel |
| `--ui-font-h2` | 18 px | Ergänzt; Bereichstitel |
| `--ui-line-body` | 1.5 | Ergänzt; regulärer Text |
| `--ui-line-reading` | 1.6 | Ergänzt; längerer Lesetext |
| `--ui-line-heading` | 1.15 | Ergänzt; Hauptüberschrift |
| `--ui-line-subheading` | 1.333333 | Ergänzt; Bereichstitel 18/24 px |
| `--ui-weight-body` | 400 | Ergänzt; normaler Text |
| `--ui-weight-medium` | 600 | Gemeinsame Betonung; kein drittes sichtbares Gewicht |
| `--ui-weight-semibold` | 600 | Ergänzt; semibold |
| `--ui-weight-heading` | 600 | Hauptüberschrift; Hierarchie durch Grösse und Position |
| `--ui-control-min` | 44 px | Ergänzt; Desktop-Controlhöhe nach Owner-Vorgabe |
| `--ui-target-min` | 44 px | Ergänzt; Mindestziel auf Desktop |
| `--ui-touch-min` | 48 px | Bestehend; Touch-Ziel nach Owner-Vorgabe |
| `--ui-header-min` | 72 px | Ergänzt; reguläre Desktop-Kopfzeile |
| `--ui-row-min` | 80 px | Ergänzt; Mindestzeilenhöhe, wächst mit Inhalt |
| `--ui-icon-size` | 20 px | Ergänzt; Standard-Icon, ohne Gleichsetzung mit Trefferfläche |
| `--ui-border-width` | 1 px | Ergänzt; Standardrahmen |
| `--ui-focus-width` | 3 px | Ergänzt; Fokuslinie |
| `--ui-focus-offset` | 3 px | Ergänzt; Fokusabstand |
| `--ui-read-max` | 75 ch | Ergänzt; reguläre maximale Lesebreite |

Seitenränder verwenden die bereits vorhandenen Raumtokens: breit `--ui-space-8`, mittel `--ui-space-6`, klein `--ui-space-4`. Ein zusätzlicher projektspezifischer Gutter-Alias darf auf diese Werte verweisen; er erzeugt keine neue Skala.

**Operative Lesbarkeit:** `--ui-label-min` ist eine unterste Ausnahmeschwelle und kein allgemeiner Stil für Labels. Kontoname, Zugriffshinweis, Tabellenmetadaten, Status, Dauer, Zeitpunkt, Formularlabel und Fehlermeldung bleiben mindestens 14 px. Die v1-Darstellung wichtiger Angaben in 11–12 px wird damit nicht fortgeführt.

Schriftmasse werden im Overlay in px dokumentiert. Eine spätere zentrale Umstellung auf gleichwertige rem-Werte ist möglich, ohne eine zweite Skala einzuführen. Entscheidend sind gemeinsame Tokens und ein funktionierendes Skalierungsverhalten.

## 5. Komponentenzustände und Beispielformulierungen

| Komponente / Fall | Standard | Abweichender Zustand | Erwartete Gestaltung und Verhalten |
|---|---|---|---|
| Primäraktion | «Änderungen speichern» | Speichern läuft | «Wird gespeichert …», keine Doppelauslösung, stabile Buttonbreite, Bearbeitungsinhalt bleibt sichtbar |
| Speichern | Bestätigter Erfolg | Ausgang unklar | Kein grüner Haken; «Speicherstatus konnte nicht bestätigt werden. Prüfen Sie den Stand erneut.» Keine ungeprüfte erneute Mutation erzwingen |
| Eingabe | Sichtbares Label | Ungültiger Wert | Konkreter Fehler am Feld, verständliche Korrektur, nicht nur rote Umrandung |
| Nicht verfügbare Aktion | Sichtbar und deaktiviert | Fehlende Voraussetzung | Grund im relevanten Kontext erklären, nicht nur über einen Hover-Tooltip |
| Filter | Suche und direkter Hauptfilter | Zusätzliche Filter aktiv | Sichtbare Kriterien mit einzelnen Entfernen-Aktionen; Ergebnisanzahl passt zum aktuellen Ausschnitt |
| Tabelle | Datenzeilen | Wird aktualisiert | Bestehende Zeilen erhalten; dezenter Hinweis im Listenbereich; keine vollständige leere Ersatzfläche |
| Tabelle | Datenzeilen | Nulltreffer | «Keine Aufnahme passt zu diesen Filtern.» plus «Filter zurücksetzen» |
| Tabelle | Noch keine Datensätze | Echte leere Liste | Zweck und passende erste Handlung; kein erfundener Verarbeitungsfehler |
| Tabelle | Datensätze | Laden fehlgeschlagen | «Aufnahmen konnten nicht geladen werden.» plus Wiederholen; vorhandene Daten ausdrücklich als bisherigen Stand zeigen |
| Zugriff | «Nur für mich» | Gemeinsamer Zugriff | Tatsächlichen bekannten Kontext nennen und «Wer hat Zugriff?» erhalten |
| Textverarbeitung | «Text wird erstellt» | Verarbeitung fehlgeschlagen | Aufnahme und Textverarbeitung getrennt behandeln; nur die tatsächlich fehlgeschlagene Stufe erneut anbieten |
| Kurze Quelle | Verfügbarer Text | Zu wenig strukturierbarer Inhalt | Kompakte Rückmeldung, keine lange Folge leerer Kapitel |
| Dialog | Benannter Titel, Ziel, Handlung | Abbruch / Abschluss | Fokus zum Auslöser oder zu sinnvoller Folgeaktion; verdeckte Hintergrundcontrols nicht erreichbar |
| Dokument | Gespeicherte Fassung | Ungespeicherte Änderung | Sichtbaren Änderungsstand erhalten; Verlassen entsprechend tatsächlichem Produktvertrag behandeln |
| Aufnahme | «Aufnahme läuft», Timer | Unterbrochen | Keine weiterlaufende falsche Aufnahmebestätigung; vorhandenen Stand und möglichen nächsten Schritt erklären |

Diese Formulierungen sind Beispiele. Die Implementierung muss sie an verlässlich unterscheidbare Zustände anbinden. Ein Frontend darf keinen unklaren Speicherausgang als sicheren Fehler oder sicheren Erfolg erraten.

## 6. Drei sichtbare Muster für die Überarbeitung

### Aufnahmen und Arbeitsliste

Eine starke Titelzeile und eine kompakte Werkzeugleiste stehen vor der breiten Liste. Die häufigste Suche ist deutlich breiter als der Statusfilter. Zusätzliche Filter werden nach Bedarf geöffnet. Zeit, Titel, Zuständigkeit und Arbeitsstand bilden ein gemeinsames Raster. Beschreibende Metadaten sind 14 px gross und ruhiger gefärbt; die Titel bleiben mit 16 px die zuerst erkennbaren Inhalte. Es gibt keine zusätzlichen Kennzahlkarten zur Füllung der freien Fläche.

### Aufnahme-Detail

Titel, Zugriff und Herkunft stehen oberhalb des Audiobereichs. Danach führt das Layout in Quelle links und Dokument rechts. «Dokument bearbeiten» trägt die Hauptfarbe. Downloads sind zusammengefasst, Ablage bleibt als eigene Konsequenz erreichbar. Eine kurze Zusammenfassung beansprucht nur die für ihren Inhalt nötige Höhe. Fehler und nicht abgeschlossene Verarbeitung stehen beim betroffenen Inhalt.

### Mobile Aufnahme

Der erste Blick erfasst «Aufnahme läuft» und die Dauer. Der zweite Blick findet «Aufnahme beenden» und «Pausieren». Audiopegel bestätigen den Eingang zusätzlich, ersetzen aber keinen eindeutigen Aufnahmestatus. Mikrofonwechsel und weitere Einstellungen sind sekundär. Nach dem Ende unterscheidet die Rückmeldung gesicherte Aufnahme und noch laufende Texterstellung.

## 7. Agentenroutine und überprüfbare Übergabe

Vor einer UI-Änderung:

- `docs/design/DESIGN_MANIFEST.md`, `docs/design/DESIGN_GOVERNANCE.md`, `static/css/tokens.css` und die einschlägigen Agenten-/Fachvorgaben lesen; insbesondere den fachlichen Vorrang von `clinic-spec/CLAUDE.md` berücksichtigen.
- Die Aufgabe und betroffenen Ansichten benennen; vorhandene fachliche Zustände und erlaubte Aktionen anhand des Projekts prüfen.
- Eine bis drei relevante Persona-Aufgaben auswählen, ohne Aussagen über echte Mitarbeitende zu erfinden.
- Bestehende Komponenten und Begriffe wiederverwenden. Eine Ausnahme vor ihrer Umsetzung mit konkretem Grund festhalten.

Während der Umsetzung:

- Die Regeln DM-01 bis DM-22 auf betroffene Komponenten anwenden, keine zusätzliche parallele Designgrundlage eröffnen.
- Hauptaktion, Titelhierarchie und räumliche Gruppierung zuerst festlegen; danach Details wie Icons, Rahmen und Hover verfeinern.
- Standard, lange Inhalte, leere Inhalte und Fehler mit synthetischen Daten gestalten.
- Farben und Masse aus gemeinsamen Tokens beziehen; neue Tokens nur zentral und mit ihrer Bedeutung ergänzen.
- Fachzustände, Sichtbarkeit und Erfolgsrückmeldungen nicht aus optischen Annahmen ableiten.

Zur Übergabe:

- [ ] Geänderte Ansichten und betroffene DM-Regeln genannt.
- [ ] Höchstens eine Hauptaktion im Markenakzent pro Ansicht; im hellen Modus Bordeaux, im dunklen Modus der vorhandene Roséakzent. Headeraktionen konkurrieren nicht.
- [ ] Operative Aktionen besitzen sichtbare Buttonflächen; Branding, Navigation, Konto und Aufnahmetitel bleiben entsprechend DM-06 flach. Mindestgrössen 44 px Desktop und 48 px Touch gelten für alle Bedienziele.
- [ ] Schriftgrössen der operativen Informationen mindestens 14 px.
- [ ] Abstände, Radien, Controlhöhen und Palette an gemeinsame Tokens gebunden.
- [ ] Desktopbreite sinnvoll genutzt; Lesetext begrenzt; längste Inhalte berücksichtigt.
- [ ] Zugriff, Zuständigkeit, Verarbeitung und Bearbeitung voneinander unterscheidbar.
- [ ] Original, Ableitung und bearbeitete Fassung nachvollziehbar benannt.
- [ ] Laden, leer, Fehler, beschäftigt und bestätigter Erfolg behandelt.
- [ ] Tastaturpfad, Fokus, Dialogrückkehr und Zoom betrachtet; tatsächlichen Prüfstatus ausgewiesen.
- [ ] Heller und dunkler Modus betrachtet; tatsächlichen Kontrastprüfstatus ausgewiesen.
- [ ] Mobile Aufnahme behält ihren begrenzten Arbeitszweck.
- [ ] Bilder als Entwurf oder tatsächliche HTML-Ansicht korrekt bezeichnet.
- [ ] Offene Prüfungen und dokumentierte Ausnahmen benannt, ohne daraus bestandene Abnahmen zu machen.

**Kurzform für Arbeitsaufträge; der Integrationspatch enthält die konkreten Agentenverweise:**

> Bei Änderungen an Ploudrli-Oberflächen sind `docs/design/DESIGN_MANIFEST.md`, `docs/design/DESIGN_GOVERNANCE.md` und `static/css/tokens.css` vor Beginn zu lesen. Die DM-Regeln sind für neue und geänderte Oberflächen verbindlich; die Governance regelt technische Gates und unabhängigen Review. Der fachliche Vorrang von `clinic-spec/CLAUDE.md` bleibt bestehen. Operative Aktionen sind sichtbare Buttons mit Rahmen oder Füllung. Branding, Navigation, Konto und Aufnahmetitel behalten die flache Darstellung gemäss DM-06. Sämtliche Bedienziele sind mindestens 44 px auf Desktop und 48 px bei Touch gross; pro Ansicht gibt es höchstens eine Hauptaktion im Markenakzent (`--brand-accent`). Implementiere keine zweite Farb-, Typografie- oder Statuslogik. Dokumentiere eine sachlich erforderliche Abweichung mit Regel-ID und Grund. Verwende synthetische Daten. Unterscheide in der Übergabe zwischen Codeprüfung, gerenderter Sichtprüfung, interaktiver Prüfung und Prüfung am angebundenen System. Generierte Designbilder sind keine Implementierungs- oder Testnachweise. Aktuelle ausdrückliche Nutzeranweisungen haben Vorrang.

Der verantwortliche Integrator nimmt diesen Verweis im überprüfbaren Patch in die Root-`AGENTS.md` und die passenden Einstiegspunkte unter `clinic-spec` auf. Ein bereitgestellter Patch ist noch kein Remote-Push, keine gemergte Änderung und kein Beleg dafür, dass andere Agenten den Text bereits gelesen haben.

## 8. Quellen und Nachweisgrenzen

- **[Q1]** `PERSONA_REVIEW.md` im Übergabepaket, Persona-Review der drei Desktop-Ansichten, 4. Dezember 2026. Zwölf synthetische Rollenmodelle; keine realen Interviews.
- **[Q2]** Bereitgestellte Screenshots A1 Aufnahmen, A2 Detail und A3 Arbeitsliste sowie `SDD.md` und `Mockups_v2.fragment.html` im Übergabepaket. Die Bilder belegen sichtbare Darstellung und Beschriftung, nicht tatsächliche Rechte, Datenverträge oder Integrationsverhalten.
- **[Q2a]** Aktuelle Nutzerkorrektur und `docs/design/references/B1_Ziel_Flach.webp`: flache Richtung wie in der ersten Polish-Runde, mit verbesserter Anordnung und Bedienbarkeit. `docs/design/references/B2_Verworfen_Kastenheader.webp` zeigt den ausdrücklich abgelehnten Zwischenentwurf. Die genaue Einordnung steht in `docs/design/DESIGN_KORREKTUR.md`; diese Referenzen begründen keinen neuen Produktumfang.
- **[Q3]** W3C, [Understanding SC 2.4.11: Focus Not Obscured (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum), abgerufen am 4. Dezember 2026. Das Projektziel eines vollständig erkennbaren Fokus ist strenger als die hier beschriebene Mindestbedingung.
- **[Q4]** W3C, [Understanding SC 2.5.8: Target Size (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum), abgerufen am 4. Dezember 2026. Die Projektgrössen 44/48 px sind vorhandene Owner-Vorgaben.
- **[Q5]** W3C, [Understanding SC 1.4.3: Contrast (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), abgerufen am 4. Dezember 2026. Die Referenz begründet den genannten Textkontrast; sie bestätigt keine Gesamtkonformität der Anwendung.
- **[Q6]** Tatsächlich gelesene lokale Repository-Baseline `ploudrli_design/BASE/static/css/tokens.css` und vorgeschlagene Erweiterung `ploudrli_design/REPO_OVERLAY/static/css/tokens.css`, abgeglichen am 4. Dezember 2026. Die vorhandene helle und dunkle Palette ist damit belegt; die zusätzlichen Geometrie- und Typografietokens sind Teil des vorbereiteten Patches und noch kein gemergter Bestand.

Der begleitende Vertrag `docs/design/DESIGN_GOVERNANCE.md` integriert die vom Nutzer gelieferte Governance-Vorlage: Prävention, deterministische Gates, unabhängiger Review, höchstens drei Review-Runden und Regression. Die vorliegende Beauftragung autorisiert dessen Einrichtung; spätere Worker dürfen Regeln, Tests oder Baselines nicht absenken, um einen Fehler verschwinden zu lassen.

Die Normen dieses Manifests sind begründete Designentscheidungen. Weder die Persona-Analyse noch die statische Vorschau ersetzen eine Prüfung der realen Anwendung mit ihren tatsächlichen Berechtigungen, Audiofunktionen und Speichervorgängen.

### Projektquellen für die Integration

Basis ist `joehomeskillet/ploudrli` auf `dev`, Commit `6ef965f9e46bc49d703ed5d57eb9d865ff3e0787`. Gelesen wurden [AGENTS.md](https://github.com/joehomeskillet/ploudrli/blob/6ef965f9e46bc49d703ed5d57eb9d865ff3e0787/AGENTS.md), [clinic-spec/CLAUDE.md](https://github.com/joehomeskillet/ploudrli/blob/6ef965f9e46bc49d703ed5d57eb9d865ff3e0787/clinic-spec/CLAUDE.md) und [static/css/tokens.css](https://github.com/joehomeskillet/ploudrli/blob/6ef965f9e46bc49d703ed5d57eb9d865ff3e0787/static/css/tokens.css). Architektur, Branch-Verfahren, Lizenz, Fachumfang und Prüfregeln bleiben erhalten.

Bei Änderung dieses Manifests: Version erhöhen, betroffene DM-Regeln benennen, Tokens und Beispielansichten gemeinsam abgleichen und laufende UI-Agenten ausdrücklich über die Änderung informieren. Eine ältere Kurzfassung in einem Agentenauftrag ersetzt den aktuellen Vertrag nicht.


## 9. Verbindliche Administration – Ergänzung in Version 1.2

Die [Admin-Blueprints](admin/ADMIN_BLUEPRINTS.md), Version 1.0, konkretisieren dieses Manifest für alle bestehenden und neuen Admin-Seiten. Sie sind Teil derselben Gestaltungsgrundlage. Es entsteht keine zweite Formensprache.

**MUSS:** Jede Admin-Seite verwendet ABP-00 und genau einen Haupt-Blueprint ABP-01 bis ABP-06. Das [Seitenregister](admin/ADMIN_REGISTRY.json) enthält die vollständige Zuordnung, Speichergrenzen und Zustandsnachweise. Das [Funktionsinventar](admin/ADMIN_PAGE_CONTENT.json) sichert die vorhandenen Unterfunktionen. Neue Ziele werden gegen unabhängige echte Routerquellen inventarisiert; das Register darf nicht sich selbst als Vollständigkeitsbeweis prüfen.

**MUSS:** ADM-01 bis ADM-12, die [Abnahmefälle](admin/ABNAHME_ADMIN.md) und der [Agentenauftrag](admin/AGENT_ADMIN_AUFTRAG_VORLAGE.md) gelten vor Umsetzung und Integration. Bestehende Rechte, getrennte Speicheroperationen, Konfliktverträge und Legacy-Zugänge bleiben erhalten. Ein gemeinsamer Seitenaufbau vereinheitlicht keine fachlich unterschiedlichen Transaktionen.

Der erste Umsetzungsauftrag bindet den Vertragsvalidator in die realen Projektgates ein. Bis zur tatsächlich ausgeführten gerenderten und fachlichen Abnahme bleiben die betroffenen Nachweise `not_run` oder konkret `blocked`; ein fertiges Mockup zählt nicht als Produktintegration. Die bestehenden Release- und Design-Gates bleiben zusätzlich verbindlich.

**Änderungsnachweis 1.2:** Administration ergänzt; bisherige flache Gestaltung und DM-Regeln erhalten. Quelle und detaillierte Ist→Soll-Zuordnung: [Ist-Analyse](admin/IST_ANALYSE_ADMIN.md), gepinnte Basis `f943a2a85269fc877cda3d261aa0aa392f357a33`. Laufende Worker müssen diese Ergänzung ausdrücklich erhalten.
