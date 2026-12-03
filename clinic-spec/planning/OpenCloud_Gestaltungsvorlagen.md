# Gestaltungsvorlagen für OpenCloud und Persona-Prüfung

Die Vorlage deckt zwei Bedienabläufe ab. Die eigenständigen HTML-Dateien lassen sich offline öffnen. Das Neuladen der HTML-Datei setzt ihren Testzustand zurück.

| Vorlage | Durchspielbare Aufgaben | Spätere Umsetzung |
| --- | --- | --- |
| [Dokumentkarte und Speicherdialog](../../tests/fixtures/prototypes/opencloud-save/index.html) | Testprofil wählen, alle zugänglichen Arbeitsbereiche ansehen, Root oder Unterordner wählen, Namen und Format prüfen, speichern oder abbrechen, Ergebnis öffnen. Konflikt, abgelaufene Verbindung, unklarer Transferstatus, entzogene Rechte und ungespeicherte Änderungen als Testsituationen auswählen. | OC-12c/12d liefern die echten Ziele und Rechte. OC-13/14 übernehmen die Übertragung und Statusklärung. OC-15a/15b übernehmen Reihenfolge, Bezeichnungen, Fokus und Zustände. |
| [Persönliche Verbindung und Administration](../../tests/fixtures/prototypes/opencloud-connection/index.html) | Als Testperson verbinden, abbrechen oder trennen. In der getrennten Administrationsansicht die Aktivierung und einen technischen Status simulieren. | OC-11 integriert die Administration. OC-12a/12b binden Keycloak und das eigene Benutzerkonto an. Die Ansichtswahl im Prototyp ist ein Hilfsmittel für die Beurteilung. Die spätere Adminansicht benötigt die echte Ploudrli-Adminberechtigung. |

**Für die Umsetzung verwenden.** Beim Öffnen der Dokumentkarte gilt der bereits gespeicherte Stand. In einer gemeinsamen Liste erscheinen alle für das jeweilige Konto lesbaren Ziele. Die spätere Anwendung bezieht diese aus Graph und WebDAV; die Testprofile des Mockups dienen ausschliesslich der Gestaltungsvorschau. Im Dialog sind aktueller Ort, Schreibrecht, Format, Dateiname und Zielrechte vor dem expliziten Klick ersichtlich. Die Aktion «In OpenCloud öffnen» setzt einen bestätigten Erfolg voraus. Im Prototyp zeigt sie eine lokale Vorschau. Bestehende Download- und Bearbeitungsfunktionen werden weiterhin über die Projektkomponenten verdrahtet. Die Übernahme in die Anwendung erfolgt in eigenen Produkt-WPs nach der UX-Entscheidung.

Im Arbeitspaket OC-15v sind die lokale Prüfung und ihre Eingabedaten gebündelt. Das gemeinsame Browser-Prüfskript unterstützt beide Vorlagen.

## Aufgaben für alle zwölf Originalpersonas

Die folgenden Aufgaben sind redaktionell definierte Testaufträge. Als Grundlage dienen die Dateien in `scripts/persona_panel/personas/`, die synthetische AD-Matrix und die tatsächlich geprüften OpenCloud-Rechte. An den Bildschirmtexten sind jeweils die Verständlichkeit und der nächste Schritt zu prüfen. Konto- oder Gruppennamen sind keine simulierten Aussagen.

