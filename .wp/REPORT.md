# WAVE-TESTS

- Worktree: `/nvmetank1/projects/speakr/.claude/worktrees/wave-tests`
- Branch: `clinic/wave-tests`
- Assigned base: `8bf70d487d046d067a2ecce973395b028c8109ba`

The candidate inventory below comes from `git log --no-merges --cherry-pick --right-only` against each assigned `fork/clinic/par-…` ref. Patch-equivalence left 35 source commits. The dispositions compare their intent with the assigned base as well as their literal patches. Selected changes were cherry-picked or reconstructed where the current templates, test fixtures, or route contracts had changed.

## Package disposition

- **J-273dc4 — dropped.** `641fa8c31`: the base already dismisses the vocabulary review with the current target locators and provides a `defineAsyncComponent` stub.
- **J-2e7e7d — landed.** `8747c21b5` removes the second author-pool membership insert from the live-handoff fixture. Dropped `ff3b4aa4b` because the base already guards draft protection and the SB send review has its own protection UI. Dropped `dd509b7f0` because SB-01–04 put the confirmed destination in the saved review and use the configured automatic routing on mobile. Dropped `39467593c` because HD-01 already exercises the profile menu at 768 px, and the recipient-choice browser cases assert the recorder-only screen on mobile. Dropped `f07864920` because save-on-exit already waits for the review view.
- **J-35e148 — landed.** Adapted `e1b5d56b0` to the current recordings card. Active processing retains the existing text-status label and adds the queued/running phase. Failed processing retains the existing explicit failure label. Dropped `707d879e1` because the recordings list is desktop-only. Dropped `443cf40be` because the current test waits for the actual send-shortcut control; the old result-count locator is gone.
- **J-6df12b — landed.** From `9ff459ee9`, supplied the active editor state for the finish shortcut and kept the positive checked-ID assertion without changing the base's open-selection contract. From `fe642fada`, carried over the API assertion that the viewer cannot correct. The direct editor/hash and isolation checks already exist. From `1471d716d`, used the dictation's processing navigation control after opening the current single-action row. Dropped the superseded row and navigation expectations. Dropped `282fee593` because private notes already use an isolated server.
- **J-75b99e — dropped.** `53bc82e7c`: the browser notification test already has a distinct basename. `e9455ff46`: the old P-144 progress hash does not describe the assigned base; the manifest is recomputed from the current specification progress. `43fc6bec7`: finish output already skips preference loading; the old recorder controls, upload signature and optional fake-Vue hooks do not match the current Ploudrli flow and fixtures. `0ffb9f320`: the accessible vocabulary cell name and the default author-pool/browser selection assertions already exist. `007422c0f`: SB already saves desktop recordings as drafts before review and guards submission with confirmed metadata; the old direct-send state machine is superseded. `58bfe8cca`: the vocabulary page is desktop-only.
- **J-8d19d6 — dropped.** `85a6d6380`: the base already limits local file actions to desktop and requires a selected recording type before upload. `03724b702`: the older pre-save routing-availability UI is superseded. The current SB flow distinguishes preflight guidance, confirmed draft routing, and submission receipts.
- **J-b8996d — landed.** From `4b5527928`, kept the file-control capture at the reachable 768 px desktop boundary and retained the audio/text import assertions with the train's waits. The installed 390 px recorder-only assertion stays. The lazy recorder-only module and route guard are already wired in the base. Dropped `2e1e6fe9a` because the shell navigation already tests 768 px.
- **J-b9f8f8 — landed.** Reconciled `3a67fbdce` with the current editor. Writable refresh requests missing alignment only after metadata loads for the exact current audio source. The read-only initial load, explicit reload, and after-save contracts are covered. Applied the intent of `827516dc6` to the 768 px file-control capture. Dropped `6a2c907ed` because the base already asserts the absence of the old correction document and verifies the visible, editable word-editor text control.
- **J-bd2ad9 — landed.** From `d4495452e`, verified the explicit recorder destination after clicking the refusal link. The base already renders this hint within the branded error page and preserves JSON refusals. From `d7dbef70f`, kept the output-view readiness assertion after dismissing the review. The stricter live read-aloud textarea assertions still describe the base. Dropped `dbb5ed4dc` because the author-pool fix is covered by J-2e7e7d. Dropped `47ead2ecd` because self-correction without a staff pool and its file preflight are implemented and tested. Dropped `5b355988f` because the current desktop receipt already keeps the link and the browser test follows it. Dropped `955d917cb` because the current desktop authorization/UI proof and worklist case label cover the surviving behavior. The additional mobile captures depended on bypassing the recorder-only shell.
- **J-ce531c — dropped.** `1c66a4b56` and `708ba1509` already match the current login classes for both email and password.
- **J-f3363f — dropped.** `beb2b9a9e`: the recorder review and destination follow SB-01–04. The mobile recipient and live-picker browser paths already follow Q-MOBILE and keep their supported desktop coverage.

No upstream test files or assertions were deleted or rewritten. No separate SA feature-removal commit remained in the candidate inventory. The spec's `clinic-spec/PROGRESS.md` and its build-manifest entry were updated.

## Integration commits

- `efef00478` clinic(J-2e7e7d) — seed live handoff author membership once.
- `a1122bd4a` clinic(J-b9f8f8) — wait for current audio before requesting alignment.
- `565219aa3` clinic(J-35e148) — show queued and running transcription phases on recording rows.
- `a28f372ed` clinic(J-6df12b) — verify current editor, worklist and processing navigation.
- `ab62ff2d1` clinic(J-b8996d) — cover the narrow desktop editor file controls.
- `0127f1c38` clinic(J-b9f8f8) — center the file controls at the desktop breakpoint.
- `ba3c5b6e8` clinic(J-bd2ad9) — verify recorder refusal and output navigation destinations.
- `899c9bd2e` clinic(J-b9f8f8) — test media readiness through reload and save.
- `b9f22f41e` clinic(WAVE-TESTS) — record reconciliation and refresh the progress hash.

