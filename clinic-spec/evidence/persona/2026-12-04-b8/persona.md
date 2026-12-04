# Persona-Ersatzlauf mit Claude nach Release 71f1d35c6 (kein TinyTroupe), 04.12.2026

Synthetische Personas, synthetische Konten und Daten. Die Befunde sind Empfehlungen an den Owner, keine Entscheidungen.

## Blocker (zuerst lesen)

1. **Blocker, Autor: Ein gesendeter Bericht liess sich nicht freigeben.** Bericht «04.12.2026, 14:15» von `qa-visual`: Nach «Prüfung beginnen» zeigt Schritt 3 «Audio, geprüfter Text oder Fall-Kontext fehlen. Freigabe ist gesperrt.», «Fertigstellen» bleibt gesperrt (`f5-01`). Text und Audio sind auf der Seite sichtbar. Es gibt keinen Knopf, der das Fehlende ergänzt, und der Satz sagt nicht, welches der drei Dinge fehlt. Ebenfalls gesperrt bleibt damit jede Datei unter «Ausgabe» (`f1-04`).
   Vermutung aus dem Code, nicht am Server nachgewiesen: Es fehlt der Fall-Kontext (`src/clinic/routes_dictation_detail.py`, `binding['release']`; `static/js/clinic/workflow-actions-ui.js`, Prüfung auf `context_revision_id`). Geprüft wurde nur dieses eine Diktat.
   Vorschlag: Nur das tatsächlich Fehlende nennen und direkt daneben einen Knopf anbieten («Fallnummer erfassen»), oder sagen, wer es erledigt.

## Grundlage und Grenzen

- TinyTroupe wurde nicht gestartet. Ein direkter Test des Panel-Proxys ergab HTTP 429 `model_cooldown`, `usage_limit_reached` (Modell `gpt-6.2-sol`).
- Ersatz: Claude (Sonnet 5.5) hat die Personas aus `scripts/persona_panel/personas/` anhand der Bildschirmfotos durchgespielt. Das ist eine einzige Modellsicht, kein unabhängiges Panel. Es gibt keine Punktzahlen.
- Staging `https://speakr.joelduss.xyz`. Der Stand `71f1d35c6` stammt aus dem Auftrag; der ausgelieferte Stand wurde nicht separat geprüft.
- Konten: `qa-visual` (Autor), `p-schreibkraft` (Schreibkraft, Zugangsdatei `persona-schreibkraft`), `staging-identity-admin` (Admin).
- Handy: Chromium mit 390×844 und iPhone-Kennung, Fake-Mikrofon. **Kein echtes iPhone oder Android-Gerät.** Die M-Prüfungen auf echtem iPhone bleiben offen.
- «Weitere Aufnahme vorbereiten» ist nicht vorhanden (kein Treffer in `static/js/clinic`); live heisst der Knopf «Weitere Aufnahme starten».
- **Nicht geprüft (`not_run`):** Hinweis «Diese Fassung ist noch nicht freigegeben» im OpenCloud-Dialog (kein Bericht von `qa-visual` zeigte den Knopf «In OpenCloud speichern…», und das Konto ist nicht mit OpenCloud verbunden); Download aus «Weitere Formate»; Freigabe bis zum Ende; Ausstellen eines Einmalcodes; offene Aufnahme am Handy; Verbindungsabbruch; Bildschirmsperre; Schriftgrösse 200 % und 320×640 (keine Produktänderung in diesem Paket).

## Ablauf 1: Autor am Computer