| Persona-ID | Rolle | Aufgabe | Beobachtbares Kriterium |
| --- | --- | --- | --- |
| `assistenzaerztin` | Assistenzärztin | Word im Klinik-Hauptverzeichnis speichern. Vor dem Klick prüfen, welche gespeicherte Version exportiert wird. | Bestätigter Dateiname und Klinik sichtbar. Datei im Hauptverzeichnis auffindbar. |
| `chefarzt` | Chefarzt | Am Mobilgerät zwischen Team Hauptklinik und Team Ambulanz wechseln. Gleichnamige Ordner auseinanderhalten. | Beide Teamnamen bleiben im Pfad unterscheidbar. Kein automatischer Zielwechsel. |
| `psychologe` | Psychologie | Persönlichen Entwurf als Markdown in den eigenen Bereich legen. Vor einem zweiten Versuch im Team die Sichtbarkeit benennen. | Persönlicher und gemeinsamer Zielort sind vor dem Speichern erkennbar. Am Original ändert sich nichts. |
| `pflege` | Pflege | Durch die Klinik zu einem Fallunterordner gehen, eine Ebene hinauf und über den Pfad zurück. Dann bewusst speichern. | Die Klinik ist trotz indirekter Mitgliedschaft sichtbar. Es ist klar, in welchem Ordner die Kopie liegt. |
| `sozialarbeit` | Sozialarbeit | Klinik/Faelle/00142/Verlauf/Berichte auswählen, als Word speichern und wiederfinden. Mit 142 vergleichen. | Vor dem Klick Zielpfad und Name vorlesen. Danach genau eine DOCX im gewählten Ordner nachweisen. In 142 und den übergeordneten Ordnern erscheint keine Kopie. Die Dokument-FID bleibt identisch. |
| `schreibkraft` | Schreibdienst Hauptklinik | Mit Tastatur durch Ordner navigieren, den Namen ändern, mit Escape abbrechen und den Dialog erneut öffnen. | Nach Escape kehrt der Fokus zur Karte zurück. Titel und FID bleiben identisch. Beim Neuöffnen stehen der ursprüngliche Namensvorschlag und eine leere Zielauswahl. In den besuchten Ordnern gibt es keine neue MD- oder Word-Datei. |
| `leitung_schreibdienst` | Leitung Schreibdienst | Zwischen beiden Teams und Klinik wechseln. Einen bereits belegten Namen behandeln. | Alle berechtigten Bereiche erscheinen in einer Liste. Namen ändern oder abbrechen. Keine stille Überschreibung. |
| `klinik_it` | Klinik-IT | Im persönlichen Bereich abgelaufene Anmeldung erkennen. Zentrale Dienstfreigabe und persönliche Verbindung erklären. | Team und Klinik bleiben verborgen. Neue Anmeldung startet keinen Export. Die Testrolle erhält durch ihren Namen keine Administration. |
| `datenschutz` | Datenschutz | Lesemappe öffnen und in einen Unterordner gehen. Den Grund für die gesperrte Speichern-Aktion finden. Persönlich fortfahren. | Lesemappe und Unterordner öffnen. Markdown und Word einzeln wählen. In beiden Fällen ist Speichern deaktiviert und der Grund lesbar. Erst beim bestätigten Klick im persönlichen Ziel entsteht eine Datei. |
| `psychologe_ambulant` | Psychologie Ambulanz | Im Team Ambulanz speichern und einen Verbindungsunterbruch nach Absenden beurteilen. | Unklarer Status ist als solcher erkennbar. Die Person kann nachsehen und vermeidet doppeltes Absenden. |
| `arzt_ambulant` | Arzt Ambulanz | Zwischen eigenem Bereich und Team Ambulanz wechseln. Einen Bericht allgemein ohne Fallordner ablegen. | Persönlich und Team sind zugänglich. Auch ohne Fallauswahl kann gespeichert werden. |
| `schreibkraft_ambulant` | Schreibdienst Ambulanz | Den ausdrücklich freigegebenen fremden Ordner von Team Ambulanz unterscheiden. Zum Freigabestamm zurückgehen. | Nur der freigegebene Teil erscheint. Seine übergeordneten privaten Ordner bleiben verborgen. |

## Fachliche Personagruppen

Die [Namens-, ID- und Rollenliste](Ploudrli-Personagruppen.md) umfasst 33 synthetische Personen. **Klinik – Versorgung und Patientendokumentation** enthält die zwölf ursprünglichen Profile sowie [Tagesklinik, Fachstelle Anmeldung und Beratung, Klinikapotheke, Sport- und Kunsttherapie](personas/klinik/). Hierzu gehören Klinik-IT und Datenschutz jeweils mit eingeschränkter Sicht. Die beiden Interviewprozesse zu je sechs Rollen beziehen sich auf die zwölf ursprünglichen Profile. Das ergänzte Pflegeprofil deckt auch die Übergabe während Abend- und Wochenendschichten ab. Die historische Interviewantwort stammt aus der damaligen Profilfassung. Für die 21 zusätzlich zur Originalgruppe aufgenommenen Personen sind hier keine Konzeptinterviews belegt.

