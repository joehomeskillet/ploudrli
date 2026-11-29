# WAVE2-REPAIR

Branch `integrate/manual-wave2` (worktree `.claude/worktrees/int-wave-2`). No push, no PR.

## Merge resolution (commit a41399fac)

`clinic/wave-sa` merged into the branch holding fork/dev + SA-53 + P-075 + clinic/wave-tests + clinic/wave-arch.
wave-arch and wave-sa both integrated P-110 (archive grouping, guarded reopen) and P-125 (non-destructive deletion requests).

- P-110: one implementation keeps archive-month grouping per month and author, the recording date range filters (`Von`/`Bis`) and the guarded reopen action (`archive-reopen`). Follow-up in the repair commit: the archive table uses the wave-sa layout with six columns; `Öffnen` and `Bearbeiten` share the action cell. The leftover second `Bearbeiten` column header and the `colspan="7"` row group came from the textual merge and did not match the row cells.
- P-125: actor-scoped idempotency and the guard for already purged drafts are kept.
- `tests/clinic/browser/test_wfb_delete_request_flow.py`: the two sides differed only by a local variable name.
- `tests/clinic/data/clinic_route_table.txt`: the union merge left `on clinic_imports_web.retention_preview` twice; one copy is removed. The route and its ADMIN policy (`src/clinic/route_policy_imports.py`) remain.
- No conflict markers remain: `rtk rg -n "^(<<<<<<<|>>>>>>>)" src static templates tests` returns no match (exit 1).

## Fixed failures (step 2)

Three ids in the failing list no longer exist; the SA packages had already removed them with their feature: `test_v8_header_menus.py::test_upstream_header_has_no_v8_markup`, `test_diarization_label_normalization.py::test_upload_stores_normalized_labels_and_embedding_keys` and `test_keyless_llm.py::test_identify_from_conversation_is_disabled_without_a_model`. Their whole files were run instead.

| Test | Cause | Fix |
|---|---|---|
| `test_localization.py::test_every_server_key_in_english_is_used` | The SA removals (SSO, webhooks, groups, API tokens, organizer, inquire) left server locale keys that nothing uses anymore. | Those keys are removed from all seven `static/locales/*.json`. |
| `test_server_i18n.py` (4 tests) | The tests used `server.flash.loginFailed`, the Speakr password-login flash. It is gone from `src/` and from the locales. | The example key is now `server.flash.loginRequired`, which `src/app.py` still uses. The assertions are just as strict: exact text in de and en, German fallback. |
| `test_localization.py::test_file_size_call_sites_delegate_to_i18n[templates/group-admin.html]` | SA-21 (8ca85221e) replaced the Speakr group administration, including its storage-size display, in `group-admin.html`. | The `group-admin.html` parameter is removed. The other three call sites stay. |
| `test_hot_settings_registration.py::test_the_setting_maps_are_found` | Modules were removed, so `>= 17` no longer holds. | The test now asserts the exact module set (stricter). |
| `test_wp_v8_recordings_api.py::test_recording_type_filters_before_pending_and_paging` | FX-rta93 (11241e56e) decided that an unknown stored type is listed for its author only. | Expectation updated: the author sees it; `unknown not in admin_ids` is kept. |
| `test_documented_defaults.py::test_every_recording_path[...]` | The clinic stores no voice embeddings (`src/clinic/voice_embedding_guard.py`). Follow-up jobs also run in the summary queue. | The test asserts `speaker_embeddings is None`; `_drain` also runs `SUMMARY_JOBS`. |
| `test_ds2_upload.py::test_asr_receives_decoded_wav_and_derived_file_is_removed` | Lossless compression turned decoded dictation WAV into another format before ASR. | `convert_if_needed(..., compress_lossless=False)` for decoded dictations and the `clinic_stub` connector (`src/utils/audio_conversion.py`, `src/tasks/processing.py`). |
| `test_password_change_session`, `test_service_worker` sign-out, `test_wp_identity_login_wire` logout | Sign-out with an expired CSRF token failed, and `_same_origin_request` was too loose. | `handle_csrf_error` signs out only a same-origin HTML form post to `auth.logout` (`logout_session()` in `src/api/auth.py`). `_same_origin_request` now compares scheme and host of Origin, or of Referer when Origin is absent; this is stricter than before. |
| `test_wp_contract_identity.py::test_reuse_maps_...` | SSO routes are removed and CLINIC_MODE no longer exists. | Contract `clinic-evidence/contracts/identity-web.openapi.json` no longer has SSO rows and uses standalone wording. The test now asserts that no `/auth/sso` or `/api/v1/sso` route exists. |
| `test_wp_v8_shell_mount_menu.py::test_upstream_page_has_no_menu_markup` | No upstream page exists anymore. | Rewritten as `test_standalone_page_has_menu_markup_without_mode_flag`: the page has the menu even with the flag off. |
| `test_wp_v8_148_upstream_boot_guard.py::test_main_page_boot_requests[upstream]` | Upstream mode was removed. | The upstream parameter is dropped; the clinic assertions are unchanged. |
| `test_wp_rest27_repeat_ui.py::...[normal]` | Standalone: `data-clinic-mode` is always `True`. | Parameter ids are now `flag-off`/`flag-on`; both expect `True`. |
| `test_api_v1_users_me`, `test_api_v1_scope_coverage`, `test_transcription_deleted_recording`, `test_par_asr_engine_capability`, `test_par_route_catalog_parity`, `test_audit_live_handoff_browser`, `test_v8_upstream_lockdown` | Fixed by the base state or by the route-table de-duplicate. | — |
| `browser/test_v8_recorder_draft_audio.py` (3 sizes) | Recording starts on its own; the `rec-begin` click raced with it. | The test waits for `rec-stop`. |
| `browser/test_par_author_to_export.py` | The flow still used the old UI: Fall-ID, the Einreichen button, a worklist row click for preview, and the alertdialog release. | Adapted to the owner decisions and the current UI: SB-01..04 send to Sekretariat, the label `Fallnummer`, a row click opens the dictation directly (LY-10/LS-152), so preview goes through `worklist-table-toggle` + `preview-row`, and release goes through the `Fertigstellen` dialog with `Ohne Ausgabe fertigstellen`, then `Schliessen`. All server assertions are kept: binding, revisions, lease rights, assignment, release payload, export hash, 403/404 checks. |
| `browser/test_recordings_pointer.py`, `browser/test_v8_grants_revoke.py`, `browser/test_v8_recorder_adapter.py` | The first row was not the seeded row reliably, and the type label was timing-sensitive. | The tests pick the seeded `Synthetisch` row explicitly and wait with `SHOW_TIMEOUT_MS`. |
| UI `compose-detail.js`, `compose-worklist.js` | The dictation label still said `Fall-ID`. | It now says `Fallnummer`, like `TEXT.caseId` and the rest of the UI. |
| Verifier | `clinic-spec/evidence/build-manifest.json` did not match the changed files. | sha256 and bytes are recomputed; the verifier passes. |

