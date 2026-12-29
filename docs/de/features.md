# Funktionen im Klinikablauf

[English](../features.md)

| Aufgabe | Bedienweg | Woran Sie den Erfolg erkennen |
|---|---|---|
| Aufnehmen oder Audiodateien importieren | Unter **Neue Aufnahme** Aufnahmeart wählen (**Bericht**, **Sitzung**, **Patientengespräch**, **Persönliche Notizen**) und per Mikrofon aufnehmen oder einzelne/mehrere Audiodateien (bis zu 50 Dateien am Computer) hochladen. | Der Server bestätigt das gespeicherte Audio (**Aufnahme gespeichert**). Ein Bericht lässt sich am Computer separat ans Sekretariat senden; auf dem Telefon geht er automatisch ans Standard-Sekretariat. |
| Live diktieren | Im Profilmenü **Diktat und Ausgabe → Live-Diktat** wählen und nach jedem Satz kurz pausieren. | Spinner und Wartehinweise zeigen laufende Sätze (typischerweise 15–30 Sekunden pro Satz); bestätigte Sätze sind markiert. |
| Sprache lokal erkennen | Das konfigurierte lokale ASR-Profil arbeitet im Hintergrund; Ladeanzeigen zeigen den Fortschritt. | Einen bekannten Satz anhören und mit dem gespeicherten Text vergleichen. Wortgenaues Anspringen setzt Wortzeiten der Engine voraus. |
| Zuweisen und korrigieren | In der **Arbeitsliste** filtern, Eintrag zuerst lesend öffnen und mit **Übernehmen und bearbeiten** übernehmen. | Im Schreibplatz stehen Vollbildmodus (`Strg/Cmd+Umschalt+F`), **Textbausteine**, nicht destruktive Audiobearbeitung (≥ 16 Rückgängig-Schritte) und **Verlauf** bereit. |
| Dokumente im Vollbild bearbeiten | Auf der Karte **Word-Dokument** **Dokument bearbeiten** öffnen. | Ein Vollbild-Dialog bietet links den **Markdown-Editor** mit Werkzeugleiste und rechts die laufende **Vorschau**. |
| Prüfen, freigeben und exportieren | Unter **Prüfen und Freigeben** exakt geprüfte Versionen abnehmen und über **Ausgabe** exportieren. | Bereit stehen **TXT**, **RTF**, **DOCX** und **ODT** (mit Vorlagenwahl), **OneNote (.mht)**, **Markdown (.md)**, **OpenCloud** und die **Zwischenablage**. |

## Unterschiede zum Desktop-Diktat und offene Laborlücken

Ploudrli läuft vollständig im Webclient; einen nativen Desktop-Diktatclient gibt es nicht. Der optionale Windows-Importagent (`apps/windows-import`) überträgt zugelassene Diktatdateien an die Klinik. Die Verwaltung der **Diktiergeräte** (`/admin#/diktiergeraete`) ist im Webclient integriert, der Gerätedienst (`Ploudrli.DeviceService`) arbeitet bislang aber nur mit einem Simulator:

- **Philips-Geräte:** Physische Abnahme (LFH9600/LFH9620, SpeechMike) und SDK-Zugang sind noch offen (`WG-IMP-009`, `WG-IMP-010`).
- **KIS:** Rein lesender URL-Kontext (`?fall=`), bisher nur mit Simulator geprüft; nichts wird ins KIS zurückgeschrieben.
- **Entra:** Adapter vorbereitet und deaktiviert (`enabled: false`), ohne reale Mandantenabnahme.
- **Office-Fenster & globale Tasten:** Das direkte Einfügen in bereits geöffnete native Word-/Writer-Fenster sowie globale OS-Tastenkürzel ausserhalb des Browsers bleiben offen (`WG-EXP-004`, `WG-EXP-005`, `WG-OPS-003`).

Weitere Einzelheiten stehen im [Funktionsvergleich](roadmap.md) und in der [Bildergalerie](screenshots.md).

**Videodateien im gemeinsamen Importpfad.** Die übernommene Einstellung `VIDEO_PASSTHROUGH_ASR` ist standardmässig ausgeschaltet. Aktiviert überträgt der gemeinsame Videoimport den ursprünglichen Videocontainer an den gewählten ASR-Dienst. Reine Audio-APIs können ihn abweisen. Die Klinikauswahl für Diktate nimmt Audiodateien an.

## Verwaltung und entfernte Speakr-Funktionen

Die vereinheitlichte Administration umfasst **22 Bereiche in 6 Gruppen** ([Administrationshandbuch](admin-guide/index.md)). Öffentliche Freigabelinks, Ordner, offene Gruppen, Tags, mobile Begleit-Apps, Transkriptvorlagen, Aufnahmechat, E-Mail-Versand und Cloud-ASR sind in Ploudrli nicht enthalten. Für lokale Textmodelle siehe [Modellwahl](admin-guide/model-configuration.md), für Schnittstellen die [API-Referenz](user-guide/api-reference.md).

Originalreferenz zu Upstream-Speakr: [archivierte Upstream-Seite](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/features.md).
