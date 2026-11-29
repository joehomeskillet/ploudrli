# TAIL-SA — remaining SA packages and trains

Branch `clinic/tail-sa`, base `fork/dev` eb4f77431. Not pushed.

## Commits on this branch

| Commit | Subject |
|---|---|
| e416a0d3f | clinic(SA-31): make clinic intake and workflow unconditional (from 7270c2d3f; dev's `recordings_list` tuple indexing and recorder UI tests kept) |
| 201070e19 | clinic(SA-40): remove mode gates from identity and import adapters (from 4dc3c8a11; dev's recipient browser test kept) |
| 5d9c61de4 | clinic(SA-41): make dictation and workflow adapters unconditional (from 1d7093a4a) |
| f3a5ecd7d | clinic(SA-42): serve audio, correction, live, TTS and voice adapters without the mode switch (from 9350b6f15, clean) |
| 7deb54079 | clinic(SA-44): make output and statistics routes unconditional (from 0b6046511, clean) |
| b916f4076 | clinic(J-8ce344): drop the retired webhook routes from the API reference (doc part of d2c016d2a) |
| caf54bb97 | clinic(TAIL-SA): refresh the PROGRESS.md manifest entry |
| b636414f8 | clinic(SA-40): check import rights through the policy in the shared import fixture |

b636414f8 is a repair after the cherry-picks:
- SA-40's `routes_imports_web._can_import` still passed `enforce_policy=True`. dev's `_may_import` no longer takes that argument, so the route raised TypeError and returned 500.
- SA-31 had made the `env` author and colleague `is_admin=True` in `tests/clinic/test_import_centre.py`. `test_wp_v8_import_routes` imports that fixture and checks that a user without the import right gets 403. Those admin flags hid the refusal: the route answered 200.
- The fix keeps the shared fixture users as non-admins. The import centre module now gives them an explicit central-policy `import` grant through a module-local autouse fixture. No assertion was relaxed.

## Package dispositions

| Package | Disposition | Reason | Commits |
|---|---|---|---|
| SA-06 | dropped (already met) | dev 337ea15ca retired KIS delivery execution. P-056/P-110/P-125 are in dev as 81ba2d435, 75f9c5e0a/4361e8c28, 085b6c3a9/2557c7da0. | ff97abd2f, 593c054ac, e5f7ced90, 42ab5ed59 |
| SA-31 | landed | Intake, workflow, archive, offline and context gates removed. The JS test hunks only aligned to an old dev state, so dev's version was kept. | 7270c2d3f → e416a0d3f, b636414f8. Shared bf1bf2e74 = dev 5264b6be0 (already met) |
| SA-40 | landed | Identity, import, pool, grant, directory and preference adapters have no mode gate. The recipient browser test hunk was an alignment to an old dev state, so dev's version was kept. | 4dc3c8a11 → 201070e19, b636414f8. Shared SA-20/21/27/30 = dev c9303ef1d, 8ca85221e, ac68c7dd5, 62d61d18f/087dbcf18 (already met) |
| SA-41 | landed (adapters) / dropped (obsolete) for 828ae736c | 1d7093a4a landed. 828ae736c only aligned browser tests and texts to the then-dev UI. dev already uses "Schreibpools" and "Administrationsrollen geben keinen Zugriff auf Diktate." Its `recorderOnly` change would regress dev's computed `recorderOnly` (props or media), which mobile = recorder only needs. | 1d7093a4a → 5d9c61de4; 828ae736c dropped |
| SA-42 | landed | Clean cherry-pick. P-065 4f438b0bf = dev d13fbccf9 (already met). | 9350b6f15 → f3a5ecd7d |
| SA-44 | landed | Clean cherry-pick. | 0b6046511 → 7deb54079 |
| SA-46 | dropped (already met) | dev 40de2c420 plus FX-955aa3 4f050f6f9 retired the theme slots. Only `cards/`, `default/` and `desk/` turn templates remain. SA-45 4af459647 = dev 60d5727d0. The remaining test hunks were alignments to an old dev state. | 7ca128bfa, 4af459647, 063eac018 |
| J-8ce344 | landed (docs) / dropped (already met) for tests | dev had already removed the webhook API and rewritten `test_query_token_read_only.py`. `tests/test_api_scope_docs.py` no longer exists. The API reference still listed ten retired webhook routes; that part landed. | d2c016d2a → b916f4076 |
| J-866051 | dropped (already met) | Locale keys are already gone in dev. `test_server_i18n`, `test_upload_idempotency_race` and `test_api_v1_external_refs` are already on the retired surfaces. The logout-token test change contradicts dev's stale-form logout behaviour (`logout_session` in `handle_csrf_error`); dev wins. | 4529b512c |
| J-841bc7 | dropped (already met / superseded) | SA-10 is in dev as f6b89ba35/7236f6937. `login.html` already has `data-clinic-login`. The receipt capture in `test_adm_user_switch` is already in dev. The recorder guards in 1b2665911 target the pre-SB-01..04 controller; dev rewrote `prepareSubmit`, `another`, `editableDraftId` and `switchBusy`, with dirty, savingDefault and mobile delivery guards. The webhook and locale hunks target removed surfaces. | 1b2665911, a31322852, e3c5e198c, 93d2cae92 |
| J-154ad7 | dropped (already met) | The session-key fixtures for SA-14 are already in dev. The target test files pass on this branch (see checks). | eda8e4aa2 |
| J-b8005d | dropped (already met / obsolete) | `test_phone_layout_ui.py` was already removed. dev already has logout and the `rd` alias in `routes_workflow`. The rest aligned tests to an old dev state. | 3ee97e2ec (+ shared SA-26/SA-06/P-* already met) |
| J-0c3924 | dropped (obsolete) | Browser-check reconciliations for the train state. dev's own HM-20, LY-01 and recorder contracts (wave2 PR #114) supersede them. The logout CSRF path already exists in `src/app.py:604`. | 42a2ce86b, 5736b6ac6, 5fc238078, 0e72ac7d4, d9decc65f (checksum), J-2e7e7d f07864920/39467593c/dd509b7f0/ff3b4aa4b |
| J-3be53b | dropped (obsolete) | Train reconciliation. Its PROGRESS hunk deletes 21 lines of dev history. The JS hunk targets the old review template (dev already has `{{ ' ' + m.uploadPercent + ' %' }}`). SA-23 0ac36cb93's row change is already in dev (`compose-recordings.js:421`). | 11a8e38c1, 0ac36cb93, a21295738 |
| J-f9fe5d | dropped (already met) | Only shared SA-20/21/27/30 commits, all in dev. | — |
| J-9674f7 | dropped (already met / obsolete) | Shared SA-20/21/27/30, plus a21295738 (header menu test for the old menus). | a21295738 |
| J-657bc2 | dropped (already met) | SA-43 = dev 43f6d0833. J-2e7e7d commits: the old template structure was replaced by dev's send-preview / draft-protection layout (`compose-recording.js:2176`). | 7d820322d |
| J-a1ae10 | dropped (obsolete) | Recorder deep link, focus restore and submit-shortcut changes for the train's old template. They are not in dev; dev's SB-01..04 submit flow defines the current contracts. Integration test hunks aligned to the old state. | aa200d231, 6b1fb0e66 |
| J-8e2fd1 | dropped (already met) | Only shared SA-26/SA-06/P-* commits, all in dev. | — |
| J-b909d0 | dropped (obsolete) | J-2e7e7d recorder-template commits; dev's layout supersedes them (see J-657bc2). | f07864920, 39467593c, dd509b7f0, ff3b4aa4b |
| J-49de48 | dropped (obsolete) | Old PROGRESS checksum refresh. | 4c63cfafd |
| J-c8b8cd | dropped (obsolete / superseded) | Browser wait tweaks for the train. J-8d19d6 renames `send-destination`, which dev still uses. The local-file / upload guard (`!selectedType \|\| !m.canUpload`) is already in dev (`compose-recording.js:2151`). | ccdf01bb9, 03724b702, 85a6d6380 |
| J-6ce8b0 | dropped (already met) | Only SA-20 commits, all in dev. | — |
| J-426792 | dropped (obsolete) | J-6df12b browser fixture alignments; dev a28f372ed verifies the current editor, worklist and processing navigation. | 282fee593, fe642fada, 9ff459ee9 |
| J-7c8348 | dropped (obsolete) | As J-426792, plus a processing-proof navigation tweak. | 1471d716d |
| J-4ecf85 | dropped (already met / superseded) | Session fixtures already pass on dev. Live handoff membership = dev efef00478. The recorder-only branded refusal uses dev's own `clinic_desktop_only_hint` mechanism (`guard.py:_page_refusal`); dev wins (mobile = recorder only). | 826d49acf, d4495452e, dbb5ed4dc |
| J-fdb56d | dropped (already met) | SA-07 session keys in the fixtures. The target tests pass on this branch. | d8795fc82 |
| J-8c8858 | dropped (obsolete) | Old manifest refresh. | d3ae7e32c |

No package is blocked.

Possible follow-ups. These are small train-only UX refinements that dev never adopted; they are not ported here because dev's submit flow wins:
- After the send preview is cancelled, focus goes back to the submit button (aa200d231).
- The "open created" links point straight to `#/diktat/<id>` (aa200d231).
- The recorder `starting` guard is part of the account-switch busy check, and `beginning`/`end` are wrapped in `whileActive` (1b2665911).

Remaining gate: `src/clinic/pools.py::_actor` still has `if not enforce_policy and not clinic_mode_enabled()`, as SA-40 left it. Removing that gate belongs to a separate package.

## Checks

JS: no JS file changed on this branch, so `node --check` was not run.

`rtk npx vitest run tests/clinic/ui`:
```
 Test Files  145 passed (145)
      Tests  2044 passed (2044)
   Start at  21:30:35
   Duration  8.89s (transform 46.63s, setup 0ms, collect 209.22s, tests 9.85s, environment 43ms, prepare 30.37s)
```

pytest on the changed test files, the test files of changed modules and the fixture files of the dropped trains: 52 files, plus `tests/test_query_token_read_only.py`. Flags: `-q -p no:cacheprovider -n 6 --dist loadfile --timeout=180`.
- Run 1 (before b636414f8) failed `test_wp_v8_import_routes.py::test_clinic_routes_in_a_fresh_app_process`; the cause is described above.
- Run 2 (after b636414f8):
```
FAILED tests/clinic/test_par_text_blocks.py::test_pool_member_inserts_block_in_word_aligned_editor
FAILED tests/clinic/test_manual_first_correction.py::test_signed_in_owner_types_saves_and_reopens
FAILED tests/clinic/test_wp_v8_hotfix_play_open.py::test_author_opens_own_dictation_from_aufnahmen
FAILED tests/clinic/test_manual_first_correction.py::test_asr_wait_opens_manual_editor[asr-wait]
4 failed, 712 passed, 12 skipped in 181.01s (0:03:01)
```
  Cause: `static/css/tailwind.css` was missing in this worktree, contrary to the brief. The unstyled `#organizerModals` overlay intercepted the clicks. `rtk scripts/build_css.sh` built it (`Done in 8377ms.`). Then:
```
rtk venv/bin/python -m pytest tests/clinic/test_par_text_blocks.py tests/clinic/test_manual_first_correction.py tests/clinic/test_wp_v8_hotfix_play_open.py -q -p no:cacheprovider -n 6 --dist loadfile --timeout=180
14 passed in 74.87s (0:01:14)
```
  Import fixture repair, in isolation:
```
rtk venv/bin/python -m pytest tests/clinic/test_import_centre.py tests/clinic/test_wp_v8_import_routes.py -q -p no:cacheprovider -n 6 --dist loadfile --timeout=180
28 passed, 12 skipped in 24.16s
```

`rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec` (after the manifest refresh; clinic-spec is unchanged since):
```
"status": "passed", "passed_check_count": 1942, "errors": []
```

Full suite not run (the orchestrator gates).