| Persona | Aufgabe | Gezögert oder verwirrt | Schwere | Vorschlag |
|---|---|---|---|---|
| Chefarzt (Brunner) | Bericht freigeben | `f1-03`, `f5-01`: Die drei nummerierten Schritte sind klar. Schritt 3 ist gesperrt, ohne Ausweg. | Blocker (siehe oben) | Fehlendes nennen, Knopf daneben. |
| Chefarzt (Brunner) | Orientierung | `f1-03`: Über «Prüfen und Freigeben» steht «Ploudrli › Arbeitsliste», er kam aber aus «Aufnahmen». «Zur Korrektur» ist unklar (wer korrigiert?). | Niedrig | Brotkrumen weglassen, oben steht schon «Zurück zu Aufnahmen». |
| Psychologin (Frei) | Dokument bearbeiten | `f1-07`: Neu sind «Überschrift», «Aufzählung», «Fett» und eine Vorschau. Im Eingabefeld steht weiter «## Gedanken». Sie hält das für einen Fehler. | Hoch | Zeichen im Eingabefeld nicht zeigen. |
| Sozialarbeit (Hofer) | Herunterladen | `f1-05`, `f1-06`: «Word herunterladen» steht vorn, Text und Markdown unter «Weitere Formate». Gut. | – | – |
| Datenschutz (Vogel) | Ausgabe prüfen | `f1-04`: Ein einziger Hinweis «Dateien gibt es erst, wenn …». Auf «Diktatdetails» gibt es trotzdem «Text herunterladen (TXT-Datei)» (`f1-02`). Der Einleitungssatz verspricht «Text kopieren», ein solcher Knopf ist nicht zu sehen. Die Spalte «Status» ist leer. | Mittel | Regel in einem Satz erklären; Satz und leere Spalte bereinigen. |
| Datenschutz (Vogel) | Versandziel | `f1-02`: «Alle berechtigten Schreibkräfte (admin, QA Visuell, qa-lead)» nennt Kontonamen. | Mittel | Nur das Sekretariat nennen. |
| Assistenzärztin (Keller) | Ältere Berichte | `f1-02` gegen `f1-11`: Der Bericht von 14:15 öffnet «Diktatdetails», jener vom 27.11. den «Schreibplatz» mit vielen Symbolknöpfen. Ursache nicht untersucht. | Mittel | Aus «Aufnahmen» immer dieselbe Ansicht öffnen. |
| Pflege (Roth) | Zusammenfassung lesen | `f1-02`: Zusammenfassung ist offen. «Für diesen Bericht liegt noch kein Word-Dokument vor.» sagt nicht, wer es erstellt; oben steht «Das Dokument erstellt das Sekretariat.» | Niedrig | Sätze zusammenlegen. |
| Arzt ambulant (Wyss) | OpenCloud | `f1-10`: Dialog sagt klar «Persönliches Konto verbinden», «Abbrechen». Gut (private Notiz). | – | – |

## Ablauf 2: Schreibkraft am Computer

| Persona | Aufgabe | Gezögert oder verwirrt | Schwere | Vorschlag |
|---|---|---|---|---|
| Schreibkraft (Meier) | Offene Arbeit finden | `f2-01`: Neue Optionen «Neu, Vorbereitung & Zu schreiben», «Zu korrigieren, in Arbeit, Abnahme», «Abgenommen & abgeschlossen». Das Diktat «Zu korrigieren» erscheint in der passenden Gruppe (Anzahl 1, sonst 0). Die Namen sind lang; «Was muss ich noch tun?» braucht zwei Optionen. | Niedrig | Zusätzlich «Noch zu erledigen». |
| Schreibkraft ambulant (Steiner) | Tabelle lesen | `f2-03`: «Status» bricht nicht mehr mitten im Wort. Bei 1440 px ist rechts «Erstellt» abgeschnitten, Namen und Titel brechen auf drei Zeilen, «Anmerkung» und «Fällig bis» sind leer, «Kennung» ist unklar. | Mittel | Leere Spalten ausblenden, «Kennung» nur unter «Ansicht». |
| Leitung Schreibdienst (Zimmermann) | Filtern | `f2-01`, `f2-04`: «Filterregeln» steht weiter über «Erweiterte Filter». «Speichern» ist Hauptknopf, auch ohne Name und Bedingung. | Mittel | Beschriftung vereinheitlichen; «Speichern» erst mit Name und Bedingung aktivieren. |
| Schreibkraft (Meier) | Diktat ansehen | `f2-06`: Ein Klick auf die Zeile fordert sofort die Bearbeitung an («Bearbeitung wird angefordert …»). | Mittel | Zeilenklick nur lesend, oder deutlich «Zum Schreiben geöffnet». |
| Schreibkraft ambulant (Steiner) | Bearbeitung beenden | `f2-08`: Statt eines Fensters erscheint «5 Wortvorschläge» mit «Jetzt prüfen» und «Später». Deutlich besser. | – | – |
| Schreibkraft (Meier) | Wortvorschläge prüfen | `f2-10`: «Schliessen» liegt ganz unten, im ersten Ausschnitt nicht sichtbar. Vorschläge «C8-03», «synthetisch», «Sekretariat» sind keine Fachwörter. Nur beim ersten Vorschlag ist «Für mich übernehmen» hervorgehoben. «Für das Team übernehmen» wirkt folgenreich. | Mittel | «Schliessen» fest sichtbar; kein hervorgehobener Knopf in der Liste; Vorschläge enger filtern. |
| Schreibkraft (Meier) | Schreibplatz | `f2-07`: Die Werkzeugleiste besteht fast nur aus Symbolen. «Vokabular vormerken» ist unklar. | Mittel | Sichtbare Beschriftung für die wichtigsten Werkzeuge. |