## Checks

The brief limits gates to changed-file JavaScript syntax, clinic UI Vitest, focused pytest, and the specification verifier. Full Python, CSS build, dependency installation, standalone npm test, OCR, and staging gates were outside this run.

### JavaScript syntax

The six commands below exited 0 with empty output.

```sh
rtk node --check static/js/clinic/compose-correction.js
rtk node --check static/js/clinic/compose-recordings.js
rtk node --check static/js/clinic/correction-alignment-ui.js
rtk node --check tests/clinic/ui/compose-correction.test.js
rtk node --check tests/clinic/ui/list-references.test.js
rtk node --check tests/clinic/ui/par-open-lease.test.js
```

### Vitest

The first run exposed three alignment tests that did not exercise a loaded media element after the writable refresh. Commit `899c9bd2e` models that lifecycle and preserves the read-only open, reload, and save assertions. The successful retry follows.

`rtk npx vitest run tests/clinic/ui` (exit 0)

```text
 RUN  v2.1.9 /nvmetank1/projects/speakr/.claude/worktrees/wave-tests
 ✓ tests/clinic/ui/correction-toolbar-ui.test.js (27 tests) 24ms
 ✓ tests/clinic/ui/alignment-binding.test.js (49 tests) 56ms
 ✓ tests/clinic/ui/ui-api-client.test.js (23 tests) 31ms
 ✓ tests/clinic/ui/worklist-filters-ui.test.js (12 tests) 15ms
 ✓ tests/clinic/ui/preferences-panel.test.js (13 tests) 22ms
 ✓ tests/clinic/ui/columns-ui.test.js (17 tests) 19ms
 ✓ tests/clinic/ui/voice-commands-ui.test.js (11 tests) 14ms
 ✓ tests/clinic/ui/regex-ui.test.js (14 tests) 13ms
 ✓ tests/clinic/ui/clipboard-ui.test.js (19 tests) 25ms
 ✓ tests/clinic/ui/grants-ui.test.js (14 tests) 25ms
 ✓ tests/clinic/ui/vocabulary-ui.test.js (30 tests) 34ms
 ✓ tests/clinic/ui/vocabulary-review-ui.test.js (19 tests) 34ms
 ✓ tests/clinic/ui/worklist-ui.test.js (22 tests) 22ms
 ✓ tests/clinic/ui/worklist-refresh-ui.test.js (15 tests) 24ms
 ✓ tests/clinic/ui/v8-alignment-ui.test.js (18 tests) 48ms
 ✓ tests/clinic/ui/recordings-v8-look.test.js (15 tests) 21ms
 ✓ tests/clinic/ui/v8-word-highlight.test.js (19 tests) 91ms
 ✓ tests/clinic/ui/recordings-ui.test.js (53 tests) 35ms
 ✓ tests/clinic/ui/lease-ui.test.js (17 tests) 39ms
 ✓ tests/clinic/ui/compose-archive.test.js (16 tests) 21ms
 ✓ tests/clinic/ui/templates-ui.test.js (26 tests) 248ms
 ✓ tests/clinic/ui/compose-vocabulary.test.js (18 tests) 71ms
 ✓ tests/clinic/ui/correction-waveform-controls.test.js (7 tests) 21ms
 ✓ tests/clinic/ui/compose-admin-pools.test.js (31 tests) 42ms
 ✓ tests/clinic/ui/compose-authors.test.js (17 tests) 29ms
 ✓ tests/clinic/ui/clinic-recorder-adapter.test.js (17 tests) 86ms
 ✓ tests/clinic/ui/compose-asr-profiles.test.js (19 tests) 39ms
 ✓ tests/clinic/ui/asr-profiles-ui.test.js (17 tests) 17ms
 ✓ tests/clinic/ui/compose-import.test.js (38 tests) 43ms
 ✓ tests/clinic/ui/compose-users.test.js (18 tests) 25ms
 ✓ tests/clinic/ui/compose-settings.test.js (12 tests) 30ms
 ✓ tests/clinic/ui/repeat-transcription.test.js (41 tests) 66ms
 ✓ tests/clinic/ui/compose-activity.test.js (53 tests) 60ms
 ✓ tests/clinic/ui/compose-output.test.js (46 tests) 108ms
 ✓ tests/clinic/ui/live-session-ui.test.js (13 tests) 13ms
 ✓ tests/clinic/ui/compose-offline.test.js (28 tests) 267ms
 ✓ tests/clinic/ui/audio-markers-ui.test.js (9 tests) 16ms
 ✓ tests/clinic/ui/audio-edit-ui.test.js (12 tests) 20ms
 ✓ tests/clinic/ui/worklist-layout-ui.test.js (10 tests) 17ms
 ✓ tests/clinic/ui/correction-modes-ui.test.js (14 tests) 31ms
 ✓ tests/clinic/ui/correction-editor-ui.test.js (15 tests) 41ms
 ✓ tests/clinic/ui/compose-resources.test.js (12 tests) 19ms
 ✓ tests/clinic/ui/preferences-ui.test.js (10 tests) 20ms
 ✓ tests/clinic/ui/acceptance-policy-ui.test.js (13 tests) 29ms
 ✓ tests/clinic/ui/correction-waveform-ui.test.js (11 tests) 46ms
 ✓ tests/clinic/ui/correction-alignment-ui.test.js (8 tests) 16ms
 ✓ tests/clinic/ui/correction-document-ui.test.js (7 tests) 21ms
 ✓ tests/clinic/ui/compose-live.test.js (37 tests) 31ms
 ✓ tests/clinic/ui/directory-ui.test.js (13 tests) 15ms
 ✓ tests/clinic/ui/compose-settings-pedal-consent.test.js (9 tests) 12ms
 ✓ tests/clinic/ui/voice-consent-ui.test.js (8 tests) 14ms
 ✓ tests/clinic/ui/accounts-ui.test.js (15 tests) 13ms
 ✓ tests/clinic/ui/offline-crypto-ui.test.js (12 tests) 35ms
 ✓ tests/clinic/ui/offline-store-ui.test.js (13 tests) 41ms
 ✓ tests/clinic/ui/correction-save-ui.test.js (11 tests) 41ms
 ✓ tests/clinic/ui/categories-ui.test.js (12 tests) 15ms
 ✓ tests/clinic/ui/compose-review.test.js (48 tests) 67ms
 ✓ tests/clinic/ui/compose-worklist.test.js (31 tests) 108ms
 ✓ tests/clinic/ui/key-bindings-ui.test.js (6 tests) 17ms
 ✓ tests/clinic/ui/par-pedal-replay.test.js (8 tests) 13ms
 ✓ tests/clinic/ui/jobs-ui.test.js (10 tests) 17ms
 ✓ tests/clinic/ui/compose-worklist-open.test.js (13 tests) 34ms
 ✓ tests/clinic/ui/playback-gain-ui.test.js (9 tests) 24ms
 ✓ tests/clinic/ui/recorder-phases-ui.test.js (10 tests) 15ms
 ✓ tests/clinic/ui/compose-commands-templates.test.js (12 tests) 117ms
 ✓ tests/clinic/ui/workflow-actions-ui.test.js (10 tests) 11ms
 ✓ tests/clinic/ui/record-level-ui.test.js (6 tests) 9ms
stdout | tests/clinic/ui/clinic-recorder-clock.test.js > useAudio clinic recording clock > accumulates subsecond active segments on the same recorder, ignoring pauses and wall-clock jumps
[WakeLock] Acquired - screen will stay awake during recording
[WakeLock] Released
stdout | tests/clinic/ui/clinic-recorder-clock.test.js > useAudio clinic recording clock > asks for consent before capture and stops if the recorder view has closed
[WakeLock] Acquired - screen will stay awake during recording
[WakeLock] Released
stdout | tests/clinic/ui/clinic-recorder-clock.test.js > useAudio clinic recording clock > snapshots elapsed time when stopped between display ticks and then freezes
[WakeLock] Acquired - screen will stay awake during recording
[WakeLock] Released
stdout | tests/clinic/ui/clinic-recorder-clock.test.js > useAudio clinic recording clock > includes the prior time when continuing a recovered stock server session in clinic mode
[Recording] Resuming server session recovered-session from chunk 4
[WakeLock] Acquired - screen will stay awake during recording
[WakeLock] Released
stdout | tests/clinic/ui/clinic-recorder-clock.test.js > useAudio clinic recording clock > warns once and enforces the active-time cap at 60 displayed seconds
[WakeLock] Acquired - screen will stay awake during recording
[WakeLock] Released
stdout | tests/clinic/ui/clinic-recorder-clock.test.js > useAudio clinic recording clock > warns once and enforces the active-time cap at 62 displayed seconds
[WakeLock] Acquired - screen will stay awake during recording
stdout | tests/clinic/ui/clinic-recorder-clock.test.js > useAudio clinic recording clock > warns once and enforces the active-time cap at 62 displayed seconds
[WakeLock] Released
 ✓ tests/clinic/ui/clinic-recorder-clock.test.js (6 tests) 25ms
 ✓ tests/clinic/ui/compose-jobs.test.js (19 tests) 24ms
 ✓ tests/clinic/ui/persistence-gate.test.js (13 tests) 19ms
 ✓ tests/clinic/ui/richtext-editor-ui.test.js (10 tests) 12ms
 ✓ tests/clinic/ui/dictation-protection-ui.test.js (11 tests) 13ms
 ✓ tests/clinic/ui/par-history-shortcut.test.js (6 tests) 17ms
 ✓ tests/clinic/ui/v8-worklist-prototype.test.js (19 tests) 26ms
 ✓ tests/clinic/ui/compose-detail.test.js (28 tests) 39ms
 ✓ tests/clinic/ui/pedal-ui.test.js (22 tests) 46ms
 ✓ tests/clinic/ui/v8-save-contract.test.js (23 tests) 206ms
 ✓ tests/clinic/ui/par-worklist-layout.test.js (8 tests) 25ms
 ✓ tests/clinic/ui/vox-gate.test.js (5 tests) 29ms
 ✓ tests/clinic/ui/account-pages.test.js (5 tests) 29ms
 ✓ tests/clinic/ui/ui-token-contract.test.js (7 tests) 9ms
 ✓ tests/clinic/ui/list-views-visual.test.js (8 tests) 15ms
 ✓ tests/clinic/ui/v8-profile-offline-login.test.js (12 tests) 16ms
 ✓ tests/clinic/ui/dictation-properties-ui.test.js (10 tests) 11ms
 ✓ tests/clinic/ui/p04-submit-draft.test.js (18 tests) 149ms
 ✓ tests/clinic/ui/compose-correction.test.js (58 tests) 361ms
 ✓ tests/clinic/ui/history-ui.test.js (9 tests) 11ms
 ✓ tests/clinic/ui/audit-live-capture.test.js (9 tests) 440ms
 ✓ tests/clinic/ui/playback-tempo-ui.test.js (8 tests) 18ms
 ✓ tests/clinic/ui/pools-ui.test.js (8 tests) 21ms
 ✓ tests/clinic/ui/worklist-roles.test.js (8 tests) 38ms
 ✓ tests/clinic/ui/tooltip.test.js (10 tests) 9ms
 ✓ tests/clinic/ui/par-worklist-filters.test.js (4 tests) 11ms
 ✓ tests/clinic/ui/takeover-and-rowfilter.test.js (7 tests) 152ms
 ✓ tests/clinic/ui/par-review-marker-editor.test.js (9 tests) 34ms
 ✓ tests/clinic/ui/par-open-dispatch.test.js (9 tests) 24ms
 ✓ tests/clinic/ui/pedal-webhid.test.js (3 tests) 11ms
 ✓ tests/clinic/ui/admin-pool-lead.test.js (10 tests) 22ms
 ✓ tests/clinic/ui/workflow-contract-v130.test.js (12 tests) 10ms
 ✓ tests/clinic/ui/par-open-lease.test.js (6 tests) 34ms
stdout | tests/clinic/ui/worklist-load-states.test.js
You are running a development build of Vue.
Make sure to use the production build (*.prod.js) when deploying for production.
 ✓ tests/clinic/ui/par-own-enrollment.test.js (4 tests) 18ms
 ✓ tests/clinic/ui/handmic-webhid.test.js (18 tests) 484ms
 ✓ tests/clinic/ui/par-metadata-fields.test.js (4 tests) 6ms
 ✓ tests/clinic/ui/v8-schreibplatz.test.js (12 tests) 11ms
 ✓ tests/clinic/ui/arbeitsseiten-v8.test.js (22 tests) 14ms
 ✓ tests/clinic/ui/compose-recordings.test.js (6 tests) 14ms
 ✓ tests/clinic/ui/context-bind-ui.test.js (24 tests) 16ms
 ✓ tests/clinic/ui/wfb-finish-options.test.js (7 tests) 11ms
 ✓ tests/clinic/ui/compose-resources-presentation.test.js (6 tests) 16ms
 ✓ tests/clinic/ui/wfb-acceptance-scopes.test.js (6 tests) 11ms
 ✓ tests/clinic/ui/vocabulary-family-v8.test.js (4 tests) 10ms
 ✓ tests/clinic/ui/compose-scoped-views.test.js (9 tests) 11ms
 ✓ tests/clinic/ui/assign-ui.test.js (11 tests) 12ms
 ✓ tests/clinic/ui/compose-recording.test.js (116 tests) 571ms
 ✓ tests/clinic/ui/par-training-capability.test.js (3 tests) 6ms
 ✓ tests/clinic/ui/v8-verwaltung-content.test.js (11 tests) 12ms
 ✓ tests/clinic/ui/caution-words.test.js (5 tests) 8ms
 ✓ tests/clinic/ui/worklist-load-states.test.js (1 test) 222ms
 ✓ tests/clinic/ui/workflow-actions-v8-130.test.js (4 tests) 9ms
 ✓ tests/clinic/ui/correction-recognition-marks.test.js (6 tests) 21ms
 ✓ tests/clinic/ui/compose-ops-v8.test.js (14 tests) 10ms
 ✓ tests/clinic/ui/history-labels.test.js (3 tests) 7ms
 ✓ tests/clinic/ui/dictation-choices.test.js (3 tests) 10ms
 ✓ tests/clinic/ui/list-safe-headings.test.js (4 tests) 6ms
 ✓ tests/clinic/ui/correction-player-position.test.js (5 tests) 6ms
 ✓ tests/clinic/ui/ui-api-client-codes.test.js (17 tests) 11ms
 ✓ tests/clinic/ui/recorder-only.test.js (10 tests) 107ms
 ✓ tests/clinic/ui/asr-consent-v8.test.js (4 tests) 9ms
 ✓ tests/clinic/ui/list-references.test.js (4 tests) 13ms
 ✓ tests/clinic/ui/correction-constituents-v8.test.js (2 tests) 7ms
 ✓ tests/clinic/ui/compose-command-catalog.test.js (1 test) 4ms
 ✓ tests/clinic/ui/par-worklist-refresh.test.js (3 tests) 32ms
 ✓ tests/clinic/ui/clinic-recording-formats.test.js (1 test) 3ms
 ✓ tests/clinic/ui/par-worklist-search.test.js (4 tests) 13ms
 ✓ tests/clinic/ui/neu-one-button.test.js (3 tests) 25ms
 ✓ tests/clinic/ui/par-source-boundary.test.js (8 tests) 19ms
 ✓ tests/clinic/ui/no-auto-open-last-recording.test.js (3 tests) 28ms
 ✓ tests/clinic/ui/par-asr-skip.test.js (4 tests) 30ms
 ✓ tests/clinic/ui/par-recognition-choice.test.js (2 tests) 26ms
 ✓ tests/clinic/ui/v8-peaks-wiring.test.js (4 tests) 18ms
 ✓ tests/clinic/ui/discovery.test.js (2 tests) 3ms
 ✓ tests/clinic/ui/processing-state.test.js (6 tests) 7ms
 ✓ tests/clinic/ui/v8-small-fixes.test.js (3 tests) 15ms
 ✓ tests/clinic/ui/recordings-text-pruefen.test.js (1 test) 6ms
 ✓ tests/clinic/ui/session-transport-ui.test.js (8 tests) 21ms
 Test Files  145 passed (145)
      Tests  2036 passed (2036)
   Start at  18:26:58
   Duration  4.05s (transform 24.00s, setup 0ms, collect 93.92s, tests 6.53s, environment 37ms, prepare 15.09s)
```

