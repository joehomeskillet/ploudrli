# Persona-Ersatzlauf mit Claude nach Release 31d330c23 (kein TinyTroupe), 04.12.2026

Synthetische Personas, synthetische Konten und Daten. Die Befunde sind Empfehlungen an den Owner, keine Entscheidungen.

## Blocker (zuerst lesen)

1. **Blocker, Autor: Das Live-Diktat nimmt auf Staging nicht auf, und die Meldung führt in die Irre.** Nach «Fortsetzen» erscheint innert einer Sekunde «Verbindung unterbrochen. Wiederaufnahme ab dem gespeicherten Stand.» mit «Verbindung wiederherstellen» (`w02-haupt-laeuft`, `w02-laeuft`, `f03-nach-fortsetzen`). «Verbindung wiederherstellen» führt zurück zu «Live-Diktat pausiert.», das nächste «Fortsetzen» wieder zum Abbruch. Der Server meldet auf dem WebSocket `"status": "error"` mit `"code": "CAPABILITY_UNAVAILABLE"` und schliesst die Verbindung. Es ist also kein Verbindungsproblem, das die Person beheben kann. Warum die Live-Erkennung als nicht verfügbar gilt (Einrichtung von Staging oder Produkt), wurde nicht untersucht. Beobachtet auf `31d330c23` mit Chromium ohne Bildschirm und Test-Mikrofon.
   Vorschlag: Bei diesem Code sagen «Live-Diktat ist zurzeit nicht verfügbar. Nehmen Sie mit «Neue Aufnahme» auf.» mit genau diesem Knopf. Auf Staging die Live-Erkennung bereitstellen oder den Zustand dokumentieren.

## Grundlage und Grenzen

- TinyTroupe-Versuch (Ablauf 1, `arzt_ambulant` und `schreibkraft`): beide `FAILED TypeError`. Direkter Test des Panel-Proxys: HTTP 429 `model_cooldown` (Modell `gpt-6.2-sol`). Die übrigen Abläufe wurden nicht über TinyTroupe gestartet.
- Ersatz: Claude (Sonnet 5.5) hat die Personas aus `scripts/persona_panel/personas/` anhand der Bildschirmfotos durchgespielt. Das ist eine einzige Modellsicht, kein unabhängiges Panel. Es gibt keine Punktzahlen.
- **Zwei Staging-Stände.** Während des Laufs entstand um 20:25:37 Uhr das Release-Verzeichnis `c40d8a3f30e30b7770f8746ebdac533a6540f201`. Bilder bis 20:24 Uhr gelten für `31d330c23` (`e-*`, `l*`, `w*`, `r*`, `f0*`, `o*`, `s*`, `p*`, `q01`). Bilder ab 20:25 Uhr gelten für den neueren Stand (`q10`–`q37`, `t*`, `m*`, `d*`). Die Zuordnung folgt aus der Uhrzeit; der Zeitpunkt der Umschaltung und der ausgelieferte Commit wurden nicht separat geprüft.
- Staging `https://speakr.joelduss.xyz`. Konten: `qa-visual` (Autor), `p-schreibkraft` (Schreibkraft), `persona-assistenzaerztin` (Autorin).
- Computer 1440×900, Handy 390×844 mit iPhone-Kennung, Test-Mikrofon. **Kein echtes iPhone oder Android-Gerät.** Die M-Prüfungen auf echtem iPhone bleiben offen.
- Schwebendes Fenster: Chromium ohne Bildschirm; für die Bilder wurde das Fenster auf die vom Programm verlangten 340×320 gesetzt. Ein sichtbares Fenster in Chrome oder Edge über Word wurde nicht geprüft.
- **Nicht geprüft (`not_run`):** laufende Live-Aufnahme (im Hauptfenster und im schwebenden Fenster, wegen Blocker 1); Fensterwechsel während laufender Aufnahme (WG-WP-01 nur pausiert belegt); «Text kopieren» im schwebenden Fenster mit freigegebener Fassung; Einfügen in echtes Word oder Writer; KIS; Bildschirmsperre; 320×640 (kein Produktänderungspaket); 200 % Schrift ausser auf «Ausgabe».

