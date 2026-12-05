# Ploudrli – verbindliche Admin-Blueprints

**Version:** 1.0 · **Stand:** 4. Dezember 2026  
**Basis:** Design-Manifest 1.1, aktuelle Nutzerentscheidung «flach wie früher, aber durchdachter», sechs bereitgestellte Admin-Screenshots und Quellstand `f943a2a85269fc877cda3d261aa0aa392f357a33`.  
**Geltung:** alle neuen sowie im Auftrag umgebauten Admin-Seiten. Die hier beschriebenen Regeln sind der Implementierungsauftrag; eine wirksame Repository- und CI-Verankerung ist erst nach Integration nachgewiesen.

## 1. Die Entscheidung

Die Administration erhält **eine gemeinsame Shell, sechs fachlich benannte Navigationsbereiche und sechs verbindliche Seiten-Blueprints**. Neue Admin-Seiten dürfen ihren Aufbau nicht frei erfinden. Sie wählen einen Blueprint, werden im gemeinsamen Register erfasst und durchlaufen dieselben Abnahmefälle.

Der visuelle Kern bleibt flach: freies Original-Logo, Textnavigation, ruhige Flächen, klare Trennlinien, präzise Abstände. Operative Aktionen sind erkennbare Buttons. Navigation, Auswahlzustand und Tastaturfokus sind unterschiedliche Dinge. Ein nativer Button für eine Navigation erhält deshalb keinen zusätzlichen Kasten.

Diese Ergänzung konkretisiert `docs/design/DESIGN_MANIFEST.md`, insbesondere DM-01 bis DM-08, DM-17 und DM-22. Sie ersetzt weder fachliche Regeln in `clinic-spec/CLAUDE.md` noch vorhandene Berechtigungen, APIs, Gate-Anforderungen oder den Worker-Vertrag. Änderungen am Aussehen sind keine Erlaubnis, Funktionen, Pflichtfelder, Fehlerbehandlung oder Tests zu entfernen.

## 2. Eine vollständige Navigation

### ADM-01 – Ein Register, sechs Bereiche

Die fachliche Zuordnung ist in `ADMIN_REGISTRY.json` vollständig beschrieben. Die darin enthaltenen 21 Ziele stammen aus dem geprüften Quellstand. Die Seiten-IDs und bestehenden URLs bleiben erhalten; die Gruppierung und einzelne sichtbare Bezeichnungen ändern sich.

| Bereich | Ziele in dieser Reihenfolge |
|---|---|
| Personen & Zugriff | Benutzer · Sekretariate · Diktierende · Verzeichnisabgleich |
| Diktat & Workflow | Kategorien · Regeln · Spalten · Abnahme je Diktat |
| Sprache & Vorlagen | Wortschatz · Befehle und Vorlagen · Diktatvorlagen · Sprachprofile |
| System & Verarbeitung | Verarbeitung · Systemeinstellungen · Modellwahl · Vorgaben |
| Integrationen | Import · Andere Dienste |
| Protokolle & Auswertungen | Systemstatistik · Diktatverlauf · Systemprotokoll |

**MUSS:** Jedes Ziel besitzt genau einen kanonischen Ort. «Weitere Einstellungen» und «Protokolle» sind keine zusätzlichen Sammelmenüs. Seiten mit demselben fachlichen Gegenstand können flache Unterreiter besitzen; die Seitennavigation hat höchstens Bereich → Seite.

**MUSS:** «Diktatverlauf» behält seine bestehenden Statistikfunktionen. «Abnahme je Diktat» bezeichnet die vorhandene Konfiguration eines konkreten Diktats; sie wird nicht zu einer globalen Freigaberichtlinie und nicht zur KIS-Signatur. «Befehle und Vorlagen» bleibt von den versionierten Diktatvorlagen getrennt. «Modellwahl», «Systemeinstellungen» und «Sprachprofile» werden nicht zusammengelegt. [S2–S7]

**MUSS:** Die Navigation verwendet für alle Gruppen dasselbe aufklappbare Muster. Beim Direktaufruf ist die aktuelle Gruppe offen und genau eine Seite mit `aria-current="page"` markiert. Weitere Gruppen können bewusst geöffnet werden; ein fremder Seiteninhalt darf ihre Reihenfolge nicht verändern. Eine Suchfunktion filtert ausschliesslich Admin-Ziele und Synonyme, keine klinischen Daten. Sie berücksichtigt nur tatsächlich erlaubte Ziele und zeigt bei Nulltreffern einen Rücksetzweg. «Abnahme» und «Verzeichnis» bleiben als Suchsynonyme erhalten.

**MUSS:** Back/Forward, Reload und Direktlink behalten das Ziel. `#/aktivitaet` führt weiterhin zu `#/diktatverlauf`; die im bestehenden System vorhandenen Weiterleitungen von `/#/verwaltung/…` bleiben erhalten. Parameter wie der Konto-Filter des Systemprotokolls gehen nicht verloren. URL-Migration ist kein Bestandteil des visuellen Aufräumens.