## Ablauf 3: Admin am Computer («Neues Passwort»)

| Persona | Aufgabe | Gezögert oder verwirrt | Schwere | Vorschlag |
|---|---|---|---|---|
| Klinik-IT (Gerber) | Neues Passwort | `a03-rueckfrage-aktiv`: Rückfrage mit Kontoname und Folge («Die Person wird abgemeldet …»); beim wartenden Konto ohne diesen Satz. «Abbrechen» sendete keine Anfrage. Gut. | – | – |
| Klinik-IT (Gerber) | Rückfrage mit Tastatur | Nach dem Öffnen liegt der Fokus auf «Einmalcode ausstellen». Einmal Eingabetaste würde die Person abmelden (aus dem Fokus gefolgert, nicht ausgelöst). | Mittel | Fokus auf «Abbrechen». |
| Leitung Schreibdienst (Zimmermann) | Knöpfe im Dialog | Gemessen 113×38 px und 192×38 px, unter den verlangten 44 px. | Mittel (verletzt die Knopfregel) | Mindesthöhe 44 px. |
| Leitung Schreibdienst (Zimmermann) | Kontoliste | `a01`: «Neues Passwort» bricht bei 1440 px in eine zweite Zeile; jede Zeile ist etwa 120 px hoch, bei 41 Konten viel Rollen. «Neue Aufnahme» und «Konto anlegen» sind beide gefüllt. | Niedrig | Knöpfe in eine Zeile; auf Verwaltungsseiten nur eine Hauptaktion. |
| Klinik-IT (Gerber) | Wartendes Konto zurückziehen | `a02-zeile-wartend`: weiter nur «Bearbeiten» und «Neues Passwort». | Mittel | «Deaktivieren» auch für nicht aktivierte Konten. |

## Ablauf 4: Autor am Handy (390×844)