## Ablauf 1: Schwebendes Diktatfenster (WG-WP-02), Stand 31d330c23

| Persona | Aufgabe | Gezögert oder verwirrt | Schwere | Vorschlag |
|---|---|---|---|---|
| Arzt ambulant (Wyss) | Diktieren mit Fenster | `w02-laeuft`: «Verbindung unterbrochen … Bitte verbinden Sie sich erneut, um den Speicherstand zu prüfen.» Er prüft sein WLAN, es hilft nichts. | Blocker (siehe oben) | Klare Meldung und Ausweg. |
| Psychologin (Frei) | Fenster schliessen | `w01-pausiert`, `w02-laeuft`: In 340×320 liegt «Schwebendes Fenster schliessen» unter dem Rand (Unterkante 380 px pausiert, 468 px bei Abbruch). Bei Abbruch ist auch «Text kopieren» nicht ganz zu sehen. Erst Rollen zeigt die Knöpfe (`w08-tastaturfokus`, Fokusrahmen gut sichtbar). | Hoch (in sichtbarem Browser nachprüfen) | Fenster höher anfordern oder Statusfeld und Abstände kürzen. |
| Pflege (Roth) | Status verstehen | `w01-pausiert`: Name des Entwurfs, «Live-Diktat pausiert.», ein gefüllter Knopf «Aufnahme fortsetzen». Klar. Kein Diktattext im Fenster. | – | – |
| Datenschutz (Vogel) | Was ist über anderen Programmen sichtbar? | `w01-pausiert`: Nur der selbst vergebene Entwurfsname und der Status. Wer einen Patientennamen als Entwurfsname wählt, zeigt ihn dauernd an. | Niedrig | Beim Feld «Name des Entwurfs» auf «ohne Patientennamen» hinweisen. |
| Chefarzt (Brunner) | Text übernehmen | `w01-pausiert`: «Text kopieren» gesperrt, «… sobald eine freigegebene Fassung vorliegt.» Er sieht nicht, wo er freigibt. | Mittel | Sagen, wer freigibt und wo. |
| Assistenzärztin (Keller) | Entwurf anlegen | Drei von vier eigenen Aufnahmen (18:44, 14:15, 10:15) wurden abgelehnt, erst die vierte ging. Bei 18:44 stand «Der Entwurf oder die Aufnahme wurde inzwischen geändert. Ihre Eingabe bleibt hier erhalten.», obwohl sie nichts geändert hat (Ausgabe des Prüfskripts; Bild überschrieben). Ursache nicht untersucht. | Hoch | Nur wählbare Aufnahmen anbieten oder den wahren Grund nennen. |
| Assistenzärztin (Keller) | Nach Browser-Ende weiterarbeiten | Kurz nach dem Ende des Browsers «Der Entwurf konnte nicht verbunden werden. Prüfen Sie, ob Sie in einem anderen Browserfenster diktieren.» Es gibt kein anderes Fenster, und im gelesenen Seitentext keinen Knopf zum Übernehmen. Zweimal gesehen (Ausgabe des Prüfskripts, kein Bild), spätere Versuche gingen; Dauer nicht gemessen. | Mittel | «Hier weiterdiktieren» anbieten oder die Wartezeit nennen. |
| Arzt ambulant (Wyss) | Beenden | `w10-beendet`: Dialog «Wörter und Sprachbefehle prüfen» mit «Keine offenen Vorschläge.» Er muss ein leeres Fenster schliessen. | Mittel | Ohne Vorschläge keinen Dialog zeigen. |
| Schreibkraft (Meier) | Live-Diktat öffnen | `w13-schreibkraft-live`: «Eigene Aufnahme», darunter «Keine passenden Diktate im eigenen Berechtigungsbereich.» Das Fenster ist für sie so nicht erreichbar. «Berechtigungsbereich» versteht sie nicht. | Niedrig | «Sie haben noch keine eigene Aufnahme.» oder Menüpunkt ausblenden. |

Ebenfalls beobachtet: Beim Verlassen der Ansicht schliesst sich das Fenster (`r07-ansicht-verlassen`). Am Handy zeigt `#/live` «Diese Seite ist nur am Computer verfügbar.» mit «Zur Aufnahme» (`w12-handy-live`).