### ADM-02 – Sichtbarkeit ist keine Autorisierung

Die vorhandenen Serverrechte bestimmen Sicht und Aktionen. Ein optisch vereinfachtes Menü begründet keine neuen Rechte.

- Ein bestätigtes 401/403 wird als eigener Zugriffszustand behandelt. Bei 401 gilt der bestehende Anmeldefluss, bei 403 die bestehende Zugriffsverweigerung.
- Ein Netzfehler oder 404 darf ein bekanntes Ziel nicht als «nicht erlaubt» verschwinden lassen. Der Inhalt zeigt den eigenen Lade-/Verfügbarkeitsfehler. Das ist bereits im aktuellen Admin-Root so vorgesehen. [S2]
- Ein direkt aufgerufenes verbotenes Ziel zeigt keinen erlaubten Ersatzinhalt mit irreführender URL. Serverseitiger Schutz bleibt erforderlich.
- Site-Admin, Teamleitung und Fachrollen behalten ihre unterschiedlichen Fähigkeiten. «Modellwahl» ist im bestehenden Testvertrag ausdrücklich Site-Admin vorbehalten. [S4]
- Eine Suche oder ein leerer Navigationsbereich darf keine zusätzlichen Namen geschützter Objekte offenlegen. Der bestehende Rollenvertrag wird in der Integration geprüft.

## 3. Gemeinsame Shell: ABP-00

ABP-00 ist Pflicht für jeden Seitentyp. Die folgenden Namen bezeichnen Komponentenrollen; der Integrator verwendet geeignete vorhandene Komponenten oder führt die Rollen zentral innerhalb des bestehenden Stacks ein.

| Zone | Vertrag |
|---|---|
| AppHeader | Original-Logo frei; bestehende globale Ziele flach; Administration als aktueller Kontext; Avatar ohne rechteckigen Aussenrahmen |
| AdminNavigation | Ein gemeinsames Register, feste Reihenfolge, einheitliche Gruppen, aktiver Ort und sichtbarer Fokus |
| AdminPageHeader | Kontextpfad, genau ein H1, höchstens ein kurzer Zweck-Satz, eine Aktionsgruppe |
| AdminPageBody | Genau ein registrierter Haupt-Blueprint; keine zweite seitenlokale Shell |
| Feedback | Feldfehler am Feld; Ergebnis-/Statusregion im betroffenen Kontext; globale Meldung ersetzt keine Eingabe |
| SaveBar | Nur bei editierbaren Daten; Änderungsstand, Verwerfen und Speichern gehören zu derselben Speichergrenze |

### ADM-03 – Geometrie und Hierarchie

| Element | Verbindlicher Ausgangswert |
|---|---|
| Header | vorhandener Token, mindestens 72 px |
| Seitennavigation | 240 px als zentraler Admin-Token; kein lokaler Einzelwert pro Seite |
| Hauptinhalt | verfügbare Restbreite, `min-width: 0`; keine globale 1200-px-Zentrierung |
| Seitenränder | vorhandene 32 / 24 / 16 px je Layout |
| Titel → Inhalt | 24–32 px; eine gemeinsame Titelflucht |
| Abschnitte | 24–32 px Abstand, ruhiger horizontaler Trenner wenn nötig |
| Feldgruppen | 16–24 px; Label und zugehöriger Hilfetext bleiben zusammen |
| Normales Formular | eine Spalte, maximal etwa 48 rem für die Feldgruppe; keine Begrenzung der ganzen Arbeitsfläche |
| Listen und Monitore | volle verfügbare Breite, stabile Spalten, keine Einzelkarten je Zeile |
| Längere Texte | 16 px, etwa 65–80 Zeichen Lesebreite |
| Operative Texte | mindestens 14 px, auch Labels, Status, Hinweise und Zeitangaben |
| Überschriften | H1 28 px, Bereichstitel 18 px; Gewichte 400 und 600 |
| Bedienziele | mindestens 44 × 44 px, bei Touch 48 × 48 px; sichtbarer Fokus |

Neue Geometrietokens werden in der bestehenden Tokenquelle ergänzt. Eine Mockup-Fallback-Palette ist kein Auftrag für eine zweite CSS-Quelle. Grössere Arbeitsflächen bleiben nutzbar: kurze Statusmeldungen dürfen schmal sein, Tabellen und Editorflächen dürfen breit sein. Freie Fläche ist erlaubt; sie wird nicht mit Kennzahlen oder Karten aufgefüllt.

### ADM-04 – Eine dominante Aktion