| Persona | Aufgabe | Gezögert oder verwirrt | Schwere | Vorschlag |
|---|---|---|---|---|
| Arzt ambulant (Wyss) | Neue Aufnahme | `m01`–`m03`: «Aufnahme starten», «Pause», «Fortsetzen», «Beenden und senden» sind klar. | – | – |
| Assistenzärztin (Keller) | Gewissheit im Nachtdienst | `m04`–`m06`: «Aufnahme gespeichert», «Beim Sekretariat eingegangen», Hinweis auf den Computer und «Weitere Aufnahme starten» sind gut. «Zusammenfassung wird erstellt …» stand nach rund 30 Sekunden noch da; später war sie am Computer vorhanden (`f4-01`). Soll sie warten? | Niedrig | «Sie müssen nicht warten.» |
| Assistenzärztin (Keller) | Inhalt prüfen | `f4-01`: Text und Zusammenfassung lauten «Bis zum nächsten Mal.», obwohl nur der Testton des Fake-Mikrofons aufgenommen wurde. | Hoch (mit echter Stille nachprüfen) | Ohne erkannte Sprache «Keine Sprache erkannt», keine Zusammenfassung. |
| Pflege (Roth) | Pause | `m03`: Weiter «Bewegen sich die Balken, nimmt das Mikrofon Ihre Stimme auf.» | Niedrig | Satz in der Pause ausblenden. |
| Sozialarbeit (Hofer) | Startseite | `m09`: «Gespeichertes Dokument öffnen» steht weiter ohne Überschrift in eigener Karte. Der kurz zuvor (18:44) gesendete Bericht erscheint nicht; «Zuletzt gespeichert» zeigt die ältere private Notiz. | Mittel | «Zuletzt gesendet» zeigen oder Überschrift «Meine privaten Aufnahmen». |
| Psychologin (Frei) | Konto-Knopf | `m10`: Der runde Knopf zeigt nur ein Personensymbol; das Menü enthält nur «Abmelden», ohne Namen. Auf einem geteilten Gerät weiss sie nicht, wer angemeldet ist. | Mittel | Name oben im Menü. |
| Psychologin (Frei) | Darstellung | `m02`: «Mikrofon wechseln» und «Aufnahmeeinstellungen» sind verschieden breit. `m06`: Unter «Weitere Aufnahme starten» liegt weiter eine grüne Linie. | Niedrig | Gleiche Breite; Linie entfernen. |

Gemessen: kein horizontaler Überlauf (0 px) auf den fotografierten Ansichten. `#/aufnahmen` zeigt am Handy «Diese Seite ist nur am Computer verfügbar.» mit «Zur Aufnahme» (`m07`).

## Vergleich mit dem letzten Lauf (2026-12-04-b6)

| Befund b6 | Stand | Beleg oder Rest |
|---|---|---|
| Blocker: «Passwort» ohne Rückfrage | behoben | Rückfrage, Name «Neues Passwort»; neu: Fokus und Knopfhöhe. |
| Prüfen und Freigeben ohne Reihenfolge, Kennung sichtbar | teilweise | Nummerierte Schritte, keine Kennung; Freigabe weiter gesperrt ohne Ausweg (Blocker). |
| Verschiedene Ansichten je Bericht, Knopf «Diktatdetails» | teilweise | Neuer Bericht mit Reitern; 27.11. öffnet den Schreibplatz. |
| Markdown-Zeichen im Dokumentfeld | teilweise | Formatknöpfe und Vorschau; «##» bleibt. |
| «Markdown» neben den Downloads | behoben | Unter «Weitere Formate». |
| Zusammenfassung zugeklappt, Symbolknöpfe | behoben (Diktatdetails) | Im Schreibplatz weiter zugeklappt. |
| Viermal «Keine freigegebene Version.» | behoben | Ein Hinweis. Download vor Freigabe weiter unerklärt. |
| Kontonamen im «Versandziel» | offen | `f1-02` |
| Filter «Offen» zeigt nichts | behoben | Neue Gruppennamen. |
| Statusspalte bricht im Wort | behoben | Tabelle rechts weiter abgeschnitten, leere Spalten. |
| «Filterregeln», «Speichern» ohne Bedingung, aktive Kriterien | offen | Aktive Kriterien nicht als eigene Zeile. |
| Zeilenklick übernimmt sofort | offen | `f2-06` |
| Wortvorschläge drängen sich beim Beenden auf | behoben | Hinweis mit «Jetzt prüfen» und «Später». |
| Symbolleiste im Schreibplatz | offen | `f2-07` |
| Gesendeter Bericht am Handy nicht auffindbar | offen (Owner-Entscheid) | Abschlussseite verweist jetzt auf den Computer. |
| Zusammenfassung ohne gesprochene Sprache | offen | `f4-01` |
| Balkensatz in der Pause | offen | `m03` |
| «Senden» gegen «Beenden und senden» | nicht geprüft | Keine offene Aufnahme erzeugt. |
| «Gespeichertes Dokument öffnen» ohne Überschrift | offen | `m09` |
| Knopfbreiten, grüne Linie | offen | `m02`, `m06` |
| Wartendes Konto nicht deaktivierbar | offen | `a02-zeile-wartend` |
| Drei Zeilenknöpfe untereinander | teilweise | Zwei oben, «Neues Passwort» darunter. |
| Anzeige des Einmalcodes | nicht geprüft | Kein Code ausgestellt. |
| «Fachrechte», lose «Anmelderichtlinie» | offen | `a01`, `a03` |

