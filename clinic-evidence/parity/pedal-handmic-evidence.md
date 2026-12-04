# Pedal, hand microphone and source-switch evidence (P-230)

Rows: PAR-OPS-001 / BT-OPS-001 / WB-011, PAR-OPS-002 / BT-OPS-002, PAR-COR-004 / BT-COR-004, PAR-ASR-007 / BT-ASR-007; WG-WP-08 background-event measurement (Webalternative zu WG-OPS-003 for PAR-OPS-003 / BT-OPS-003 — not a 1:1 parity claim; `WG-OPS-003` remains `open`).

**Initial status: `not_run` for every row and every device/browser combination.** No approved physical pedal or handmic/DPM, exact model/firmware/driver inventory, model-specific WebHID report contract, two-source lab, or real target run was available. Synthetic keyboard events and mocks are not device evidence. This record changes no catalog status and closes no web gap.

## Run manifest and prerequisites

For each run record operator/date, target commit, synthetic marked-audio SHA-256 and duration, exact device model, firmware, connection/dock mode, OS and exact driver version, full browser version, keyboard/WebHID mode, key mapping, and approved vendor HID report specification. Record the two microphone identities and the permitted compressed-output codec. Unidentified or absent models remain `not_run`; never infer support from another model, driver, or browser.

For the WG-WP-08 measurement (WG-OPS-003), run on a clinic workstation with managed Microsoft Edge (recording exact Edge version and managed policy state) and the clinic-deployed Philips models per owner answer Q-20 (SpeechMike `SMP3700` / `SMP3710` and the clinic Philips foot pedal model).

The manual browser matrix is **Google Chrome, Microsoft Edge, and Mozilla Firefox**, using the clinic-approved pinned versions. Headless Chromium automation is only a development check, not physical-device evidence. An unavailable browser/API/driver stays `not_run`. Use synthetic audio only, a real audible output, explicit user permissions, and no native helper, extension, native messaging, localhost tunnel, or cloud ASR.

## Reproducible lab procedure

1. Open the approved staging build, load marked audio, connect the two approved sources, verify audible playback, and save the initial manifest, permissions, mappings, UI state, and browser console/event log.
2. For each pedal model/browser, exercise play toggle, hold-to-play/release-to-pause (including auto-rewind), rewind, stop, and recording where supported. Change the mapping, restart the browser, and verify the persisted mapping and context-specific recording/correction actions.
3. For each handmic/DPM, exercise record, standby, stop, playback, correction navigation, and EOL. Compare physical control, browser event, UI state, audible result, and each actual LED. Record `unsupported` only from exact-model documentation/observation; never simulate an LED capability.
4. Play at 0.5x, 1x, and 2x, reset to normal, then pedal-rewind/fast-forward. Confirm intelligible marks, text/audio position consistency, 1x after reset, and displayed audio time rather than wall time.
5. During a held action and again while recording, remove page focus, hide the tab, revoke device/microphone permission, disconnect, and reconnect. Confirm no blurred input is consumed, held/latching actions are released, and loss cannot leave uncontrolled recording. Record permission and reconnect behavior independently.
6. Select each source at session start and switch during a session; verify visible confirmation and that the next recording comes from the selected source. Through the permitted file-export path, verify actual standard/compressed codecs and playback, and rejection of unsupported formats rather than renamed WAV. No mail or KIS delivery is included.
7. Attach raw trusted-event/HID logs, permission logs, UI captures, source/output hashes and codec probes, audible observations, and operator sign-off. A status changes only with its linked real target artifact: observed failure is `failed`; an untried combination remains `not_run`.
8. **WG-WP-08 measurement (`Ereignis bei fremdem Vordergrundprogramm`, managed Edge, Q-20 devices):** With SpeechMike (`SMP3700` / `SMP3710`) and the clinic Philips foot pedal paired via WebHID, observe in the raw browser WebHID `inputreport`/console log whether HID input events arrive in the browser (a) while another application (e.g. KIS or Word) is in the foreground and (b) while the Edge window is minimized. Record both sub-cases separately per exact device model. The rule in step 5 remains strictly unchanged: blurred inputs are not processed by the application. Any change to background handling requires both measured incoming WebHID events and an explicit owner decision (`O-WG-08`) in a separate follow-up package.

## Observation ledger — all cells initially `not_run`

Repeat every row for each exact model/driver/browser. Do not combine physical action, browser event, audible response, LED support, focus, `Ereignis bei fremdem Vordergrundprogramm`, and disconnect into one aggregate pass. In `Ereignis bei fremdem Vordergrundprogramm`, record separately whether raw WebHID events arrive with (a) another foreground application and (b) a minimized browser window.

| Exact device / driver / browser | Physical action | Browser event | Audible response | LED support | Focus / blur | Ereignis bei fremdem Vordergrundprogramm | Disconnect / permission / reconnect | Status / artifact |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pedal: identity unavailable | Play toggle | not_run | not_run | not_run | not_run | not_run | not_run | not_run |
| Pedal: identity unavailable | Hold and release | not_run | not_run | not_run | not_run | not_run | not_run | not_run |
| Pedal: identity unavailable | Rewind / fast-forward and tempo reset | not_run | not_run | not_run | not_run | not_run | not_run | not_run |
| Pedal: identity unavailable | Stop | not_run | not_run | not_run | not_run | not_run | not_run | not_run |
| Handmic/DPM: identity unavailable | Record / standby / stop | not_run | not_run | not_run | not_run | not_run | not_run | not_run |
| Handmic/DPM: identity unavailable | Correction navigation / EOL | not_run | not_run | not_run | not_run | not_run | not_run | not_run |
| Approved source pair: identities unavailable | Source switch and permitted output | not_run | not_run | not_run | not_run | not_run | not_run | not_run |