Im aktiven Arbeitskontext ist höchstens eine operative Aktion in Bordeaux beziehungsweise dem vorhandenen dunklen Akzent dominant. «Neue Aufnahme» bleibt im Admin-Kontext bei Bedarf erreichbar, erhält aber keine konkurrierende Primärbetonung.

- Liste: die Erstellung oben rechts, z. B. «Wort hinzufügen».
- Formular: «Änderungen speichern» beziehungsweise der etablierte spezifische Speichertext.
- Versionierter Editor: «Als neue Version speichern».
- Regeltest: «Vorschau erstellen»; die spätere Übernahme ist eine eigene Handlung.
- Monitor: häufig keine Primäraktion; «Aktualisieren» ist sekundär.
- Modal: die Dialoghandlung übernimmt den Schwerpunkt, der Hintergrund ist inaktiv.

Eine SaveBar und ein Header dürfen nicht gleichzeitig zwei unabhängige Primäraktionen zeigen. Wenn dieselbe Speicherhandlung aus Gründen langer Inhalte an zwei Stellen erreichbar ist, darf höchstens eine primär betonte Instanz gleichzeitig sichtbar sein; Name, Zustand und Wirkung sind identisch. Buttons verwenden die gemeinsamen Varianten, keine Mischung aus runden Petrolpillen und anders geformten Bordeauxaktionen.

## 4. Die sechs zwingenden Seiten-Blueprints

### ABP-01 – Verwaltungsliste

**Einsatz:** Benutzer, Sekretariate, Diktierende, Kategorien, Spalten, Wortschatz, Ressourcen-Befehle/Vorlagen und Sprachprofile, jeweils mit ihren bestehenden Unteransichten.

**Reihenfolge:** PageHeader mit Hauptaktion → fachlicher Kontext → kompakte Filter → aktive Filter/Ergebniszahl → Tabelle oder Liste → Seitennavigation.

**Pflichtbausteine:** verständliche Objektöffnung, beschriftete Suche sofern fachlich vorhanden, erlaubter Geltungsbereich, getrennte Zeilenaktionen, Null-/Fehlerzustände.

**MUSS:** «Wort hinzufügen» sitzt im Header und übernimmt die ausgewählte Wortliste. Es erscheint nicht zwischen Suchkriterien. Wortliste und häufigster Statusfilter bleiben sichtbar. Suchmodus und seltene Kriterien liegen unter «Weitere Filter»; aktive Kriterien bleiben nach dem Einklappen erkennbar. Eine Änderung des Filters ist keine Speicherung eines Wortes.

**MUSS:** Ein leerer Bestand («Noch keine Wörter in dieser Liste») unterscheidet sich von Nulltreffern («Keine Wörter für diese Filter») und Ladefehlern («Wortliste konnte nicht geladen werden»). Die passende Folge ist Hinzufügen, Filter zurücksetzen oder Erneut laden. Ein Ladefehler wird nicht als leere Liste dargestellt.

**MUSS:** Berechtigte bestehende Zusatzfunktionen bleiben erreichbar, beispielsweise Vorschläge, Aussprache und Spracherkennung. «Markierten Text hinzufügen» erscheint nur in einem Kontext, in dem die Quelle der Markierung verständlich und vorhanden ist; die Funktion wird nicht still gelöscht.

**Einheitliche Beispiele:** Benutzer → «Konto anlegen»; Wortschatz → «Wort hinzufügen»; Kategorien → vorhandene Erstellaktion. Die Liste darf unterliegende Rechte/Formulare nur darstellen, nicht neu definieren.

**Pflichtzustände:** Daten, lädt, leer, Nulltreffer, Ladefehler, nur lesen, kein Zugriff, lange Inhalte, Tastatur, laufende Aktion.

### ABP-02 – Einstellungsformular

**Einsatz:** Modellwahl, Systemeinstellungen, Vorgaben und Abnahme je Diktat. Die fachlich unterschiedlichen Gegenstände bleiben getrennte Seiten beziehungsweise klar abgegrenzte Unteransichten.

**Reihenfolge:** PageHeader → Geltungsbereich → thematische Abschnitte mit Feldern → Änderungsleiste → bestätigtes Ergebnis.

**MUSS:** Eine Formulartransaktion hat genau eine bekannte Speichergrenze. Die UI unterscheidet gespeicherte, bearbeitete und tatsächlich wirksame Werte. Der Reiterwechsel, Kontextwechsel oder Refresh darf keine ungespeicherten Eingaben ohne Entscheidung verwerfen.

**MUSS bei Systemeinstellungen:** Die vorhandene Übersicht öffnet einen typabhängigen Editor für genau einen Schlüssel. Ein POST speichert diesen Schlüssel; der Modellkatalog bleibt lesend. Keine seitenweite Sammelspeicherung erfinden. Zentrale Vorgaben speichern ebenfalls den jeweils ausgewählten Schlüssel innerhalb ihres tatsächlichen Geltungsbereichs.

