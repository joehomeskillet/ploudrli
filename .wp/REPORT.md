# TAIL-FEAT report

Worktree `.claude/worktrees/tail-feat`, branch `clinic/tail-feat`, base fork/dev `eb4f77431`. Not pushed.

## Packages

| package | result | reason | commits |
|---|---|---|---|
| P-047 | landed | `grants-ui.js` ACTIONS lacked delete/rename/priority/reassign/reopen although `policy.py` and the labels already had them. Cherry-picked with the browser action-matrix test. The test's review-page anchor `Revisionsnachweis` no longer exists on dev, so it now waits for the `Entscheidung` region. | 977ea149b, 6ce864d70 (source f7bc64b01) |
| P-127 | dropped (obsolete) | Builds on `attach_document` in `document_ingest.py`. SA-04 (8b6ff09a9, "retire attachment and external document intake") removed that function and its intake on purpose. | – (9866bf3e9) |
| P-156 | landed | Backend `/imports/devices` (`device_inventory_view.get_device_report_view`) and `/admin/agents` exist on dev, but the UI was missing. Re-applied on the current import view: the device panel (model filter, driver, capabilities) and station register/enable. Dev's title `Import`, file inventory, device send and firmware panels stay. The device panel has its own empty text `devicesEmpty`. `clinicImportUser` is now passed in `app.modular.js` and `index.html`. | 6feb92c4e (source 7886086fb) |
| P-213 | landed | PAR-COR-009 requires reserving a phrase for later vocabulary review, and a proposal is not a published entry. Dev only had a direct "Markierten Text hinzufügen" to the own list; the `/vocabulary-proposal` route had no UI. Re-applied: `correction-vocabulary-ui.js`, a button and feedback in the Schreibplatz. The import-count contract went from 21 to 22 because one module was added; the exact module list stays asserted. The browser test now uses dev's single transcript field `data-testid="text"` instead of the old paragraph groups. It no longer checks the empty-field placeholder, which this package did not add and dev does not render. | 57c96f85f (source 42fb0256a) |
| PB-04 | blocked | Autosave of encrypted recorder chunks while recording (6cb06269c, 80b4cb58d). Dev rebuilt the recorder with a different offline design: `createClinicRecorder(..., offlineDrafts, recordingFormats)` keeps a take only after a failed upload (`saveTake`/`removeTake`, report type only), and it adds recovery/continue (`restoreRecoveredFile`) and the VOX gate. Chunk autosave during capture is not in dev. Putting it in means redesigning how chunk records fit the managed-draft take store and the recovery flow. That is a new work package with a design decision, not a cherry-pick. | – |
| BR-04 | landed | Archive, review and import already say Ploudrli on dev. The live and settings breadcrumbs and four user-facing hints (live transfer ×2, notification settings, source delete hint) still said Speakr. The vitest test covers the breadcrumbs. | aadae7c6d (re-implemented, source 7363e58d1) |
| P-040 | dropped (already met) | Dev already acquires the lease on a writing open (`acquireAutomaticLease`, `par-open-lease.test.js`) and keeps alignment reads side-effect free (`readOnlyAlignment`). 4066a6fd2 (P17 expects an alignment job queued on open) contradicts dev's decision that open does not queue alignment. Dev's seed adds the queued job explicitly. | – (4015696eb, 26162d799, 4066a6fd2) |
| P-075 | dropped (obsolete) | It changed `test_par_author_to_export.py` to an explicit-editing flow (read-only open, then "Bearbeiten"). Dev uses acquire-on-open and the SB submit flow (report-send). Dev's test already covers the current journey. | – (93b36fc6d) |
| HM-02 | dropped (already met / obsolete) | 62f22162d: the archive filter submit already has inline `color: var(--v8-on-ink)` (already met). 2a3f8e5a7: `MATRIX_SEED` already stores the ASR alignment (already met). ca78b13d1: the phone two-row topbar compaction is obsolete: mobile = recorder only (`recorder-header`), and dev has its own ≤530px topbar rule. | – |
| FX-fa9ed7 | dropped (already met) | `finish-options-ui.js` already calls `output.load({ includePreferences: false })`. | – (067741ee2) |
| FX-dfbf3a | dropped (already met) | `canRequestAlignment`, `requestMissingAlignment` and the `loadedmetadata` listener are already in dev. | – (3a67fbdce) |
| FX-20ed48 | dropped (already met) | The `dropfolders` fixture already deletes all ProcessingJob rows (`test_wp_dropfolder_autosend_wiring.py` l. 30–33). The test passes on dev (3 passed). | – (5125dae20) |
| J-a01a40 | dropped (already met) | Dev replaced the approach: `guard._page_refusal` sets `g.clinic_desktop_only_hint`, and `refuse_admin_page` renders through `_finish_error`. The desktop-only page is now a component (`desktop_only_inline`). | – (b92a95756) |

