# Install Ploudrli

[Deutsch](../de/getting-started/installation.md)

These instructions build Ploudrli from source for a single-host evaluation. Ploudrli has no published image; you always build it locally. Choose the public `main` branch. Record the commit so you can rebuild the same release.

```sh
git clone --branch main --single-branch https://github.com/joehomeskillet/ploudrli.git
cd ploudrli
git rev-parse HEAD
docker build --platform linux/amd64 --build-arg PRODUCTION=1 -t ploudrli:local .
```

## Prepare the services

Use a Linux x86-64 Docker host with enough free storage for images, audio, the database, backups and model weights. The multistage [Dockerfile](https://github.com/joehomeskillet/ploudrli/blob/main/Dockerfile) downloads pinned Python packages, frontend assets, FFmpeg and the DSS decoder at build time. Allow build-time access to those sources. Run model inference on your own infrastructure. A successful web image build supplies neither weights nor a recognition service.

Create a private Docker network for the application, its database and the recognition service:

```sh
docker network create ploudrli
```

### PostgreSQL database

Ploudrli runs on PostgreSQL only. Without a `postgresql://` database URL, startup stops with an error that names the backend but not the URL. Create a private file `~/.config/ploudrli/db.env`, readable only by the operator (mode 0600), with a strong password from your secret store:

```dotenv
POSTGRES_DB=ploudrli
POSTGRES_USER=ploudrli
POSTGRES_PASSWORD=<database password>
```

Start the database with a persistent volume:

```sh
docker run -d --name ploudrli-db --network ploudrli --restart unless-stopped \
  --env-file "$HOME/.config/ploudrli/db.env" \
  --volume ploudrli-pgdata:/var/lib/postgresql/data \
  postgres:16.15-alpine
```

You can also use an operator-managed PostgreSQL server. Create an empty database and a login that owns it. The application creates its tables on first start.

### Speech recognition

Connect a local, OpenAI-compatible recognition service to the same network, for example [Speaches](https://github.com/speaches-ai/speaches). The example below assumes that the service resolves as `speaches` on port 8000 and serves the API under `/v1`. Substitute the real private service address, port and model. A self-hosted service with the multipart `POST /asr` API uses the [other connector](../advanced/custom-connectors.md).

### Application settings

Create a private configuration file at `~/.config/ploudrli/app.env`, readable only by the operator (mode 0600). Keep it outside the source directory, so that it never enters the image build:

```dotenv
SQLALCHEMY_DATABASE_URI=postgresql://ploudrli:<database password>@ploudrli-db:5432/ploudrli
TRANSCRIPTION_CONNECTOR=openai_whisper
TRANSCRIPTION_BASE_URL=http://speaches:8000/v1
TRANSCRIPTION_API_KEY=not-needed
TRANSCRIPTION_MODEL=Systran/faster-whisper-large-v3
```

Percent-encode characters such as `@`, `:` or `/` in the database password within the URL. Set `SECRET_KEY` in that file to a unique strong random value supplied by your secret store. Keep it stable across restarts and replicas. Leave `ADMIN_USERNAME`, `ADMIN_EMAIL` and `ADMIN_PASSWORD` unset; use the bootstrap step below. There is no mode switch: the clinic behaviour always applies, and an old `CLINIC_MODE` entry has no effect. For optional text generation configure a separately approved local model endpoint (`TEXT_MODEL_BASE_URL`) and its served `TEXT_MODEL_NAME`. Keep hosted provider credentials out of this configuration.

## Start and open

```sh
docker run -d --name ploudrli --network ploudrli --restart unless-stopped \
  --env-file "$HOME/.config/ploudrli/app.env" \
  --publish 127.0.0.1:8899:8899 \
  --volume ploudrli-instance:/data/instance \
  --volume ploudrli-uploads:/data/uploads \
  ploudrli:local
```

On every start the container creates missing tables in an empty database and applies pending migrations to an existing one. Check the container log for `Database schema is ready.` before you continue. Back up the database separately from the upload volume.

The checked-in [Compose example](https://github.com/joehomeskillet/ploudrli/blob/main/config/docker-compose.example.yml) builds the same `ploudrli:local` image and starts it with a PostgreSQL 16 database. It keeps the database and user name `speakr`, so that existing Speakr data volumes keep working. It reads `.env` from the project directory; move that file outside the build context or exclude it from the build before you put secrets in it.

Open `http://localhost:8899/login` on the Docker host. For users on other computers or phones, terminate trusted HTTPS at your reverse proxy and forward to the private app listener. Remote microphones need a secure browser context.

## Create the first identity administrator

Run this once against the same application and database. Replace the example account and address with the deployment’s chosen technical contact before running it.

```sh
docker exec -it -e PLOUDRLI_SKIP_BACKGROUND_TASKS=true ploudrli \
  python scripts/clinic_bootstrap_admin.py \
  --username clinic-admin --email admin@example.invalid
```

Enter the passphrase at the hidden prompt (15–128 characters). Usernames have 2–20 characters. An already initialized installation reports that it made no change. Sign in at `/login`, create a separate test author through user management and grant only the resources required for a [first dictation](../getting-started.md).

Before inviting users, verify playback, local transcription, reopening a saved correction, scoped access from a second account, and a restore of the database plus associated audio into an isolated instance. Keep build configuration, model identifiers, permissions and the tested commit with your backup procedure. Submit changes to Ploudrli via `dev`.

## Video input on a shared ingestion route

Leave `VIDEO_PASSTHROUGH_ASR=false` for an audio-only service. Setting it to true sends the full original video to ASR on the shared ingestion path; standard audio-only APIs reject unsupported video containers. The clinic dictation form is designed for audio files. Test using synthetic material before enabling video for any separate ingestion route.

## Import dictation files

Dictation files from approved devices and folders reach Ploudrli through the [Windows import agent](../user-guide/companion-apps.md). It uses the folders, devices and filename patterns approved for each source. Ploudrli has no server-side watch folder.

## Maintenance and upgrades

Keep TLS at the reverse proxy, for example Caddy, and publish only the private app listener. Set `TRUSTED_PROXIES` to the address or network from which that proxy reaches Ploudrli. Without it, Ploudrli ignores forwarded client address, protocol and host. Sign-in, rate limits and generated links are then wrong behind the proxy. Do not publish the database port. Restrict access to the app configuration and backups. Keep the same session secret on any replicas. Provision database, instance and upload paths with the permissions of the actual container process. Do not keep uploads inside an ephemeral container filesystem.

Optionally set `APP_BASE_URL` to the public HTTPS address, including any path prefix. Generated documents use this address for absolute links. If the setting is blank, documents use the request URL.

When building the image, set `PLOUDRLI_REVISION` to the full commit (40 hexadecimal characters). The same value may be in the file `REVISION`. The account page then links **Quellcode von Ploudrli** to that exact tree. If the value is missing in an image without a Git checkout, the link is only the repository, not the running commit. That link is the source offer under AGPL §13.

The `production` profile starts only when the upstream lock for container images and speech-model hashes has a resolved status (the `status` text must not contain `unresolved`, `unreadable` or `blocked`). Open pins, a missing file or unreadable JSON stop the start with a message about unresolved image and model pins. Record the digests and model hashes and set a resolved status before you use `CLINIC_PROFILE=production`. Other profiles start even with an open lock.

The Docker build context excludes the original-artefact folder (`.dockerignore`, pattern `02_Originalartefakte`). Those files do not belong in the image. Keep clinic originals on durable storage, not in the build.

Before upgrading, record the running image digest and source commit, take a consistent database and audio backup, and restore it in an isolated test environment. Build the candidate from the target `main` commit. Give it its own test database and volumes. Check login, media playback, creation of a test draft, local recognition and a saved correction. During the actual switch, drain active jobs and use one queue owner. Retain the previous image and the matching backup until the release passes its checks. An existing Speakr installation, including one on SQLite, is moved as described in [Upgrade and migration](../admin-guide/migration-guide.md).

For capacity planning, measure the size of your usual recording, the growth of the upload and database volumes, and the time spent waiting versus recognizing. Test a realistic simultaneous load before raising worker counts. See [processing jobs](../advanced/job-queue-system.md) and [storage administration](../admin-guide/storage.md).

Ploudrli is derived from Speakr. Original reference for upstream Speakr: [archived upstream page](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/getting-started/installation.md).
