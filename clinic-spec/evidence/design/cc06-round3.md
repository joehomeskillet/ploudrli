# CC-06 Runde 3 – Unabhängiger Design-Review

4. Dezember 2026 · Batch 8 · geprüfter Stand `f943a2a85269fc877cda3d261aa0aa392f357a33`

**Designurteil FAIL.** Fünf neue Abweichungen sind belegt, darunter ein Blocker: Die aktive Sammelausgabe ist im Dunkelmodus praktisch unlesbar. Von den fünf Befunden aus Runde 2 sind vier behoben und einer teilweise behoben. Mit Runde 3 endet der vereinbarte Reviewzyklus. Die Designabnahme bleibt offen.

Geprüft gegen [Design-Manifest 1.1](../../../docs/design/DESIGN_MANIFEST.md), [Designkorrektur 2.1](../../../docs/design/DESIGN_KORREKTUR.md), [Referenz B1](../../../docs/design/references/B1_Ziel_Flach.webp) und das verworfene [Beispiel B2](../../../docs/design/references/B2_Verworfen_Kastenheader.webp). Die Aufnahmenliste entspricht der flachen Richtung für Logo, Reiter, Konto und Zeilentitel.

## Befunde aus Runde 2

1. **Behoben (DM-06):** In Diktatdetails und Verarbeitung ist «Neue Aufnahme» in beiden Themes ein umrandeter Sekundärknopf und im geladenen Detail trägt «Ausfüllen» als einzige Aktion den Markenakzent. [Detail](../../../.wp/shots/zusatz/r2-detail-stabil-light.png), [Verarbeitung](../../../scripts/design/out/audit/diktat-verarbeitung_desktop-1440_dark.png)
2. **Behoben (DM-06, DM-17):** Der Kontozugang auf dem mobilen Startschirm und im Recorder ist in beiden Themes ein runder Avatar ohne zusätzlichen Rahmen, mit gemessenen 48 × 48 px bei 100 % und sichtbarem Tastaturfokus. [Startschirm](../../../.wp/shots/recorder/home-empty-390x844-light.png), [Recorder](../../../.wp/shots/zusatz/neu-pausiert-390x844-100-dark.png)
3. **Behoben (DM-07):** Im geladenen Detail hat die äussere Aktionssektion 0 px Rahmen, während der Workflowbereich seinen einzelnen 1-px-Rahmen behält. [Detail](../../../.wp/shots/zusatz/r2-detail-stabil-dark.png), [Messwerte](../../../.wp/shots/zusatz/messwerte.json)
4. **Behoben (DM-11):** Die Aufnahmenliste zeigt die Suche mit 855 px und den Status mit 356 px Breite bei 1440 px, während vier weitere Kriterien über «Weitere Filter» erreichbar sind und aktive Kriterien einzeln entfernbar bleiben. [Offene Filter](../../../.wp/shots/zusatz/r2-filter-offen-light.png), [Aktives Kriterium](../../../scripts/design/out/audit/aufnahmen-nulltreffer_desktop-1440_light.png)
5. **Teilweise behoben (DM-10):** In der Arbeitslistentabelle beginnen Titel und Kennung bündig bei x = 129 px, «Dauer» ist rechtsbündig mit tabellarischen Ziffern und «Diktiert von» sowie «Erstellt» bleiben einzeilig, doch «Vorschau» und «Kennung» stehen weiterhin unter dem Titelblock, die Beispielzeile bleibt rund 191 px hoch und der kurze Name in «Zuständig» bricht um. [Tabelle](../../../.wp/shots/zusatz/r2-tabelle-stabil-light.png), [Messwerte](../../../.wp/shots/zusatz/messwerte.json)

## Neue Befunde

### 1. BLOCKER · Aktive Sammelausgabe im Dunkelmodus kaum lesbar

**Ansicht** Ausgabe (P16), freigegebenes Diktat, mindestens ein Format ausgewählt, 1440 × 900.

**Regel** DM-18 fordert mindestens 4,5:1 für normalen Text.

**Abweichung** «Ausgewählte ausgeben» ist aktiv und zeigt weisse Schrift (RGB 255/255/255) auf fast weisser Füllung (247/246/242). Die Messung an den gerenderten Pixeln ergibt 1,08:1 im Dunkelmodus und 11,70:1 im Hellmodus. Damit fehlt ein lesbarer Knopf für die Sammelausgabe. [Dunkel](../../../.wp/shots/v8/v8-130/p091-rows-1440x900-dark.png), [Hell](../../../.wp/shots/v8/v8-130/p091-rows-1440x900-light.png)

**Vorschlag** In `static/js/clinic/compose-output.js` den Sammelknopf bei `@click="c.exportSelected()"` auf die vorhandene Aktionsvariante mit gepaarten Vorder- und Hintergrundtokens umstellen. Wenn die Auswahl die aktuelle Hauptaufgabe ist, dort `--brand-accent` und `--ui-on-accent` verwenden und «Als Text kopieren» sekundär darstellen. Den aktivierten Zustand nach einer Formatauswahl in beiden Themes auf 4,5:1 prüfen.