**MUSS:** «Weitere Einstellungen» wird innerhalb der Seite durch einen fachlichen Namen ersetzt, sobald der Inhalt feststeht. Beispiele für das Muster sind «Anmeldevorgaben» oder «Aufbewahrung» – nur verwenden, wenn diese Felder tatsächlich zum betreffenden Formular gehören. Das Muster erfindet keine neuen Einstellungen.

**Konkretes Beispiel Modellwahl:** drei vorhandene Bereiche: Modell für den Prozessor, Modell für die Grafikkarte und Textmodell. Override, serverseitige Vorgabe und wirksamer Zustand bleiben unterscheidbar. Ein gespeicherter Modellname beweist kein aktives Modell. Die bestehenden 409-Konflikte bleiben erhalten. [S4]

**Konkretes Beispiel Abnahme:** Diktat-ID zuerst, anschliessend die bestehende required-/Verantwortlichen-/Pool-/Ausnahmekonfiguration und Entscheidungen. Der Scope «dieses Diktat» steht sichtbar beim Formular. Kein globaler «Alle Diktate freigeben»-Schalter. [S5]

**Pflichtzustände:** unverändert, geändert, ungültig, speichert, bestätigt gespeichert, Speicherfehler, unklarer Speicherausgang, Konflikt, nur lesen, kein Zugriff, lange Inhalte, Tastatur, Ladezustände.

### ABP-03 – Versionierter Editor

**Einsatz:** Diktatvorlagen. Dieser Blueprint ist auch für zukünftige versionierte Inhaltseditoren vorgesehen, wenn deren Versionierungsvertrag real existiert.

**Reihenfolge:** PageHeader → Objekt-/Scope-Auswahl → Version und Änderungsstand → Editor mit Vorschau → gemeinsame Speicherhandlung → Versionsverlauf.

**MUSS:** Die vier Aufnahmearten werden als flache Textreiter oder bei engem Platz als beschriftetes Auswahlfeld angeboten. Keine vier grossen Auswahlkarten. «Dokument» und «Zusammenfassung» sind klar benannte Unteransichten desselben Aufnahmeart-Entwurfs. Briefkopf-Zuordnung bleibt erhalten. Der Wechsel zwischen Dokument und Zusammenfassung kann denselben Entwurf anzeigen; er darf dessen zweite Hälfte nicht verwerfen.

**MUSS:** Die globale Zusammenfassungsanweisung liegt in einer eigenen Unteransicht «Globale Anweisung». Ihre Reichweite auf alle betreffenden Zusammenfassungen steht direkt am Editor. Sie hat eine eigene SaveBar und wird nie beiläufig zusammen mit einer einzelnen Aufnahmeart gespeichert. Die bestehende API verwendet separate Speicheroperationen. [S3]

**MUSS:** Die Vorschau zeigt den lokalen Entwurf, nicht angeblich gespeicherten Inhalt. Editor und Vorschau bilden eine Arbeitsfläche ohne Karte-in-Karte-Aufbau. Lange Zeilen laufen nicht über die Seite hinaus. Auf schmalem Layout werden die zwei Bereiche gestapelt oder kontrolliert umgeschaltet; die Eingabe bleibt erhalten.

**MUSS:** Aufnahmeart-, Versions- und Seitenwechsel schützen geänderten Inhalt. «Standard wiederherstellen» benennt das betroffene Objekt. Frühere Versionen werden angesehen; eine Übernahme erzeugt entsprechend dem bestehenden Vertrag eine neue Version. Die frühere Version wird nicht überschrieben. `expected_version` und bestehende Validierung bleiben bestehen. [S3]

**Pflichtzustände:** geladen, geändert, ungültig, speichert, bestätigt gespeichert, Fehler, unklarer Ausgang, Konflikt, frühere Version ansehen, Standard/Version übernehmen, Kontextwechsel, lange Inhalte, Tastatur und Zugriffszustände.

### ABP-04 – Integration und Verfügbarkeit

**Einsatz:** Verzeichnisabgleich, Import, Andere Dienste; untergeordnete Listen/Formulare bleiben in diesem fachlichen Rahmen möglich.

**Reihenfolge:** PageHeader → ein verständlicher Verfügbarkeitszustand → Voraussetzungen/Geltung → vorhandene Konfiguration oder Diagnose → sinnvoller nächster Schritt.

**MUSS:** «Nicht aktiviert», «nicht eingerichtet», «eingeschränkt», «Fehler» und «Status unbekannt» sind unterschiedliche Zustände. Kein grüner Erfolg ohne bestätigte Verfügbarkeit. Ein Seitenaufruf bestätigt weder Synchronisation noch Verbindung.