**Klinik Services** umfasst Marketing, Technischen Dienst, Sicherheit, die gemeinsame Leitung Technischer Dienst und Hausdienst, Hausdienst, CEO, ein weiteres Geschäftsleitungsmitglied, HR, Controlling, die Leitung Hotellerie, Qualitätsmanagement, Empfang, Buchhaltung, Patientenadministration und Küche. Die [15 Services-Profile](personas/klinik-services/) stehen für separate servicebezogene Aufgaben zur Verfügung. Die Fachgruppen verleihen keine AD-, Space-, Patienten- oder Administrationsrechte. Vera erhält den folgenden Designauftrag. Ein Stagingtest mit einer Serviceperson verwendet ausschliesslich die synthetischen Daten und Rechte des jeweiligen Auftrags.

Tagesklinik (Elena Marti), Fachstelle Anmeldung und Beratung (Lea Guggisberg) und Klinikapotheke (Florian Egger) gehören zur Klinik. Empfang (Fabian Bühler) gehört zu Klinik Services. Eine spätere Prüfung dokumentiert je Rolle ein passendes synthetisches Beispiel und die tatsächlich gewährten Testrechte.

[Pascal Imhof](personas/sahag/sahag_arbeitsintegration.agent.json) vertritt die eigenständige SAHAG. Er beurteilt später, ob er einen synthetischen Werkstattauftrag in seiner eigenen Ablage wiederfindet. Für Ramona Jakob (Patientenadministration) und Tobias Gasser (Küche) sind Ablage und Wiederfinden ihrer eigenen Testunterlagen vorgesehen. Eine eigene Diktataufnahme ist bei diesen drei Rollen kein Interviewthema.

[Eva Stettler](personas/klinik-services/qualitaetsmanagement.agent.json) vertritt **eine gemeinsame Rolle** für Qualitätsmanagement, Patientenbefragungen und Prozesse. Ihr zusammenhängender Prüfauftrag verwendet ausschliesslich synthetische aggregierte Befragungsresultate. Sie wertet die Rückmeldungen aus, passt den Eintrittsprozess mit dem Team an und prüft die Wirkung bei der nächsten Befragung.

**Interviewauswahl.** Zum Diktieren befragen wir nur klinisches Personal, das diese Tätigkeit ausübt. Der Schreibdienst beurteilt die Bearbeitung und Ablage, Marketing den Markenauftritt. Bei nichtklinischen Personen entfällt der Fragenblock zum Diktieren. Diese Themenauswahl verändert keine Testkonten oder Rechte. Die zwölf Interviews zum Speicherdialog beziehen sich auf die Ablage einer bereits bestätigten Fassung.

## Ergänzender CI/CD- und UI/UX-Review

[Vera Aeschlimann, Marketing und Kommunikation](personas/klinik-services/marketing_ci_ux.agent.json), ergänzt die zwölf klinischen Originalrollen als zusätzliche Fachperspektive aus Klinik Services. Corporate Identity und Corporate Design bezeichnen hier den Markenauftritt. Die zwei Gruppen, deren AD-Matrix und deren Interviewbudget gelten für die zwölf klinischen Originalrollen. Vera benötigt für den Designreview weder ein klinisches Konto noch Verwaltungsrechte.

Für die separate Bewertung erhält Vera freigegebene synthetische Desktop- und Mobilaufnahmen von Staging.

| Ansicht | Aufgabe | Auswertbarer Befund |
| --- | --- | --- |
| Dokumentkarte und Dialog | Markenauftritt, Tastaturfokus und Hauptaktion auf Desktop und Handy prüfen. | Bezeichnung, Zustand und Bildschirmgrösse nennen. |
| Zielordner und «Nur lesen» | Zielpfad prüfen und den Grund für eine deaktivierte Aktion ohne Farbe erklären. | Betroffenen Text oder sichtbares Bedienelement und einen prüfbaren Änderungsvorschlag nennen. |
| Abbruch, Konflikt und Erfolg | Tonalität, sichtbare Unterscheidung und «In OpenCloud öffnen» prüfen. | Nächsten Schritt beschreiben. Beobachtung und persönlichen Geschmack trennen. |