### 2. MAJOR · Versandhinweis läuft bei 200 % über die Aufnahmekarte

**Ansicht** Handy `#/neu`, Vorbereitung, 390 × 844 bei 200 % CSS-Schriftgrösse.

**Regel** DM-17 verlangt, dass wesentliche Informationen beim Vergrössern zugänglich bleiben.

**Abweichung** «Sekretariat» reicht im Kartenknopf «Bericht» bis über den inneren Rahmen. Das Kuvertsymbol sitzt am linken Rand. Der Überlauf liegt innerhalb des Rasters und erscheint deshalb trotz 390 px Dokumentbreite in beiden Themes. Die Versandfolge soll bereits bei der Auswahl klar lesbar sein. [Hell](../../../.wp/shots/zusatz/neu-leer-390x844-200-light.png), [Dunkel](../../../.wp/shots/zusatz/neu-leer-390x844-200-dark.png)

**Vorschlag** In `static/css/clinic-v8.css` bei `.recorder-purpose .recorder-routing` die Breite auf die Karteninnenseite begrenzen. In `static/js/clinic/compose-recording.js` den Hinweistext im `small.recorder-routing` in ein schrumpfbares Textelement setzen und dort Umbruch zulassen. Das zweispaltige `.recorder-purpose-grid` bei zu wenig Platz in eine Spalte wechseln lassen.

### 3. MAJOR · Benutzerverwaltung hebt eine aufgabenfremde Aktion hervor

**Ansicht** `/admin#/benutzer`, Kontenliste und geöffnetes Kontoformular, 1440 × 900.

**Regeln** DM-06 und DM-08 verknüpfen den Markenakzent mit der wichtigsten Handlung der aktuellen Aufgabe.

**Abweichung** «Neue Aufnahme» bleibt im festen Header bordeaux beziehungsweise rosé. «Konto anlegen» erscheint in der Liste petrol beziehungsweise weiss und «Speichern und schliessen» im offenen Formular ebenso. Die Hervorhebung lenkt beim Anlegen und Bearbeiten eines Kontos zu einer anderen Aufgabe. [Liste hell](../../../.wp/shots/benutzer/plain-admin-empty-1440x900-light.png), [Formular dunkel](../../../.wp/shots/benutzer/plain-admin-actions-1440x900-dark.png)

**Vorschlag** In `templates/components/header-controls.html` `[data-testid="nav-clinic-new"]` für `clinic_admin_header` mit `.top-action--secondary` anzeigen. In `static/css/clinic-admin.css` die Primärrolle auf `.clinic-users-view .head-actions .primary` oder auf den sichtbaren `.clinic-users-view .cadm-form__actions .btn--primary` im Formular legen. Den Markenakzent je Zustand nur einmal vergeben.

### 4. MAJOR · «Aufnahme starten» kündigt den Start vor der Vorbereitung an

**Ansicht** Aufnahmenliste am Desktop und mobiler Abschluss.

**Regel** DM-14 reserviert «Aufnahme starten» für den tatsächlichen Start und «Neue Aufnahme» für die Vorbereitung.

**Abweichung** «Aufnahme starten» in der Aufnahmenliste verlinkt auf `/#/neu`. «Weitere Aufnahme starten» im mobilen Abschluss setzt den Recorder auf die Vorbereitung zurück. Erst der nachfolgende Knopf dort startet das Mikrofon. Die Formulierung kann dazu führen, dass jemand zu sprechen beginnt, bevor die Aufnahme läuft. [Aufnahmen](../../../scripts/design/out/audit/aufnahmen_desktop-1440_light.png), [Abschluss](../../../.wp/shots/zusatz/neu-gespeichert-390x844-100-light.png), [Vorbereitung](../../../.wp/shots/zusatz/neu-leer-390x844-100-light.png)

**Vorschlag** `startRecording` in `static/js/clinic/recordings-ui.js` und den gleichlautenden Link in `static/js/clinic/compose-worklist.js` (`[data-testid="start-recording"]`) in «Neue Aufnahme» ändern. Im mobilen Abschluss in `static/js/clinic/compose-recording.js` (`[data-testid="another"]`) «Neue Aufnahme» oder «Weitere Aufnahme vorbereiten» verwenden. `[data-testid="rec-begin"]` behält «Aufnahme starten».

### 5. MINOR · Der Arbeitsstand «Zu schreiben» wechselt die Farbe

**Ansicht** Aufnahmen, Arbeitsliste und Diktatdetails, jeweils hell und dunkel.

**Regel** DM-08 verlangt dieselbe semantische Farbe für denselben Zustand.

