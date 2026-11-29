# TAIL-LIVE — Report

Branch `clinic/tail-live`, base fork/dev `eb4f77431`. Not pushed.

New commits:
- `adc29e4d3` clinic(J-94523c): show Ploudrli in the remaining live and settings views
- `02e635eb5` clinic(J-5ebb8d): load shared style tokens once per page (cherry-pick -x of `ccacfa833`)
- `51c018c34` clinic(J-bfd684): cover rollback when the author pool lookup fails on upload

| Package | Result | Reason | Commits |
|---|---|---|---|
| J-5ebb8d | landed (partly), rest dropped (obsolete) | `ccacfa833`: dev still had `@import './tokens.css'` in styles.css while every page template already links tokens.css, so tokens loaded twice. Cherry-picked. `41c8a1a3b`: manifest sync for an old PROGRESS.md (obsolete). Its `endpoint="auth.login"` fixture change is not needed: `test_par_directory_identity_fixtures.py` passes on dev (4 passed). | landed `02e635eb5`; dropped `41c8a1a3b` |
| J-705d43 | dropped (already met) | dev's `test_recordings_after_send.py` already waits for the loaded editor (`aria-busy=false`) and uses a long timeout before the detail check. | `72c307079` |
| J-a56e76 | dropped (already met) | `e1b5d56b0`: dev's compose-recordings.js shows the text state and the transcription phase separately (`recording-text-state`, `recording-transcription-phase`). `707d879e1`: the targeted mobile row rule no longer exists; the recordings list was rebuilt (`.clinic-list-page .recording-row`). | `e1b5d56b0`, `707d879e1` |
| J-19e23f | dropped (already met) | dev's `test_wfb_finish_dialog.py` already expects the automatic lease on row click and the current download label. | `30d81852f` |
| J-b514bd | dropped (already met / obsolete) | Private drafts without pool: dev creates no workflow row when the pool is empty (`web_ingest.py`), `owner_id` already captured. Typed-start, trash response and recognition checks exist in dev's rewritten recorder tests. `app_wiring` import in `_active_pool` is present. Login field borders: dev has no `!border-ui-text-muted` on the login fields anymore. Manifest and merge-reconcile commits are obsolete. | `6dfd058c5`, `f021c260e`, `705c485aa`, `e5e8117a0`, `1c66a4b56`, `0cae3a7df`, `708ba1509`, `3c828548c`, `12bfc6e02` |
| J-f4e3e4 | dropped (already met) | P-248 is part of dev's `d893df528` (live binding, same `test_audit_live_binding_browser.py`). The resize wait exists in dev's `test_wp_mount_correction.py` (`wait_for_function(controls_fit, …)`). | `c6c96e44e`, `406d8d86c` |
| J-45cff6 | dropped (already met) | P-253 landed in dev as `d893df528` + `c7c857869` (binding, pinning, layout test). | `c6c96e44e`, `9aed7c069`, `66a394082` |
| J-5bbf91 | dropped (already met) | Only P-248, in dev via `d893df528`. | `c6c96e44e` |
| J-0ee389 | dropped (already met) | Finish dialog loads output without preferences (`includePreferences: false`), download label `Herunterladen`, session-review close in the release test, lease/session test flow, and the `send` capability (`dictation.is_report`) are all in dev. | `c65790af3`, `d5e46d291`, `b97fb8f8f` |
| J-f09653 | dropped (already met) | `routes_clipboard.client_can_copy()` in dev already catches `FileNotFoundError`. The editor/recorder test alignments exist in other form. The extra destinations assertion (`clipboard` unavailable) contradicts dev's test environment, which has a clipboard profile: tried, failed with `assert True is False`, reverted. `641fa8c31`: session-review close and `defineAsyncComponent` stub are in dev. | `85a85f8b7`, `641fa8c31` |
| J-b8b749 | dropped (already met / obsolete) | `53bc82e7c` file rename is in dev. `e9455ff46` manifest (obsolete). `43fc6bec7`: `includePreferences` in dev; the radio priority and button categories were superseded by dev's draft form (select with touch size, inline read-only view, Swiss deadline). `007422c0f`: dev's `canSubmit` requires saved draft metadata for every `draftMetadata` take, which covers reopened takes. `0ffb9f320`: vocabulary cell `aria-label` in dev; pool test rewritten. `58bfe8cca`: the vocabulary panel CSS was rebuilt. | `53bc82e7c`, `e9455ff46`, `43fc6bec7`, `0ffb9f320`, `007422c0f`, `58bfe8cca` |
| J-bfd684 | landed (test), rest dropped | `3305f0ce8`: dev already looks up the author pool inside the try block; the parametrized rollback test was missing and is now added. `925c82bce`: `get_one` and the `moment` rewrite change no behaviour (both error paths answer 500; `_time_source` makes the two `moment` forms equal) — obsolete. `692e23c1f`/`fedc98bfe` cancel out; dev has the final label. `c47eca081`: dev has `:aria-label="TEXT.downloadLabel"`. `9a850f4db`: upload progress test rewritten in dev. P-248 in dev. | landed `51c018c34`; dropped `c6c96e44e`, `c47eca081`, `692e23c1f`, `925c82bce`, `fedc98bfe`, `9a850f4db` |
| J-94523c | landed (partly), rest dropped (already met) | P-056, P-110, P-125, FX-dfbf3a (`requestMissingAlignment`, `canRequestAlignment`) and J-7c6bda are in dev. BR-04 reached dev only for archive, review and import; the live breadcrumb, the settings breadcrumb and the notification hint still said “Speakr”. Re-implemented on current code with a vitest check. Offline and model selection have no breadcrumb anymore. | landed `adc29e4d3`; dropped `42ab5ed59`, `e5f7ced90`, `593c054ac`, `9e73200ab`, `3a67fbdce` (`7363e58d1` re-implemented) |
| J-56e111 | dropped (already met) | `tests/clinic/browser/test_wfb_notification_preferences_browser.py` exists in dev. | `53bc82e7c` |
| J-494904 | dropped (already met) | Same single commit as J-56e111. | `53bc82e7c` |
| J-c68693 | dropped (already met) | dev's tests already use `RECORDER_VIEWPORTS`, the desktop-only hint on phones in recipient settings, the worklist start link, `menu-archive` and the longer timeouts. | `e80d57ffa`, `503242bf5` |