**Beispiel Verzeichnisabgleich:** Bei deaktiviertem Abgleich eine kompakte Erklärung plus «Lokale Konten verwalten». Der Browserhinweis zu lokalen Windows-Konten erklärt eine konkrete Webgrenze; er wird nicht als zweite gleichgewichtige Statusbox über die gesamte Breite aufgezogen. Der aktuelle Host bietet keinen Einrichtungsdialog: ein funktionsfähiger «Entra verbinden»- oder «LDAP aktivieren»-Knopf wird nicht erfunden. [S2]

**MUSS:** Nur tatsächlich gelieferte Diagnosewerte wie ein letzter erfolgreicher Abgleich werden angezeigt. Ist der Datenstand unbekannt, steht dies ausdrücklich da. Vorhandene Integrationsfunktionen und Importgrenzen bleiben erhalten.

**Pflichtzustände:** lädt, deaktiviert, verfügbar, eingeschränkt, Fehler, unbekannt, nicht unterstützte Umgebung, Zugriff/Lesemodus, Tastatur und lange Inhalte.

### ABP-05 – Metadatenregeln und Vorschau

**Einsatz:** vorhandene Regex-Regeln, die aus Text Metadaten-Zuweisungen vorschlagen. Dies ist keine neue Routing- oder klinische Umschreibungsengine. [S6]

**Reihenfolge:** PageHeader → flache Unterreiter «Regeln» / «Testen» → Verwaltungsliste ODER Testeingabe → Ergebnis und gegebenenfalls explizite Übernahme.

**MUSS:** Im Listenreiter heisst die Hauptaktion «Regel hinzufügen». Im Testreiter ist die Hauptaktion «Vorschau erstellen». Eine leere Regelliste erhält keinen unstrukturiert darunterhängenden Komplett-Testeditor.

**MUSS:** Regex, Zielfeld, Ersetzung und Priorität bleiben erhalten. Die vorhandene Vorschau benötigt einen berechtigten Diktatkontext und Beispieltext. In Tests wird ein synthetisches Testdiktat verwendet. Die Diktatauswahl bleibt als eigene, klar bezeichnete Pflichtauswahl erhalten; ein reiner Texttest ohne Kontext wäre eine separate API-Änderung und ist hier nicht beauftragt. Die UI zeigt, ob nur eine Vorschau erstellt oder eine Metadatenänderung übernommen wird. Vor einer Übernahme werden betroffene Felder sichtbar.

**Beispiel:** Synthetischer Text «Notiz: DEMO» schlägt mit dem Muster `Notiz:\s*(.+)` für das vorhandene Feld Anmerkungen (`notes`) den Wert «DEMO» vor. Eine leere Ersetzung übernimmt nach bestehendem Vertrag die erste Capturegruppe; eine explizite Gruppenreferenz verwendet die vorhandene Python-Syntax `\1`. Die UI-Neuanlage unterstützt `title`, `notes`, `priority` und `deadline`; keine Kategoriezuweisung erfinden. Diese Vorschau ist noch keine Änderung am Diktat. Nach einer Eingabeänderung wird das vorige Ergebnis als veraltet markiert.

**Pflichtzustände:** Regeln vorhanden/leer, ungültige Eingabe, prüft, Treffer, kein Treffer, Testfehler, veraltete Vorschau, explizite Übernahme und gemeinsame Zugriffs-/Tastatur-/Ladezustände.

### ABP-06 – Betrieb und Protokoll

**Einsatz:** Verarbeitung, Systemstatistik, Diktatverlauf einschliesslich bestehender Statistik und Systemprotokoll.

**Reihenfolge:** PageHeader → Zeitraum/Kontextfilter → Datenstand → Tabelle, Verlauf oder fachlich vorhandene Grafik → Detail.

**MUSS:** Eine Aktualisierung zeigt einen echten Datenstand. Bei einem Abruffehler bleiben zuvor geladene Daten, soweit zulässig, mit ihrem Zeitpunkt erhalten und sind als möglicherweise veraltet erkennbar. «Keine Einträge im Zeitraum» ist kein Synonym für «Daten nicht geladen».

**MUSS:** Rücksprünge bewahren Filter und Sortierung. Diagnosekennungen werden in Details angeboten, ohne neue sensible Inhalte in Tabellen oder Logs einzuführen. Kennzahlen werden nur für eine konkrete Betriebsentscheidung und mit vorhandener Quelle dargestellt.

**MUSS:** «Erneut verarbeiten» oder Löschen sind operative Eingriffe mit ihrem bestehenden Berechtigungs- und Bestätigungsvertrag. Eine Ansicht unter «Protokolle» verleiht keine solchen Rechte. Nicht mutierende Aktualisierung bleibt optisch sekundär.

