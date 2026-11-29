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
