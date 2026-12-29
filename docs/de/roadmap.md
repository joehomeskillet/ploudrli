# Desktop-Parität und Abnahme

[English](../roadmap.md)

Für die Bewertung einer Ablösung von DNS-Comfort gibt es ein [Klinik-Anforderungsregister](https://github.com/joehomeskillet/ploudrli/blob/main/clinic-spec/planning/parity-matrix.json) mit 101 verpflichtenden Verhaltensweisen. In seinen ursprünglichen Nachweisfeldern ist kein direkter Original-Ziel-Vergleich verzeichnet. Die Zahl der Anforderungen sagt nichts über die Zahl fertig abgenommener Funktionen aus.

## Was sich bereits erproben lässt

Mit synthetischem Material lässt sich ein Diktat aufnehmen, per Mehrfachimport hochladen oder im **Live-Diktat** Satz für Satz erfassen, lokal erkennen und an einen begrenzten Schreibkräfte-Pool geben. Hören Sie es ab, speichern Sie Textkorrekturen, bearbeiten Sie das zugehörige **Word-Dokument** im Vollbild-Markdown-Editor und prüfen Sie Zuweisung, Abnahme, Freigabe sowie den Export als **DOCX**, **ODT**, **OneNote (.mht)**, **RTF**, **TXT**, **Markdown** oder nach **OpenCloud**. Nach einem Audioschnitt lassen sich Text- und Audiokennung vergleichen und über die Schnittstelle hinweg abhören.

## Offene Softwarepfade und Laborlücken

| Bereich | Aktueller Stand und offene Lücke | Prüfaufgabe |
|---|---|---|
| Live-Diktat | Mikrofon-Stream (`clinic-live-v1`), Satz-für-Satz-Erkennung mit Wartehinweis (~15–30 s) und schwebendes Fenster existieren. Direktes Diktieren in fremde Windows-Programme und SpeechLock an fremde Fenster bleiben offen (`WG-LIVE-002`, `WG-LIVE-006`, `WG-LIVE-007`). | Zwei Sätze sprechen, laufende Warteanzeige prüfen, Verbindung unterbrechen und nach Wiederverbindung gespeicherte Phrasen vergleichen. |
| Sprachgesteuerte Aufnahme (VOX) | Ein Schwellwertdetektor liegt vor; die Abnahme in realer Umgebung steht aus. | Stille, eine leise Anlautsilbe und Sprache aufnehmen und beide Grenzen im gespeicherten Audio anhören. |
| Offline-Wiederherstellung | Verwaltete Offlinespeicherung im Browser ist standardmässig deaktiviert (`available: false`). `.sdict`-Dateien lassen sich über **Diktatdateien** sichern und laden; die vollständige Offline-Browser-Wiederherstellung bleibt offen. | Verwalteten Testbrowser schliessen, neu öffnen, entsperren und gespeicherte Entwürfe prüfen. |
| Sprachressourcen | **Textbausteine** sind unter **Befehle und Vorlagen** sowie im Schreibplatz nutzbar. Für lokales Vorlesen, wirksame Unterdrückung negativer Wörter und produktives Training aus Korrekturen fehlt der vollständige End-to-End-Nachweis an einer Engine. | Selektierte Passage vorlesen lassen oder identisches Audio mit und ohne Unterdrückung vergleichen. |
| Dokumentausgabe in geöffnete Programme | **TXT**, **RTF**, **DOCX**, **ODT** (inkl. gespeicherter Vorlagen) und **OneNote (.mht)** stehen in **Ausgabe** bereit. Das direkte Einfügen in bereits geöffnete native Word- oder Writer-Fenster bleibt offen (`WG-EXP-004`, `WG-EXP-005`). | Versionierte Vorlage auswählen, erzeugte Datei öffnen und Text, Marken sowie Formatierung prüfen. |

## Abhängigkeiten ausserhalb der Anwendung

Das [Register der Web-Paritätslücken](https://github.com/joehomeskillet/ploudrli/blob/main/clinic-spec/planning/web-parity-gaps.json) führt 13 Konflikte, darunter globale Tastenkürzel, Eingabe in Fremdanwendungen, Desktop-Office-Automation sowie Rekorderkonfiguration und Gerätesoftware. Folgende Abnahmen in realer Umgebung stehen weiterhin aus:

- **Philips-Diktiergeräte:** Physische Erkennung, Dateiimport und Geräteverwaltung an LFH9600, LFH9620 und SpeechMike; SDK-Zugang bei Philips offen (`WG-IMP-009`, `WG-IMP-010`). Der Gerätedienst nutzt bisher nur den Simulator.
- **KIS:** Rein lesender URL-Kontext (`?fall=`), bisher nur mit einem Simulator geprüft; keine Rückschreibung ans KIS.
- **Entra:** Adapter vorbereitet, aber deaktiviert (`enabled: false`), ohne reale Mandantenabnahme (Test-AD nutzt Keycloak/LDAPS).
- **Fusspedal und iPhone:** Reale Hardwareabnahme vor Ort offen.

Bewerten Sie Erkennungsfehler an einem freigegebenen repräsentativen Korpus; Negationen, Zahlen und Medikamentennamen gehören in die fachliche Prüfung.

Originalreferenz zu Upstream-Speakr: [archivierte Upstream-Seite](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/roadmap.md).