## Ablauf 2: Bindung bei Fensterwechsel (WG-WP-01) und Einfügehinweis (WG-WP-04)

| Persona | Aufgabe | Gezögert oder verwirrt | Schwere | Vorschlag |
|---|---|---|---|---|
| Arzt ambulant (Wyss) | Anderer Tab, zurück (pausiert, `31d330c23`) | `r04-fenster-anderer-tab`, `r05-zurueck`: «Gebunden: Persona b9 synthetisch» bleibt im Haupt- und im schwebenden Fenster, auch beim Klick ins Textfeld. Gut. | – | – |
| Datenschutz (Vogel) | Gleicher Entwurf in zweitem Tab | `w05-zweiter-tab-gleicher-entwurf`: Der zweite Tab wird abgewiesen, der erste behält die Bindung. Gut. | – | – |
| Schreibkraft (Meier) | Im Schreibplatz tippen, Tab wechseln, zurück | `s05-zurueck-ungespeichert`, `s06-gespeichert`: Ungespeicherter Text bleibt, der Cursor ist wieder im Transkript, Speichern geht. Gut. | – | – |
| Schreibkraft (Meier) | Text nach Word übernehmen (`31d330c23`) | `s07-ausgabe-fenster`: «Text kopieren oder …», darunter «Keine Berechtigung für diese Ausgabe.», leere Spalte «Status», vier gesperrte Knöpfe. Kein Kopierknopf, kein Einfügehinweis. Sie weiss nicht, wen sie fragen soll. | Hoch (Rechte auf Staging nachprüfen) | Nur zeigen, was erlaubt ist; sonst sagen, wer ausgibt. |
| Assistenzärztin (Keller) | Eigenen Bericht ausgeben (`31d330c23`) | `p02-ausgabe-fenster`: Dasselbe auf ihrem eigenen Bericht vom 01.12. | Hoch (Rechte auf Staging nachprüfen) | Wie oben. |
| Chefarzt (Brunner) | Kopieren nach Freigabe (neuerer Stand) | `q31-ausgabe-fenster`, `q33-kopiert`: «Als Text kopieren», «Mit Formatierung kopieren», «In die Zwischenablage kopiert.» und «Danach im geöffneten Dokument an die gewünschte Stelle klicken und Strg+V drücken.» Die Zwischenablage enthielt den freigegebenen Text. Verständlich. | – | – |
| Sozialarbeit (Hofer) | Formatierung | `q31-ausgabe-fenster`: Hervorgehoben ist «Als Text kopieren». Sie weiss nicht, welchen Knopf sie für Word nehmen soll. | Niedrig | Ein Halbsatz: «Für Word: Mit Formatierung kopieren». |
| Psychologin (Frei) | Ausgabeseite lesen | `q31-ausgabe-fenster`: «Ausgegebene Version: b8a306c3-64d6-4e34-932c-f1e57d5159c0». Sie hält das für einen Fehler. | Mittel | Kennung weglassen, Datum und Person nennen. |

## Ablauf 3: CC-06 R3 (neuerer Stand, ab 20:25 Uhr)

