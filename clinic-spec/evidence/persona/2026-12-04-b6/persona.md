# Persona-Ersatzlauf mit Claude nach Release 83c11132c (kein TinyTroupe), 04.12.2026

Synthetische Personas, synthetische Konten und Daten. Die Befunde sind Empfehlungen an den Owner, keine Entscheidungen.

## Blocker (zuerst lesen)

1. **Blocker, Verwaltung: Der Zeilenknopf «Passwort» wirkt ohne Rückfrage.** Ein Klick stellt sofort einen Einmalcode aus. Bei einem aktiven Konto beendet das laut Code die laufenden Sitzungen der Person und verlangt ein neues Passwort (`static/js/clinic/accounts-ui.js`, `issueRecovery` ohne Dialog; `src/clinic/identity.py`, `issue_recovery`, Zweig `reset_local`). «Deaktivieren» direkt darüber fragt dagegen nach. Belegt: Klick auf einem neuen, noch nicht aktivierten Testkonto (`a07`) und Code gelesen. **Nicht ausgeführt** auf einem aktiven Konto.
   Vorschlag: Rückfrage wie bei «Deaktivieren»: «Neuen Einmalcode für <Name> ausstellen? Die Person wird abgemeldet.» Knopf umbenennen in «Neues Passwort».

## Grundlage und Grenzen

- TinyTroupe-Versuch (Ablauf 3, drei Personas): alle `FAILED TypeError`. Direkter Test des Panel-Proxys: HTTP 429 `model_cooldown`, `usage_limit_reached`. Die übrigen Abläufe wurden nicht über TinyTroupe gestartet.
- Ersatz: Claude (Sonnet 5.5) hat die Personas aus `scripts/persona_panel/personas/` anhand der Bildschirmfotos durchgespielt. Das ist eine einzige Modellsicht, kein unabhängiges Panel. Es gibt keine Punktzahlen.
- Staging `https://speakr.joelduss.xyz`. Der Stand `83c11132c` stammt aus dem Auftrag und wurde nicht separat geprüft.
- Konten: `qa-visual` (Autor), `p-schreibkraft` (Schreibkraft, Zugangsdatei `persona-schreibkraft`), `staging-identity-admin` (Admin).
- Handy: Chromium mit 390×844 und iPhone-Kennung, Fake-Mikrofon. **Kein echtes iPhone oder Android-Gerät.** Die M-Prüfungen auf echtem iPhone bleiben offen.
- Nicht geprüft: Verbindungsabbruch, Bildschirmsperre, Ausschlag der Pegelbalken, Freigabe eines Diktats, Aktivierung des neuen Kontos, Knopf «Öffnen» in der Vorschau.

## Seit dem letzten Lauf sichtbar verbessert

- Handy: «Beenden und senden» statt «Aufnahme beenden»; «geht ans Sekretariat» auf der Karte «Bericht»; Grund unter dem gesperrten «Neue Aufnahme»; offene Aufnahme mit Uhrzeit und Dauer, getrennt von «Zuletzt gespeichert»; Versandziel ohne Kontonamen auf dem Bestätigungsbildschirm.
- Verwaltung: «Neues Konto» als eigene Ansicht mit nur «Konto anlegen» und «Abbrechen»; Hinweis zum nächsten Schritt nach dem Anlegen; Zeilenknöpfe mit Text; Reiter «Zuordnung zu Sekretariaten»; «Deaktivieren» mit verständlicher Rückfrage.

## Ablauf 1: Autor am Computer

