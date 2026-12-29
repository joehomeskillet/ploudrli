# What the clinic workflow supports

[Deutsch](de/features.md)

| Task | How to use it | What to check |
|---|---|---|
| Record or import audio files | Under **Neue Aufnahme**, choose the recording type (**Bericht**, **Sitzung**, **Patientengespräch**, **Persönliche Notizen**) and record via microphone or upload single/multiple audio files (up to 50 files on desktop). | The server confirms stored audio (**Aufnahme gespeichert**). On desktop, reports can be sent separately to the secretariat; on a phone, reports go automatically to the default secretariat. |
| Dictate live | Choose **Diktat und Ausgabe → Live-Diktat** from the profile menu and pause briefly after each sentence. | Spinners and wait notices show running sentences (typically 15–30 seconds per sentence); confirmed sentences are marked. |
| Recognise speech locally | The configured local ASR profile processes audio in the background; loading indicators show progress. | Play a known sentence and compare with the saved transcript. Word-level highlighting depends on word timings returned by the engine. |
| Assign and correct | Filter **Arbeitsliste**, open an entry read-only first and claim it with **Übernehmen und bearbeiten**. | The workspace offers fullscreen (`Ctrl/Cmd+Shift+F`), **Textbausteine**, non-destructive audio editing (≥ 16 undo steps) and **Verlauf** (history). |
| Edit documents fullscreen | On the **Word-Dokument** card, open **Dokument bearbeiten**. | A fullscreen dialog shows the **Markdown editor** with toolbar on the left and a live **Vorschau** (preview) on the right. |
| Review, approve and export | Under **Prüfen und Freigeben**, approve exact versions and export via **Ausgabe**. | Available targets include **TXT**, **RTF**, **DOCX** and **ODT** (with template choice), **OneNote (.mht)**, **Markdown (.md)**, **OpenCloud** and **Zwischenablage** (clipboard). |

## Differences from desktop dictation and open lab gaps

Ploudrli runs entirely in the web client; there is no native desktop dictation client. The optional Windows import agent (`apps/windows-import`) transfers approved dictation files to the clinic. **Diktiergeräte** (`/admin#/diktiergeraete`) manages devices in the web UI, while `Ploudrli.DeviceService` currently runs with its simulator only:

- **Philips devices:** Physical acceptance (LFH9600/LFH9620, SpeechMike) and Philips SDK access remain open (`WG-IMP-009`, `WG-IMP-010`).
- **KIS:** Read-only URL context (`?fall=`) tested against a simulator only; nothing is written back to the KIS.
- **Entra:** Adapter prepared and disabled (`enabled: false`), without real tenant acceptance.
- **Office windows & global keys:** Direct insertion into already open native Word/Writer windows and system-wide OS hotkeys outside the browser remain open (`WG-EXP-004`, `WG-EXP-005`, `WG-OPS-003`).

See the [parity and acceptance roadmap](roadmap.md) and [gallery](screenshots.md) for further details.

**Video files in shared ingestion.** The inherited `VIDEO_PASSTHROUGH_ASR` setting defaults to `false`. When enabled, shared video ingestion sends the original video container to the selected ASR service; audio-only backends may reject it. The clinic dictation picker accepts audio files.

## Administration and removed Speakr features

Unified administration covers **22 areas in 6 groups** ([Administration guide](admin-guide/index.md)). Public share links, folders, open groups, tags, mobile companion apps, transcript templates, recording chat, email of any kind and cloud ASR are not included in Ploudrli. See [Model configuration](admin-guide/model-configuration.md) for local text models and the [API reference](user-guide/api-reference.md) for interfaces.

Original reference for upstream Speakr: [archived upstream page](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/features.md).
