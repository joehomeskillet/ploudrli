# Ploudrli installieren

[English](../../getting-started/installation.md)

Diese Anleitung baut Ploudrli für einen Testbetrieb auf einem einzelnen Host aus dem Quellcode. Für Ploudrli gibt es kein veröffentlichtes Image; Sie bauen es immer lokal. Wählen Sie den öffentlichen Branch `main` und notieren Sie den ausgegebenen Commit, damit sich der Stand erneut bauen lässt.

```sh
git clone --branch main --single-branch https://github.com/joehomeskillet/ploudrli.git
cd ploudrli
git rev-parse HEAD
docker build --platform linux/amd64 --build-arg PRODUCTION=1 -t ploudrli:local .
```

## Dienste vorbereiten

Verwenden Sie einen Linux-x86-64-Host mit Docker und Platz für Images, Audio, Datenbank, Sicherungen und Modellgewichte. Das mehrstufige [Dockerfile](https://github.com/joehomeskillet/ploudrli/blob/main/Dockerfile) lädt beim Build die festgelegten Python-Pakete, Frontend-Ressourcen, FFmpeg und den DSS-Decoder. Die Bezugsquellen müssen beim Bauen erreichbar sein. Die Modelle laufen in Ihrer eigenen Infrastruktur. Der Bau des Webimages stellt weder Modellgewichte noch einen Erkennungsdienst bereit.

Richten Sie ein privates Docker-Netz für Anwendung, Datenbank und Erkennungsdienst ein:

```sh
docker network create ploudrli
```

### PostgreSQL-Datenbank

Ploudrli läuft nur mit PostgreSQL. Ohne `postgresql://`-Datenbankadresse bricht der Start mit einer Fehlermeldung ab, die das Datenbanksystem nennt, aber nicht die Adresse. Legen Sie `~/.config/ploudrli/db.env` nur für das Betriebskonto lesbar an (Modus 0600) und tragen Sie ein starkes Passwort aus Ihrer Geheimnisverwaltung ein:

```dotenv
POSTGRES_DB=ploudrli
POSTGRES_USER=ploudrli
POSTGRES_PASSWORD=<Datenbankpasswort>
```

Starten Sie die Datenbank mit einem dauerhaften Volume:

```sh
docker run -d --name ploudrli-db --network ploudrli --restart unless-stopped \
  --env-file "$HOME/.config/ploudrli/db.env" \
  --volume ploudrli-pgdata:/var/lib/postgresql/data \
  postgres:16.15-alpine
```

Sie können auch einen selbst betriebenen PostgreSQL-Server verwenden. Legen Sie dort eine leere Datenbank und ein Konto an, dem sie gehört. Die Anwendung legt ihre Tabellen beim ersten Start an.

### Spracherkennung

Verbinden Sie einen lokalen, OpenAI-kompatiblen Erkennungsdienst mit demselben Netz, zum Beispiel [Speaches](https://github.com/speaches-ai/speaches). Das Beispiel setzt einen Dienst voraus, der im Netz als `speaches` auf Port 8000 erreichbar ist und seine API unter `/v1` anbietet. Tragen Sie Ihren tatsächlichen privaten Dienst, Port und das Modell ein. Ein selbst betriebener Dienst mit Multipart-API `POST /asr` verwendet den [anderen Konnektor](../advanced/custom-connectors.md).

### Anwendungseinstellungen

Legen Sie `~/.config/ploudrli/app.env` nur für das Betriebskonto lesbar an (Modus 0600). Die Datei liegt ausserhalb des Quellverzeichnisses und gelangt so nie in den Image-Build:

```dotenv
SQLALCHEMY_DATABASE_URI=postgresql://ploudrli:<Datenbankpasswort>@ploudrli-db:5432/ploudrli
TRANSCRIPTION_CONNECTOR=openai_whisper
TRANSCRIPTION_BASE_URL=http://speaches:8000/v1
TRANSCRIPTION_API_KEY=not-needed
TRANSCRIPTION_MODEL=Systran/faster-whisper-large-v3
```

Zeichen wie `@`, `:` oder `/` im Datenbankpasswort schreiben Sie in der Adresse prozentkodiert. Ergänzen Sie in der Datei einen eindeutigen, starken Zufallswert aus Ihrer Geheimnisverwaltung für `SECRET_KEY`. Er muss bei Neustarts und über Replikate hinweg stabil bleiben. Lassen Sie `ADMIN_USERNAME`, `ADMIN_EMAIL` und `ADMIN_PASSWORD` frei. Das erste Konto entsteht im folgenden Konsolenschritt. Es gibt keinen Moduswechsel: Das Klinikverhalten gilt immer, ein alter Eintrag `CLINIC_MODE` bleibt wirkungslos. Für optionale Textgenerierung konfigurieren Sie separat die freigegebene lokale Modelladresse `TEXT_MODEL_BASE_URL` und den dort angebotenen `TEXT_MODEL_NAME`. Zugangsdaten für gehostete Anbieter gehören nicht in diese Konfiguration.

## Start und Aufruf

```sh
docker run -d --name ploudrli --network ploudrli --restart unless-stopped \
  --env-file "$HOME/.config/ploudrli/app.env" \
  --publish 127.0.0.1:8899:8899 \
  --volume ploudrli-instance:/data/instance \
  --volume ploudrli-uploads:/data/uploads \
  ploudrli:local
```

Bei jedem Start legt der Container in einer leeren Datenbank fehlende Tabellen an und führt in einer bestehenden die ausstehenden Migrationen aus. Warten Sie im Containerprotokoll auf `Database schema is ready.`, bevor Sie fortfahren. Sichern Sie die Datenbank zusätzlich zum Upload-Volume.

Das eingecheckte [Compose-Beispiel](https://github.com/joehomeskillet/ploudrli/blob/main/config/docker-compose.example.yml) baut dasselbe Image `ploudrli:local` und startet es mit einer PostgreSQL-16-Datenbank. Es behält den Datenbank- und Kontonamen `speakr`, damit bestehende Speakr-Datenvolumes weiter funktionieren. Es liest `.env` aus dem Projektordner; verschieben Sie diese Datei aus dem Build-Kontext oder schliessen Sie sie vom Build aus, bevor Sie Geheimnisse eintragen.

Öffnen Sie am Docker-Host `http://localhost:8899/login`. Für andere Rechner und Telefone stellen Sie vor dem privaten Anwendungsport einen Reverse-Proxy mit vertrauenswürdigem HTTPS bereit. Das Mikrofon auf einem entfernten Browser benötigt einen sicheren Browserkontext.

## Erstes Identitätsadministratorkonto

Führen Sie den folgenden Schritt einmal gegen dieselbe Anwendung und Datenbank aus. Ersetzen Sie Beispielkonto und Adresse vor dem Aufruf durch den gewählten technischen Kontakt.

```sh
docker exec -it -e PLOUDRLI_SKIP_BACKGROUND_TASKS=true ploudrli \
  python scripts/clinic_bootstrap_admin.py \
  --username clinic-admin --email admin@example.invalid
```

Geben Sie die Passphrase verdeckt im Terminal ein (15–128 Zeichen). Anmeldenamen haben 2–20 Zeichen. Eine bereits initialisierte Installation meldet, dass sie nichts geändert hat. Melden Sie sich unter `/login` an. Legen Sie über die Benutzerverwaltung ein separates Test-Autorenkonto an und vergeben Sie nur die Rechte für das [erste Diktat](../getting-started.md).

Prüfen Sie vor der Nutzung Wiedergabe, lokale Erkennung, erneutes Öffnen einer gespeicherten Korrektur, den Sichtbereich eines zweiten Kontos sowie eine Wiederherstellung von Datenbank und Audio in einer getrennten Instanz. Halten Sie Buildkonfiguration, Modellkennungen, Rechte und getesteten Commit bei der Sicherungsanleitung fest. Beiträge zu Ploudrli gehen über `dev`.

## Videoeingang im gemeinsamen Importpfad

Lassen Sie `VIDEO_PASSTHROUGH_ASR=false` bei einem reinen Audiodienst gesetzt. Bei aktiviertem Schalter sendet der gemeinsame Importpfad das vollständige Originalvideo an den ASR-Dienst. Herkömmliche Audio-APIs lehnen nicht unterstützte Videocontainer ab. Das Klinikformular ist für Audiodateien vorgesehen. Prüfen Sie die Änderung mit synthetischem Material, bevor Sie Video für einen gesonderten Importweg aktivieren.

## Diktatdateien importieren

Diktatdateien von freigegebenen Geräten und Ordnern gelangen über den [Windows-Importagenten](../user-guide/companion-apps.md) zu Ploudrli. Er verwendet die je Quelle freigegebenen Ordner, Geräte und Dateimuster. Einen überwachten Ordner auf dem Server gibt es in Ploudrli nicht.

## Wartung und Aktualisierung

Terminieren Sie TLS am Reverse-Proxy, zum Beispiel Caddy, und veröffentlichen Sie am App-Container nur den privaten Zugang. Setzen Sie `TRUSTED_PROXIES` auf die Adresse oder das Netz, von dem der Proxy Ploudrli erreicht. Ohne diesen Wert ignoriert Ploudrli weitergeleitete Angaben zu Adresse, Protokoll und Host. Dann stimmen Anmeldung, Rate-Limits und erzeugte Links hinter dem Proxy nicht. Veröffentlichen Sie den Datenbankport nicht. Begrenzen Sie den Zugriff auf Konfiguration und Sicherungen. Verwenden Sie auf etwaigen Repliken denselben Sitzungsschlüssel. Datenbank-, Instanz- und Uploadpfade benötigen passende Rechte für den tatsächlichen Containerprozess. Audiodateien gehören auf einen dauerhaften Speicher.

Sie können die öffentliche HTTPS-Adresse samt Pfadpräfix über `APP_BASE_URL` setzen. Erzeugte Dokumente verwenden diese Adresse für absolute Links. Bleibt die Einstellung leer, verwenden sie die URL der Anfrage.

Setzen Sie beim Image-Build `PLOUDRLI_REVISION` auf den vollen Commit (40 hexadezimale Stellen). Dieselbe Angabe kann in der Datei `REVISION` stehen. Die Kontoseite verlinkt damit unter **Quellcode von Ploudrli** genau diesen Stand. Fehlt die Angabe in einem Image ohne Git-Verzeichnis, zeigt der Link nur das Repository, nicht den laufenden Commit. Das ist die Quellenangabe nach AGPL §13.

Das Profil `production` startet nur, wenn die Sperrdatei der vorgelagerten Images und Spracherkennungsmodelle einen abgeschlossenen Stand hat (`status` ohne `unresolved`, `unreadable` oder `blocked`). Offene Pins, eine fehlende Datei oder unlesbares JSON beenden den Start mit einer Meldung zu ungelösten Image- und Modell-Pins. Legen Sie die Digests und Modell-Hashes fest und setzen Sie einen abgeschlossenen Status, bevor Sie `CLINIC_PROFILE=production` verwenden. Andere Profile starten auch mit offener Sperrdatei.

Der Docker-Buildkontext schliesst den Ordner der Originalartefakte aus (`.dockerignore`, Muster `02_Originalartefakte`). Diese Dateien gehören nicht ins Image. Legen Sie Klinikoriginale auf den dauerhaften Speicher, nicht in den Build.

Halten Sie vor einem Update laufenden Image-Digest und Quellcommit fest. Sichern Sie Datenbank und Audio konsistent und stellen Sie beides in einer getrennten Testumgebung wieder her. Bauen Sie den Kandidaten vom vorgesehenen `main`-Commit. Geben Sie ihm eine eigene Testdatenbank und eigene Volumes. Prüfen Sie Anmeldung, Wiedergabe, neuen Testentwurf, lokale Erkennung und gespeicherte Korrektur. Lassen Sie beim Wechsel aktive Aufträge abschliessen und genau einen Queue-Eigentümer arbeiten. Bewahren Sie das alte Image und die passende Sicherung bis zur erfolgreichen Abnahme auf. Eine bestehende Speakr-Installation, auch eine mit SQLite, übernehmen Sie nach [Aktualisierung und Migration](../admin-guide/migration-guide.md).

Messen Sie für die Kapazitätsplanung Aufnahmegrössen, Wachstum von Upload- und Datenbankspeicher sowie Wartezeit und Erkennungsdauer. Prüfen Sie typische gleichzeitige Last, bevor Sie Workerzahlen erhöhen. Siehe [Verarbeitungsaufträge](../advanced/job-queue-system.md) und [Speicherverwaltung](../admin-guide/storage.md).

Ploudrli ist aus Speakr hervorgegangen. Originalreferenz zu Upstream-Speakr: [archivierte Upstream-Seite](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/getting-started/installation.md).