| Persona | Aufgabe | Gezögert oder verwirrt | Schwere | Vorschlag |
|---|---|---|---|---|
| Chefarzt (Brunner) | Bericht öffnen und freigeben | `f1-05`: «Geprüfte Fassung Text 2832f7e7…», «Prüfung beginnen», daneben «Nicht zur Bearbeitung geöffnet.», «Fertigstellen» gesperrt, «Ohne bestätigten Kontext ist keine endgültige Ausgabe möglich.» Er weiss nicht, was er zuerst tun muss. | Hoch | Nummerierte Schritte mit genau einem aktiven Knopf; Kennung entfernen; «Kontext» durch «Fallnummer» ersetzen, falls das gemeint ist. |
| Assistenzärztin (Keller) | Eigenes Diktat kontrollieren | `f1-02`: Der Bericht von 10:14 hat eine andere, kürzere Ansicht als jener vom 27.11. (`f1-07`): keine Reiter, kein Dokument anlegbar. Der Knopf «Diktatdetails» unter der Überschrift «Diktatdetails» rollt offenbar nur nach unten (`f1-03`). | Mittel | Eine gemeinsame Ansicht; überflüssigen Knopf entfernen; bei «kein Word-Dokument» sagen, wer es erstellt. |
| Psychologin (Frei) | Dokument bearbeiten | `f1-09`: Eingabefeld zeigt «## Gedanken», Hilfe «## Überschrift, - Aufzählung, **fett**». Sie hält die Zeichen für einen Fehler. | Hoch | Normales Textfeld mit Knöpfen «Überschrift», «Aufzählung», «Fett»; keine Zeichen sichtbar. |
| Sozialarbeit (Hofer) | Word herunterladen | `f1-08`: «Word herunterladen» ist klar, der Download lieferte «Persönliche Notizen 04.12.2026.docx». «Text herunterladen», «Word herunterladen», «Markdown herunterladen» stehen nebeneinander; «Markdown» ist unbekannt. | Niedrig | «Markdown» unter «Weitere Formate». |
| Pflege (Roth) | Zusammenfassung lesen | `f1-04`: «Zusammenfassung» ist zugeklappt, darunter viele Symbolknöpfe ohne Text. | Mittel | Zusammenfassung für Autoren offen zeigen; selten genutzte Symbole unter «Mehr». |
| Datenschutz (Vogel) | Ausgabe prüfen | `f1-06`: Viermal «Keine freigegebene Version.» und vier gesperrte «Ausgabe starten», gleichzeitig gibt es anderswo «Text herunterladen». `f1-02`: «Versandziel» nennt Kontonamen (admin, QA Visuell, qa-lead). | Mittel | Ein Hinweis statt vier; Regel «Download vor Freigabe» erklären; nur den Namen des Sekretariats zeigen. |

## Ablauf 2: Schreibkraft am Computer

| Persona | Aufgabe | Gezögert oder verwirrt | Schwere | Vorschlag |
|---|---|---|---|---|
| Schreibkraft (Meier) | Offene Arbeit finden | `f2-02`/`f2-03`: Status «Offen» zeigt nichts, obwohl das Diktat «Zu korrigieren» ist und ihr zugeteilt ist. Es erscheint nur unter «In Bearbeitung». | Hoch | «Offen» soll alles zeigen, was noch zu tun ist, oder Optionen umbenennen («Noch niemand», «Bei mir»). |
| Schreibkraft ambulant (Steiner) | Tabellenansicht nutzen | `f2-06`: Spalte «Status» bricht bei 1440 px mitten im Wort um («Arbeit / sstand / : Zu / korrigi / eren»). Die Zeile wird sehr hoch. | Hoch | Mindestbreite für «Status», Vorsilbe «Arbeitsstand:» weglassen, leere Spalten ausblenden. |
| Leitung Schreibdienst (Zimmermann) | Filtern | `f2-01`: Beschriftung «Filterregeln» über «Erweiterte Filter». `f2-05`: Im Filtereditor ist «Speichern» der Hauptknopf, auch ohne Bedingung und Namen. Aktive Kriterien sieht man nur in den Auswahlfeldern und am Knopf «Filter zurücksetzen». | Mittel | Aktive Kriterien als Zeile «Angezeigt: Status Offen, Suche …»; «Speichern» erst mit Name und Bedingung aktivieren. |
| Schreibkraft (Meier) | Diktat übernehmen | `f2-07`: Vorschau bietet «Öffnen» und «Übernehmen und bearbeiten». Ein Klick auf die Zeile selbst übernimmt das Diktat sofort (`f2-08`: «Von Ihnen übernommen», «bis 14:17 Uhr»). | Mittel | Verhalten sagen: «Zum Schreiben geöffnet», oder Zeilenklick nur lesend öffnen. |
| Schreibkraft ambulant (Steiner) | Bearbeitung beenden | `f2-10`: Nach «Bearbeitung beenden» erscheint unerwartet «Wörter und Sprachbefehle prüfen» mit Vorschlägen wie «C8-03», «synthetisch», «Sekretariat» und je drei Knöpfen. Kein sichtbares «Später» oder «Schliessen» im Ausschnitt. | Hoch | Nicht beim Beenden aufdrängen; Hinweis mit Anzahl und ein Knopf «Später» oben. |