**MUSS bei Mischfunktionen:** Der Monitor-Blueprint macht eine Seite nicht automatisch vollständig lesend. Systemstatistik enthält einen gesonderten Stimmprofil-Prüfauftrag sowie «Referenz neu setzen» mit konkreter Bestätigung vor Ersatz der bisherigen Referenz. Diktatverlauf speichert Erhebungsvorgaben getrennt je Art. Im Systemprotokoll bleiben Ereignisse unveränderlich; «Hinweis schliessen» speichert die installationsweite Hinweisbestätigung separat. Diese Aktionen behalten ihre eigenen Berechtigungen und Zustandsnachweise. [S8, S11]

**Pflichtzustände:** lädt, Daten, leerer Zeitraum, Ladefehler mit bisherigem Stand, Detail, eingeschränkt/nur lesen, kein Zugriff, laufende Aktion, lange Inhalte und Tastatur.

## 5. Gemeinsame Zustände und Speichergrenzen

### ADM-05 – Derselbe Speichervertrag auf jeder Seite

| Zustand | Anzeige und Verhalten |
|---|---|
| Unverändert | Kein irreführend aktiver Speicherbedarf |
| Geändert | «Ungespeicherte Änderungen», Werte bleiben im Entwurf |
| Ungültig | Konkrete Feldfehler; keine Datenlöschung |
| Speichert | Doppelauslösung blockiert; Inhalt bleibt sichtbar |
| Gespeichert | Nur nach bestätigter Serverantwort, mit tatsächlicher Version soweit vorhanden |
| Fehlgeschlagen | Fehler sichtbar, Entwurf erhalten |
| Ausgang unklar | Keine Erfolgsbehauptung; Serverstand kontrolliert abgleichen |
| Konflikt | Fremde Fassung nicht überschreiben; eigene Eingaben erhalten, Entscheidung vor Neuladen |
| Nur lesen | Erlaubter Inhalt bleibt lesbar, Mutationen nicht wirksam |

DirtyGuard bietet «Weiter bearbeiten» und «Änderungen verwerfen». «Speichern und wechseln» wird nur angeboten, wenn der bestehende Speichervertrag diesen Ablauf verlässlich unterstützt. Ein Modal erhält einen sinnvollen Anfangsfokus, Escape-Verhalten und Fokus-Rückkehr. Ein Refresh löst denselben Schutz aus wie ein Seitenwechsel.

### ADM-06 – Zustände nicht vereinheitlichen, indem Bedeutung verloren geht

«Keine Daten», «keine Treffer», «nicht aktiviert», «keine Berechtigung», «nicht geladen» und «nicht unterstützt» bleiben eigene Zustände mit passenden Handlungen. Jeder Blueprint zeigt eine bewusst gestaltete Fassung davon. Der Status wird nicht ausschliesslich durch Farbe vermittelt.

### ADM-07 – Erreichbar und responsiv

Die Desktop-Administration bleibt Desktop-Arbeitsfläche. Schmalere Breiten werden ohne Seitenüberlauf nutzbar; daraus entsteht keine neue mobile Administrations-App und keine Erweiterung der mobilen Aufnahmefunktion.

Bei geringem Platz wird die Seitennavigation über ein einheitliches «Bereich wählen» erreichbar. Fokus, aktives Ziel und Rückkehr bleiben nachvollziehbar. Hauptinhalt und Filter umbrechen, statt durch kleinere Schrift passend gemacht zu werden. Tabellen dürfen nur dort horizontal scrollen, wo eine semantisch vollständige Tabelle es erfordert; die Seite selbst läuft nicht horizontal über. Sticky-Elemente dürfen weder Fokus noch Fehler verdecken. Bei Zoom muss alles weiterhin erreichbar sein.

## 6. So werden die Blueprints zwingend

### ADM-08 – Neue Seiten nur mit vollständigem Registereintrag

Jede tatsächlich erreichbare Admin-Seite MUSS eine stabile ID, kanonische Route, Gruppe, Blueprint-ID/-Version, Komponentenreferenz, Referenz auf den vorhandenen Rechtevertrag, Hauptaktion oder ausdrücklich `none`, Speichergrenze sowie Pflichtzustände und Funktionsinventar erhalten. Verborgene oder nur direkt erreichbare Seiten sind keine Ausnahme.

Eine Seite wählt genau einen Haupt-Blueprint. Fachlich nötige Unteransichten verwenden gemeinsame Komponenten. Eine neue Palette, eine zweite AdminShell, ein eigener Header oder eine alternative SaveBar sind keine zulässige Abkürzung.

### ADM-09 – Drei getrennte Prüfschichten