### Focused Python and browser tests

`rtk venv/bin/python -m pytest tests/clinic/browser/test_mobile_recorder_only.py tests/clinic/browser/test_recordings_text_pruefen.py tests/clinic/browser/test_v8_139_processing.py tests/clinic/test_audit_live_handoff_browser.py tests/clinic/test_wp_mount_correction.py tests/clinic/test_wp_v8_130_release_browser.py -q -p no:cacheprovider -n 4 --dist loadfile --timeout=180` (exit 0)

```text
bringing up nodes...
bringing up nodes...

........................................................................ [ 50%]
........................................................................ [100%]ℹ️  Inquire Mode: Disabled (set ENABLE_INQUIRE_MODE=true to enable)
ℹ️  Auto-deletion: Disabled (set ENABLE_AUTO_DELETION=true to enable)
ℹ️  User deletion: Enabled (all users can delete their recordings)
ℹ️  Video retention: Disabled (video uploads extract audio only)
2026-11-29 18:26:20,150 - src.utils.proxy - WARNING - X-Forwarded-For/-Proto/-Host are trusted from any client (TRUSTED_PROXY_HOPS=1, TRUSTED_PROXIES unset). Behind a reverse proxy, set TRUSTED_PROXIES to its address or network; with no proxy in front of Speakr, set TRUSTED_PROXY_HOPS=0.
2026-11-29 18:26:20,150 - src.app - INFO - Session cookies are NOT marked Secure. Set SESSION_COOKIE_SECURE=true for production HTTPS deployments.
2026-11-29 18:26:20,360 - src.services.llm - INFO - LLM client configured: read_timeout=600s, connect_timeout=30.0s, write_timeout=30.0s, max_retries=2
2026-11-29 18:26:20,642 - src.services.job_queue - INFO - FairJobQueue initialized: 0 transcription workers, 0 summary workers
2026-11-29 18:26:21,172 - src.app - INFO - SQLite WAL mode enabled for better concurrency
2026-11-29 18:26:21,172 - src.app - INFO - Removed world read access from /tmp/speakr_pytest_tdip54sn/test.db
2026-11-29 18:26:21,320 - src.app - INFO - Applied one-shot migration '0002_backfill_recording_updated_at'
2026-11-29 18:26:21,349 - src.app - INFO - Updated order values for 0 existing tag associations
2026-11-29 18:26:21,350 - src.app - INFO - meeting_date already in DATETIME format, skipping migration
2026-11-29 18:26:21,356 - src.app - INFO - Created unique index ix_user_sso_subject on user.sso_subject
2026-11-29 18:26:21,358 - src.app - INFO - Created index ix_recording_user_file_hash on recording (user_id, file_hash)
2026-11-29 18:26:21,369 - src.app - INFO - Applied one-shot migration 'v8_146_notice_handoff'
2026-11-29 18:26:21,371 - src.app - INFO - Initialized default transcript_length_limit setting
2026-11-29 18:26:21,373 - src.app - INFO - Initialized default default_storage_quota_mb setting
2026-11-29 18:26:21,374 - src.app - INFO - Initialized default max_file_size_mb setting
2026-11-29 18:26:21,375 - src.app - INFO - Initialized default login_max_failed_attempts setting
2026-11-29 18:26:21,376 - src.app - INFO - Initialized default login_lockout_minutes setting
2026-11-29 18:26:21,377 - src.app - INFO - Initialized default max_audio_only_video_size_mb setting
2026-11-29 18:26:21,378 - src.app - INFO - Initialized default asr_timeout_seconds setting
2026-11-29 18:26:21,380 - src.app - INFO - Initialized admin_default_summary_prompt setting
2026-11-29 18:26:21,381 - src.app - INFO - Initialized admin_default_title_prompt setting
2026-11-29 18:26:21,383 - src.app - INFO - Initialized admin_default_contextual_speaker_prompt setting
2026-11-29 18:26:21,383 - src.app - INFO - Initialized recording_disclaimer setting
2026-11-29 18:26:21,384 - src.app - INFO - Initialized upload_disclaimer setting
2026-11-29 18:26:21,385 - src.app - INFO - Initialized custom_banner setting
2026-11-29 18:26:21,386 - src.app - INFO - Initialized disable_auto_summarization setting
2026-11-29 18:26:21,387 - src.app - INFO - Initialized disable_auto_translation setting
2026-11-29 18:26:21,388 - src.app - INFO - Initialized admin_default_hotwords setting
2026-11-29 18:26:21,389 - src.app - INFO - Initialized admin_default_initial_prompt setting
2026-11-29 18:26:21,390 - src.app - INFO - Initialized enable_folders setting
2026-11-29 18:26:21,391 - src.app - INFO - Initialized default_timezone setting
2026-11-29 18:26:21,392 - src.app - INFO - Initialized permission_create_groups setting
2026-11-29 18:26:21,393 - src.app - INFO - Initialized audit_log_notice_dismissed setting
2026-11-29 18:26:21,394 - src.app - INFO - Initialized users_can_delete setting
2026-11-29 18:26:21,395 - src.app - INFO - Initialized enable_auto_deletion setting
2026-11-29 18:26:21,396 - src.app - INFO - Initialized global_retention_days setting
2026-11-29 18:26:21,397 - src.app - INFO - Initialized deletion_mode setting
2026-11-29 18:26:21,398 - src.app - INFO - Initialized recording_tombstone_days setting
2026-11-29 18:26:21,399 - src.app - INFO - Initialized video_retention setting
2026-11-29 18:26:21,400 - src.app - INFO - Initialized video_passthrough_asr setting
2026-11-29 18:26:21,401 - src.app - INFO - Initialized asr_async_jobs setting
2026-11-29 18:26:21,402 - src.app - INFO - Initialized help_center_url setting
2026-11-29 18:26:21,403 - src.app - INFO - Initialized help_center_label setting
2026-11-29 18:26:21,404 - src.app - INFO - Initialized default_ui_theme setting
2026-11-29 18:26:21,405 - src.app - INFO - Initialized default_color_scheme setting
2026-11-29 18:26:21,406 - src.app - INFO - Initialized default_audio_player_position setting
2026-11-29 18:26:21,407 - src.app - INFO - Initialized max_concurrent_uploads setting
2026-11-29 18:26:21,408 - src.app - INFO - Initialized session_idle_timeout_minutes setting
2026-11-29 18:26:21,409 - src.app - INFO - Initialized api_query_tokens_enabled setting
2026-11-29 18:26:21,409 - src.app - INFO - Initialized sso_api_tokens_enabled setting
2026-11-29 18:26:21,410 - src.app - INFO - Initialized sso_api_allowed_clients setting
2026-11-29 18:26:21,411 - src.app - INFO - Initialized sso_api_exchange_clients setting
2026-11-29 18:26:21,412 - src.app - INFO - Initialized sso_api_scopes setting
2026-11-29 18:26:21,413 - src.app - INFO - Initialized sso_api_client_scopes setting
2026-11-29 18:26:21,414 - src.app - INFO - Initialized sso_api_client_names setting
2026-11-29 18:26:21,415 - src.app - INFO - Initialized audit_log_enabled setting
2026-11-29 18:26:21,416 - src.app - INFO - Initialized audit_log_retention_days setting
2026-11-29 18:26:21,417 - src.app - INFO - Initialized audit_log_store_ip setting
2026-11-29 18:26:21,418 - src.app - INFO - Initialized audit_log_record_views setting
2026-11-29 18:26:21,431 - src.app - INFO - Applied one-shot migration '0001_normalize_transcription_language'
2026-11-29 18:26:21,436 - src.app - INFO - Linked transcript speakers to saved speakers in 0 recording(s)
2026-11-29 18:26:21,436 - src.app - INFO - Applied one-shot migration '0003_link_transcript_speakers'
2026-11-29 18:26:21,437 - src.app - INFO - Applied one-shot migration '0004_remove_orphaned_speaker_rows'
2026-11-29 18:26:21,437 - src.app - INFO - Applied one-shot migration '0005_clear_stale_session_links'
2026-11-29 18:26:21,438 - src.app - INFO - Applied one-shot migration '0006_folder_group_name_index'
2026-11-29 18:26:21,445 - src.app - INFO - Applied one-shot migration '0008_remove_generic_speaker_labels'
2026-11-29 18:26:21,446 - src.app - INFO - Applied one-shot migration '0010_clear_ended_session_text'
2026-11-29 18:26:21,453 - src.app - INFO - LLM client initialized:  / 
2026-11-29 18:26:21,454 - src.app - INFO - === Speakr v0.11.1 Starting Up ===
2026-11-29 18:26:21,463 - src.services.transcription.registry - INFO - Initialized transcription connector: openai_whisper
2026-11-29 18:26:21,464 - src.services.transcription.registry - INFO - Capabilities: ['HOTWORDS', 'CHUNKING', 'INITIAL_PROMPT', 'LANGUAGE_DETECTION', 'TIMESTAMPS']
2026-11-29 18:26:21,464 - src.app - INFO - Transcription connector initialized: openai_whisper
2026-11-29 18:26:21,464 - src.app - INFO - Connector capabilities: ['HOTWORDS', 'CHUNKING', 'INITIAL_PROMPT', 'LANGUAGE_DETECTION', 'TIMESTAMPS']
2026-11-29 18:26:21,464 - src.app - INFO - Speaker diarization: NOT AVAILABLE (connector does not support it)
2026-11-29 18:26:21,684 - src.app - INFO - Set MAX_CONTENT_LENGTH to 1000MB (max_file_size_mb=250, max_audio_only_video_size_mb=1000)
2026-11-29 18:26:21,685 - src.app - INFO - Singleton 'speakr.job_queue_owner': this process holds it
2026-11-29 18:26:21,688 - src.services.job_queue - INFO - Started 0 transcription workers, 0 summary workers, 0 index workers and 0 convert workers
2026-11-29 18:26:21,697 - src.app - INFO - Job queues started: transcription (0 workers, 0 queued), summary (0 workers, 0 queued), index (0 workers, 0 queued), convert (0 workers, 0 queued)
2026-11-29 18:26:21,697 - src.app - INFO - Singleton 'speakr.auto_deletion_owner': this process holds it
2026-11-29 18:26:21,698 - src.app - INFO - Archival scheduler started - will run daily at 2:00 AM
2026-11-29 18:26:21,698 - src.app - INFO - Archival scheduler initialized - running daily at 2:00 AM
2026-11-29 18:26:21,698 - src.app - INFO - Next archival scheduled for: 2026-11-30 02:00:00 (in 7.6 hours)
2026-11-29 18:26:21,698 - src.app - INFO - Singleton 'speakr.session_cleanup_owner': this process holds it
2026-11-29 18:26:21,698 - src.app - INFO - Recording-session cleanup scheduler started (interval=3600s)
2026-11-29 18:26:21,698 - src.app - INFO - ✅ Recording-session cleanup scheduler initialized
2026-11-29 18:26:21,699 - src.app - INFO - Singleton 'speakr.voice_embedding_check_owner': this process holds it
2026-11-29 18:26:21,699 - src.app - INFO - Voice embedding check disabled (DISABLE_VOICE_EMBEDDING_CHECK=true)

144 passed in 242.52s (0:04:02)
```