Die Symbolleiste im Schreibplatz (`f2-08`) besteht fast nur aus Symbolen ohne Text (Mittel; sichtbare Beschriftung für Übernahme, Prüfmarken, Einstellungen, Speichern).

## Ablauf 3: Autor am Handy (390×844)

| Persona | Aufgabe | Gezögert oder verwirrt | Schwere | Vorschlag |
|---|---|---|---|---|
| Arzt ambulant (Wyss) | Bericht zwischen zwei Konsultationen | `m01`–`m03`: Start, Pause, Fortsetzen, Beenden und senden sind klar. `m10`: Der eben gesendete Bericht steht nicht unter «Zuletzt gespeichert», dort steht die ältere private Notiz. «Ist der Bericht weg?» | Mittel | «Zuletzt gesendet» mit Uhrzeit und «Zusammenfassung lesen» zeigen, oder die Überschrift in «Meine privaten Aufnahmen» ändern. |
| Assistenzärztin (Keller) | Gewissheit im Nachtdienst | `m09`: «Aufnahme gespeichert» und «Beim Sekretariat eingegangen» sind gut. Die Zusammenfassung «Bis zum nächsten Mal.» wurde nie diktiert (Fake-Mikrofon, nur Testton). | Hoch (mit echter Stille nachprüfen) | Ohne erkannte Sprache keine Zusammenfassung, sondern «Keine Sprache erkannt». |
| Pflege (Roth) | Pause und offene Aufnahme | `m05b`: Im Pausenzustand steht weiter «Bewegen sich die Balken, nimmt das Mikrofon Ihre Stimme auf.» `m06`: «Senden» (offene Aufnahme) und «Beenden und senden» (Rekorder) heissen verschieden. | Niedrig | Satz in der Pause ausblenden; gleiche Beschriftung. |
| Sozialarbeit (Hofer) | Gespeicherte Zusammenfassung lesen | `m11`: Zusammenfassung der privaten Notiz ist gut lesbar. `m10`: «Gespeichertes Dokument öffnen» steht ohne Überschrift in einer eigenen Karte; welches Dokument? | Niedrig | Knopf in die Karte der zugehörigen Aufnahme. |
| Psychologin (Frei) | Langes Diktat | `m02`: «Mikrofon wechseln» und «Aufnahmeeinstellungen» sind verschieden breit; «Handmikrofon koppeln» unklar. `m09`: Unter «Weitere Aufnahme starten» liegt eine grüne Linie ohne Bedeutung. | Niedrig | Gleiche Breite; Linie prüfen. |

Gut: Beim Aufruf von `#/aufnahmen` auf dem Handy erscheint «Diese Seite ist nur am Computer verfügbar.» mit «Zur Aufnahme» (`m05`). Kein horizontaler Überlauf (gemessen 0 px) auf den Aufnahmeseiten.

## Ablauf 4: Admin am Computer