OC-16c kopiert für diesen separaten Lauf den unveränderten Runner, dessen `config.ini.example` und nur Veras Profil in eine temporäre Arbeitskopie mit `personas/marketing_ci_ux.agent.json`. Dann `walkthrough` mit `--personas marketing_ci_ux` und den freigegebenen Staging-Aufnahmen ausführen. Eigene `report.md` und `raw.json` sichern. Befunde pro Ansicht mit Priorität, Entscheid und Nachtest referenzieren. Der Marketingreview ist geplant. Für die anderen ergänzenden Profile funktioniert dasselbe Verfahren. Die kanonischen Quelldateien liegen unter `planning/personas/` in ihrer fachlichen Gruppe. Pro Auftrag nur die vorgesehenen IDs in den temporären Runner übernehmen und ausdrücklich mit `--personas` auswählen. Der Standardrunner verwendet weiterhin die zwölf Originalprofile.

## Drei unterschiedliche Nachweise

1. **Konzeptinterview.** Mit dem Originalrunner werden alle zwölf Rollen zu einem synthetisch beschriebenen Ablauf befragt. Pro Antwort ist festzuhalten, was die Person erwarten würde, wo sie zögert und welche Formulierung hilft. Erkenntnisse gehen mit ID, betroffener Ansicht, Priorität, Entscheidung und prüfbarem Akzeptanzkriterium in OC-11/12/15 ein. Offene Widersprüche gehen an den Auftraggeber. Der frühere P16-Bericht zur Dokumentausgabe begründet die sichtbare Öffnen-Aktion, den Zielpfad und einen lesbaren Versionsstand.
2. **Lokale Browserprüfung.** Chromium führt die Simulation für die Testprofile in Desktop- und Mobilgrösse aus. Die Ergebnisse belegen Sichtbarkeit, Tastenbedienung und Zustandswechsel im Mockup. Für die spätere Produktabnahme zählen weiterhin echte AD-Konten, Graph/DAV und die am Ziel zurückgelesenen Dokumente.
3. **Bildgestützter Walkthrough auf Staging.** Sobald die freigegebene UI auf dem erlaubten Staging läuft, werden für jede Rolle die eigenen, vorab geprüften synthetischen Ansichten bei 1440 × 900 und 390 × 844 verwendet. Als Abfolge Dokumentkarte, Ziele, tiefer oder lesbarer Ordner und Ergebnis oder erwarteter Fehler zeigen. Nur mit tatsächlich erzeugten Originaldateien `report.md` und `raw.json` werden Rückmeldungen protokolliert. Zugangsdaten, produktive Screens und Inhalte anderer Rollen bleiben aus den Prompts. Der lokale HTML-Prototyp und seine Screens sind keine Staging-Captures.

Der technische Vollzug von Anmelden, Abbrechen, Rechteentzug, Doppelklick und Öffnen bleibt Teil von OC-16b. Im späteren Walkthrough OC-16c erklären die Rollen insbesondere, wer die Kopie lesen kann und wie sie diese wiederfinden. Alle zwölf Rollen sind eingeplant. Beim Teil mit echten Bildsequenzen das Gesamtbudget von ungefähr 120 000 Tokens über die Rollen verteilen.

### Runner

Vom Worktree-Stamm zeigt `plan` die beiden Originalkommandos. `start` startet sie parallel. Beide erhalten denselben synthetischen Text. Jede Gruppe erhält ein Richtbudget von 60 000 Tokens, zusammen rund 120 000. Der Originalrunner prüft das Budget vor einem Modellaufruf. Ein letzter Aufruf kann über die Grenze reichen.

| Gruppe | Sechs Originalpersonen |
| --- | --- |
| A | assistenzaerztin, psychologe_ambulant, schreibkraft, pflege, datenschutz, chefarzt |
| B | arzt_ambulant, psychologe, schreibkraft_ambulant, sozialarbeit, klinik_it, leitung_schreibdienst |

    rtk python3 scripts/persona_panel/opencloud_2x6.py plan /var/lib/ploudrli-oc-test/panels/20261202-opencloud-grok
    rtk env PERSONA_PANEL_MODEL=grok-4.7 python3 scripts/persona_panel/opencloud_2x6.py start /var/lib/ploudrli-oc-test/panels/20261202-opencloud-grok
    rtk python3 scripts/persona_panel/opencloud_2x6.py merge /var/lib/ploudrli-oc-test/panels/20261202-opencloud-grok