### Narrow desktop and recorder-only captures

The separate file round-trip run enabled its screenshot and DOM evidence path. The synthetic artifacts are in `/tmp/ploudrli-wave-tests.WGHbA9cr/artifacts`.

`rtk venv/bin/python -m pytest tests/clinic/test_wp_mount_correction.py::test_dictation_files_round_trip -q -p no:cacheprovider -n 4 --dist loadfile --timeout=180` (exit 0)

```text
bringing up nodes...
bringing up nodes...

.                                                                        [100%]ℹ️  Inquire Mode: Disabled (set ENABLE_INQUIRE_MODE=true to enable)
ℹ️  Auto-deletion: Disabled (set ENABLE_AUTO_DELETION=true to enable)
ℹ️  User deletion: Enabled (all users can delete their recordings)
ℹ️  Video retention: Disabled (video uploads extract audio only)
2026-11-29 18:29:32,974 - src.utils.proxy - WARNING - X-Forwarded-For/-Proto/-Host are trusted from any client (TRUSTED_PROXY_HOPS=1, TRUSTED_PROXIES unset). Behind a reverse proxy, set TRUSTED_PROXIES to its address or network; with no proxy in front of Speakr, set TRUSTED_PROXY_HOPS=0.
2026-11-29 18:29:32,974 - src.app - INFO - Session cookies are NOT marked Secure. Set SESSION_COOKIE_SECURE=true for production HTTPS deployments.
2026-11-29 18:29:33,206 - src.services.llm - INFO - LLM client configured: read_timeout=600s, connect_timeout=30.0s, write_timeout=30.0s, max_retries=2
2026-11-29 18:29:33,360 - src.services.job_queue - INFO - FairJobQueue initialized: 0 transcription workers, 0 summary workers
2026-11-29 18:29:33,806 - src.app - INFO - SQLite WAL mode enabled for better concurrency
2026-11-29 18:29:33,806 - src.app - INFO - Removed world read access from /tmp/speakr_pytest_jem7k8v3/test.db
2026-11-29 18:29:33,960 - src.app - INFO - Applied one-shot migration '0002_backfill_recording_updated_at'
2026-11-29 18:29:33,985 - src.app - INFO - Updated order values for 0 existing tag associations
2026-11-29 18:29:33,985 - src.app - INFO - meeting_date already in DATETIME format, skipping migration
2026-11-29 18:29:33,990 - src.app - INFO - Created unique index ix_user_sso_subject on user.sso_subject
2026-11-29 18:29:33,991 - src.app - INFO - Created index ix_recording_user_file_hash on recording (user_id, file_hash)
2026-11-29 18:29:33,999 - src.app - INFO - Applied one-shot migration 'v8_146_notice_handoff'
2026-11-29 18:29:34,001 - src.app - INFO - Initialized default transcript_length_limit setting
2026-11-29 18:29:34,002 - src.app - INFO - Initialized default default_storage_quota_mb setting
2026-11-29 18:29:34,003 - src.app - INFO - Initialized default max_file_size_mb setting
2026-11-29 18:29:34,004 - src.app - INFO - Initialized default login_max_failed_attempts setting
2026-11-29 18:29:34,005 - src.app - INFO - Initialized default login_lockout_minutes setting
2026-11-29 18:29:34,006 - src.app - INFO - Initialized default max_audio_only_video_size_mb setting
2026-11-29 18:29:34,007 - src.app - INFO - Initialized default asr_timeout_seconds setting
2026-11-29 18:29:34,008 - src.app - INFO - Initialized admin_default_summary_prompt setting
2026-11-29 18:29:34,009 - src.app - INFO - Initialized admin_default_title_prompt setting
2026-11-29 18:29:34,010 - src.app - INFO - Initialized admin_default_contextual_speaker_prompt setting
2026-11-29 18:29:34,011 - src.app - INFO - Initialized recording_disclaimer setting
2026-11-29 18:29:34,011 - src.app - INFO - Initialized upload_disclaimer setting
2026-11-29 18:29:34,012 - src.app - INFO - Initialized custom_banner setting
2026-11-29 18:29:34,013 - src.app - INFO - Initialized disable_auto_summarization setting
2026-11-29 18:29:34,014 - src.app - INFO - Initialized disable_auto_translation setting
2026-11-29 18:29:34,015 - src.app - INFO - Initialized admin_default_hotwords setting
2026-11-29 18:29:34,016 - src.app - INFO - Initialized admin_default_initial_prompt setting
2026-11-29 18:29:34,016 - src.app - INFO - Initialized enable_folders setting
2026-11-29 18:29:34,017 - src.app - INFO - Initialized default_timezone setting
2026-11-29 18:29:34,018 - src.app - INFO - Initialized permission_create_groups setting
2026-11-29 18:29:34,019 - src.app - INFO - Initialized audit_log_notice_dismissed setting
2026-11-29 18:29:34,019 - src.app - INFO - Initialized users_can_delete setting
2026-11-29 18:29:34,020 - src.app - INFO - Initialized enable_auto_deletion setting
2026-11-29 18:29:34,021 - src.app - INFO - Initialized global_retention_days setting
2026-11-29 18:29:34,022 - src.app - INFO - Initialized deletion_mode setting
2026-11-29 18:29:34,023 - src.app - INFO - Initialized recording_tombstone_days setting
2026-11-29 18:29:34,024 - src.app - INFO - Initialized video_retention setting
2026-11-29 18:29:34,024 - src.app - INFO - Initialized video_passthrough_asr setting
2026-11-29 18:29:34,025 - src.app - INFO - Initialized asr_async_jobs setting
2026-11-29 18:29:34,026 - src.app - INFO - Initialized help_center_url setting
2026-11-29 18:29:34,027 - src.app - INFO - Initialized help_center_label setting
2026-11-29 18:29:34,028 - src.app - INFO - Initialized default_ui_theme setting
2026-11-29 18:29:34,029 - src.app - INFO - Initialized default_color_scheme setting
2026-11-29 18:29:34,030 - src.app - INFO - Initialized default_audio_player_position setting
2026-11-29 18:29:34,031 - src.app - INFO - Initialized max_concurrent_uploads setting
2026-11-29 18:29:34,031 - src.app - INFO - Initialized session_idle_timeout_minutes setting
2026-11-29 18:29:34,032 - src.app - INFO - Initialized api_query_tokens_enabled setting
2026-11-29 18:29:34,033 - src.app - INFO - Initialized sso_api_tokens_enabled setting
2026-11-29 18:29:34,034 - src.app - INFO - Initialized sso_api_allowed_clients setting
2026-11-29 18:29:34,035 - src.app - INFO - Initialized sso_api_exchange_clients setting
2026-11-29 18:29:34,036 - src.app - INFO - Initialized sso_api_scopes setting
2026-11-29 18:29:34,036 - src.app - INFO - Initialized sso_api_client_scopes setting
2026-11-29 18:29:34,037 - src.app - INFO - Initialized sso_api_client_names setting
2026-11-29 18:29:34,038 - src.app - INFO - Initialized audit_log_enabled setting
2026-11-29 18:29:34,039 - src.app - INFO - Initialized audit_log_retention_days setting
2026-11-29 18:29:34,040 - src.app - INFO - Initialized audit_log_store_ip setting
2026-11-29 18:29:34,041 - src.app - INFO - Initialized audit_log_record_views setting
2026-11-29 18:29:34,054 - src.app - INFO - Applied one-shot migration '0001_normalize_transcription_language'
2026-11-29 18:29:34,057 - src.app - INFO - Linked transcript speakers to saved speakers in 0 recording(s)
2026-11-29 18:29:34,058 - src.app - INFO - Applied one-shot migration '0003_link_transcript_speakers'
2026-11-29 18:29:34,058 - src.app - INFO - Applied one-shot migration '0004_remove_orphaned_speaker_rows'
2026-11-29 18:29:34,059 - src.app - INFO - Applied one-shot migration '0005_clear_stale_session_links'
2026-11-29 18:29:34,059 - src.app - INFO - Applied one-shot migration '0006_folder_group_name_index'
2026-11-29 18:29:34,064 - src.app - INFO - Applied one-shot migration '0008_remove_generic_speaker_labels'
2026-11-29 18:29:34,065 - src.app - INFO - Applied one-shot migration '0010_clear_ended_session_text'
2026-11-29 18:29:34,071 - src.app - INFO - LLM client initialized:  / 
2026-11-29 18:29:34,071 - src.app - INFO - === Speakr v0.11.1 Starting Up ===
2026-11-29 18:29:34,078 - src.services.transcription.registry - INFO - Initialized transcription connector: openai_whisper
2026-11-29 18:29:34,078 - src.services.transcription.registry - INFO - Capabilities: ['TIMESTAMPS', 'CHUNKING', 'LANGUAGE_DETECTION', 'HOTWORDS', 'INITIAL_PROMPT']
2026-11-29 18:29:34,078 - src.app - INFO - Transcription connector initialized: openai_whisper
2026-11-29 18:29:34,078 - src.app - INFO - Connector capabilities: ['TIMESTAMPS', 'CHUNKING', 'LANGUAGE_DETECTION', 'HOTWORDS', 'INITIAL_PROMPT']
2026-11-29 18:29:34,078 - src.app - INFO - Speaker diarization: NOT AVAILABLE (connector does not support it)
2026-11-29 18:29:34,286 - src.app - INFO - Set MAX_CONTENT_LENGTH to 1000MB (max_file_size_mb=250, max_audio_only_video_size_mb=1000)
2026-11-29 18:29:34,286 - src.app - INFO - Singleton 'speakr.job_queue_owner': this process holds it
2026-11-29 18:29:34,289 - src.services.job_queue - INFO - Started 0 transcription workers, 0 summary workers, 0 index workers and 0 convert workers
2026-11-29 18:29:34,295 - src.app - INFO - Job queues started: transcription (0 workers, 0 queued), summary (0 workers, 0 queued), index (0 workers, 0 queued), convert (0 workers, 0 queued)
2026-11-29 18:29:34,295 - src.app - INFO - Singleton 'speakr.auto_deletion_owner': this process holds it
2026-11-29 18:29:34,296 - src.app - INFO - Archival scheduler started - will run daily at 2:00 AM
2026-11-29 18:29:34,296 - src.app - INFO - Archival scheduler initialized - running daily at 2:00 AM
2026-11-29 18:29:34,296 - src.app - INFO - Next archival scheduled for: 2026-11-30 02:00:00 (in 7.5 hours)
2026-11-29 18:29:34,296 - src.app - INFO - Singleton 'speakr.session_cleanup_owner': this process holds it
2026-11-29 18:29:34,296 - src.app - INFO - Recording-session cleanup scheduler started (interval=3600s)
2026-11-29 18:29:34,296 - src.app - INFO - ✅ Recording-session cleanup scheduler initialized
2026-11-29 18:29:34,297 - src.app - INFO - Singleton 'speakr.voice_embedding_check_owner': this process holds it
2026-11-29 18:29:34,297 - src.app - INFO - Voice embedding check disabled (DISABLE_VOICE_EMBEDDING_CHECK=true)

1 passed in 25.21s
```

### Specification verifier

`rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec` (exit 0)

```json
{
  "scope": "Specification/integrity only; not application, hardware, medical, KIS or parity validation.",
  "status": "passed",
  "passed_check_count": 1942,
  "errors": [],
  "counts": {
    "requirements": 177,
    "tests": 252,
    "original_parity_functions": 101,
    "original_behavior_tests": 101,
    "tasks": 27,
    "open_web_clause_conflicts": 13,
    "test_states": {
      "not_run": 252
    }
  },
  "product_tests_executed": false,
  "full_parity_validated": false,
  "production_approved": false
}
```

WP-REPORT: DONE — 11 packages reconciled, 6 landed and 5 dropped. All scoped checks passed.