No change to clinic-evidence/PROGRESS.md, so build-manifest.json was not touched. No test of behaviour that stays was weakened. No Speakr feature was removed.

Environment note: `static/css/tailwind.css` was missing in the worktree, contrary to the brief, so browser tests skipped. I ran `scripts/build_css.sh` once (generated file, not committed).

Not done: no screenshots or staging check of the new import device panel and the "Vokabular vormerken" button. They need the orchestrator's visual check before deploy. No persona panel run for the changed import and Schreibplatz flows.

## Checks

`rtk node --check` on static/js/app.modular.js, static/js/clinic/{compose-correction,compose-import,compose-live,compose-settings,correction-vocabulary-ui,grants-ui,import-source-routing,live-transfer-ui}.js: no output, exit 0 for each.

`rtk npx vitest run tests/clinic/ui`:
```
 Test Files  145 passed (145)
      Tests  2054 passed (2054)
   Start at  21:30:24
   Duration  9.11s (transform 48.46s, setup 0ms, collect 214.09s, tests 10.14s, environment 78ms, prepare 33.60s)
```

`rtk venv/bin/python -m pytest tests/clinic/browser/test_adm_action_matrix.py tests/clinic/test_cor_vocabulary_proposal_browser.py tests/clinic/test_cor_vocabulary_proposal_api.py tests/clinic/test_wp_mount_correction.py tests/clinic/test_wp_v8_admin_mount.py tests/clinic/test_wp_v8_shell_mount_menu.py tests/clinic/test_wp_v8_verwaltung_shell.py tests/clinic/browser/test_import_source_routing.py -q -p no:cacheprovider -n 6 --dist loadfile --timeout=180`:
```
57 passed in 131.56s (0:02:11)
```

Additionally: `tests/clinic/test_wp_dropfolder_autosend_wiring.py` on dev before changes: `3 passed in 2.16s`.

`rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec`:
```
"status": "passed",
"passed_check_count": 1942,
"errors": [],
```

The full suite was not run (the orchestrator gates).


# WAVE3-REPAIR — gate repair after SA-31/40/41/42/44 (integrate/manual-wave3, base 7e4f827fb)

The batch gate failed with 134 pytest ids. All 134 are handled: 130 pass, 4 were deleted as tests of removed behaviour, and 5 of the 130 were renamed (listed below).

## Causes and fixes

1. **Mandatory clinic intake (SA-31): 403 `clinic_no_author_pool`.** Every web upload now creates a clinic dictation, and a Bericht needs the author's pool. Upstream upload tests created users without a pool.
   Fix (fixtures only): new helper `join_author_pool(user_id)` in `tests/clinic/clinic_support.py`. It creates a synthetic pool and a membership. Applied in the user fixtures of `test_cov_recordings_write`, `test_upload_cancel`, `test_log_file_names`, `test_upload_conversion_job` (also used by `test_weba_audio`), `test_storage_quota`, `test_asr_voice_recorder_upload`, `test_upload_join` (single upload only; join uploads create no dictation), `test_upload_junk_video`, `test_filename_dates_upload`, `test_documented_defaults`, `tests/ingestion_char_support.World` and `tests/clinic/test_ds2_upload`. `test_retention_run_logs_no_file_name` rejoins the pool after its own `_purge_clinic_rows()`.