Der lokale Panel-Proxy beantwortete am 2. Dezember 2026 eine konkrete Frage zum Zielordner mit HTTP 200 über `grok-4.7`. Um 23:42:45 MEZ begannen beide Originalprozesse auf dieser Route. Der Ersatztermin vom 5. Dezember wurde gestrichen. Die Erstversuche mit der Codex-Route sind weiterhin als historische Fehler dokumentiert. Der tatsächlich verwendete Laufordner steht im Startbeleg.

Jede Gruppe schreibt ihre eigenen `report.md` und `raw.json`. `merged.json` und `merged.md` verknüpfen Antworten über die Persona-ID mit ihren Originalquellen. Fehlende, leere und fehlerhafte Antworten bleiben sichtbar. Der Hash des gemeinsamen Kontextes, Modellrouten, Exitcodes und beobachteter Tokenverbrauch gehören zum Befund. Ein Teilergebnis gilt als unvollständig.

Für das spätere bildgestützte Interview die freigegebenen **eigenen Staging-Screens** je Rolle einsetzen. Beispiel für Sozialarbeit:

```sh
rtk python3 scripts/persona_panel/persona_panel.py walkthrough 'OpenCloud: Ziel wählen, speichern und wiederfinden' /tmp/oc-staging/sozialarbeit-desktop.png /tmp/oc-staging/sozialarbeit-mobil.png --personas sozialarbeit --cap-tokens 10000
```

Bei `--own-view` gelten die Hostbindung in `scripts/persona_panel/capture.py`, das synthetische Konto und die rollenspezifischen Startrouten. Beim Schreibdienst ist die Arbeitsliste der Einstieg. Externe Anmeldeseiten werden separat technisch geprüft.

## Stand des Konzeptinterviews vom 2. Dezember 2026

Der [erste Codex-Laufbeleg für alle zwölf Rollen](../evidence/opencloud/gestaltung/blocker-evidence.json) dokumentiert drei Antworten HTTP 429 der konfigurierten Modellroute. Der Runner erhielt keine Persona-Aussage. Es entstanden weder report.md noch raw.json. Der [verwendete synthetische Interviewkontext](../evidence/opencloud/gestaltung/interviewkontext.txt) wurde unverändert an beide Grok-Gruppen übergeben.

Die Grok-Gruppen lieferten zehn Antworten. Chefarzt und Leitung Schreibdienst antworteten im genehmigten Nachlauf. Damit liegen zwölf zuordenbare Originalantworten vor. Die [Auswertung je Rolle](../evidence/opencloud/gestaltung/interviews-grok/Auswertung.md) verbindet konkrete Aussagen mit den zuständigen WPs und Abnahmetests.

## Lokale Browserabnahme

Chromium prüfte alle zwölf Ablagelisten bei beiden Bildschirmgrössen. Die eigenständige HTML-Datei bestand 28 Prüfgruppen, die Kontoverbindung mit Administration weitere vier. Für die Dokument-FID 00142 wählte der Test bewusst den Ordner 142. Bei ungeklärtem Upload blieb der ursprüngliche Name nach Schliessen und Wiederöffnen gesperrt. Quellen der Ergebnisse sind das [Dialogprotokoll](../evidence/opencloud/gestaltung/browser-dialog.json) und das [Verbindungsprotokoll](../evidence/opencloud/gestaltung/browser-verbindung.json).

Voraussetzungen sind das vorhandene Python-Playwright und der lokale Chromium. Zum Nachvollziehen im Projektstamm:

```sh
rtk python3 tests/fixtures/prototypes/opencloud-save/verify_preview.py tests/fixtures/prototypes/opencloud-save/index.html --chromium /usr/bin/chromium --output /tmp/oc-dialog
rtk python3 tests/fixtures/prototypes/opencloud-save/verify_preview.py tests/fixtures/prototypes/opencloud-connection/index.html --kind connection --chromium /usr/bin/chromium --output /tmp/oc-verbindung
```

## Unabhängige Grok-Prüfung

Grok prüfte den Quelltext und die Rollenaufgaben getrennt. Die [Befunde und Entscheidungen](../evidence/opencloud/gestaltung/grok-befund.md) präzisieren die drei Aufgaben für Sozialarbeit, Datenschutz und Schreibdienst. In der Vorlage bleiben Konflikthinweise beim Zurückgehen sichtbar, ein simulierter Rechteentzug gilt für den gewählten Teilbaum und eine Statusprüfung liest den vorhandenen Vorgang.
