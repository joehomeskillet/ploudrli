<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/lockup-compact-dark.svg">
    <img src="docs/assets/brand/lockup-compact-light.svg" alt="Ploudrli" width="400">
  </picture>
</h1>

**SWISS VOICE INTELLIGENCE**

**Du redsch. Mir merke.**

Ploudrli ist eine selbst gehostete Webanwendung für Klinikdiktate.

**Deutsch** · [English](README.en.md)

**Ploudrli 1.0.0-preview (Stand 29. Dezember 2026).** Dies ist der aktuelle Entwicklungsstand von Ploudrli. Sie baut auf [Speakr](https://github.com/murtaza-nasir/speakr) v0.11.1 (Originalprojekt) auf und enthält ausschliesslich den Klinikablauf.

Ploudrli wird als webbasierte Ablösung für dns.comfort entwickelt, mit Fokus auf den Arbeitsablauf von dns.comfort.pro ([Hersteller](https://www.sonic-labs.net/produkte/dns-comfort-pro)). Es ist kein Produkt dieses Herstellers. Diktierende nehmen im Browser auf, die Spracherkennung läuft auf eigener Infrastruktur, und der Schreibdienst hört ab und korrigiert. Auch Prüfung, Dokumentbearbeitung und Freigabe erfolgen ausschliesslich im Webclient, ohne nativen Diktatclient.

Das Projekt richtet sich an Kliniken und Entwicklungsteams, die einen Diktat- und Schreibdienstablauf im Browser erproben oder weiterentwickeln wollen, ohne Audio an Cloud-Spracherkennung zu senden. Die Oberfläche ist deutschsprachig (Schweizer Schreibweise).

**Benutzerhandbuch:** [Deutsch](https://joehomeskillet.github.io/ploudrli/de/) · [English](https://joehomeskillet.github.io/ploudrli/) · [Release-Notiz 29.12.2026](https://joehomeskillet.github.io/ploudrli/de/release-notes/2026-12-29/)

**Windows-Dateiimport (x64) · unsignierte Testversion:** [EXE herunterladen](https://github.com/joehomeskillet/ploudrli/releases/download/windows-import-v0.11.1-preview.1/Speakr-Import-win-x64-preview.exe) · [SHA-256 prüfen und Serveradresse einrichten](https://joehomeskillet.github.io/ploudrli/de/admin-guide/devices/#windows-importagent)

<details>
<summary>Windows-Importagent einrichten</summary>

| HTTPS-Adresse der Klinik eingeben | Adresse nach erneutem Öffnen |
| --- | --- |
| ![Serveradresse im Windows-Importagenten](docs/images/clinic/windows-import-server.png) | ![Nach dem Neustart wieder angezeigte Serveradresse](docs/images/clinic/windows-import-gespeichert.png) |

</details>

> [!IMPORTANT]
> **Entwicklungsstand.** Ploudrli ist nicht für den Produktivbetrieb freigegeben. Die Entwicklungsvorgaben des Projekts erlauben nur synthetische Daten; verwenden Sie keine echten Patientendaten. Was belegt ist und was fehlt, steht unter [Stand der Ablösung](#stand-der-ablösung).

<table>
  <tr>
    <td width="64%" valign="top"><img src="docs/images/clinic/readme/neu-desktop.png" alt="Seite «Neue Aufnahme» am Computer mit den vier Aufnahmearten und der Wahl Ja oder Nein für die automatische Textumwandlung" width="100%"></td>
    <td width="36%" valign="top"><img src="docs/images/clinic/readme/phone-neu.png" alt="Aufnahmegerät von Ploudrli auf einem Smartphone" width="100%"></td>
  </tr>
  <tr>
    <td>Neue Aufnahme am Computer: Aufnahmeart wählen, automatische Textumwandlung Ja oder Nein. Alle gezeigten Daten sind synthetisch.</td>
    <td>Aufnehmen auf dem Smartphone. Alle gezeigten Daten sind synthetisch.</td>
  </tr>
</table>

[Aufnahmearten](#aufnahmearten) · [Oberfläche](#oberfläche) · [Funktionen](#funktionen) · [Stand der Ablösung](#stand-der-ablösung) · [Nachweise und Register](#nachweise-und-register) · [Erste Schritte](#erste-schritte) · [Mitwirken](#mitwirken) · [Herkunft und Lizenz](#herkunft-und-lizenz)

## Aufnahmearten

Unter «Neue Aufnahme» fragt Ploudrli zuerst: «Was möchten Sie aufnehmen?»

| Aufnahmeart | Wofür | Was mit der Aufnahme geschieht |
| --- | --- | --- |
| Bericht | Sie diktieren allein. | Geht ans Sekretariat (Schreibdienst). |
| Sitzung | Mehrere Personen. Informieren Sie alle Beteiligten vor der Aufnahme. | Nur für Sie, wird nicht gesendet. |
| Patientengespräch | Informieren Sie die Patientin oder den Patienten vor der Aufnahme und holen Sie die Einwilligung ein. | Nur für Sie, wird nicht gesendet. |
| Persönliche Notizen | Für Ihre eigenen Gedanken. Bitte keine Patientendaten. | Nur für Sie, wird nicht gesendet. |

- **Automatische Textumwandlung.** Bei jeder Aufnahmeart ist «Automatisch in Text umwandeln?» standardmässig auf «Ja» gesetzt. Vor dem Start lässt sich «Nein» wählen. Die Spracherkennung läuft nur auf dem Server der Klinik; Ladeanzeige und Hinweistext zeigen die laufende Hintergrundverarbeitung an.
- **Am Computer.** Nach dem Speichern öffnet sich das Transkript. Ein Bericht öffnet sich im Schreibplatz mit «Ans Sekretariat senden». Private Aufnahmen (Sitzung, Patientengespräch, Persönliche Notizen) öffnen sich nur lesend mit «Text herunterladen» sowie der Dokumentkarte.
- **Auf dem Smartphone.** Smartphones nehmen nur auf; die übrigen Seiten zeigen den Hinweis «Diese Seite ist nur am Computer verfügbar.» Nach dem Speichern erscheint ein grosses Häkchen mit «Aufnahme gespeichert», und das Aufnahmegerät ist für die nächste Aufnahme bereit. Ein Bericht geht automatisch an das Standard-Sekretariat der diktierenden Person. Ist kein Standard-Sekretariat hinterlegt, bleibt der Bericht ein Entwurf, und nichts wird gesendet.
- **In den Listen** ist die Aufnahmeart bei jeder Aufnahme angezeigt.

<img src="docs/images/clinic/readme/phone-saved.png" alt="Smartphone nach dem Speichern: grosses Häkchen mit «Aufnahme gespeichert» und «Weitere Aufnahme vorbereiten»" width="300">

*Nach dem Speichern auf dem Smartphone. Alle gezeigten Daten sind synthetisch.*

## Oberfläche

- Weisse Kopfzeile mit dem Ploudrli-Logo, Schaltfläche «Neue Aufnahme» und Profilmenü.
- Die Listen «Aufnahmen» (eigene Aufnahmen) und «Arbeitsliste» (Schreibdienst; Klick öffnet zuerst lesend, Übernahme per «Übernehmen und bearbeiten»).
- Der Schreibplatz mit Wiedergabe, Korrektureditor (Vollbild möglich), Dokumentkarte mit Vollbild-Markdown-Editor und Vorschau.
- Die vereinheitlichte Administration in sechs Gruppen (22 Bereiche): Personen & Zugriff, Diktat & Workflow, Sprache & Vorlagen, System & Verarbeitung, Integrationen (inkl. Diktiergeräte), Protokolle & Auswertungen, mit Direktsuche («Seite suchen»).
- Im Profilmenü stehen «Einstellungen», «Verbindungsstatus / Entwürfe», «Konto», «Ressourcen», «Administration» (bzw. «Team verwalten») sowie unter «Diktat und Ausgabe» die Einträge «Live-Diktat», «Archiv» und «Dateien und Geräteimport».

<img src="docs/images/clinic/readme/aufnahmen.png" alt="Liste «Aufnahmen» mit Symbolen für die Aufnahmeart" width="100%">

*Liste «Aufnahmen» mit Symbol der Aufnahmeart. Alle gezeigten Daten sind synthetisch.*

## Funktionen

Ploudrli enthält nur den Klinikablauf; es gibt keinen zweiten Betriebsmodus (`CLINIC_MODE` wird nicht mehr gelesen). Nicht enthalten sind: Freigabelinks, Ordner, offene Gruppen, Tags, Transkriptvorlagen im Konto, mobile Begleit-Apps, Aufnahmechat, Inquire-Assistent, Kalenderereignisse, Inkognito-Modus, Selbstregistrierung, Passwortrücksetzung per E-Mail, Cloud-Spracherkennungsanbieter, E-Mail jeder Art (kein SMTP, keine Benachrichtigungsmails, kein EML-Download; Benachrichtigungen erscheinen nur in der Anwendung), Windows-Einmalanmeldung (kein IWA, Negotiate oder Kerberos), PDF- oder Bildanhänge, Dokumentimport und Citrix/RDP/ICA. Die Anmeldung ist die normale Web-Anmeldung mit lokalen Konten (plus Einmalcode-Aktivierung auf `/login`).

### Aufnahme im Browser, Mehrfachimport und Live-Diktat

- Unter «Neue Aufnahme» im Browser aufnehmen oder am Computer eine einzelne Audiodatei sowie über **Dateien auswählen** («Mehrere Audiodateien») bis zu 50 Audiodateien (`.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus`, `.flac`, `.dss`, `.ds2`, `.amr`) in einem Stapel hochladen. Dokumente und Bilder werden abgewiesen.
- DSS- und DS2-Diktatdateien werden nur mit passender Dateikennung angenommen. Das Original bleibt unverändert; für die Erkennung dekodiert ein fest gepinnter [dss-codec](https://github.com/hirparak/dss-codec) die Datei.
- **Live-Diktat** (`/#/live`): Überträgt Mikrofon-Audio über WebSocket (`clinic-live-v1`) an den lokalen Live-ASR-Adapter und liefert den Text **Satz für Satz und verzögert** (typischerweise 15 bis 30 Sekunden pro Satz, mit Spinner und Wartehinweis). Ein schwebendes Steuerfenster steht auf unterstützten Desktop-Browsern bereit.

### Lokale Spracherkennung

- Erwartet wird ein OpenAI-kompatibler Spracherkennungsdienst, zum Beispiel Speaches. Er ist nicht Teil dieses Repositorys.
- Verwenden Sie ausschliesslich lokale oder private Erkennungsdienste. Beim OpenAI-kompatiblen Anschluss prüft Ploudrli die konfigurierte Adresse. Für andere Anschlüsse muss der Betrieb die erlaubten Netzwerkziele begrenzen.
- Aufgenommene Dateien werden im Hintergrund über die bestehende Verarbeitungswarteschlange transkribiert; Lade-Spinner und Statusmarken zeigen den Fortschritt an. Ist `TRANSCRIPTION_WORD_TIMESTAMPS=1` gesetzt und liefert der Dienst Wortzeiten, markiert der Schreibplatz beim Abspielen das gesprochene Wort. Je nach Wartezeit-Regel kann während längerer Wartezeiten **Manuell schreiben** eingeblendet werden.
- Optional: [`deployment/gpu-asr-service`](deployment/gpu-asr-service) ist ein OpenAI-kompatibler Whisper-Dienst auf OpenVINO für Intel-Arc-GPUs. Er ist nicht die Standardeinstellung.

### Arbeitsliste und Zuweisung

<img src="docs/images/clinic/readme/arbeitsliste.png" alt="Arbeitsliste des Schreibdiensts mit synthetischen Testdiktaten" width="100%">

*Arbeitsliste des Schreibdiensts. Alle gezeigten Daten sind synthetisch.*

- Die «Arbeitsliste» ordnet Diktate nach Schreibkräfte-Pool und Autor. Ein Klick auf eine Zeile öffnet zuerst lesend; erst **Übernehmen und bearbeiten** bzw. **Diktat übernehmen und schreiben** reserviert die Bearbeitung.
- Sie zeigt Zähler für «Offen», «In Bearbeitung» und «Abgeschlossen» und bietet Filter, Sortierung und Tastaturnavigation. Prioritäten reichen von «Bei Gelegenheit» bis «Dringend».
- Ein Diktat lässt sich namentlich zuweisen (Kandidatenliste vom Server). Bearbeiten setzt eine exklusive, zeitlich begrenzte Übernahme voraus; die Bearbeitung lässt sich an den Schreibdienst zurückgeben.
- Autorenpools und Schreibkräfte-Pools sind getrennt.

### Schreibplatz und Dokumenteditor: Abhören, Korrigieren, Markdown im Vollbild

- Wiedergabe mit 0,5- bis 2-facher Geschwindigkeit, Lautstärkeausgleich nur für die Wiedergabe (das Original bleibt unverändert) und Wortmarkierung mit Mitverfolgen.
- Fusspedale im Tastaturmodus: Die Funktions- oder Medientasten, die ein Pedal sendet, lassen sich Wiedergabeaktionen zuordnen (Abspielen/Pause, Abspielen bei gedrückter Taste, Zurück, Vor). WebHID wird nicht verwendet.
- Korrektureditor mit Rückgängig und Wiederholen, Suchen und Ersetzen, Schriftgrösse, **Vollbild** (`Strg/Cmd+Umschalt+F`), **Textbausteine**, Tastaturhilfe (`F1`) und **Wort merken**. Ohne Erkennungstext lässt sich manuell schreiben.
- **Dokument im Vollbild bearbeiten (Markdown-Editor):** Auf der Karte **Word-Dokument** öffnet **Dokument bearbeiten** einen Vollbild-Dialog mit Markdown-Werkzeugleiste (Überschriften, Fett, Kursiv, Durchgestrichen, Listen, Checklisten, Zitat, Trennlinie, Rückgängig/Wiederholen) und paralleler **Vorschau**.
- Nicht destruktive Audiobearbeitung (Einfügen, Überschreiben, Ausschneiden, Kürzen) mit mindestens 16 Rückgängig-Schritten.
- Textrevisionen werden nur angehängt, nie überschrieben; **Verlauf** zeigt alle Fassungen.

### Prüfen, Freigeben, Export und Archiv

- «Prüfen und Freigeben» zeigt die geprüfte Text-, Audio- und Kontextrevision. Eine Freigabe bindet genau diese Fassung.
- **Export:** Auf der Dokumentkarte stehen **Word (.docx)**, **OneNote (.mht)**, **Markdown (.md)** und **OpenCloud** bereit. Unter **Ausgabe** für freigegebene Diktate sind **Textdatei (TXT)**, **Word-Dokument (DOCX)**, **Rich-Text-Dokument (RTF)**, **OpenDocument-Text (ODT)** und **OneNote (.mht)** sowie **Zwischenablage** verfügbar; bei DOCX und ODT lassen sich gespeicherte Vorlagen und der Ausgabemodus (**Mit Formatierung** / **Nur Text**) wählen. Eine direkte KIS-Ausgabebox gibt es nicht.
- Das «Archiv» (`/#/archiv`) listet abgeschlossene Diktate.

### Rollen, Sichtbereiche und Administration

<img src="docs/images/clinic/readme/admin.png" alt="Administration mit den sechs Gruppen Personen & Zugriff, Diktat & Workflow, Sprache & Vorlagen, System & Verarbeitung, Integrationen und Protokolle & Auswertungen" width="100%">

*Administration. Alle gezeigten Daten sind synthetisch.*

- Der Zugriff wird zentral entschieden. Diktierende sehen, hören und bearbeiten standardmässig nur eigene Diktate.
- Jede weitere Aktion braucht eine ausdrückliche Berechtigung mit Geltungsbereich: eigene Diktate, bestimmte Diktierende, ein Autorenpool oder alle. Ausdrückliche Verweigerungen gehen immer vor.
- Berechtigungen ändern nur Administratoren; Identitätsadministratoren und alle anderen Konten können das nicht. Jede Änderung wird protokolliert. Routen ohne Eintrag in der Routenrichtlinie sind gesperrt.
- Die vereinheitlichte Administration zeigt 22 Bereiche in 6 Gruppen (inklusive **Diktatvorlagen** und **Diktiergeräte**), bestätigt Berechtigungen über die API und speichert jeden Abschnitt für sich.

### Optional

- **Windows-Dateiimport** ([EXE herunterladen](https://github.com/joehomeskillet/ploudrli/releases/download/windows-import-v0.11.1-preview.1/Speakr-Import-win-x64-preview.exe) · [`apps/windows-import`](apps/windows-import/README.md)): Ein .NET-10-Agent lädt Diktatdateien aus ausdrücklich freigegebenen Ordnern oder Wechseldatenträgern unverändert über HTTPS mit Client-Zertifikat (mTLS) hoch. Der zugehörige Gerätedienst (`Ploudrli.DeviceService`) läuft bislang im Simulator. Ein Autorenhinweis aus dem DS2-Dateikopf gewährt keine Rechte.
- **Geräteverwaltung** (`/admin#/diktiergeraete`): Liste gemeldeter Diktiergeräte, Bezeichnung ändern, Zuordnung zu Personen nach Namen (ohne Diktatrechte zu erteilen), Speichern einer Vorgabe (Autorenliste, Energiesparen; keine PIN, Verschlüsselung immer aus) und Firmware-Vergleich. Das Speichern überträgt noch nichts direkt aus dem Browser.
- **KI-Zusammenfassung:** Öffnen Sie das Diktat und wählen Sie «KI-Zusammenfassung» (Dauer ca. 1 bis 3 Minuten). Mit Bearbeitungsrecht können Sie die aktuelle gespeicherte Textfassung lokal zusammenfassen lassen.
- **Modellwahl:** Site-Administratoren sehen und ändern unter «Modellwahl» (`/admin#/system/modelle`) die wirksamen lokalen Modellkennungen für CPU-Erkennung, GPU-Erkennung und Zusammenfassungen.

## Stand der Ablösung

Der [Projektauftrag](clinic-spec/CLAUDE.md) umfasst 101 Pflichtfunktionen. Das ursprüngliche Register ordnet 56 dem Webclient zu und nennt bei 32 eine zu prüfende Abhängigkeit. Bei 13 weiteren stehen Teilanforderungen im Konflikt mit der Webarchitektur. Alle bleiben im Umfang. Eine 1:1-Gleichwertigkeit mit dns.comfort wird nicht behauptet, solange Webgrenzen, Laborabnahmen und vollständige Referenzvergleiche offen sind.

### Belegt (mit synthetischen Abläufen)

- Aufnahmen, Mehrfach-Audio-Webimport (bis 50 Dateien) und Hintergrundtranskription mit Ladeanzeigen
- Live-Diktat über WebSocket mit Satz-für-Satz-Wartehinweis und schwebendem Steuerfenster
- lokale Spracherkennung mit Wortzeiten, Aufnahmenliste und Arbeitsliste (lesend zuerst)
- Abhören, Vollbild-Transkripteditor, Textbausteine und Vollbild-Markdown-Dokumenteditor mit Vorschau
- Zuweisung über Schreibkräfte-Pools, Prüfen, Freigeben und Archiv
- Export als TXT, RTF, DOCX und ODT (inkl. Vorlagenwahl), OneNote (.mht), Markdown und OpenCloud
- vereinheitlichte Administration (22 Bereiche in 6 Gruppen)

### Teilweise umgesetzt

- **Windows-Dateiimport & Geräteverwaltung:** Import mit simuliertem Laufwerk getestet; Gerätedienst arbeitet nur mit dem Simulator (`SYNTH-07`); Arbeitsplatzbindung im Web fehlt noch; Abnahme an physischen Geräten steht aus.

### Offene Labor- und Softwarelücken

- **Philips-Diktiergeräte:** Physische Abnahme an LFH9600, LFH9620 und SpeechMike sowie Philips-SDK-Zugang stehen aus (`WG-IMP-009`, `WG-IMP-010`).
- **KIS:** Rein lesender URL-Kontext (`?fall=`), bisher nur mit Simulator geprüft; nichts wird ins KIS geliefert oder zurückgeschrieben.
- **Microsoft Entra ID:** Adapter vorbereitet, aber deaktiviert (`enabled: false`), ohne reale Mandantenabnahme (Test-AD nutzt Keycloak/LDAPS).
- **Hardware & Mobilgeräte vor Ort:** Echte Fusspedal-Abnahme und Abnahme auf einem echten iPhone stehen aus.
- **Offene Software-/Webpfade:** Sprachgesteuerter Aufnahmestart (VOX) in realer Umgebung, verwaltete Offline-Browser-Wiederherstellung, End-to-End-Anbindung von lokalem TTS und akustischem Training, Einfügen in bereits geöffnete Word- oder Writer-Fenster (`WG-EXP-004`, `WG-EXP-005`), globale Tastenkürzel (`WG-OPS-003`), Tray-Prozess (`WG-OPS-004`) und Direktdiktat in fremde Windows-Anwendungen (`WG-LIVE-002`, `WG-LIVE-006`, `WG-LIVE-007`).

## Nachweise und Register

Die öffentlichen Projektregister beschreiben Anforderungen, ihre Zuordnung und die vorgesehenen Tests. Sie sind keine Testprotokolle und deutschsprachig. Ihre Statusfelder (`not_started`, `not_run`) stammen aus der Spezifikation vom 17.11.2026; sie sind kein aktueller Testnachweis. Den hier beschriebenen Stand fasst [Stand der Ablösung](#stand-der-ablösung) zusammen.

Ploudrli hat eigene [GitHub-CI-Prüfungen](.github/workflows/test.yml), darunter Python-Tests auf SQLite und PostgreSQL sowie Browserprüfungen. Die vorhandene [Forgejo-Konfiguration](.forgejo/workflows/test.yml) ist davon getrennt. Workflow-Dateien beschreiben Prüfungen, belegen aber keinen erfolgreichen Lauf.

- [Alle 101 Pflichtfunktionen](clinic-spec/docs/20_Alle_101_Pflichtfunktionen.md): Sollverhalten jeder Pflichtfunktion (PAR)
- [PAR-Paritätsmatrix](clinic-spec/planning/parity-matrix.csv) (auch als [JSON](clinic-spec/planning/parity-matrix.json)): Zuordnung jeder Pflichtfunktion zu Modulen, Wiederverwendung und Tests
- [Parität und Webgrenze](clinic-spec/docs/11_Paritaet_und_Webgrenze.md) und [offene Webgrenzen](clinic-spec/planning/web-parity-gaps.json): die 13 offenen Teilklauseln
- [Projektspezifikation](clinic-spec/CLAUDE.md): verbindlicher Entwicklungsauftrag
- [Benutzerhandbuch](https://joehomeskillet.github.io/ploudrli/de/) (auch auf [Englisch](https://joehomeskillet.github.io/ploudrli/)): Bedienung von Ploudrli

## Erste Schritte

Ausgangspunkt ist der Branch `main` mit der veröffentlichten Version. Für Ploudrli gibt es kein veröffentlichtes Image: Sie bauen es lokal aus diesem Quellcode. [`config/docker-compose.example.yml`](config/docker-compose.example.yml) baut das lokale Image `ploudrli:local` und startet es zusammen mit einer PostgreSQL-16-Datenbank.

### Voraussetzungen

- Git und Docker; der Image-Build ist für `linux/amd64` ausgelegt, weil der Prüfwert des DSS/DS2-Decoders nur für diese Architektur gilt
- PostgreSQL: Ploudrli läuft nur mit PostgreSQL und startet ohne `postgresql://`-Datenbankadresse nicht. Das Compose-Beispiel stellt die Datenbank bereit.
- ein OpenAI-kompatibler Spracherkennungsdienst unter einer lokalen oder privaten Adresse, zum Beispiel Speaches
- für die Tests ohne Docker: Python 3.11 und ffmpeg unter Linux sowie Node.js 18 oder ab 20 für die JavaScript-Tests

### Image bauen und starten

```bash
git clone -b main https://github.com/joehomeskillet/ploudrli.git
cd ploudrli
docker build --platform linux/amd64 -t ploudrli:local .
```

Das [`Dockerfile`](Dockerfile) installiert die Abhängigkeiten aus den Lock-Dateien mit Hash-Prüfung und baut den DSS/DS2-Decoder sowie das CSS. Mit `--build-arg LIGHTWEIGHT=1` entsteht ein Image ohne die Embedding-Abhängigkeiten.

Die [Installationsanleitung](https://joehomeskillet.github.io/ploudrli/de/getting-started/installation/) führt durch PostgreSQL-Datenbank, lokale Modellauswahl, Netzwerk, Start und das erste Administratorkonto. Legen Sie die Umgebungsdatei ausserhalb des Build-Verzeichnisses ab. Eine bestehende Speakr-Installation, auch eine mit SQLite, übernehmen Sie nach der Anleitung [Aktualisierung und Migration](https://joehomeskillet.github.io/ploudrli/de/admin-guide/migration-guide/). Weitere Optionen der Spracherkennung stehen in [`config/env.transcription.example`](config/env.transcription.example). Testen Sie die neue Installation mit einer kurzen synthetischen Aufnahme.

## Mitwirken

Beiträge sind willkommen. Die laufende Entwicklung findet auf dem Branch `dev` statt: Zweigen Sie von `dev` ab und eröffnen Sie Pull Requests auf `dev`.

### Entwicklungsumgebung und Tests

```bash
python3.11 -m venv venv
venv/bin/pip install --require-hashes --no-deps -r requirements.lock -r requirements-dev.lock
scripts/build_css.sh
venv/bin/python -m pytest tests/ -q -n 4 --dist loadfile -p no:cacheprovider --timeout=120
venv/bin/python -m pytest tests/clinic -q -p no:cacheprovider
venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec
npm ci
npm test
```

- `scripts/build_css.sh` lädt die gepinnte Tailwind-CLI, prüft ihren Hash und erzeugt `static/css/tailwind.css`.
- `scripts/clinic_pg_run.sh` führt `tests/clinic` gegen einen temporären PostgreSQL-Container aus (Docker erforderlich).
- Der Windows-Importagent wird unter Windows mit dem .NET-10-SDK getestet: `dotnet test apps/windows-import/Speakr.Clinic.ImportAgent.sln`.
- Behoben (NS-15): der parallele Wackeltest von `tests/test_audit_log_coverage.py::test_no_marker_reaches_a_row_or_a_fallback_line` kam vom Audit-Writer-Backoff mit `time.sleep` (ignorierte `flush`/`_wake`); behoben über `_wake.wait` (`8eaba5911`).

### Regeln

- Legen Sie neue Fachlogik unter `src/clinic/` und Tests unter `tests/clinic/` ab. Behalten Sie den bestehenden Stack bei (Flask, SQLAlchemy, Vue, Tailwind) und nutzen Sie für Hintergrundarbeit `ProcessingJob` und `JobQueue`.
- Schwächen Sie bestehende Tests nie ab, um einen Lauf grün zu machen.
- Spracherkennung bleibt lokal. Kein nativer Diktatclient, keine Browsererweiterung.
- Verwenden Sie in Tests, Fixtures, Screenshots und Issues ausschliesslich synthetische Daten.
- Markieren Sie offene Punkte in [`clinic-spec/planning/web-parity-gaps.json`](clinic-spec/planning/web-parity-gaps.json) nicht als erledigt.

### Lizenz von Beiträgen

Beiträge stehen unter der GNU AGPL v3, der Lizenz dieses Repositorys. Wer eine geänderte Fassung über ein Netzwerk für andere bereitstellt, muss deren Nutzenden den Quellcode dieser Fassung anbieten (Abschnitt 13 der [Lizenz](LICENSE)). Bestehende Urheber- und Lizenzhinweise bleiben erhalten.

Für Beiträge zu Ploudrli siehe [Beitragsleitfaden](CONTRIBUTING.md). Für Beiträge an das Originalprojekt gelten dessen [Beitragsbedingungen](https://github.com/murtaza-nasir/speakr/blob/48d3018fb7d80b77f897bedd86bcc89b5034d1f5/CONTRIBUTING.md) und [Contributor License Agreement](CLA.md).

## Herkunft und Lizenz

- Ploudrli ist aus [Speakr](https://github.com/murtaza-nasir/speakr) (Originalprojekt) hervorgegangen, Version v0.11.1, Commit `48d3018fb7d80b77f897bedd86bcc89b5034d1f5`. Aufnahme, Transkriptionsanbindung, Verarbeitungswarteschlange, Benutzerverwaltung und Oberfläche bauen auf der Arbeit des Speakr-Projekts auf. Einen Abgleich mit dem Originalprojekt gibt es nicht mehr; einzelne Speakr-Funktionen sind nicht enthalten (siehe [Funktionen](#funktionen)).
- Repository: [github.com/joehomeskillet/ploudrli](https://github.com/joehomeskillet/ploudrli), Branch `main` (veröffentlichte Version) und Branch `dev` (laufende Entwicklung).
- Lizenz: GNU Affero General Public License, Version 3 (AGPL-3.0), siehe [`LICENSE`](LICENSE).
- Das Originalprojekt beschreibt seine [separate kommerzielle Lizenzierung](https://github.com/murtaza-nasir/speakr/blob/48d3018fb7d80b77f897bedd86bcc89b5034d1f5/README.md). Anfragen zu dessen Angebot richten Sie an das Originalprojekt. Für die hier veröffentlichten Änderungen gilt die oben verlinkte AGPL v3.
- Das [Benutzerhandbuch](https://joehomeskillet.github.io/ploudrli/de/) dokumentiert Ploudrli. Die [Quellenübersicht](docs/de/sources.md) verlinkt die auf einen Commit fixierte Originaldokumentation. Das Docker-Hub-Image des Originalprojekts enthält dessen eigene Fassung.
- Die DSS/DS2-Dekodierung nutzt [dss-codec](https://github.com/hirparak/dss-codec), im Dockerfile auf einen festen Commit gepinnt.
- dns.comfort und dns.comfort.pro sind Produkte ihres Herstellers. Die Namen beschreiben hier nur das Funktionsziel.
