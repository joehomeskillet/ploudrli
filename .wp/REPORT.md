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