| Persona | Aufgabe | Gezögert oder verwirrt | Schwere | Vorschlag |
|---|---|---|---|---|
| Arzt ambulant (Wyss) | Neue Aufnahme finden | `t01-aufnahmen-status`: «Neue Aufnahme» als einziger gefüllter Knopf. Klar. | – | – |
| Assistenzärztin (Keller) | Nach dem Senden | `m04-fertig`, `d04-fertig`: «Weitere Aufnahme vorbereiten» ist klar und startet nichts von selbst; danach steht «Aufnahme starten» (`m05-vorbereitet`, `d05-vorbereitet`). | – | – |
| Datenschutz (Vogel) | Ziel prüfen | `m01-neu` sagt «Geht nach dem Speichern automatisch an: Staging Schreibdienst», nach dem Senden steht «Versandziel: Alle berechtigten Schreibkräfte» (`m04-fertig`, `d04-fertig`). Wohin ging es? | Hoch | Vorher und nachher denselben Namen zeigen. |
| Pflege (Roth) | Art wählen am Handy | `m01-neu`: «Nur für mich · wird nicht gesendet» bricht auf drei Zeilen, das Schloss steht lose links daneben. | Niedrig | Schloss direkt vor den Text; kürzer «Nur für mich». |
| Psychologin (Frei) | Abschlussseite | `m04-fertig`, `d04-fertig`: Unter dem Knopf liegt weiter eine grüne Linie. | Niedrig | Linie entfernen. |
| Chefarzt (Brunner) | Mehrere Formate ausgeben | `q31-ausgabe-fenster`: «Ausgewählte ausgeben» ist erst gesperrt. `q35-zwei-gewaehlt`: nach der Wahl gefüllt. `q36-sammel-ergebnis`: zweimal «Datei erzeugt» und «Auf dem Gerät speichern». Gut. Bei 200 % kein horizontaler Überlauf (`q37-1440-200`). | – | – |
| Sozialarbeit (Hofer) | Zwei Dateien speichern | `q36-sammel-ergebnis`: Jede Datei muss einzeln gespeichert werden; «Ausgewählte ausgeben» bleibt gefüllt, als wäre noch etwas zu tun. | Niedrig | Danach den Hinweis «Jetzt jede Datei speichern» zeigen. |
| Schreibkraft (Meier) | Statusfarben | `t01-aufnahmen-status`, `t02-arbeitsliste-status`: «Fertiggestellt» grün mit Haken, in beiden Listen gleich; «Nur für Sie» blau. «Zu korrigieren» und «In Bearbeitung» sind beide gelb mit Uhr, sie liest nur das Wort. | Niedrig | Falls beide unterschieden werden sollen: anderes Symbol für «In Bearbeitung». |
| Leitung Schreibdienst (Zimmermann) | Dauer vergleichen | `t01` gegen `t02`: 18:44 hat 00:06 beziehungsweise 00:05, 10:14 hat 00:10 beziehungsweise 00:09. | Niedrig | Gleich runden. |
| Chefarzt (Brunner) | Freigeben | `q12-pruefen` sagt jetzt «Es fehlt: ein von einer Person geprüfter Text. Wählen Sie «Zur Korrektur», prüfen Sie den Text und speichern Sie ihn.» Nach Speichern: «Fertigstellen», zwei Häkchen, «Das Diktat ist fertiggestellt.» (`q23-nach-klick`, `q24-fertig`). | – | – |
| Assistenzärztin (Keller) | Fallnummer | Vor «Übernehmen und bearbeiten» sind Eingabefeld und «Fallnummer verknüpfen» gesperrt (im Browser gemessen). Ein Grund wurde im gelesenen Seitentext nicht gefunden. Verknüpft wurde die Staging-Simulation (MockKIS). | Mittel | Grund nennen. |
| Psychologin (Frei) | Zusammenfassung nach Korrektur | `q30-details-status`: «Der Bezug zur aktuellen Textfassung ist nicht bestätigt.» Sie weiss nicht, was sie tun soll. | Mittel | «Der Text wurde geändert. Zusammenfassung neu erstellen» mit Knopf. |
| Assistenzärztin (Keller) | Inhalt prüfen | `d04-fertig`: Zusammenfassung «Bis zum nächsten Mal.», obwohl nur das Test-Mikrofon lief. | Hoch (mit echter Stille nachprüfen) | Ohne erkannte Sprache «Keine Sprache erkannt». |

Gemessen: kein horizontaler Überlauf (0 px) auf den vom Skript erfassten Hauptansichten.

## Vergleich mit dem letzten Lauf (2026-12-04-b8), nur erneut Gesehenes