## Vorschläge nach Priorität

| Priorität | Vorschlag |
|---|---|
| 1 | Gesperrte Freigabe klären: Ursache nachweisen, Fehlendes nennen, Weg anbieten. |
| 2 | Spracherkennung und Zusammenfassung ohne Sprache prüfen. |
| 3 | Rückfrage «Neues Passwort»: Fokus auf «Abbrechen», Knöpfe mindestens 44 px. |
| 4 | Dokumenteditor ohne «##». |
| 5 | Zeilenklick in der Arbeitsliste, Filtereditor, Tabellenbreite. |
| 6 | Konto-Menü mit Name; gesendete Berichte am Handy (Owner-Entscheid). |

## Bildschirmfotos (`.wp/shots/`, nicht eingecheckt)

- Autor: `f1-01-liste`, `f1-02-bericht`, `f1-03-pruefen`, `f1-04-ausgabe`, `f1-05-notiz`, `f1-06-weitere-formate`, `f1-07-editor`, `f1-10-oc-notiz`, `f1-11-bericht-27`, `f4-01-neuer-bericht`, `f5-01-pruefung-begonnen`
- Schreibkraft: `f2-01-arbeitsliste`, `f2-02-filter`, `f2-03-tabelle`, `f2-04-filter-erweitert`, `f2-05-liste-zurueck`, `f2-06-nach-zeilenklick`, `f2-07-uebernommen`, `f2-08-beendet`, `f2-09-beendet-ganz`, `f2-10-wortvorschlaege`
- Admin: `a01-liste`, `a02-zeile-wartend`, `a02-zeile-aktiv`, `a03-rueckfrage-wartend`, `a03-rueckfrage-aktiv`, `a04-abgebrochen-wartend`, `a04-abgebrochen-aktiv`
- Handy: `m00-start`, `m01-neu`, `m01b-neu-ganz`, `m02-laeuft`, `m03-pause`, `m04-nach-beenden`, `m05-gesendet`, `m06-gesendet-spaeter`, `m06b-gesendet-ganz`, `m07-start-nachher`, `m07b-start-ganz`, `m09-start`, `m09b-start-ganz`, `m10-konto`

## Spuren auf Staging

- Ein neuer synthetischer Bericht von `qa-visual` («04.12.2026, 18:44») an «Staging Schreibdienst», nicht gelöscht.
- Beim Bericht «04.12.2026, 14:15» wurde «Prüfung beginnen» ausgelöst (Bearbeitung bis 18:52 Uhr); nichts abgenommen oder freigegeben.
- Das Diktat «01.12.2026 02:42» wurde von `p-schreibkraft` dreimal zur Bearbeitung geöffnet, zweimal ausdrücklich beendet, ohne Textänderung. Beim ersten Mal brach das Testskript während der Übernahme ab. Kein Wortvorschlag wurde übernommen oder zurückgestellt.
- Die Rückfrage «Neues Passwort» wurde bei `p-panel-b6-90222` und `p-sozialarbeit` geöffnet und abgebrochen. Das Testkonto aus dem letzten Lauf besteht weiter.
- OpenCloud-Dialog geöffnet, nichts verbunden oder gespeichert. Dokumenteditor geöffnet, nichts gespeichert.
