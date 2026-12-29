<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/lockup-compact-dark.svg">
    <img src="docs/assets/brand/lockup-compact-light.svg" alt="Ploudrli" width="400">
  </picture>
</h1>

**SWISS VOICE INTELLIGENCE**

**Du redsch. Mir merke.** (Swiss German: «You talk. We remember.»)

Ploudrli is a self-hosted web application for clinical dictation.

[Deutsch](README.md) · **English**

**Ploudrli 1.0.0-preview (as of December 29, 2026).** This is the current development state of Ploudrli. It builds on [Speakr](https://github.com/murtaza-nasir/speakr) v0.11.1 (the original project) and contains only the clinic workflow.

Ploudrli is being developed as a web-based replacement for dns.comfort, with a focus on the dns.comfort.pro workflow ([manufacturer](https://www.sonic-labs.net/produkte/dns-comfort-pro)). It is not a product of that manufacturer. Authors dictate in the browser, speech recognition runs on your own infrastructure, and typists play back and correct the text. Review, document editing and approval also take place only in the web client, without a native dictation client.

The project is for clinics and development teams who want to evaluate or extend a dictation and transcription workflow in the browser without sending audio to cloud speech recognition. The interface is in German (Swiss spelling).

**User manual:** [English](https://joehomeskillet.github.io/ploudrli/) · [Deutsch](https://joehomeskillet.github.io/ploudrli/de/) · [Release notes 2026-12-29](https://joehomeskillet.github.io/ploudrli/release-notes/2026-12-29/)

**Windows file import (x64) · unsigned preview:** [Download the EXE](https://github.com/joehomeskillet/ploudrli/releases/download/windows-import-v0.11.1-preview.1/Speakr-Import-win-x64-preview.exe) · [Verify SHA-256 and set the server address](https://joehomeskillet.github.io/ploudrli/admin-guide/devices/#windows-import-agent)

<details>
<summary>Set up the Windows import agent</summary>

| Enter the clinic's HTTPS address | Address after reopening |
| --- | --- |
| ![Server address in the Windows import agent](docs/images/clinic/windows-import-server.png) | ![Previously saved server address shown after restart](docs/images/clinic/windows-import-gespeichert.png) |

</details>

> [!IMPORTANT]
> **Development status.** Ploudrli is not ready for production use. The project's development rules permit synthetic data only; do not use real patient data. See [Replacement status](#replacement-status) for what has been verified and what is still missing.

<table>
  <tr>
    <td width="64%" valign="top"><img src="docs/images/clinic/readme/neu-desktop.png" alt="The new recording page on a desktop computer with the four recording types and the yes/no choice for automatic transcription" width="100%"></td>
    <td width="36%" valign="top"><img src="docs/images/clinic/readme/phone-neu.png" alt="The Ploudrli recorder on a smartphone" width="100%"></td>
  </tr>
  <tr>
    <td>New recording on a desktop computer: choose the recording type and automatic transcription yes or no. All data shown is synthetic.</td>
    <td>Recording on a smartphone. All data shown is synthetic.</td>
  </tr>
</table>

[Recording types](#recording-types) · [Interface](#interface) · [Features](#features) · [Replacement status](#replacement-status) · [Evidence and registers](#evidence-and-registers) · [Getting started](#getting-started) · [Contributing](#contributing) · [Credits and license](#credits-and-license)

## Recording types

Under «Neue Aufnahme» (new recording), Ploudrli first asks «Was möchten Sie aufnehmen?» (what do you want to record?).

| Recording type | Used for | What happens to the recording |
| --- | --- | --- |
| «Bericht» (report) | You dictate alone. | Goes to the secretariat (transcription team). |
| «Sitzung» (meeting) | Several people. Inform everyone involved before recording. | Private, never sent. |
| «Patientengespräch» (patient conversation) | Inform the patient before recording and obtain their consent. | Private, never sent. |
| «Persönliche Notizen» (personal notes) | Your own thoughts. No patient data. | Private, never sent. |

- **Automatic transcription.** For every recording type, «Automatisch in Text umwandeln?» (convert to text automatically?) is set to «Ja» (yes) by default. You can choose «Nein» (no) before starting. Speech recognition runs only on the clinic's own server; loading spinners and status hints show background processing.
- **On a desktop computer.** After saving, the transcript opens. A report opens in the transcription workspace with «Ans Sekretariat senden» (send to the secretariat). Private recordings (meeting, patient conversation, personal notes) open read-only with «Text herunterladen» and the document card.
- **On a phone.** Phones only record; the other pages show the hint «Diese Seite ist nur am Computer verfügbar.» (this page is available on a computer only). After saving, a large check mark with «Aufnahme gespeichert» (recording saved) appears, and the recorder is ready for the next recording. A report goes automatically to the author's default secretariat. If no default secretariat is set, the report stays a draft and nothing is sent.
- **In the lists**, each recording shows its recording type.

<img src="docs/images/clinic/readme/phone-saved.png" alt="Phone after saving: large check mark with «Aufnahme gespeichert» (recording saved) and «Weitere Aufnahme vorbereiten» (prepare another recording)" width="300">

*After saving on a phone. All data shown is synthetic.*

## Interface

- A white header with the Ploudrli logo, «Neue Aufnahme» button and profile menu.
- The lists «Aufnahmen» (own recordings) and «Arbeitsliste» (transcription team worklist; clicking a row opens read-only first, claimed via «Übernehmen und bearbeiten»).
- The transcription workspace with player, correction editor (supports fullscreen), document card with fullscreen Markdown editor and live preview.
- Unified administration in six groups (22 areas): Personen & Zugriff, Diktat & Workflow, Sprache & Vorlagen, System & Verarbeitung, Integrationen (including Diktiergeräte), Protokolle & Auswertungen, with direct page search («Seite suchen»).
- In the profile menu: «Einstellungen», «Verbindungsstatus / Entwürfe», «Konto», «Ressourcen», «Administration» (or «Team verwalten»), and under «Diktat und Ausgabe» the links «Live-Diktat», «Archiv» and «Dateien und Geräteimport».

<img src="docs/images/clinic/readme/aufnahmen.png" alt="Recordings list with an icon for each recording type" width="100%">

*Recordings list with the recording type icon. All data shown is synthetic.*

## Features

Ploudrli contains only the clinic workflow; there is no second operating mode (`CLINIC_MODE` is no longer read). Not included: share links, folders, open groups, tags, account transcript templates, mobile companion apps, recording chat, Inquire assistant, calendar events, incognito mode, self-registration, password reset by email, cloud speech recognition providers, mail of any kind (no SMTP, no notification mail, no EML download; notifications are in-app only), Windows single sign-on (no IWA, Negotiate or Kerberos), PDF or image attachments, document import, and Citrix/RDP/ICA. Sign-in is the normal web sign-in with local accounts (plus one-time-code activation on `/login`).

### Recording in the browser, multi-file upload and live dictation

- Under «Neue Aufnahme», record in the browser or, on a desktop computer, upload a single audio file or select **Dateien auswählen** («Mehrere Audiodateien») to upload up to 50 audio files (`.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus`, `.flac`, `.dss`, `.ds2`, `.amr`) in one batch. Documents and images are rejected.
- DSS and DS2 dictation files are accepted only with a matching file signature. The original stays unchanged; for recognition, a pinned [dss-codec](https://github.com/hirparak/dss-codec) decodes the file.
- **Live dictation** (`/#/live`): Streams microphone audio over WebSocket (`clinic-live-v1`) to the local live-ASR adapter and returns text **sentence by sentence with delay** (typically 15 to 30 seconds per sentence, with spinner and wait notice). A floating control window is available on supported desktop browsers.

### Local speech recognition

- The application expects an OpenAI-compatible speech recognition service, for example Speaches. That service is not part of this repository.
- Configure only local or private recognition services. Ploudrli checks the configured address of the OpenAI-compatible connector. For other connectors, operators must restrict reachable network destinations.
- Recorded files are transcribed in the background through the existing processing queue; loading spinners and status badges show progress. When `TRANSCRIPTION_WORD_TIMESTAMPS=1` is set and the service returns word timings, the workspace highlights the spoken word during playback. Depending on the ASR wait policy, **Manuell schreiben** lets users start typing manually during long waits.
- Optional: [`deployment/gpu-asr-service`](deployment/gpu-asr-service) is an OpenAI-compatible Whisper service on OpenVINO for Intel Arc GPUs. It is not the default.

### Worklist and assignment

<img src="docs/images/clinic/readme/arbeitsliste.png" alt="Transcription team worklist with synthetic test dictations" width="100%">

*Worklist of the transcription team. All data shown is synthetic.*

- The «Arbeitsliste» (worklist) groups dictations by typist pool and author. Clicking a row opens read-only first; only **Übernehmen und bearbeiten** or **Diktat übernehmen und schreiben** claims the editing lease.
- It shows counters for «Offen» (open), «In Bearbeitung» (in progress) and «Abgeschlossen» (completed), and supports filtering, sorting and keyboard navigation. Priorities range from «Bei Gelegenheit» to «Dringend».
- A dictation can be assigned to a named person (candidate list from server). Editing requires an exclusive, time-limited lock; work can be handed back to the transcription team.
- Author pools and typist pools are separate.

### Transcription workspace and document editor: playback, correction, fullscreen Markdown

- Playback at 0.5× to 2× speed, volume leveling for playback only (the original stays unchanged) and word highlighting with follow-along.
- Foot pedals in keyboard mode: the function or media keys a pedal sends can be mapped to playback actions (play/pause, play while held, rewind, skip forward). WebHID is not used.
- Correction editor with undo and redo, find and replace, font size, **fullscreen** (`Ctrl/Cmd+Shift+F`), **Textbausteine** (text blocks), keyboard help (`F1`) and **Wort merken**. Without recognised text, you can type manually.
- **Fullscreen document editing (Markdown editor):** On the **Word-Dokument** card, **Dokument bearbeiten** opens a fullscreen dialog with a Markdown toolbar (headings, bold, italic, strikethrough, lists, checklists, quote, divider, undo/redo) and parallel **Vorschau** (preview).
- Non-destructive audio editing (insert, overwrite, cut, trim) with at least 16 undo steps.
- Transcript revisions are only appended, never overwritten; «Verlauf» (history) shows the order of changes.

### Review, approval, export and archive

- «Prüfen und Freigeben» (review and approve) shows the reviewed text, audio and context revision. An approval binds exactly that version.
- **Export:** On the document card, **Word (.docx)**, **OneNote (.mht)**, **Markdown (.md)** and **OpenCloud** are available. Under **Ausgabe** for released dictations, **Textdatei (TXT)**, **Word-Dokument (DOCX)**, **Rich-Text-Dokument (RTF)**, **OpenDocument-Text (ODT)**, **OneNote (.mht)** and **Zwischenablage** (clipboard) are supported; DOCX and ODT support stored templates and choosing **Mit Formatierung** or **Nur Text**. There is no KIS delivery box.
- The «Archiv» (`/#/archiv`) lists completed dictations.

### Roles, access scopes and administration

<img src="docs/images/clinic/readme/admin.png" alt="Administration with the six groups Personen & Zugriff, Diktat & Workflow, Sprache & Vorlagen, System & Verarbeitung, Integrationen and Protokolle & Auswertungen" width="100%">

*Administration. All data shown is synthetic.*

- Access is decided centrally. By default, authors can view, play and edit only their own dictations.
- Every other action needs an explicit grant with a scope: own dictations, specific authors, an author pool or all dictations. Explicit denials always take precedence.
- Only administrators can change grants; identity administrators and all other accounts cannot. Every change is audited. Routes without an entry in the route policy are denied.
- Unified administration presents 22 areas in 6 groups (including **Diktatvorlagen** and **Diktiergeräte**), verifies permissions against the API and saves each section independently.

### Optional

- **Windows file import** ([Download the EXE](https://github.com/joehomeskillet/ploudrli/releases/download/windows-import-v0.11.1-preview.1/Speakr-Import-win-x64-preview.exe) · [`apps/windows-import`](apps/windows-import/README.md)): a .NET 10 agent uploads dictation files from explicitly approved folders or removable drives, unchanged, over HTTPS with a client certificate (mTLS). The accompanying device service (`Ploudrli.DeviceService`) currently runs with its simulator only. An author hint from the DS2 file header grants no permissions.
- **Device management** (`/admin#/diktiergeraete`): Lists reported devices, edits labels, assigns devices by person name (granting no dictation permissions), saves desired profiles (author list, standby; no PIN, encryption always off) and compares firmware status. Saving does not push directly from the browser.
- **AI summary:** Open a dictation and expand «KI-Zusammenfassung» (typically 1 to 3 minutes). With editing permission, you can request a local summary of the current saved text.
- **Model selection:** Site administrators view and change effective local model IDs for CPU recognition, GPU recognition and summaries under «Modellwahl» (`/admin#/system/modelle`).

## Replacement status

The [project specification](clinic-spec/CLAUDE.md) covers 101 mandatory functions. The original register classifies 56 for the web client, identifies dependencies to verify for 32, and records specific conflicts with the web architecture for 13. All remain in scope. This project does not claim 1:1 equivalence with dns.comfort while web-boundary gaps, lab acceptances and complete reference comparisons remain open.

### Verified (with synthetic flows)

- recording, multi-file audio web import (up to 50 files) and background transcription with loading indicators
- live dictation over WebSocket with sentence-by-sentence wait notice and floating control window
- local speech recognition with word timings, recordings list and worklist (read-only first)
- playback, fullscreen transcript editor, text blocks and fullscreen Markdown document editor with live preview
- assignment through typist pools, review, approval and archive
- export to TXT, RTF, DOCX and ODT (with template selection), OneNote (.mht), Markdown and OpenCloud
- unified administration (22 areas in 6 groups)

### Partially implemented

- **Windows file import & device management:** Import tested with a simulated drive; device service runs with simulator only (`SYNTH-07`); web workstation binding is missing; acceptance testing with physical devices is pending.

### Open lab and software gaps

- **Philips dictation devices:** Physical acceptance on LFH9600, LFH9620 and SpeechMike plus Philips SDK access remain open (`WG-IMP-009`, `WG-IMP-010`).
- **KIS:** Read-only URL context (`?fall=`) tested against a simulator only; nothing is delivered or written back to the KIS.
- **Microsoft Entra ID:** Adapter prepared and disabled (`enabled: false`), without real tenant acceptance (test AD uses Keycloak/LDAPS).
- **On-site hardware & mobile:** Real foot pedal acceptance and physical iPhone acceptance remain open.
- **Open software/web paths:** Voice-activated start (VOX) in real environments, managed offline browser recovery, end-to-end verification of local TTS and acoustic training, inserting into already open Word or Writer windows (`WG-EXP-004`, `WG-EXP-005`), global shortcuts (`WG-OPS-003`), system tray process (`WG-OPS-004`) and direct dictation into foreign Windows applications (`WG-LIVE-002`, `WG-LIVE-006`, `WG-LIVE-007`).

## Evidence and registers

The public project registers describe the requirements, how they map to the code and which tests are planned. They are not test logs, and they are in German. Their status fields (`not_started`, `not_run`) come from the specification dated November 17, 2026; they are not current test evidence. [Replacement status](#replacement-status) summarizes the state described here.

Ploudrli has its own [GitHub CI checks](.github/workflows/test.yml), including Python tests on SQLite and PostgreSQL and browser checks. The existing [Forgejo configuration](.forgejo/workflows/test.yml) is separate. Workflow files describe checks but do not prove a successful run.

- [All 101 mandatory functions](clinic-spec/docs/20_Alle_101_Pflichtfunktionen.md): target behavior of each mandatory function (PAR)
- [PAR parity matrix](clinic-spec/planning/parity-matrix.csv) (also as [JSON](clinic-spec/planning/parity-matrix.json)): maps each mandatory function to modules, reuse and tests
- [Parity and web boundary](clinic-spec/docs/11_Paritaet_und_Webgrenze.md) and [open web-boundary gaps](clinic-spec/planning/web-parity-gaps.json): the 13 open sub-clauses
- [Project specification](clinic-spec/CLAUDE.md): the binding development brief
- [User manual](https://joehomeskillet.github.io/ploudrli/) (also in [German](https://joehomeskillet.github.io/ploudrli/de/)): how to use Ploudrli

## Getting started

Start from the `main` branch, which holds the published version. Ploudrli has no published image: you build it locally from this source tree. [`config/docker-compose.example.yml`](config/docker-compose.example.yml) builds the local image `ploudrli:local` and starts it together with a PostgreSQL 16 database.

### Prerequisites

- Git and Docker; the image build targets `linux/amd64`, because the checksum of the DSS/DS2 decoder applies to that architecture only
- PostgreSQL: Ploudrli runs on PostgreSQL only and does not start without a `postgresql://` database URL. The compose example provides the database.
- an OpenAI-compatible speech recognition service at a local or private address, for example Speaches
- for the tests without Docker: Python 3.11 and ffmpeg on Linux, and Node.js 18 or 20+ for the JavaScript tests

### Build and run the image

```bash
git clone -b main https://github.com/joehomeskillet/ploudrli.git
cd ploudrli
docker build --platform linux/amd64 -t ploudrli:local .
```

The [`Dockerfile`](Dockerfile) installs the dependencies from the lock files with hash checks and builds the DSS/DS2 decoder and the CSS. With `--build-arg LIGHTWEIGHT=1`, you get an image without the embedding dependencies.

The [installation guide](https://joehomeskillet.github.io/ploudrli/getting-started/installation/) covers the PostgreSQL database, local model configuration, networking, startup and the first administrator account. Keep the environment file outside the build directory. An existing Speakr installation, including one on SQLite, is moved over as described in the [upgrade and migration guide](https://joehomeskillet.github.io/ploudrli/admin-guide/migration-guide/). Further speech recognition options are documented in [`config/env.transcription.example`](config/env.transcription.example). Test the installation with a short synthetic recording.

## Contributing

Contributions are welcome. Ongoing development happens on the `dev` branch: branch from `dev` and open pull requests against `dev`.

### Development environment and tests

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

- `scripts/build_css.sh` downloads the pinned Tailwind CLI, checks its hash and builds `static/css/tailwind.css`.
- `scripts/clinic_pg_run.sh` runs `tests/clinic` against a throwaway PostgreSQL container (requires Docker).
- The Windows import agent is tested on Windows with the .NET 10 SDK: `dotnet test apps/windows-import/Speakr.Clinic.ImportAgent.sln`.
- Resolved (NS-15): the parallel flake of `tests/test_audit_log_coverage.py::test_no_marker_reaches_a_row_or_a_fallback_line` came from audit writer backoff using `time.sleep` (ignored `flush`/`_wake`); fixed via `_wake.wait` (`8eaba5911`).

### Rules

- Put new domain code in `src/clinic/` and tests in `tests/clinic/`. Keep the existing stack (Flask, SQLAlchemy, Vue, Tailwind) and use `ProcessingJob` and `JobQueue` for background work.
- Never weaken existing tests to make a run pass.
- Speech recognition stays local. No native dictation client, no browser extension.
- Use synthetic data only in tests, fixtures, screenshots and issues.
- Do not mark open items in [`clinic-spec/planning/web-parity-gaps.json`](clinic-spec/planning/web-parity-gaps.json) as done.

### License of contributions

Contributions are licensed under the GNU AGPL v3, the license of this repository. If you make a modified version available to others over a network, you must offer its users the source code of that version (section 13 of the [license](LICENSE)). Existing copyright and license notices stay in place.

For contributions to Ploudrli, see the [contribution guide](CONTRIBUTING.md). Contributions to the original project follow its [upstream contribution terms](https://github.com/murtaza-nasir/speakr/blob/48d3018fb7d80b77f897bedd86bcc89b5034d1f5/CONTRIBUTING.md) and [Contributor License Agreement](CLA.md).

## Credits and license

- Ploudrli is derived from [Speakr](https://github.com/murtaza-nasir/speakr) (the original project), version v0.11.1, commit `48d3018fb7d80b77f897bedd86bcc89b5034d1f5`. Recording, transcription integration, processing queue, user management and interface build on the work of the Speakr project. There is no longer any sync with the original project; some Speakr features are not included (see [Features](#features)).
- Repository: [github.com/joehomeskillet/ploudrli](https://github.com/joehomeskillet/ploudrli), branch `main` (published version) and branch `dev` (ongoing development).
- License: GNU Affero General Public License, Version 3 (AGPL-3.0), see [`LICENSE`](LICENSE).
- The original project describes its [separate commercial licensing offer](https://github.com/murtaza-nasir/speakr/blob/48d3018fb7d80b77f897bedd86bcc89b5034d1f5/README.md). Direct enquiries about that offer to the original project. The changes published here are covered by the AGPL v3 linked above.
- The [user manual](https://joehomeskillet.github.io/ploudrli/) documents Ploudrli. The [sources page](docs/sources.md) links to the pinned original documentation. The original project's Docker Hub image contains the original project's build.
- DSS/DS2 decoding uses [dss-codec](https://github.com/hirparak/dss-codec), pinned to a fixed commit in the Dockerfile.
- dns.comfort and dns.comfort.pro are products of their manufacturer. The names are used here only to describe the functional goal.