1. **Vertragsprüfung:** unabhängiger Vergleich echter Admin-Ziele mit `ADMIN_REGISTRY.json`; eindeutige Zuordnung, keine doppelten Routen, kein unbekannter Blueprint, keine fehlenden Pflichtzustände oder nicht auflösbaren Quellen. Im Repository: `scripts/design/admin/verify_admin_blueprints.py`, aufgerufen über `npm run design:admin`; Gegenbeispiele in `tests/design/admin/`.
2. **Implementierungsprüfung:** gemeinsame Shell/Blueprint-Bausteine, reale Fokus-/Zustands-/Speicher- und Berechtigungstests, vorhandene Design-Lint-/Token-/Audit-Gates. Ein einfacher Registertest beweist weder serverseitige Rechte noch Pixel- oder Tastaturqualität.
3. **Unabhängiger Review:** tatsächliche gerenderte Seiten mit denselben Situationen prüfen. Die bestehenden Grenzen des Designreviews bleiben bestehen; keine Endlosschleife kosmetischer Wünsche.

Der mitgelieferte Parser liest die aktuellen Deklarationen in `templates/admin.html` ohne Ausführung des JavaScript. Er verweigert den bekannten Vertrag, wenn seine Struktur nicht mehr erkannt wird. Nach einer Routerauslagerung wird der Adapter an die echte unabhängige Quelle angepasst; es ist ausdrücklich untersagt, die Routerliste bloss aus dem zu prüfenden Register zu kopieren. Weitere Admin-Routingorte müssen zusätzlich inventarisiert werden. Der Parser allein beweist nicht, dass niemand an anderer Stelle eine neue Route implementiert hat.

`--phase contract` prüft den Entwurfsvertrag. `--phase implementation` muss bei `planned`, fehlender Evidenz oder nicht ausgeführten Pflichtzuständen fehlschlagen. Existierende Evidenzdateien sind Referenzen; ihr Inhalt und ihre Bindung an den aktuellen Commit werden im echten CI-/Review-Vertrag geprüft. Ein Dateiname ist kein Echtheitsnachweis.

Die vielen Zustandszuordnungen sind eine Abdeckungsmatrix, kein Auftrag für einen separaten Test je Registerzeile. Ein sinnvoller parameterisierter oder zusammenhängender Szenariotest kann mehrere benannte Zustände nachweisen. Die Evidenz muss erkennen lassen, welche Speichergrenze und welcher Zustand tatsächlich durchlaufen wurden. Behauptete Versionsgarantien sind unzulässig, wenn der bestehende Endpunkt keine solche Garantie besitzt; entsprechende `evidenceTask`-Einträge verlangen stattdessen die reale Konkurrenzbehandlung und ihre dokumentierte Grenze.

### ADM-10 – Migration ohne pauschale Alt-Ausnahme

Die bekannten 21 Ziele sind das Ausgangsinventar. Die Migration erfolgt in Arbeitspaketen mit benannten Restfällen. Neue Seiten dürfen nicht als unprüfbare Altseiten etikettiert werden. Änderungen an Navigationstests sind nur als nachvollziehbare Anpassung an den ausdrücklichen neuen Menüauftrag zulässig; die Zusicherungen zu Back/Forward, aktiver Seite, Zielerreichbarkeit und Rechten bleiben gleichwertig oder stärker.

Tests, Referenzbilder und Regeln werden nicht abgeschwächt, um Grün zu erzeugen. Fachliche Gegenbeispiele bleiben erhalten. Fehlende Infrastruktur führt zu `blocked` oder `not_run`, nie zu `passed`.

### ADM-11 – Agentenauftrag und Nachweis

Vor Admin-Arbeit sind Manifest, Governance, diese Blueprints und das Register zu lesen. Der Auftrag nennt `ABP-xx`, relevante `ADM-xx`, betroffene bestehende Funktionen und den gewünschten Endzustand. Der Bericht nennt die tatsächlich ausgeführten Prüfungen, die Quelle des Routerinventars, fehlende Nachweise und den Stand der Migration.

Ein blosses Dokument in Google Drive erzwingt keine Befolgung. Deshalb enthält das Paket einen geprüften Dokumentations-Patch für die tatsächlich eingelesene Root-`AGENTS.md` und die vorhandenen Designeinstiege. Die Aktivierung der technischen Gates und die Seitenmigration sind ausdrücklich Teil des Claude-Code-Auftrags.

### ADM-12 – Keine Umdeutung von Fachfunktionen

Die Ist→Soll-Zuordnung in `IST_ANALYSE_ADMIN.md` und `ADMIN_REGISTRY.json` ist Pflicht. Eine neue Bezeichnung erklärt die vorhandene Funktion. Sie behauptet keine neue Transaktion, Modellverfügbarkeit, Verbindung, Freigabe oder Speicherung. Unklare Anschlusslücken werden dokumentiert und separat bearbeitet.

## 7. Musterbausteine nach dem flask-tabler-starter (Stufe A, 5. Dezember 2026)