| Persona | Aufgabe | Gezögert oder verwirrt | Schwere | Vorschlag |
|---|---|---|---|---|
| Klinik-IT (Gerber) | Konto anlegen und aktivieren | `a05`: Hinweis zum nächsten Schritt ist gut. `a07`: «Passwort» heisst hier in Wahrheit «Einmalcode ausstellen». | Blocker (siehe oben) | Rückfrage und klarer Name. |
| Klinik-IT (Gerber) | Falsch angelegtes Konto zurückziehen | `a07`: Ein Konto mit «Aktivierung ausstehend» hat nur «Bearbeiten» und «Passwort»; im sichtbaren Teil von «Bearbeiten» (`a08`) kein Weg zum Deaktivieren. | Mittel | «Deaktivieren» auch für nicht aktivierte Konten. |
| Leitung Schreibdienst (Zimmermann) | Zeilenknöpfe | `a01`: Drei Knöpfe untereinander machen jede Zeile sehr hoch; bei 40 Konten viel Rollen. Beim eigenen Hauptkonto «admin» steht «Deaktivieren» gleich prominent. | Niedrig | Knöpfe nebeneinander. |
| Datenschutz (Vogel) | Einmalcode weitergeben | `a07`: Der Code erscheint gross oben auf der Seite, bei einer weit unten liegenden Zeile vermutlich ausserhalb des Bildschirms (nicht geprüft). Kein «Code kopieren», kein Ablaufdatum sichtbar. | Mittel | Code in einem Dialog mit «Kopieren», Ablaufzeit und Kontoname. |
| Klinik-IT (Gerber) | Begriffe | Reiter «Fachrechte» bleibt unklar; «Anmelderichtlinie für … öffnen» steht lose unter der Tabelle. | Niedrig | «Rechte für Diktate»; Richtlinie in «Bearbeiten». |

## Vorschläge nach Priorität

| Priorität | Vorschlag |
|---|---|
| 1 | Rückfrage bei «Passwort». |
| 2 | Filter «Offen» und Statusspalte der Tabellenansicht korrigieren. |
| 3 | Verhalten der Spracherkennung ohne Sprache prüfen. |
| 4 | «Prüfen und Freigeben» als klare Schrittfolge; Dokumenteditor ohne Markdown-Zeichen. |
| 5 | Wortvorschläge nicht beim Beenden der Bearbeitung aufdrängen. |
| 6 | Gesendete Berichte am Handy wiederauffindbar machen (Owner-Entscheid). |

## Bildschirmfotos (`.wp/shots/`, nicht eingecheckt)

- Autor: `f1-01-liste`, `f1-02-bericht-einfach`, `f1-03-diktatdetails`, `f1-04-schreibplatz`, `f1-05-pruefen`, `f1-06-ausgabe`, `f1-07-zusammenfassung`, `f1-08-notiz`, `f1-09-dokument-bearbeiten`, `f1-10-nach-download`
- Schreibkraft: `f2-01-arbeitsliste`, `f2-02-filter-offen`, `f2-03-suche`, `f2-05-erweitert`, `f2-06-tabelle`, `f2-07-vorschau`, `f2-08-uebernommen`, `f2-10-beendet`
- Handy: `m00-start`, `m01-neu`, `m02-laeuft`, `m03-pause`, `m04-weiter`, `m05-offene`, `m05b-pausiert`, `m06-offene`, `m07-fortgesetzt`, `m08-gesendet`, `m09-gesendet-spaeter`, `m10-start-nachher`, `m11-gespeichert`
- Admin: `a01-liste`, `a02-konto-anlegen`, `a04-ausgefuellt`, `a05-angelegt`, `a07-passwort`, `a08-bearbeiten`, `a09-deaktivieren-rueckfrage`, `a10-abgebrochen`

## Spuren auf Staging

- Ein synthetischer Bericht von `qa-visual` an «Staging Schreibdienst» (gesendet, nicht gelöscht).
- Neues Testkonto `p-panel-b6-90222` (`…@example.org`), «Aktivierung ausstehend», mit einem ausgestellten, nicht verwendeten Einmalcode. Es liess sich in der Zeile nicht deaktivieren und besteht weiter. Der Code ist im lokalen Foto `a07` lesbar.
- Das Diktat «01.12.2026 02:42» wurde von `p-schreibkraft` zur Bearbeitung geöffnet und ohne Textänderung wieder beendet.
- Bei `p-sozialarbeit` wurde «Deaktivieren» geöffnet und abgebrochen; das Konto ist weiter «Aktiv».
- Der Editor der privaten Notiz wurde geöffnet, nichts gespeichert.