## Deleted or rewritten upstream tests (allow_upstream_tests)

- Deleted `tests/test_voyage_embeddings.py`: Voyage/embedding search (inquire) is removed from `src/`. `rtk rg -n -i "voyage" src requirements.lock` and `rg generate_embeddings|semantic_search_chunks` find nothing, and its helper module `tests/test_embedding_api_mode.py` is already gone.
- Rewritten `tests/test_server_i18n.py`: the example key `loginFailed` belonged to the removed Speakr password-login flash; the tests now use `loginRequired`.
- Rewritten `tests/test_localization.py`: the `group-admin.html` parameter is removed, because SA-21 removed the Speakr group size display.
- Rewritten `tests/test_documented_defaults.py`: the clinic stores no voice embeddings (replaced behaviour); follow-up jobs are drained.
- Rewritten `tests/test_hot_settings_registration.py`: the exact module set after the removals.
- Rewritten clinic tests that covered CLINIC_MODE or upstream variants (removed with standalone): `test_wp_v8_shell_mount_menu.py`, `test_wp_v8_148_upstream_boot_guard.py`, `test_wp_rest27_repeat_ui.py`, `test_wp_contract_identity.py` (SSO).

## Check output (verbatim, last lines)

Step 2 run (relevant files, before the last three fixes):
```
6 failed, 473 passed, 1 warning in 346.52s (0:05:46)
```
The 6 failures (4 × `test_server_i18n`, `test_localization[group-admin.html]`, `test_par_author_to_export`) were fixed afterwards:
```
rtk venv/bin/python -m pytest tests/test_server_i18n.py tests/test_localization.py -q -p no:cacheprovider --timeout=180
152 passed in 3.64s
rtk venv/bin/python -m pytest tests/clinic/browser/test_par_author_to_export.py -q -p no:cacheprovider --timeout=180 -x --tb=short
1 passed in 25.25s
```
Verifier:
```
rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec
"status": "passed", "passed_check_count": 1942, "errors": []
```
Step 3:
```
rtk npx vitest run tests/clinic/ui
 Test Files  145 passed (145)
      Tests  2044 passed (2044)
rtk venv/bin/python -m pytest tests/clinic/browser -q -p no:cacheprovider -n 6 --dist loadfile --timeout=180
541 passed, 24 skipped in 371.23s (0:06:11)
rtk venv/bin/python -m pytest tests/ -q -p no:cacheprovider -n 8 --dist loadfile --timeout=180 -x --co
12223 tests collected in 6.73s
```
`tests/clinic/ui` has no Python tests, so only `tests/clinic/browser` ran. The full suite was not run; the orchestrator gates.