| Befund b8 | Stand | Beleg oder Rest |
|---|---|---|
| Blocker: Freigabe gesperrt ohne Ausweg | auf dem neueren Stand an einem anderen Bericht (10:14) behoben | Mit synthetischer Fallnummer und gespeichertem Text fertiggestellt. Der Bericht von 14:15 wurde nicht erneut geprüft. |
| «Weitere Aufnahme vorbereiten» fehlt | behoben | `m04-fertig`, `d04-fertig` |
| Leere Spalte «Status» unter «Ausgabe» | teilweise | Neuerer Stand ohne Ergebnis ohne Spalte (`q31`); `31d330c23` bei Schreibkraft noch leer (`s07`). |
| Kontonamen im «Versandziel» der Diktatdetails | auf dem neueren Stand vor dem Verknüpfen weiter sichtbar | `q10b-selbst-bearbeiten`: «Alle berechtigten Schreibkräfte (admin, QA Visuell, qa-lead)» |
| Zusammenfassung ohne gesprochene Sprache | offen | `d04-fertig` |
| Grüne Linie unter dem Abschlussknopf | offen | `m04-fertig` |
| Symbolleiste im Schreibplatz | auf `31d330c23` offen | `s06-gespeichert`; auf dem neueren Stand sind einzelne Werkzeuge beschriftet (gemessen in `q20-korrektur`). |

## Vorschläge nach Priorität

| Priorität | Vorschlag |
|---|---|
| 1 | Live-Diktat: Ursache von `CAPABILITY_UNAVAILABLE` auf Staging klären, ehrliche Meldung mit Ausweg; danach Ablauf 1 und WG-WP-01 mit laufender Aufnahme wiederholen. |
| 2 | Schwebendes Fenster: alle Knöpfe ohne Rollen sichtbar. |
| 3 | Ausgabe ohne Berechtigung: Rechte der Konten prüfen, nur Erlaubtes zeigen, Zuständige nennen. |
| 4 | Versandziel vor und nach dem Senden gleich benennen. |
| 5 | Entwurf anlegen: nur wählbare Aufnahmen, wahrer Fehlergrund; Weiterdiktieren nach Browser-Ende. |
| 6 | Versionskennung entfernen, leeren Wortvorschlag-Dialog weglassen, Hinweise bei Zusammenfassung und Fallnummer. |

## Bildschirmfotos (`.wp/shots/`, nicht eingecheckt)

- Fenster: `l01-live-leer`, `l01b-nach-anlegen`, `l02-entwurf`, `w00-entwurf-erneut`, `w01-pausiert`, `w02-laeuft`, `w02-haupt-laeuft`, `w05-zweiter-tab-gleicher-entwurf`, `w08-tastaturfokus`, `w09-nach-schliessen`, `w10-beendet`, `w12-handy-live`, `w13-schreibkraft-live`, `r04-fenster-anderer-tab`, `r05-zurueck`, `r07-ansicht-verlassen`, `f03-nach-fortsetzen`
- Schreibplatz und Ausgabe: `s05-zurueck-ungespeichert`, `s06-gespeichert`, `s07-ausgabe-fenster`, `p02-ausgabe-fenster`, `q10b-selbst-bearbeiten`, `q12-pruefen`, `q23-nach-klick`, `q24-fertig`, `q30-details-status`, `q31-ausgabe-fenster`, `q33-kopiert`, `q35-zwei-gewaehlt`, `q36-sammel-ergebnis`, `q37-1440-200`, `q37-1024`
- CC-06: `t01-aufnahmen-status`, `t02-arbeitsliste-status`, `m01-neu`, `m02-laeuft`, `m04-fertig`, `m05-vorbereitet`, `d01-neu`, `d02-laeuft`, `d04-fertig`, `d05-vorbereitet`

## Spuren auf Staging (nichts gelöscht)

- `qa-visual`: Live-Entwurf «Persona b9 synthetisch» auf der persönlichen Notiz von 10:15 angelegt; mehrfach gebunden, fortgesetzt, beendet; zuletzt gebunden und pausiert zurückgelassen.
- `qa-visual`, Bericht «04.12.2026, 10:14»: übernommen, synthetische Fallnummer `SYN-0001` (MockKIS) verknüpft, die Sätze «Synthetischer Testsatz Persona b9. Zweiter Satz.» ergänzt, fertiggestellt, Text kopiert, TXT- und DOCX-Datei erzeugt.
- `qa-visual`: zwei neue synthetische Berichte (Handyansicht und Computer) an das Sekretariat gesendet.
- `p-schreibkraft`: Diktat «01.12.2026 02:42» übernommen, «Synthetischer Testsatz b9. Nach dem Fensterwechsel.» ergänzt, gespeichert, Bearbeitung beendet. Kein Wortvorschlag übernommen.