2. **Dictation anchor recordings.** The intake adds an anchor `Recording` for each dictation, owned by the uploader. Tests that took "the user's latest/only recording" or counted the user's recordings saw the anchor. Fix: helper `not_dictation_anchor()` (filter clause) for those queries. The assertions stay unchanged; they now address the upload row they always meant.
3. **SQLite id reuse in teardown → 500 `clinic_ingest_failed` (UNIQUE `clinic_dictation.recording_id`).** Upstream teardowns deleted all of a user's recordings, anchors included, while the dictation rows stayed. SQLite reused the id, and the next upload collided with it. Anchors of deleted users also leaked into later tests that got the same user id (the characterization case `size/audio-named-mp4-over-max` saw a foreign `R1`). Fix: helper `drop_clinic_intake(user_ids)`. It removes the users' anchors and purges the clinic rows, with the same isolation as `clinic_isolation` in `tests/clinic/conftest.py`. It is called at the start of every touched upload teardown. `test_upload_conversion_job::test_a_recording_deleted_during_its_conversion_leaves_no_file` deletes only the upload row mid-test, not the anchor.
4. **Fake storages without `materialize`.** The intake hashes the stored file through `storage.materialize()`. The fakes in `test_cov_recordings_write`, `test_asr_voice_recorder_upload`, `test_upload_join` and `test_upload_junk_video` lacked that method (500). Fix: a `materialize()` on each fake that serves the unmoved staging file.
5. **Code fix — storage quota counted every upload twice** (`src/services/storage_quota.py`). The anchor repeats the upload's `file_size`, so `storage_used` doubled. `test_storage_quota` showed `used_bytes` 2 MiB instead of 1 MiB, and uploads were refused early. Since SA-31 this hits every user. `storage_used` now leaves out dictation anchors (`Recording.id NOT IN clinic_dictation.recording_id`). Only the source upload or import counts.
6. **Repeat transcription of a dictation needs the edit lease** (`src/clinic/asr_input.resolve_repeat_source`, clinic behaviour). `test_documented_defaults::test_every_recording_path` now takes the author's lease (`lease.acquire`) and sends `lease_generation` with reprocess, bulk reprocess and API v1 transcribe. Without it, bulk reprocess silently skipped the recording.
7. **Import rights and author binding (SA-31/40) in agent route tests.** `_may_import` is now unconditional, and the delivery match needs a server-owned device binding. `test_wp_v8_agent_routes` env: a central-policy `import` grant for the synthetic author, as in `test_import_centre.py` (b636414f8), and `device_map={"USB-1": author}`. `test_wp_source_cleanup_api`: SA-31 made the shared `_finalize` bind USB-1 to env's author, but this test approves usb-1 for admin. It now calls `finalize_delivery` with `device_map={"USB-1": admin}`.
8. **`test_wp_v8_webm_decoder::test_init_audio_repairs_stored_webm`.** Ingest now always creates the first audio revision, so the test no longer had the legacy state (original without revision) to repair. The test now makes `probe_original_duration_ms` raise `IngestError('audio_unsupported')`. That is the real "initial audio revision deferred" path, and it leaves the same state. The repair assertions are unchanged.
9. **`tests/ingestion_char_support.py`:** `dictation_id` (random UUID, new in the upload answer) is normalized to `<dictation-id>`, so the pins stay deterministic.

## Deleted upstream/clinic tests (allow_upstream_tests: removed behaviour)

| Test | Reason (checked in src/) |
|---|---|
| `tests/test_cov_recordings_write.py::test_upload_invalid_speaker_counts_become_none` | Form `min_speakers`/`max_speakers` are always overwritten by `recording_type.transcription_params()` for web uploads (`recording_ingestion.ingest`, `registered.configured_recording_type`); the parsing of invalid form counts is no longer observable. |
| `tests/clinic/test_recording_type.py::test_non_clinic_upload_retains_upstream_contract` | The non-clinic upload contract (no `recording_type`, form speaker counts) was removed by SA-31 (`ingest` has no `clinic_mode` branch). |
| `tests/clinic/test_wp_v8_asr_link_and_receipt.py::test_upstream_receipt` | Upload receipt without `dictation_id` (mode off) was removed by SA-31; every web upload now registers a dictation. |
| `tests/clinic/test_wp_unassigned_visibility.py::test_new_service_is_unavailable_outside_clinic_mode` | SA-31 removed `_require_clinic()` from `src/clinic/import_visibility.py` (`git show e416a0d3f`). |

## Rewritten tests (replaced behaviour, same pattern as SA-40's `test_wp_preferences_api`/`test_wp_directory_api`)

| Test (new name) | Change and reason |
|---|---|
| `test_wp_output_preferences::test_missing_if_match_bad_format_and_auth_without_legacy_flag` | Was `..._auth_and_clinic_mode`. Without `CLINIC_MODE`, GET now returns 200 instead of 404 (SA-40 removed the gate in `routes_preferences.py`). |
| `test_wp_worklist_filters_crud::test_anonymous_401_and_served_without_legacy_flag` | Was `..._no_clinic_mode_404`. The 401 checks stay. Without the flag, GET of the saved filter now returns 200. The four mode-off 404 checks are gone. |
| `test_wp_key_bindings_api::test_session_and_csrf_without_legacy_flag` | Was `test_session_csrf_and_clinic_mode`. The 401/403 checks stay. Without the flag, the route returns 200. The real-app url_map absence check is gone, because registration no longer depends on this test's env. |
| `test_wp_correction_mode_preference::test_route_is_served_without_legacy_flag` | Was `test_clinic_mode_off_hides_route_and_url_map`. Without the flag, the route returns 200 with the default mode. |
| `test_wfb_notification_preferences::test_auth_csrf_validation_and_stale_version` | Last step: without the flag, the route returns 200 instead of 404. |
| `test_wp_unlink_foreign_admin::test_csrf_and_unauthenticated_leave_the_link_unchanged` | Was `..._clinic_mode_off_unchanged`. The `CLINIC_MODE=0` → 404 step is removed. The CSRF, anonymous and link-still-active checks stay. |
| `test_cov_recordings_write::test_upload_per_request_transcription_params_passed_to_job` and `test_sliced_file_upload::test_finalize_upload_carries_the_upload_form_through_ingestion` | `language`, `hotwords` and `initial_prompt` still pass through. Speaker range now comes from the recording type (default Bericht: 1/1) instead of form 2/4 (clinic replaced the per-request speaker counts). |
| `test_upload_cancel::test_a_cancel_after_the_answer_was_lost_deletes_the_recording` | The upload recording, its job and its media are still deleted. Exactly one file is left: the immutable clinic original under `clinic/originals/`, as documented in `src/clinic/web_ingest.py` ("a cancel after the request finished … leaves the bound dictation"). |

