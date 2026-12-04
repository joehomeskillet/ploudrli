# Persona-Ersatzlauf mit Claude (kein TinyTroupe), 04.12.2026

Synthetische Personas, synthetische Daten. Die Befunde sind Empfehlungen an den Owner, keine Entscheidungen.

## Grundlage und Grenzen

- TinyTroupe-Versuch für Ablauf 1: alle fünf Personas `FAILED TypeError`. Direkter Test des Panel-Proxys: HTTP 429 `model_cooldown`, `usage_limit_reached`. Abläufe 2 und 3 wurden deshalb nicht mehr über TinyTroupe gestartet.
- Ersatz: Claude (Sonnet 5.5) hat die Personas aus `scripts/persona_panel/personas/` nacheinander anhand der Bildschirmfotos durchgespielt. Das ist eine einzige Modellsicht, kein unabhängiges Panel. Es gibt keine Punktzahlen.
- Ablauf 1: Staging (`https://speakr.joelduss.xyz`), Konto `qa-visual`, Chromium-Fake-Mikrofon. Der Staging-Stand `0769ec629` stammt aus dem Auftrag und wurde nicht separat geprüft.
- Ablauf 2: Staging nur bis zum Zustand «Konto nicht verbunden» (`o02`, `o03`). Zielwahl, Format und Quittung (`o04`–`o09`) stammen vom lokalen Browser-Test-Server (Stand `b1ff67e24`) mit simulierten OpenCloud-Antworten. Das ist kein Nachweis für echtes OpenCloud.
- Ablauf 3: `qa-visual` hat keine Verwaltungsrechte (`a01`). `a02`–`a07` stammen vom lokalen Browser-Test-Server (Stand `b1ff67e24`).
- Kein echtes iPhone oder Android-Gerät. Nicht geprüft: Verbindungsabbruch, Fehlerfälle, Bildschirmsperre.

## Ablauf 1: Handyaufnahme (Autor, 390×844)

### Personas