No test of remaining behaviour was weakened. clinic-spec/PROGRESS.md was not changed, so the build manifest was not touched.

Environment note: `static/css/tailwind.css` was missing in the worktree, contrary to the brief. Without it, browser tests failed because hidden modals intercepted clicks (also with `02e635eb5` reverted). I ran `scripts/build_css.sh` once; after that all browser tests passed.

## Checks

`rtk node --check static/js/clinic/compose-live.js` — no output, exit 0.
`rtk node --check static/js/clinic/compose-settings.js` — no output, exit 0.

`rtk npx vitest run tests/clinic/ui`
```
 Test Files  145 passed (145)
      Tests  2045 passed (2045)
   Start at  21:19:27
   Duration  9.57s (transform 52.14s, setup 0ms, collect 236.61s, tests 10.55s, environment 71ms, prepare 31.75s)
```

`rtk venv/bin/python -m pytest tests/clinic/test_wp_v8_web_ingest.py tests/clinic/test_par_directory_identity_fixtures.py tests/clinic/test_audit_live_binding_browser.py tests/clinic/test_audit_live_layout_browser.py tests/clinic/browser/test_wfb_notification_preferences_browser.py tests/clinic/test_cor_document_choice_browser.py -q -p no:cacheprovider -n 6 --dist loadfile --timeout=180` (after building tailwind.css)
```
................................                                         [100%]
32 passed in 158.56s (0:02:38)
```

`rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec`
```
  "status": "passed",
  "passed_check_count": 1942,
  "errors": [],
```

The full suite was not run (orchestrator gate).
