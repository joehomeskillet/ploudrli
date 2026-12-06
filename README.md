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

**Ploudrli 1.0.0-preview (Stand 30. November 2026).** Dies ist die erste eigene Ploudrli-Version. Sie baut auf [Speakr](https://github.com/murtaza-nasir/speakr) v0.11.1 (Originalprojekt) auf und enthält nur noch den Klinikablauf.

Ploudrli wird als webbasierte Ablösung für dns.comfort entwickelt, mit Fokus auf den Arbeitsablauf von dns.comfort.pro ([Hersteller](https://www.sonic-labs.net/produkte/dns-comfort-pro)). Es ist kein Produkt dieses Herstellers. Diktierende nehmen im Browser auf, die Spracherkennung läuft auf eigener Infrastruktur, und der Schreibdienst hört ab und korrigiert. Auch Prüfung und Freigabe erfolgen ausschliesslich im Webclient, ohne nativen Diktatclient.

Das Projekt richtet sich an Kliniken und Entwicklungsteams, die einen Diktat- und Schreibdienstablauf im Browser erproben oder weiterentwickeln wollen, ohne Audio an Cloud-Spracherkennung zu senden. Die Oberfläche ist deutschsprachig (Schweizer Schreibweise).

**Benutzerhandbuch:** [Deutsch](https://joehomeskillet.github.io/ploudrli/de/) · [English](https://joehomeskillet.github.io/ploudrli/)

**Windows-Dateiimport (x64) · unsignierte Testversion:** [EXE herunterladen](https://github.com/joehomeskillet/ploudrli/releases/download/windows-import-v0.11.1-preview.1/Speakr-Import-win-x64-preview.exe) · [SHA-256 prüfen und Serveradresse einrichten](https://joehomeskillet.github.io/ploudrli/de/user-guide/companion-apps/#windows-importagent)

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

- **Automatische Textumwandlung.** Bei jeder Aufnahmeart ist «Automatisch in Text umwandeln?» standardmässig auf «Ja» gesetzt. Vor dem Start lässt sich «Nein» wählen. Die Spracherkennung läuft nur auf dem Server der Klinik.
- **Am Computer.** Nach dem Speichern öffnet sich das Transkript. Ein Bericht öffnet sich im Schreibplatz mit «Ans Sekretariat senden». Private Aufnahmen (Sitzung, Patientengespräch, Persönliche Notizen) öffnen sich nur lesend mit «Text herunterladen».
- **Auf dem Smartphone.** Smartphones nehmen nur auf; die übrigen Seiten zeigen den Hinweis «Diese Seite ist nur am Computer verfügbar.» Nach dem Speichern erscheint ein grosses Häkchen mit «Aufnahme gespeichert», und das Aufnahmegerät ist für die nächste Aufnahme bereit. Ein Bericht geht automatisch an das Standard-Sekretariat der diktierenden Person. Ist kein Standard-Sekretariat hinterlegt, bleibt der Bericht ein Entwurf, und nichts wird gesendet.
- **In den Listen** ist die Aufnahmeart bei jeder Aufnahme angezeigt.

<img src="docs/images/clinic/readme/phone-saved.png" alt="Smartphone nach dem Speichern: grosses Häkchen mit «Aufnahme gespeichert» und «Weitere Aufnahme starten»" width="300">

*Nach dem Speichern auf dem Smartphone. Alle gezeigten Daten sind synthetisch.*

## Oberfläche

- Weisse Kopfzeile mit dem Ploudrli-Logo.
- Die Listen «Aufnahmen» (eigene Aufnahmen) und «Arbeitsliste» (Schreibdienst).
- Der Schreibplatz mit Wiedergabe und Korrektureditor.
- Die Administration in vier Gruppen: Personen, Diktate, Betrieb, Auswertungen.
- Im Profilmenü ist «Administration» der einzige Verwaltungseintrag.

<img src="docs/images/clinic/readme/aufnahmen.png" alt="Liste «Aufnahmen» mit Symbolen für die Aufnahmeart" width="100%">

*Liste «Aufnahmen» mit Symbol der Aufnahmeart. Alle gezeigten Daten sind synthetisch.*

## Funktionen

Ploudrli enthält nur den Klinikablauf; es gibt keinen zweiten Betriebsmodus. Nicht enthalten sind: Freigabelinks, Kalenderereignisse, Inkognito-Modus, Selbstregistrierung, Passwortrücksetzung per E-Mail, Cloud-Spracherkennungsanbieter, E-Mail jeder Art (kein SMTP, keine Benachrichtigungsmails, kein EML-Download; Benachrichtigungen erscheinen nur in der Anwendung), Windows-Einmalanmeldung (kein IWA, Negotiate oder Kerberos), PDF- oder Bildanhänge, Dokumentimport und Citrix/RDP/ICA. Die Anmeldung ist die normale Web-Anmeldung mit lokalen Konten.

### Aufnahme im Browser

- Unter «Neue Aufnahme» im Browser aufnehmen oder am Computer eine Audiodatei hochladen. Die Aufnahmearten beschreibt der Abschnitt [Aufnahmearten](#aufnahmearten).
- DSS- und DS2-Diktatdateien werden nur mit passender Dateikennung angenommen. Das Original bleibt unverändert; für die Erkennung dekodiert ein fest gepinnter [dss-codec](https://github.com/hirparak/dss-codec) die Datei.

### Lokale Spracherkennung

- Erwartet wird ein OpenAI-kompatibler Spracherkennungsdienst, zum Beispiel Speaches. Er ist nicht Teil dieses Repositorys.
- Verwenden Sie ausschliesslich lokale oder private Erkennungsdienste. Beim OpenAI-kompatiblen Anschluss prüft Ploudrli die konfigurierte Adresse. Für andere Anschlüsse muss der Betrieb die erlaubten Netzwerkziele begrenzen.
- Aufgenommene Dateien werden im Hintergrund über die bestehende Verarbeitungswarteschlange transkribiert. Ist `TRANSCRIPTION_WORD_TIMESTAMPS=1` gesetzt und liefert der Dienst Wortzeiten, markiert der Schreibplatz beim Abspielen das gesprochene Wort.
- Optional: [`deployment/gpu-asr-service`](deployment/gpu-asr-service) ist ein OpenAI-kompatibler Whisper-Dienst auf OpenVINO für Intel-Arc-GPUs. Er ist nicht die Standardeinstellung.

### Arbeitsliste und Zuweisung

<img src="docs/images/clinic/readme/arbeitsliste.png" alt="Arbeitsliste des Schreibdiensts mit synthetischen Testdiktaten" width="100%">

*Arbeitsliste des Schreibdiensts. Alle gezeigten Daten sind synthetisch.*

- Die «Arbeitsliste» ordnet Diktate nach Schreibkräfte-Pool und Autor. Sie zeigt Zähler für «Offen», «In Bearbeitung» und «Abgeschlossen» und bietet Filter, Sortierung und Tastaturnavigation. Prioritäten reichen von «Bei Gelegenheit» bis «Dringend».
- Ein Diktat lässt sich namentlich zuweisen. Die Zuweisungsauswahl erscheint nur, wenn der Server eine Kandidatenliste liefert.
- Bearbeiten setzt eine exklusive, zeitlich begrenzte Übernahme voraus. Speichern aus einem veralteten Bearbeitungsstand wird abgewiesen. Die Bearbeitung lässt sich an den Schreibdienst zurückgeben.
- Autorenpools und Schreibkräfte-Pools sind getrennt.

### Schreibplatz: Abhören, Korrigieren, Versionen


- Wiedergabe mit 0,5- bis 2-facher Geschwindigkeit, Lautstärkeausgleich nur für die Wiedergabe (das Original bleibt unverändert) und Wortmarkierung mit Mitverfolgen.
- Fusspedale im Tastaturmodus: Die Funktions- oder Medientasten, die ein Pedal sendet, lassen sich Wiedergabeaktionen zuordnen (Abspielen/Pause, Abspielen bei gedrückter Taste, Zurück, Vor). WebHID wird nicht verwendet.
- Korrektureditor mit Rückgängig und Wiederholen, Suchen und Ersetzen, Schriftgrösse, Vollbild und Tastaturhilfe. Ohne Erkennungstext lässt sich manuell schreiben.
- Speichern setzt die aktuelle Übernahme voraus; die Verknüpfungen zwischen Text und Audio bleiben erhalten.
- Nicht destruktive Audiobearbeitung (Einfügen, Überschreiben, Ausschneiden, Kürzen) mit mindestens 16 Rückgängig-Schritten.
- Textrevisionen werden nur angehängt, nie überschrieben. Ein späteres Erkennungsergebnis wird als Nebenrevision gespeichert und ersetzt keine menschliche Korrektur. «Verlauf» zeigt die Reihenfolge der Änderungen.

### Prüfen, Freigeben, Archiv

- «Prüfen und Freigeben» zeigt die geprüfte Text-, Audio- und Kontextrevision. Eine Freigabe bindet genau diese Fassung. Ändert sich danach etwas, ist die Fassung erneut abzunehmen.
- Freigeben erfordert eine eigene Berechtigung. Freigeben, Fertigstellen und Archivieren sind getrennte Schritte.
- Das «Archiv» listet abgeschlossene Diktate.
- Zum Stand der Dokumentausgabe siehe [Stand der Ablösung](#stand-der-ablösung).

### Rollen, Sichtbereiche und Administration

<img src="docs/images/clinic/readme/admin.png" alt="Administration mit den vier Gruppen Personen, Diktate, Betrieb und Auswertungen" width="100%">

*Administration mit den Gruppen Personen, Diktate, Betrieb und Auswertungen. Alle gezeigten Daten sind synthetisch.*

- Der Zugriff wird zentral entschieden. Diktierende sehen, hören und bearbeiten standardmässig nur eigene Diktate.
- Jede weitere Aktion braucht eine ausdrückliche Berechtigung mit Geltungsbereich: eigene Diktate, bestimmte Diktierende, ein Autorenpool oder alle. Ausdrückliche Verweigerungen gehen immer vor.
- Berechtigungen ändern nur Administratoren; Identitätsadministratoren und alle anderen Konten können das nicht. Jede Änderung wird protokolliert. Routen ohne Eintrag in der Routenrichtlinie sind gesperrt.
- Verwaltungsseiten erscheinen nur, wenn die API die Berechtigung bestätigt.

### Optional

- **Windows-Dateiimport** ([EXE herunterladen](https://github.com/joehomeskillet/ploudrli/releases/download/windows-import-v0.11.1-preview.1/Speakr-Import-win-x64-preview.exe) · [`apps/windows-import`](apps/windows-import/README.md)): Ein .NET-10-Agent lädt Diktatdateien aus ausdrücklich freigegebenen Ordnern oder Wechseldatenträgern unverändert über HTTPS mit Client-Zertifikat (mTLS) hoch. Er nimmt nicht auf, spielt nicht ab, bearbeitet keinen Text und programmiert keine Geräte. Ein Autorenhinweis aus dem DS2-Dateikopf gewährt keine Rechte.
- **KI-Zusammenfassung:** Öffnen Sie das Diktat und wählen Sie «KI-Zusammenfassung». Mit Bearbeitungsrecht können Sie die aktuelle gespeicherte Textfassung zusammenfassen lassen. Bei aktivierter Automatik startet dies einmal nach der ersten erfolgreichen Erkennung eines neuen Diktats. Der Auftrag prüft Fachrecht, Textrevision und lokales Textmodell. Eine spätere Korrektur lässt sich auf Wunsch neu zusammenfassen.
- **Modellwahl:** Site-Administratoren sehen und ändern unter «Modellwahl» die wirksamen lokalen Modellkennungen für CPU-Erkennung, GPU-Erkennung und Zusammenfassungen. Neue Aufträge verwenden die gespeicherten Werte. Die Wahl des Zusammenfassungsmodells ändert weder den Titel- noch den Chatstandard.

## Stand der Ablösung

Der [Projektauftrag](clinic-spec/CLAUDE.md) umfasst 101 Pflichtfunktionen. Das ursprüngliche Register ordnet 56 dem Webclient zu und nennt bei 32 eine zu prüfende Abhängigkeit. Bei 13 weiteren stehen Teilanforderungen im Konflikt mit der Webarchitektur. Alle bleiben im Umfang. Im Originalregister ist bisher für keine der 101 Funktionen ein direkter Vergleich mit dns.comfort protokolliert. Die folgenden Ergebnisse stammen aus Tests von Ploudrli mit synthetischen Diktaten.

Hinzu kommen weitere Klinik-, Identitäts- und Grenzanforderungen. Keine Pflichtfunktion ist gestrichen; die 13 widersprüchlichen Teilklauseln bleiben offen. Eine 1:1-Gleichwertigkeit mit dns.comfort wird nicht behauptet, solange Webgrenzen und vollständige Referenzvergleiche offen sind. Die zugehörigen Register sind unter [Nachweise und Register](#nachweise-und-register) verlinkt.

### Belegt

Im Testbetrieb mit synthetischen Benutzerabläufen:

- Aufnahmen und Uploads im Webclient sowie Transkription aufgenommener Dateien im Hintergrund
- lokale Spracherkennung, geprüft an einzelnen synthetischen Aufnahmen mit Wortzeiten
- Aufnahmenliste und Arbeitsliste
- Abhören und Schreiben im Schreibplatz
- Zuweisung über Schreibkräfte-Pools und Rückgabe an den Schreibdienst
- Prüfen und Freigeben
- Archiv

### Teilweise umgesetzt

- **Windows-Dateiimport:** mit einem simulierten Laufwerk getestet; der DS2-Autor wird aus der Originaldatei gelesen. Die Abnahme mit physischen Geräten fehlt.
- **Dokumentausgabe im Prüf- und Freigabeweg:** Der Export liefert derzeit Status, Dateiname und Hash. Das Herunterladen der fertigen Datei fehlt noch.
- **Vorlagen:** Die Verwaltung zeigt gespeicherte DOCX- und ODT-Vorlagen mit Version und Einfügemarke. Im Schreibplatz lässt sich eine Vorlagenversion auswählen. Das Einfügen des Vorlagentextes und die Ausgabe in eine gewählte Vorlage bleiben offen.

### Offen

Fehlende Softwarefunktionen:

- fortlaufendes Live-Diktat über das Browsermikrofon mit laufenden Zwischenergebnissen (noch nicht durchgehend angebunden)
- sprachgesteuerter Aufnahmestart (VOX) im Browser
- erneutes Laden eines exportierten Pakets aus Audio und Text als bearbeitbare Sitzung
- Offline-Wiederherstellung im normalen Webclient
- Vorlesen per synthetischer Sprachausgabe (TTS)
- Schreiben des Geräteautors aus dem Web auf Philips-Geräte (offene Webgrenze, nicht umgesetzt)

Abnahme in realer Umgebung:

- Erkennung und Dateiimport an physischen Philips-Geräten LFH9600 und LFH9620
- echtes Fusspedal
- Partner-KIS (Krankenhausinformationssystem); die Anbindung ist rein lesend (das KIS öffnet Ploudrli mit einer Fall-ID als URL-Kontext, nichts wird an das KIS geliefert oder zurückgeschrieben), die KIS-Prüfung verwendet derzeit einen Simulator
- produktive Anmeldedienste

Verhaltenslücken:

- Desktop-Diktat in andere Anwendungen und SpeechLock
- Einfügen in bereits geöffnete Word- oder Writer-Dokumente
- globale Tastenkürzel und Symbol im Infobereich (Tray)
- bestätigtes Training akustischer Profile aus Korrekturen

## Nachweise und Register

Die öffentlichen Projektregister beschreiben Anforderungen, ihre Zuordnung und die vorgesehenen Tests. Sie sind keine Testprotokolle und deutschsprachig. Ihre Statusfelder (`not_started`, `not_run`) stammen aus der Spezifikation vom 17.11.2026; sie sind kein aktueller Testnachweis. Den hier beschriebenen Stand fasst [Stand der Ablösung](#stand-der-ablösung) zusammen.

Ploudrli hat eigene [GitHub-CI-Prüfungen](.github/workflows/test.yml), darunter Python-Tests auf SQLite und PostgreSQL sowie Browserprüfungen. Die vorhandene [Forgejo-Konfiguration](.forgejo/workflows/test.yml) ist davon getrennt. Workflow-Dateien beschreiben Prüfungen, belegen aber keinen erfolgreichen Lauf. Auch bestandene synthetische Tests ersetzen weder physische Geräteabnahmen noch den vollständigen Vergleich mit dns.comfort.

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