| Persona | Aufgabe | Gezögert oder verwirrt | Blocker | Vorschlag |
|---|---|---|---|---|
| Arzt ambulant (Wyss) | Bericht zwischen zwei Konsultationen | `m09`: «Neue Aufnahme» ist blass, ohne Begründung («Das gibt's doch nicht!»). `m05`: «Versandziel: … (admin, QA Visuell, qa-lead)». | Gesperrter Hauptknopf ohne Erklärung. | Unter dem Knopf: «Zuerst die offene Aufnahme unten fertigstellen.» |
| Pflege (Roth) | Kurzer Bericht in der Schicht | `m01`: Auf der Karte «Bericht» steht nicht, dass er ans Sekretariat geht. `m09`: «Weiter aufnehmen» oder «Senden»? | Weiss in `m09` nicht, welcher Knopf nichts verschickt. | «Bericht · geht ans Sekretariat» auf die Karte. «Senden» umbenennen in «Jetzt ans Sekretariat senden». |
| Psychologin (Frei) | Langes Diktat mit Pause | `m03`: Pause ist klar. `m02`: «Aufnahme beenden» sagt nicht, dass sofort gesendet wird. `m05`: Zusammenfassung enthält einen Satz, den sie nicht diktiert hat. | Angst, unfertig zu senden. | Knopf «Beenden und senden» bei Berichten, «Beenden und speichern» bei privaten Arten. |
| Assistenzärztin (Keller) | Diktat im Nachtdienst, Gewissheit über Speicherung | `m05`: «gespeichert» und «Beim Sekretariat eingegangen» sind gut, die zweite Zeile ist klein und grau. | Keiner. | Eingangsbestätigung grösser, Namensliste weglassen. |
| Sozialarbeit (Hofer) | Private Notiz | `m06`/`m08`: «Nur für mich · wird nicht gesendet» ist klar. `m09`: Die gespeicherte Notiz steht unter «Meine offenen Aufnahmen». | Keiner. | Gespeicherte Aufnahmen getrennt unter «Zuletzt gespeichert» zeigen. |

### Blocker

1. **Hoch:** `m09` sperrt «Neue Aufnahme», ohne den Grund zu nennen.

### Verwirrungspunkte

1. **Hoch:** «Aufnahme beenden» verschickt einen Bericht, die Beschriftung sagt das nicht. Der Hinweis «Geht nach dem Speichern automatisch an …» steht nur als kleiner grauer Text darüber.
2. **Hoch (prüfen):** Beim Fake-Mikrofon ohne Sprache entstand der Text «Bis zum nächsten Mal.» samt Zusammenfassung unter «Anlass / Fragestellung» (`m05`) bzw. «Gedanken» (`m08`). Erfundener Text bei Stille oder Geräusch wäre in Patientenberichten riskant. Mit echter Stille und Stationslärm nachprüfen.
3. **Mittel:** «Versandziel: Alle berechtigten Schreibkräfte (admin, QA Visuell, qa-lead)» zeigt Kontonamen, darunter das eigene Konto. Die Namen kommen aus Staging, die Darstellung bleibt unklar.
4. **Mittel:** «Meine offenen Aufnahmen» mischt eine pausierte Aufnahme mit einer bereits gespeicherten privaten Notiz. Die pausierte Aufnahme zeigt weder Uhrzeit noch Dauer.
5. **Mittel:** «Weiter aufnehmen» startet das Mikrofon sofort (`m10`).
6. **Niedrig:** Während der Aufnahme stehen drei Einstellungsknöpfe in verschiedenen Breiten unter «Pause». «Handmikrofon koppeln» und «Gespeichertes Dokument öffnen» sind für Laien unklar.
7. **Niedrig:** Die Schrift auf «Neue Aufnahme» und «Weiter aufnehmen» (`m00`, `m09`) ist deutlich kleiner als auf den Knöpfen im Aufnahmebildschirm.
8. **Niedrig:** Der Kopfknopf heisst «Aufnahmen», führt am Handy aber zu «Meine offenen Aufnahmen».

### Vorschläge

| Priorität | Vorschlag |
|---|---|
| 1 | Grund und nächsten Schritt beim gesperrten «Neue Aufnahme» anzeigen. |
| 2 | «Beenden und senden» bzw. «Beenden und speichern». |
| 3 | Verhalten der Spracherkennung bei Stille prüfen; ohne erkannte Sprache keine Zusammenfassung, sondern «Keine Sprache erkannt». |
| 4 | Offene und gespeicherte Aufnahmen trennen; Uhrzeit und Dauer bei der offenen Aufnahme. |
| 5 | Versandziel nur als Name des Sekretariats anzeigen. |

## Ablauf 2: OpenCloud-Speicherdialog (Desktop)

### Personas

| Persona | Aufgabe | Gezögert oder verwirrt | Blocker | Vorschlag |
|---|---|---|---|---|
| Chefarzt (Brunner) | Bericht rasch als Kopie ablegen | `o03`: «Persönliches Konto verbinden» ohne Hinweis, was danach passiert. `o05`: Format steht auf «Markdown (.md)». | Erstverbindung ohne Erklärung. | Word vorauswählen. Satz ergänzen: «Sie melden sich einmal an und kommen hierher zurück.» (nur falls das zutrifft). |
| Schreibkraft (Meier) | Kopie im Teamordner speichern | `o07`: Pfeil zurück, Pfeil hoch und Pfad tun scheinbar Ähnliches. `o05`: Der Arbeitsbereich «Nur lesen» lässt sich öffnen; erst `o06` zeigt, dass Unterordner beschreibbar sein können. | Keiner. | Pfeilknöpfe weglassen oder beschriften. |
| Schreibkraft ambulant (Steiner) | Dasselbe, unter Zeitdruck | Weiss nicht, was «Markdown» ist, und würde eine Datei ablegen, die Kolleginnen nicht öffnen können. | Falsches Standardformat. | «Word (.docx)» als Standard, Markdown nach unten oder unter «Details». |
| Datenschutz (Vogel) | Prüfen, wer die Kopie sieht | `o08`: «Für die Kopie gelten die Zugriffsrechte dieses Ordners» nennt nicht, wer das ist. `o04`: Speichern ist möglich, während «Ausgabe: Nicht freigegeben» steht; der Reiter «Ausgabe» sperrt Dateien bis zur Freigabe (`o02-ausgabe`, anderes Diktat auf Staging). | Zu klären, ob ungeprüfte Dokumente nach OpenCloud dürfen. | Bei gemeinsamer Ablage deutlicher Hinweis; Regel zur Freigabe vom Owner bestätigen lassen. |

### Blocker

1. Keiner im simulierten Ablauf. Die Erstverbindung zu echtem OpenCloud wurde nicht durchgespielt.

### Verwirrungspunkte

1. **Hoch:** Standardformat ist «Markdown (.md)», obwohl die Karte «Word-Dokument» heisst.
2. **Mittel:** Freigabestatus und OpenCloud-Knopf widersprechen sich aus Nutzersicht.
3. **Mittel:** Zustand «nicht verbunden» erklärt den nächsten Schritt nicht.
4. **Niedrig:** Symbolknöpfe ← und ↑ neben dem Pfad.
5. **Niedrig:** Der Karten-Knopf heisst «In OpenCloud speichern…», der Dialog «Kopie in OpenCloud speichern».

Gut: «Kopie speichern» bleibt bis zur Ordnerwahl gesperrt und der Grund steht daneben. Der Hinweis beim Nur-lesen-Ordner ist verständlich. Die Quittung nennt Dateiname, Ort und Format.

### Vorschläge

| Priorität | Vorschlag |
|---|---|
| 1 | Word als Standardformat. |
| 2 | Owner klärt: Speichern vor Freigabe erlaubt? Falls ja, im Dialog «Noch nicht freigegeben» anzeigen. |
| 3 | Erstverbindung in einem Satz erklären. |
| 4 | Navigation im Dialog auf den Pfad und einen beschrifteten Knopf «Zurück» reduzieren. |

## Ablauf 3: Verwaltung, Benutzer und Rollen (Admin, Desktop)

### Personas

| Persona | Aufgabe | Gezögert oder verwirrt | Blocker | Vorschlag |
|---|---|---|---|---|
| Klinik-IT (Gerber) | Konto für neue Assistenzärztin anlegen | `a05`: «Speichern und schliessen», «Übernehmen», «Abbrechen». `a05`: zweimal «Weitere Einstellungen» (Menü und Formular). `a07`: «Aktivierung ausstehend», im sichtbaren Ausschnitt kein Hinweis, was als Nächstes zu tun ist. | Keiner. | Nach dem Anlegen oben den nächsten Schritt zur Aktivierung zeigen. |
| Leitung Schreibdienst (Zimmermann) | Einer Schreibkraft Zugriff aufs Sekretariat geben | Reiter «Poolbezüge», «Fachrechte»; das Menü sagt «Sekretariate». | Findet ohne Hilfe den richtigen Reiter nicht sicher. | «Poolbezüge» → «Sekretariate», «Fachrechte» → «Rechte für Diktate». |
| Datenschutz (Vogel) | Prüfen, wer Diktate sehen darf | `a03-reiter-2`: «Administrationsrollen geben keinen Zugriff auf Diktate.» ist hilfreich, aber klein. `a02`: drei Symbolknöpfe je Zeile ohne Text, Deaktivieren und Passwort liegen direkt nebeneinander. | Keiner. | Zeilenknöpfe beschriften. |

### Blocker

1. Keiner für technikerfahrene Admins.

### Verwirrungspunkte

1. **Hoch:** Reiternamen «Poolbezüge» und «Fachrechte»; «Pool» widerspricht der Bezeichnung «Sekretariate».
2. **Mittel:** Zwei Speicherknöpfe mit unklarem Unterschied.
3. **Mittel:** Das Formular «Neues Konto» öffnet unter der Tabelle und ist beim Öffnen grösstenteils ausserhalb des Bildschirms (`a04`). Bei vielen Konten wird der Weg länger.
4. **Mittel:** Zeilenaktionen nur als Symbole.
5. **Niedrig:** «Konto anlegen» bleibt auf «Poolbezüge» und «Fachrechte» der gefüllte Hauptknopf, auf «Statistikzugriff» fehlt er. Daneben ist «Neue Aufnahme» ebenfalls gefüllt.
6. **Niedrig:** «Anmelderichtlinie für … öffnen» steht lose unter der Tabelle.

### Vorschläge

| Priorität | Vorschlag |
|---|---|
| 1 | Reiter in Alltagssprache benennen. |
| 2 | «Neues Konto» als eigene Ansicht oder oberhalb der Tabelle. |
| 3 | Beim Anlegen nur «Konto anlegen» und «Abbrechen»; danach Hinweis zur Aktivierung. |
| 4 | Zeilenknöpfe mit Text: «Bearbeiten», «Deaktivieren», «Passwort». |

## Bildschirmfotos (`.wp/shots/`, nicht eingecheckt)

- Handy, Staging: `m00-start`, `m01-neu`, `m02-laeuft`, `m03-pause`, `m04-fortgesetzt`, `m05-nach-beenden`, `m06-notiz-wahl`, `m07-notiz-laeuft`, `m08-notiz-gespeichert`, `m09-offene-mit-pausierter`, `m10-weiter-aufnehmen`, `m11-beendet`
- OpenCloud, Staging: `o01-notiz`, `o01b-bearbeiten`, `o02-dokument`, `o02-ausgabe`, `o03-dialog`
- OpenCloud, lokaler Testserver: `o04-dokument-knopf`, `o05-ziel-wahl`, `o06-nur-lesen`, `o07-ordner-gewaehlt`, `o08-format-word`, `o09-quittung`
- Verwaltung: `a01-benutzer` (Staging, nicht freigegeben); lokaler Testserver: `a02-benutzerliste`, `a03-reiter-1` bis `-3`, `a04-konto-anlegen`, `a05-formular-oben`, `a06-formular-unten`, `a07-nach-uebernehmen`

## Auf Staging erzeugte synthetische Daten (nicht gelöscht)

- Drei Berichte von `qa-visual` an «Staging Schreibdienst» (einer davon durch einen unbeabsichtigten zweiten Skriptlauf).
- Eine private Notiz von `qa-visual` mit einem von Hand ausgefüllten Dokument.
- Das Diktat vom 27.11.2026 21:34 wurde beim Öffnen kurzzeitig zur Bearbeitung übernommen (Anzeige «bis 10:21 Uhr»), ohne Textänderung.