WP-REPORT: DONE — wave-sa merge resolved (P-110/P-125 unified), step-2 failures fixed, vitest 2044/2044, browser 541 passed, collection OK, verifier passed

## WAVE2-REPAIR-2 — second gate round (on bb93390d3)

Commits: `5ccd6e0e5` (tests and the migration), `94a6d6787` (departure guard, live close link, warm asset harness).

### Causes and fixes

| Failing tests | Cause | Fix |
|---|---|---|
| `test_upgrade_path::test_recording_schema_reaches_current_model[*]`, `test_upgrade_mailr_api::test_recording_updated_at_and_tombstones[*]` | SA-56 removed the `recording.export_filename` migration together with the inquire columns. The column is still in the model (auto-export filenames, #348). Upgraded databases missed it, and the `0003_link_transcript_speakers` backfill failed on the missing column. | Code: the `add_column_if_not_exists(engine, 'recording', 'export_filename', 'VARCHAR(500)')` migration is restored in `src/init_db.py`. |
| `test_ingestion_characterization_upload` (48), `test_ingestion_characterization_entrypoints` (10) | SA-27 made German the default text. Clinic behaviour is now unconditional, so upload responses always carry `can_download_audio` (P-089 audio-export right; `false` for the synthetic uploader). | `tests/fixtures/ingestion_characterization.json` re-recorded with `INGEST_CHAR_RECORD=1` (serial). The diff has only `error` texts (English to German) and added `"can_download_audio": false` lines (+84 −36). No status code, size, job, webhook, storage or flow field changed. |
| `test_cov_recordings_write` (7), `test_upload_junk_video` (16), `test_translation_progress` (3), `test_auto_process_tags` (2), `test_api_v1_speakers::test_assign_invalid_value_type`, `test_reprocessing_service::test_v1_batch_uses_the_same_checks`, `test_sliced_file_upload::test_a_finalize_abandoned_by_a_dead_worker_can_be_taken_over` | SA-27: the tests set no language and asserted the English default text. | The assertions now name the German text from `static/locales/de.json` (same status codes and error codes). `AUDIO_DECODE_FAILED_MESSAGE` is the English constant that is translated at the HTTP boundary; the two tests compare with the German text instead. |
| `test_account_language_dropdowns::test_transcription_select_without_a_stored_value_selects_auto_detect` | SA-27: new accounts get `transcription_language='de'`. | The test creates the account with `transcription_language=None`, which is the case it is about. |
| `test_csrf_error_response::test_same_origin_does_not_replace_a_logout_csrf_token[*]` | SA-17 had inverted this upstream test. The clinic test `tests/clinic/test_wp_identity_login_wire.py::test_same_origin_logout_clears_the_session_when_its_csrf_token_has_expired` (SA-16), `test_service_worker::test_sign_out_with_an_expired_token_from_the_apps_own_page_leaves_the_mark_too` and the code (bb93390d3) require that a same-origin sign-out with an expired token signs out. | The two upstream tests from before SA-17 are restored (`test_sign_out_with_an_expired_token_from_speakr_signs_out`, `test_sign_out_with_only_a_same_site_referer_signs_out`). Cross-site sign-out stays refused (`test_sign_out_from_another_site_is_still_refused`). |
| `tests/clinic/test_wp_mount_worklist.py::test_ly15_worklist_editor_return_restores_context` (failed in earlier batch gates too) | Code race in the departure guard (`static/js/app.modular.js`). The `close` event of a `<dialog>` is a separate task. A browser back that came after «Weiter bearbeiten» but before that event was handled as a step during the open dialog: the guard restored the editor and, after the cancel, dropped the step. The user's back press did nothing and no dialog appeared. | Code: `restoreClinicView` records such a step as `attempt.followUp` when the departure dialog is already closed but its choice is still pending. `resolveClinicNavigation` then opens a new departure check for it after a cancel. Steps taken while the dialog is open behave as before. |
| `tests/clinic/test_audit_live_transfer_close_browser.py::test_live_copy_clear_and_close_preserve_saved_originals` | Code: `static/js/clinic/live-drafts-ui.js` kept `linkedId` from `?dictation=`. After «Diktat schliessen» `load()` reopened the linked dictation at once, so the picker never appeared. | Code: `closeAfterCopy` clears `linkedId` before the draft list reloads. |
| `tests/clinic/test_warm_clinic_asset_update.py` (2) | SA-21 rewrote the shared harness `test_wp_mount_admin.SERVER`. The anchor `port = int(sys.argv[1])` no longer exists, so the static folder was never replaced and the «old» build was never served. | Test harness: the hook now goes before `server = make_server(` and asserts that the anchor exists once. |
| `tests/clinic/test_wp_v8_notify_enqueue.py::test_mounted_transitions_enqueue_after_commit` (409 `STALE_VERSION`) | P-125 turned `delete` on `/archive` into a non-destructive deletion request fenced by the dictation version (`row.version_counter`), as the workflow UI sends it (`workflow-actions-ui.js` sends the workflow ETag) and as `tests/clinic/test_wfb_delete_request.py` checks. The test sent the archive-book version `:1`. | The test sends the archive-book version for `archive` and the dictation version `:0` for `delete`. The code is consistent with the UI; changing it would break the UI. All notify assertions (7 jobs, events, order) are kept. |
| `tests/clinic/test_wp_v8_verwaltung_shell.py` (2) | SA-21 seeded two staff pools and a disabled account (`w226disabled`) in the shared harness. The test still assumed an empty pool list and no disabled account. | The test expects the 2 seeded pools, creates the third and opens it, and expects exactly the one disabled account under the «Deaktiviert» filter. All UI assertions are kept. |
| `tests/clinic/test_wp_live_holder_guard.py::test_batch_refusal_leaves_even_the_uncontested_first_target_unchanged` | SA-56 retired the semantic-index route `/api/recording/<id>/process_chunks`. | The step against that route is removed; the bulk-toggle refusal and the unchanged first target are still asserted. |
| `tests/clinic/test_wp_v8_queue_hygiene.py::test_real_app_claims_training_intents_and_reports_refusal`, `tests/clinic/test_par_caution_list_admin.py::test_invalid_payloads_csrf_and_clinic_mode`, `tests/clinic/test_par_text_blocks.py::test_session_csrf_and_resource_limits`, `tests/clinic/test_wp_v8_proto_foundation.py::test_admin_omits_clinic_assets_when_the_legacy_flag_is_unset` | Q-STANDALONE: `CLINIC_MODE` no longer exists. These steps asserted the flag-off behaviour (no claim, 404, no clinic assets). | The flag-off steps assert the standalone behaviour: the claim runs unconditionally, the caution list answers 200, text blocks answer 401 for the disabled account, the admin page links `clinic-v8.css` and sets `v8-ui` (renamed to `test_admin_links_clinic_assets_without_requiring_the_legacy_flag`). |
| `test_startup_single_instance::test_run_startup_tasks_starts_no_background_work_outside_the_election` | SA-26 (82efb8809) starts the queue-owner re-election watch `JobQueueOwnerWatch` in every process that lost the election, without the legacy flag. It is the one intended per-worker thread. | The test allows exactly `['JobQueueOwnerWatch']`. New test `test_the_queue_owner_watch_only_reruns_the_election` checks that `reelect_once` only goes through `start_single_instance` with `JOB_QUEUE_OWNER_LOCK`. |
| `test_recording_deletion::test_retention_archives_and_preserves_recordings_with_snippets` | SA-26 made clinic retention unconditional: it counts from the clinical release and fails closed without one (`src/clinic/retention_eligibility.py`). The test used a plain recording without clinical state. | Rewritten as `test_retention_preserves_recordings_with_snippets_without_clinical_release`: no archive, no deleted media, snippets, jobs and audio kept, no archive event. Archival of released dictations stays covered in `tests/clinic/test_wfb_finished_retention.py` and `tests/clinic/test_archive.py`. |
| `test_audit_log_routes::test_the_tab_is_in_the_admin_page_for_site_admins_only` | SA-21 replaced the Speakr admin tabs with the standalone clinic administration. `/admin` is for site admins only, and group leads use `/group-management`. The tab button (`activeTab = 'audit'`), the team-admin `v-if` and the «view activity» link no longer exist. | Rewritten to the clinic page: the site admin page has the audit panel (`data-audit-log`, `activeTab !== 'audit'`). An ordinary account is refused and gets no audit panel. |
| vitest `static/js/modules/composables/chat-download.test.js`, `chat-threads.test.js`, `static/js/modules/utils/chat-turn.test.js` | SA-56 removed the chat assistant. `composables/chat.js`, `composables/chat-threads.js`, `assistant/chat.js` and `utils/chat-turn.js` no longer exist (`rg` finds no other reference). | Deleted with the feature. |

### Deleted or rewritten upstream tests (allow_upstream_tests)

- Deleted: `static/js/modules/composables/chat-download.test.js`, `static/js/modules/composables/chat-threads.test.js`, `static/js/modules/utils/chat-turn.test.js`. Reason: the chat assistant was removed (SA-56) and the modules are gone.
- Rewritten: `tests/test_audit_log_routes.py::test_the_tab_is_in_the_admin_page_for_site_admins_only`. Reason: SA-21 standalone administration replaced the Speakr admin tabs.
- Rewritten: `tests/test_recording_deletion.py::test_retention_archives_and_preserves_recordings_with_snippets` → `test_retention_preserves_recordings_with_snippets_without_clinical_release`. Reason: SA-26 clinical-release retention replaced upload-age retention.
- Rewritten: `tests/test_startup_single_instance.py::test_run_startup_tasks_starts_no_background_work_outside_the_election` (allows the SA-26 re-election watch) and added `test_the_queue_owner_watch_only_reruns_the_election`. Reason: the clinic re-election watch replaced the one-shot election.
- Restored: `tests/test_csrf_error_response.py` sign-out tests from before SA-17. Reason: they match the code and the SA-16 clinic test.
- Changed in the expected text or language only (SA-27 German default, assertions otherwise unchanged): `test_cov_recordings_write`, `test_upload_junk_video`, `test_translation_progress`, `test_auto_process_tags`, `test_api_v1_speakers`, `test_reprocessing_service`, `test_sliced_file_upload`, `test_account_language_dropdowns`, `tests/fixtures/ingestion_characterization.json`.

### Remarks for the owner (not changed)

- `Das Transkript ist bereits auf Italian.`: the German text contains the English language name.
- The live page still says «Speakr» in places (breadcrumb `Speakr Aufnahmen Live-Diktat`, «Ob das gelingt, kann Speakr nicht feststellen.»).

### Final output (verbatim)

```
rtk venv/bin/python -m pytest @/tmp/claude-0/wave2-failing-2-current.txt -q -p no:cacheprovider -n 6 --dist loadfile --timeout=180
116 passed in 63.45s (0:01:03)
```
The id file is the brief's 115 ids with the four renamed tests replaced by their new names, plus `test_the_queue_owner_watch_only_reruns_the_election`.

```
rtk npm test
 Test Files  209 passed (209)
      Tests  3088 passed (3088)
```
```
rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec
"status": "passed", "passed_check_count": 1942, "errors": []
```
`clinic-evidence/PROGRESS.md` did not change, so the manifest needed no update.

Regression checks of the changed areas:
```
departure guard and live pages: test_wp_v8_shell_mount_menu, test_audit_live_draft_picker_browser, browser/test_editor_direct_links, browser/test_editor_details_draft, test_wp_v8_149_entry_points, test_audit_live_layout_browser, browser/test_wfb_notification_preferences_browser, browser/test_ops008_jobs_retry
55 passed in 81.43s (0:01:21)
tests/clinic/test_wp_mount_worklist.py: 7 passed in 42.25s
tests/clinic/test_audit_live_transfer_close_browser.py: 4 passed in 38.57s
tests/clinic/test_wp_v8_verwaltung_shell.py: 14 passed in 68.32s
whole changed test files (audit_log_routes, csrf, startup, recording_deletion, language dropdowns, upgrade path, mailr api, queue hygiene, live holder, notify enqueue, caution list, text blocks, proto foundation, mount admin):
176 passed, 4 skipped (+ test_csrf_error_response.py 14 passed when rerun with the logging plugin; the one error came from -p no:logging removing caplog)
```
Not run: the full gate (`pytest tests/` and `tests/clinic` in gate order). The orchestrator runs it.

WP-REPORT: DONE — 115 gate failures fixed (2 code fixes in JS, 1 restored migration, fixture re-pinned for text/can_download_audio only, upstream tests aligned or rewritten with reasons), ids 116/116, vitest 3088/3088, verifier passed