## Re-pinned characterization (`tests/fixtures/ingestion_characterization.json`, 34 cases)

Re-recorded with `INGEST_CHAR_RECORD=1`. Every changed path comes from the now-mandatory intake. No `responses[].status` and no error code changed. No crash or 500 was pinned.
- `jobs[].params(.transcribe).min_speakers/max_speakers`: `null` (form 2/3 in `form/*/all-fields`) → `1`; `diarize`: absent → `false`. Source: the recording type Bericht.
- `responses[].json`: new `dictation_id` (`<dictation-id>`), `recording_type: "bericht"`, `use_speech_recognition: true` (40 answers).
- `recordings[]`: one extra dictation anchor row per dictation (`status PENDING`, no file, `is_inbox false`). The labels of later rows shift by one (`R2→R3`, `R3→R4` in ids, duplicate copies and jobs). `on_conflict_saw_recordings` goes 1 → 2 (anchor). Repeated identical bytes without `client_upload_id` reuse one dictation (key `web:<user>:<sha256>`), so `direct/reuse-duplicate-meeting-date` has 3 uploads and 1 anchor.

## Findings for the orchestrator (not changed)

- A cancel after the answer was lost keeps the clinic draft dictation and its original (documented in `web_ingest.py`). The author may then see a draft for an upload they cancelled. This is an owner/UX question.
- Several distinct uploads of identical bytes without `client_upload_id` share one dictation (see the re-pin above). Existing clinic intake semantics.
- Full suite: `tests/clinic/browser/test_recordings_focus.py` failed 9× in my full run with 4 `open-link` rows instead of 1 and foreign "Persönliche Notizen" rows from 22:16, so a row leak from another browser file on the same worker. The file alone passes 12/12. `tests/clinic/browser` under the gate distribution passes 542 (see below). I changed no browser file or fixture. Order-dependent, not reproduced; watch it in the orchestrator gate.

## Verbatim final outputs

`rtk venv/bin/python -m pytest @wave3-ids-now.txt -q -p no:cacheprovider -n 6 --dist loadfile --timeout=180` (the brief's 134 ids minus the 4 deleted, 5 renamed):
```
130 passed in 28.19s
```

`rtk npm test`:
```
 Test Files  209 passed (209)
      Tests  3098 passed (3098)
```

`rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec`:
```
  "status": "passed",
  "passed_check_count": 1942,
  "errors": [],
```

Full suite `rtk venv/bin/python -m pytest tests/ -q -n 4 --dist loadfile -p no:cacheprovider --timeout=120`:
```
FAILED tests/clinic/browser/test_recordings_focus.py::test_return_to_recordings_keeps_the_users_keyboard_focus
FAILED tests/clinic/browser/test_recordings_focus.py::test_return_restores_the_loaded_recordings_window[app-back]
FAILED tests/clinic/browser/test_recordings_focus.py::test_return_restores_the_loaded_recordings_window[browser-back]
FAILED tests/clinic/browser/test_recordings_focus.py::test_return_restores_the_loaded_recordings_window[vanished]
FAILED tests/clinic/browser/test_recordings_focus.py::test_return_restores_the_loaded_recordings_window[new-input]
FAILED tests/clinic/browser/test_recordings_focus.py::test_recordings_return_visual[light-1440x900]
FAILED tests/clinic/browser/test_recordings_focus.py::test_recordings_return_visual[light-1280x720]
FAILED tests/clinic/browser/test_recordings_focus.py::test_recordings_return_visual[dark-1440x900]
FAILED tests/clinic/browser/test_recordings_focus.py::test_recordings_return_visual[dark-1280x720]
9 failed, 12074 passed, 223 skipped in 1776.08s (0:29:36)
```

`rtk venv/bin/python -m pytest tests/clinic/browser/test_recordings_focus.py -q -p no:cacheprovider --timeout=180`:
```
12 passed in 41.03s
```

`rtk venv/bin/python -m pytest tests/clinic/browser -q -n 4 --dist loadfile -p no:cacheprovider --timeout=120`:
```
542 passed, 24 skipped in 890.99s (0:14:50)
```

Not run: the gate's install and `build_css` steps, and the separate `tests/clinic` quick-tier line (it is part of the full run above). No persona panel: no UI flow changed.