**Abweichung** Derselbe synthetische Bericht trägt in Aufnahmen einen neutralen Badge und in Arbeitsliste und Diktatdetails einen blauen Badge. Ein Farbwechsel suggeriert einen anderen Zustand, obwohl der Arbeitsstand unverändert ist. [Aufnahmen](../../../scripts/design/out/audit/aufnahmen_desktop-1440_dark.png), [Arbeitsliste](../../../scripts/design/out/audit/arbeitsliste_desktop-1440_dark.png), [Diktatdetails](../../../scripts/design/out/audit/diktat-detail_desktop-1440_dark.png)

**Vorschlag** `STATUS_TINT` in `static/js/clinic/recordings-ui.js` und `statusTone()` in `static/js/clinic/compose-worklist.js` für die fachlichen Arbeitsstände auf dieselbe Zuordnung abstützen. Die Selektoren `.record-status` und `.cl-workflow-status` sollen für `zu_schreiben` dieselbe Farbrolle abbilden. Den technischen Verarbeitungsstatus separat belassen.

## Bildnachweis und Prüfgrenzen

Die Sichtprüfung umfasst 20 Auditbilder und 183 zusätzliche Bilder. Der [Bildindex](../../../.wp/shots/bildindex.txt) nennt alle Dateinamen. Die gerenderten PNGs und DOM-Messwerte liegen lokal im Worktree.

| Bereich | Bilder und geprüfter Umfang |
|---|---|
| Design-Audit | [Ausgabe](../../../scripts/design/out/audit/), 20 Kombinationen für Anmeldung, Aufnahmen (normal, Nulltreffer, Ladefehler), Arbeitsliste (Liste und Tabelle), Diktatdetails, Prüfen und Verarbeitung, jeweils hell und dunkel. |
| Prüfen und Freigeben | [Freigabeschritte](../../../.wp/shots/freigabe/), 30 Bilder mit Beginn, Abnahme, Bestätigung, Fertigstellung und Abschluss. Schmale Bilder zeigen den umgebrochenen Desktop-DOM. |
| Dokumenteditor | [Formatbilder](../../../.wp/shots/), fünf Bilder mit den Knöpfen «Überschrift», «Aufzählung» und «Fett» am Desktop in beiden Themes sowie dem tatsächlichen Desktop-Hinweis bei kleinen Viewports. |
| Ausgabe | [Arbeitskopie und freigegebene Ausgabe](../../../.wp/shots/ausgabe/), zwölf Bilder. [Vorlagenvarianten](../../../.wp/shots/ausgabe-vorlagen/), zwölf Bilder mit Auswahl, bereitgestellter Datei und Vorlagenfehler. Schmale Vorlagenbilder zeigen den umgebrochenen Desktop-DOM. |
| Benutzerverwaltung | [Benutzer](../../../.wp/shots/benutzer/), 16 Bilder mit Liste, Nulltreffer, Rollenänderung und Desktop-Hinweis am Handy. |
| OpenCloud | [Ziele, ausgewähltes Ziel und Quittung](../../../.wp/shots/zusatz/), 24 Bilder in beiden Themes bei 1440 × 900 und bei kleiner Breite einschliesslich 390 × 844 mit 200 % CSS-Schriftgrösse. Die lokale App renderte echte Dialogkomponenten mit simulierten OpenCloud-Antworten. |
| Handy-Aufnahme | [`#/neu`](../../../.wp/shots/zusatz/), 24 Bilder in beiden Themes, je 390 × 844 bei 100 und 200 % CSS-Schriftgrösse sowie 320 × 640 bei 100 %, für leere Vorbereitung, laufend, pausiert und gespeichert. [Aufnahmetests](../../../.wp/shots/recorder/), 20 weitere Bilder bei 390 × 844 und 820 × 1180. |
| Ergänzende Regressionen | [Detail/Filter/Tabelle](../../../.wp/shots/zusatz/), sechs Bilder, [schmale Desktopansichten](../../../.wp/shots/layout/), neun Bilder, [Ausgabe und Freigabe aus dem End-to-end-Szenario](../../../.wp/shots/v8/v8-130/), 25 Bilder. |

Der automatische Design-Audit meldet 20 von 20 bestandene Kombinationen innerhalb seines Selektor-Inventars. Die ergänzenden Sichtbefunde bleiben offen. Im Recorder und im OpenCloud-Dialog blieb die gemessene Dokumentbreite im Viewport. Abschnittsbezogener Überlauf und angeschnittene Inhalte sind in den Bildern separat erkennbar. Die vorhandenen Interaktionstests belegen unter anderem die Schritte bis zur synthetischen Freigabe, Formatierung im Editor, Ausgabe und OpenCloud-Dialogbedienung sowie Aufnehmen, Pausieren, Fortsetzen und Senden mit virtuellem Mikrofon.

Der Prüfstand war der lokale Chromium-Testserver mit synthetischen Daten. Echtes iPhone, angebundenes OpenCloud, Staging, Produktion und die volle Python-Suite sind in dieser Runde `not_run`. Die M-Prüfungen bleiben offen. Wörtliche Ausgaben der ausgeführten Prüfungen stehen im [Arbeitsbericht](../../../.wp/REPORT.md).
