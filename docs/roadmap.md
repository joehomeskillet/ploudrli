# Desktop parity and acceptance

[Deutsch](de/roadmap.md)

Use the [clinic requirement register](https://github.com/joehomeskillet/ploudrli/blob/main/clinic-spec/planning/parity-matrix.json) when evaluating a move from DNS-Comfort. It contains 101 required behaviours. Its original evidence fields record no direct reference-versus-target comparison. A count of requirements is not a count of delivered features.

## What a team can pilot now

With synthetic material, record a dictation, upload multiple audio files or dictate sentence by sentence in **Live-Diktat**, run local transcription and hand work to a scoped writing pool. Listen back, save text corrections, edit the **Word-Dokument** in the fullscreen Markdown editor and verify assignment, acceptance, release and export to **DOCX**, **ODT**, **OneNote (.mht)**, **RTF**, **TXT**, **Markdown** or **OpenCloud**. After an audio cut, compare text and audio revision identifiers and listen across the cut.

## Open software paths and lab gaps

| Area | Current state and open gap | Acceptance exercise |
|---|---|---|
| Live dictation | Microphone streaming (`clinic-live-v1`), sentence-by-sentence recognition with wait notices (~15–30 s) and the floating window are wired. Dictating directly into foreign Windows apps and foreign-window SpeechLock remain open (`WG-LIVE-002`, `WG-LIVE-006`, `WG-LIVE-007`). | Speak two sentences, verify wait spinners, interrupt the connection and compare saved phrases after reconnect. |
| Voice activation (VOX) | A threshold detector exists; real-world acceptance testing remains open. | Record silence, a quiet first syllable and speech, and verify both boundaries in saved audio. |
| Offline recovery | Managed browser offline storage is disabled by default (`available: false`). `.sdict` bundles can be saved and loaded via **Diktatdateien**; full offline browser recovery stays open. | Close and reopen a managed test browser, unlock and check persisted drafts. |
| Voice resources | **Textbausteine** (text blocks) work under **Befehle und Vorlagen** and in the correction workspace. Local read-aloud, effective negative-word suppression and acoustic training from corrections still lack end-to-end engine verification. | Hear selected text or compare identical audio with and without suppression. |
| Output into open desktop apps | **TXT**, **RTF**, **DOCX**, **ODT** (including stored templates) and **OneNote (.mht)** are available under **Ausgabe**. Inserting directly into already open native Word or Writer windows remains open (`WG-EXP-004`, `WG-EXP-005`). | Select a versioned template, open the produced file independently and verify text, insertion marks and formatting. |

## External dependencies

The [web parity register](https://github.com/joehomeskillet/ploudrli/blob/main/clinic-spec/planning/web-parity-gaps.json) retains 13 conflicts, including global hotkeys, typing into another application, desktop Office automation, and recorder configuration/firmware. The following real-environment acceptances remain open:

- **Philips dictation devices:** Physical detection, file import and device management on LFH9600, LFH9620 and SpeechMike; Philips SDK access remains open (`WG-IMP-009`, `WG-IMP-010`). The device service currently runs with its simulator only.
- **KIS:** Read-only URL context (`?fall=`) tested against a simulator only; nothing is written back to the KIS.
- **Entra:** Adapter prepared and disabled (`enabled: false`), without real tenant acceptance (test AD uses Keycloak/LDAPS).
- **Foot pedal and iPhone:** Physical on-site hardware acceptance remains open.

Evaluate recognition errors on an approved representative corpus, with human review of negations, numbers and medication names.

Original reference for upstream Speakr: [archived upstream page](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/roadmap.md).