Owner 05.12.2026: Die Navigation bleibt, die Seiten übernehmen die Muster aus `../flask-tabler-starter` (`app/templates/gallery/specimens/`: `profile-admin-list`, `data-table`, `form-settings`, `form-sections`, `page-detail`, `empty-states`). Übernommen wird die Anordnung, nicht der Stack: kein Tabler-CSS oder -JS, keine zweite Palette. Die Bausteine liegen in `static/css/clinic-admin.css` (Abschnitt «Musterbausteine») und als Vue-Hülle in `static/js/clinic/admin-shell.js` (`AdminCard`) sowie `static/js/clinic/admin-list.js` (`AdminListState`); Inventar in `docs/design/COMPONENT_INVENTORY.md` 5.2.

| Muster | Baustein | Regel |
|---|---|---|
| Inhaltskarte | `.cadm-card.cadm-card--zones` mit `__head`, `__body` (`--flush` für Tabellen), `__foot`; `AdminCard` | Weisse beziehungsweise dunkle Fläche auf dem Seitenhintergrund, Rahmen, 12 px Radius, kein Schatten. Keine Karte in einer Karte (DM-07). |
| Liste (ABP-01) | Karte: Suche und häufige Filter im Kopf, Tabelle bündig im Körper, Anzahl und Seitennavigation in der Fusszeile | Die Erstellaktion bleibt im Seitenkopf (ADM-04). Die Ergebniszahl steht in der Fusszeile neben der Seitennavigation; aktive Filter und «Filter zurücksetzen» bleiben im Kopf sichtbar. Zeilenaktionen bleiben beschriftete Knöpfe, wo ein Test oder die Bedeutung den Text verlangt. |
| Einstellungsübersicht (ABP-02) | Eine Karte je fachlicher Gruppe (`.cadm-card-columns`), eine Zeile je Schlüssel (`.cadm-setting-row`: Name, Wert, Stift) | Der Stift öffnet weiterhin den Editor für genau einen Schlüssel. Keine seitenweite Sammelspeicherung. |
| Formular mit Abschnitten (ABP-02) | Formularkarte `.cadm-card--form` (höchstens 60 rem), Abschnitte `.cadm-form-section`, Feldraster `.cadm-form.cadm-form--fields` | Zwei Feldspalten nur, solange jede Spalte mindestens 18 rem breit ist; sonst eine Spalte. Fusszeile: die eine Hauptaktion der Speichergrenze, «Änderungen verwerfen» und der Änderungsstand. Ergänzt ADM-03 «eine Spalte» ausdrücklich für kurze, voneinander unabhängige Felder. |
| Detail | Karte «Überblick» mit Begriffsliste `.cadm-terms` (Begriff links, Wert rechts, schmal untereinander) | Nur gelieferte Werte; Erklärungen zur Wirkung in der Fusszeile. |
| Leerzustand | `AdminListState` mit `title` und `icon` (`.cadm-list-state--block`) | Symbol aus `ICON_MAP.md`, Titel, Erklärung, höchstens eine passende Aktion. Leer, Nulltreffer und Ladefehler bleiben getrennt (ADM-06). |

Umgestellt in Stufe A: Benutzer (Liste), Systemeinstellungen (Einstellungsübersicht), Modellwahl (Formular mit Abschnitten), Diktiergeräte (Liste und Detail). Umgestellt in Stufe B1: Benutzer (Zeilenaktionen als Symbolknöpfe mit Tooltip), Sekretariate, Diktierende, Verzeichnisabgleich, Kategorien, Regeln, Spalten, Abnahme je Diktat, Wortschatz (Reiter «Wörter»), Befehle und Vorlagen, Diktatvorlagen, Sprachprofile. Dazu gehören `AdminIconAction`, `.cadm-row` und `.cadm-metrics`; häufige Zeilenaktionen mit eindeutigem Symbol aus `ICON_MAP.md` dürfen als Symbolknopf mit Tooltip und zugänglichem Namen erscheinen. Die übrigen Seiten folgen in eigenen Paketen; bis dahin gelten ihre bisherigen Bausteine.

Umgestellt in Stufe B2: Verarbeitung, Vorgaben, Import (mit Importzuordnung im Dialog), Andere Dienste, Systemstatistik (Kennzahl-Karten), Diktatverlauf, Systemprotokoll.

## 8. Quellen und Abnahme

Die Quellen S1–S11 sind in `IST_ANALYSE_ADMIN.md` mit gepinnten Repositorypfaden und Referenzbildern aufgelöst. `ADMIN_PAGE_CONTENT.json` ergänzt das Inventar um 71 wesentliche Unteransichten. Implementierung und Prüffälle stehen in `SDD_ADMIN.md`, `WPS_ADMIN.md` und `ABNAHME_ADMIN.md`. Das Register enthält bewusst noch keine behaupteten Laufzeitnachweise. Die vorhandene Manifestbasis 1.1 wird im begleitenden Integrationspatch um diesen Admin-Vertrag ergänzt und als Manifest 1.2 geführt; die bisherigen DM-Regeln bleiben erhalten.
