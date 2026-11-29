# WAVE-ARCH

Worktree `/nvmetank1/projects/speakr/.claude/worktrees/wave-arch`, branch `clinic/wave-arch`, base `8bf70d487d046d067a2ecce973395b028c8109ba`.

## Paketstand

Die folgenden Quellcommits stammen aus der im Brief vorgegebenen Abfrage `git log --no-merges --cherry-pick --right-only` gegen den Startstand. Selektives Cherry-picking hält ältere Versand-, Editor- und Shell-Änderungen aus der Integration.

### J-7c6bda

Landed in `5f69ce886`, `2db7eb589`, `ea831a14b` und `0de6f4843`.

- `e5f7ced90` (P-110) gruppiert Archivdiktate nach Zürcher Archivmonat und Person. Die Datumsfilter und die separate Spalte «Öffnen» bleiben erhalten. Die Archivaktion prüft Sicht, Wiederöffnungsrecht, Version und Bearbeitungssperre. Die Freigabe bleibt historisch erhalten.
- `593c054ac` (P-125) erfasst Löschanträge separat mit Berechtigung, Version, Idempotenz und Audit. Die Bestätigung ändert weder Originale noch Aufbewahrung oder Workflowstatus. Die bestehende Sperre für Einträge im privaten Papierkorb gilt auch für die Vorschau.
- `ac13cd7b1` prüft die erfolgreiche Speicherung des Korrekturmodus vor dem Reload.

Blocked: keine.

Dropped:

- `42ab5ed59` (P-056) ist fachlich bereits auf der Basis. Sie legt beim Wiederöffnen eine eigene Arbeitsrevision an und enthält deren Regressionstest.
- `9e73200ab` passt Recorder, Fixture und Browserchecks an einen älteren Integrationsstand an. Die Basis enthält den eigenen SB-Versanddialog, den aktuellen Dateirundlauf und die eigenständige Routen-Tabelle.
- `e8b4f1cbd` ist fachlich bereits auf der Basis. Das Abschlussfenster lädt Ausgabeziele ohne persönliche Ausgabevorgaben.
- `1764dab26` ist teilweise bereits auf der Basis. Der Download hat einen zugänglichen Namen. Der zusätzliche Navigationscheck erwartete die alte Detailroute ohne Diktat-ID.
- `cb6108a7b` ist fachlich bereits auf der Basis. Der Schutzcode-Test prüft die Empfängerbestätigung am Computer und den direkten Versand ans Standardziel auf Mobilgeräten.
- `b18505ecb` ist fachlich bereits auf der Basis. Bei «Nur Schreibteams» fehlen andere Versandarten. Der aktuelle Test prüft zwei Teams, Speicherung nach Reload und Selbstkorrektur nach Aufhebung der Beschränkung.
- `357b35c4a` ist fachlich bereits auf der Basis. Die Arbeitslistenabfrage behandelt private Aufnahmen ohne Workflowzeile.
- `692e28727` ist fachlich bereits auf der Basis. Der Freigabetest prüft, dass die Wortschatzprüfung bei der Navigation zurückgestellt bleibt.

### J-c0e197

Landed in `f9c202a4c` und `0b60784f0`.

- `3a67fbdce` wartet nach einem expliziten Laden oder einer Revision auf die aktuelle Audioquelle. Das erstmalige Öffnen der Korrektur liest die vorhandene Ausrichtung weiterhin passiv.

Blocked: keine.

Dropped:

- `42ab5ed59` ist bereits auf der Basis. `e5f7ced90`, `593c054ac` und `ac13cd7b1` sind gemeinsame Quellcommits und in J-7c6bda berücksichtigt.
- `6a2c907ed` und `16d1d4fc5` sind fachlich bereits auf der Basis. Der Dateirundlauf prüft den sichtbaren Worteditor, dessen Lease und die Abwesenheit des zurückgerollten Dokumentmodus.
- `fb5ba84a6` ist fachlich bereits auf der Basis. Der Wiederholungsversuch prüft die getrennte Speicherung, Vorschau und Versandbestätigung.

### P-140

Landed in `659c62c4b` aus `3b932a538`. Administratoren bearbeiten die Sicherungseinstellungen im aktuellen Quellenformular. Der Import ordnet Personen und Pools weiter über dieselbe API zu. Die Oberfläche übernimmt die bereits hinterlegte Frist und zeigt bei fehlendem Ablaufdatum «Datum nicht verfügbar».

Dropped: keine. Blocked: keine.

### P-253

Landed in `d893df528` und `c7c857869` aus `c6c96e44e` (P-248), `9aed7c069` und `66a394082`. Das Browserfenster bindet einen ausgewählten benannten Entwurf. Direktlinks öffnen benannte Entwürfe vor der ersten Bindung im Lesemodus. Die optionale Regel und die angehefteten Bedienelemente gelten für den aktuellen Ansichtsbesuch. Die vorhandene Live-Übergabe zum Schreibplatz bleibt verfügbar. Schmale Geräte behalten den Recorder-only-Modus.

Dropped: keine. Blocked: keine.

### Teständerungen

Kein Upstream-Test wurde gelöscht oder umgeschrieben. Der Kliniktest für das bisher schreibgeschützte Archiv prüft jetzt die Wiederöffnung je berechtigter Zeile und behält die Verbote für Löschen und Wiederherstellen. Die vorhandenen Alignment-Assertions bleiben erhalten. Ihre Test-Fixture bindet ein abspielbereites Audioelement.

Der P-253-Browsertest prüft Anheften, Tastatur und Textauswahl bei 768 Pixeln mit feinem Zeiger. Bei 390 Pixeln prüft er stattdessen den Desktop-Hinweis und das geschlossene Live-Fenster. Der Test zur verspäteten Bindung simuliert das Ausblenden, hält die API-Antwort bis dahin zurück und prüft die Freigabe. Danach prüft er den von der aktuellen App vorgesehenen Reload beim Wiederanzeigen.

`clinic-spec/PROGRESS.md` und dessen Bytes und SHA256 im Build-Manifest sind aktualisiert. `clinic-evidence/PROGRESS.md` blieb unverändert.

## Commits

```text
c7c857869 clinic(P-253): verify pinning within the desktop shell contract
0b60784f0 clinic(J-c0e197): preserve passive alignment reads when opening cor...
0de6f4843 clinic(J-7c6bda): keep the archive Open action in its trailing column
d893df528 clinic(P-253): bind live drafts and pin web recording controls
659c62c4b clinic(P-140): configure import source backups in the existing form
ea831a14b clinic(J-7c6bda): verify the correction mode save before reload
f9c202a4c clinic(J-c0e197): wait for current audio before requesting alignment
2db7eb589 clinic(J-7c6bda): record non-destructive deletion requests
5f69ce886 clinic(J-7c6bda): group archived dictations and guard reopening
```

## Prüfungen

Die folgenden Blöcke enthalten die unveränderten Ausgaben der abschliessenden Läufe. Die vollständigen Projekt-Gates liegen gemäss Brief beim Orchestrator.

Die ersten Läufe deckten eine Live-Freigabe während der Wiederverbindung, veraltete Browserannahmen zu Desktopbreite und Reload sowie UI-Fixtures ohne abspielbereites Audio auf. Der abschliessende Lauf enthält die Korrekturen.

### JavaScript-Syntax

```sh
rtk node --check static/js/clinic/compose-archive.js
rtk node --check static/js/clinic/compose-correction.js
rtk node --check static/js/clinic/compose-detail.js
rtk node --check static/js/clinic/compose-import.js
rtk node --check static/js/clinic/compose-live.js
rtk node --check static/js/clinic/compose-worklist.js
rtk node --check static/js/clinic/correction-alignment-ui.js
rtk node --check static/js/clinic/import-source-routing.js
rtk node --check static/js/clinic/live-binding-ui.js
rtk node --check static/js/clinic/live-drafts-ui.js
rtk node --check static/js/clinic/workflow-actions-ui.js
rtk node --check tests/clinic/ui/compose-archive.test.js
rtk node --check tests/clinic/ui/compose-correction.test.js
rtk node --check tests/clinic/ui/compose-import.test.js
rtk node --check tests/clinic/ui/workflow-actions-ui.test.js
rtk node --check tests/clinic/ui/par-open-lease.test.js
```

Alle 16 Befehle endeten mit Exit 0 und leerer Ausgabe.

### Vitest

```sh
rtk npx vitest run tests/clinic/ui
```

Exit 0.

```text
 RUN  v2.1.9 /nvmetank1/projects/speakr/.claude/worktrees/wave-arch
 ✓ tests/clinic/ui/correction-toolbar-ui.test.js (27 tests) 26ms
 ✓ tests/clinic/ui/alignment-binding.test.js (49 tests) 67ms
 ✓ tests/clinic/ui/voice-commands-ui.test.js (11 tests) 14ms
 ✓ tests/clinic/ui/worklist-filters-ui.test.js (12 tests) 15ms
 ✓ tests/clinic/ui/clipboard-ui.test.js (19 tests) 22ms
 ✓ tests/clinic/ui/regex-ui.test.js (14 tests) 16ms
 ✓ tests/clinic/ui/columns-ui.test.js (17 tests) 21ms
 ✓ tests/clinic/ui/vocabulary-review-ui.test.js (19 tests) 25ms
 ✓ tests/clinic/ui/preferences-panel.test.js (13 tests) 27ms
 ✓ tests/clinic/ui/vocabulary-ui.test.js (30 tests) 30ms
 ✓ tests/clinic/ui/ui-api-client.test.js (23 tests) 37ms
 ✓ tests/clinic/ui/worklist-ui.test.js (22 tests) 24ms
 ✓ tests/clinic/ui/grants-ui.test.js (14 tests) 31ms
 ✓ tests/clinic/ui/v8-alignment-ui.test.js (18 tests) 53ms
 ✓ tests/clinic/ui/v8-word-highlight.test.js (19 tests) 96ms
 ✓ tests/clinic/ui/recordings-v8-look.test.js (15 tests) 26ms
 ✓ tests/clinic/ui/recordings-ui.test.js (53 tests) 37ms
 ✓ tests/clinic/ui/worklist-refresh-ui.test.js (15 tests) 29ms
 ✓ tests/clinic/ui/compose-vocabulary.test.js (18 tests) 28ms
 ✓ tests/clinic/ui/lease-ui.test.js (17 tests) 44ms
 ✓ tests/clinic/ui/templates-ui.test.js (26 tests) 251ms
 ✓ tests/clinic/ui/compose-archive.test.js (16 tests) 37ms
 ✓ tests/clinic/ui/clinic-recorder-adapter.test.js (17 tests) 83ms
 ✓ tests/clinic/ui/correction-waveform-controls.test.js (7 tests) 22ms
 ✓ tests/clinic/ui/compose-admin-pools.test.js (31 tests) 41ms
 ✓ tests/clinic/ui/compose-asr-profiles.test.js (19 tests) 46ms
 ✓ tests/clinic/ui/compose-settings.test.js (12 tests) 37ms
 ✓ tests/clinic/ui/asr-profiles-ui.test.js (17 tests) 21ms
 ✓ tests/clinic/ui/compose-authors.test.js (17 tests) 58ms
 ✓ tests/clinic/ui/compose-import.test.js (43 tests) 39ms
 ✓ tests/clinic/ui/compose-activity.test.js (53 tests) 47ms
 ✓ tests/clinic/ui/compose-output.test.js (46 tests) 95ms
 ✓ tests/clinic/ui/repeat-transcription.test.js (41 tests) 52ms
 ✓ tests/clinic/ui/compose-offline.test.js (28 tests) 272ms
 ✓ tests/clinic/ui/live-session-ui.test.js (13 tests) 16ms
 ✓ tests/clinic/ui/compose-users.test.js (18 tests) 22ms
 ✓ tests/clinic/ui/correction-modes-ui.test.js (14 tests) 17ms
 ✓ tests/clinic/ui/worklist-layout-ui.test.js (10 tests) 19ms
 ✓ tests/clinic/ui/audio-markers-ui.test.js (9 tests) 18ms
 ✓ tests/clinic/ui/compose-resources.test.js (12 tests) 25ms
 ✓ tests/clinic/ui/audio-edit-ui.test.js (12 tests) 16ms
 ✓ tests/clinic/ui/correction-editor-ui.test.js (15 tests) 37ms
 ✓ tests/clinic/ui/preferences-ui.test.js (10 tests) 22ms
 ✓ tests/clinic/ui/workflow-actions-ui.test.js (11 tests) 17ms
 ✓ tests/clinic/ui/correction-waveform-ui.test.js (11 tests) 22ms
 ✓ tests/clinic/ui/correction-alignment-ui.test.js (8 tests) 24ms
 ✓ tests/clinic/ui/compose-live.test.js (37 tests) 42ms
 ✓ tests/clinic/ui/compose-worklist.test.js (31 tests) 115ms
 ✓ tests/clinic/ui/correction-save-ui.test.js (11 tests) 41ms
 ✓ tests/clinic/ui/compose-settings-pedal-consent.test.js (9 tests) 17ms
 ✓ tests/clinic/ui/offline-crypto-ui.test.js (12 tests) 51ms
 ✓ tests/clinic/ui/directory-ui.test.js (13 tests) 18ms
 ✓ tests/clinic/ui/correction-document-ui.test.js (7 tests) 32ms
 ✓ tests/clinic/ui/acceptance-policy-ui.test.js (13 tests) 32ms
 ✓ tests/clinic/ui/offline-store-ui.test.js (13 tests) 90ms
 ✓ tests/clinic/ui/voice-consent-ui.test.js (8 tests) 21ms
 ✓ tests/clinic/ui/accounts-ui.test.js (15 tests) 25ms
 ✓ tests/clinic/ui/categories-ui.test.js (12 tests) 14ms
 ✓ tests/clinic/ui/compose-worklist-open.test.js (13 tests) 39ms
 ✓ tests/clinic/ui/par-pedal-replay.test.js (8 tests) 20ms
 ✓ tests/clinic/ui/key-bindings-ui.test.js (6 tests) 12ms
 ✓ tests/clinic/ui/playback-gain-ui.test.js (9 tests) 27ms
 ✓ tests/clinic/ui/compose-review.test.js (48 tests) 72ms
 ✓ tests/clinic/ui/compose-commands-templates.test.js (12 tests) 125ms
 ✓ tests/clinic/ui/recorder-phases-ui.test.js (10 tests) 17ms
 ✓ tests/clinic/ui/v8-worklist-prototype.test.js (19 tests) 36ms
 ✓ tests/clinic/ui/compose-detail.test.js (28 tests) 46ms
 ✓ tests/clinic/ui/jobs-ui.test.js (10 tests) 16ms
 ✓ tests/clinic/ui/persistence-gate.test.js (13 tests) 25ms
 ✓ tests/clinic/ui/record-level-ui.test.js (6 tests) 9ms
 ✓ tests/clinic/ui/par-worklist-layout.test.js (8 tests) 16ms
 ✓ tests/clinic/ui/dictation-protection-ui.test.js (11 tests) 11ms
 ✓ tests/clinic/ui/compose-jobs.test.js (19 tests) 18ms
 ✓ tests/clinic/ui/ui-token-contract.test.js (7 tests) 10ms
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
 ✓ tests/clinic/ui/clinic-recorder-clock.test.js (6 tests) 26ms
 ✓ tests/clinic/ui/richtext-editor-ui.test.js (10 tests) 14ms
 ✓ tests/clinic/ui/par-history-shortcut.test.js (6 tests) 22ms
 ✓ tests/clinic/ui/v8-profile-offline-login.test.js (12 tests) 14ms
 ✓ tests/clinic/ui/list-views-visual.test.js (8 tests) 18ms
 ✓ tests/clinic/ui/vox-gate.test.js (5 tests) 32ms
 ✓ tests/clinic/ui/dictation-properties-ui.test.js (10 tests) 10ms
 ✓ tests/clinic/ui/account-pages.test.js (5 tests) 17ms
 ✓ tests/clinic/ui/v8-save-contract.test.js (23 tests) 263ms
 ✓ tests/clinic/ui/history-ui.test.js (9 tests) 11ms
 ✓ tests/clinic/ui/takeover-and-rowfilter.test.js (7 tests) 141ms
 ✓ tests/clinic/ui/compose-correction.test.js (58 tests) 361ms
 ✓ tests/clinic/ui/pedal-ui.test.js (22 tests) 61ms
 ✓ tests/clinic/ui/pools-ui.test.js (8 tests) 36ms
 ✓ tests/clinic/ui/p04-submit-draft.test.js (18 tests) 156ms
 ✓ tests/clinic/ui/playback-tempo-ui.test.js (8 tests) 25ms
 ✓ tests/clinic/ui/audit-live-capture.test.js (9 tests) 442ms
 ✓ tests/clinic/ui/tooltip.test.js (10 tests) 11ms
 ✓ tests/clinic/ui/par-open-dispatch.test.js (9 tests) 23ms
 ✓ tests/clinic/ui/par-worklist-filters.test.js (4 tests) 17ms
 ✓ tests/clinic/ui/par-open-lease.test.js (6 tests) 40ms
 ✓ tests/clinic/ui/worklist-roles.test.js (8 tests) 28ms
 ✓ tests/clinic/ui/pedal-webhid.test.js (3 tests) 15ms
 ✓ tests/clinic/ui/context-bind-ui.test.js (24 tests) 20ms
 ✓ tests/clinic/ui/par-review-marker-editor.test.js (9 tests) 38ms
 ✓ tests/clinic/ui/handmic-webhid.test.js (18 tests) 488ms
stdout | tests/clinic/ui/worklist-load-states.test.js
You are running a development build of Vue.
Make sure to use the production build (*.prod.js) when deploying for production.
 ✓ tests/clinic/ui/admin-pool-lead.test.js (10 tests) 19ms
 ✓ tests/clinic/ui/compose-recordings.test.js (6 tests) 18ms
 ✓ tests/clinic/ui/wfb-finish-options.test.js (7 tests) 23ms
 ✓ tests/clinic/ui/assign-ui.test.js (11 tests) 17ms
 ✓ tests/clinic/ui/vocabulary-family-v8.test.js (4 tests) 12ms
 ✓ tests/clinic/ui/v8-schreibplatz.test.js (12 tests) 13ms
 ✓ tests/clinic/ui/workflow-contract-v130.test.js (12 tests) 11ms
 ✓ tests/clinic/ui/correction-recognition-marks.test.js (6 tests) 21ms
 ✓ tests/clinic/ui/par-own-enrollment.test.js (4 tests) 18ms
 ✓ tests/clinic/ui/par-metadata-fields.test.js (4 tests) 6ms
 ✓ tests/clinic/ui/wfb-acceptance-scopes.test.js (6 tests) 10ms
 ✓ tests/clinic/ui/compose-resources-presentation.test.js (6 tests) 14ms
 ✓ tests/clinic/ui/caution-words.test.js (5 tests) 12ms
 ✓ tests/clinic/ui/compose-recording.test.js (116 tests) 641ms
 ✓ tests/clinic/ui/worklist-load-states.test.js (1 test) 226ms
 ✓ tests/clinic/ui/ui-api-client-codes.test.js (17 tests) 13ms
 ✓ tests/clinic/ui/par-training-capability.test.js (3 tests) 9ms
 ✓ tests/clinic/ui/v8-verwaltung-content.test.js (11 tests) 9ms
 ✓ tests/clinic/ui/arbeitsseiten-v8.test.js (22 tests) 17ms
 ✓ tests/clinic/ui/dictation-choices.test.js (3 tests) 11ms
 ✓ tests/clinic/ui/history-labels.test.js (3 tests) 7ms
 ✓ tests/clinic/ui/compose-scoped-views.test.js (9 tests) 14ms
 ✓ tests/clinic/ui/workflow-actions-v8-130.test.js (4 tests) 10ms
 ✓ tests/clinic/ui/asr-consent-v8.test.js (4 tests) 9ms
 ✓ tests/clinic/ui/recorder-only.test.js (10 tests) 167ms
 ✓ tests/clinic/ui/compose-ops-v8.test.js (14 tests) 19ms
 ✓ tests/clinic/ui/correction-player-position.test.js (5 tests) 8ms
 ✓ tests/clinic/ui/par-worklist-refresh.test.js (3 tests) 40ms
 ✓ tests/clinic/ui/compose-command-catalog.test.js (1 test) 7ms
 ✓ tests/clinic/ui/correction-constituents-v8.test.js (2 tests) 33ms
 ✓ tests/clinic/ui/list-references.test.js (4 tests) 23ms
 ✓ tests/clinic/ui/list-safe-headings.test.js (4 tests) 59ms
 ✓ tests/clinic/ui/par-worklist-search.test.js (4 tests) 21ms
 ✓ tests/clinic/ui/clinic-recording-formats.test.js (1 test) 11ms
 ✓ tests/clinic/ui/no-auto-open-last-recording.test.js (3 tests) 30ms
 ✓ tests/clinic/ui/discovery.test.js (2 tests) 23ms
 ✓ tests/clinic/ui/neu-one-button.test.js (3 tests) 25ms
 ✓ tests/clinic/ui/par-recognition-choice.test.js (2 tests) 22ms
 ✓ tests/clinic/ui/par-asr-skip.test.js (4 tests) 39ms
 ✓ tests/clinic/ui/par-source-boundary.test.js (8 tests) 18ms
 ✓ tests/clinic/ui/processing-state.test.js (6 tests) 13ms
 ✓ tests/clinic/ui/v8-peaks-wiring.test.js (4 tests) 21ms
 ✓ tests/clinic/ui/v8-small-fixes.test.js (3 tests) 20ms
 ✓ tests/clinic/ui/recordings-text-pruefen.test.js (1 test) 7ms
 ✓ tests/clinic/ui/session-transport-ui.test.js (8 tests) 23ms
 Test Files  145 passed (145)
      Tests  2042 passed (2042)
   Start at  18:30:43
   Duration  5.66s (transform 32.36s, setup 0ms, collect 132.22s, tests 7.14s, environment 75ms, prepare 20.25s)
```

### Pytest für geänderte Python-Tests

```sh
rtk venv/bin/python -m pytest tests/clinic/browser/test_wfb_archive_projection.py tests/clinic/browser/test_wfb_delete_request_flow.py tests/clinic/test_audit_live_binding_browser.py tests/clinic/test_audit_live_draft_picker_browser.py tests/clinic/test_audit_live_layout_browser.py tests/clinic/test_wfb_delete_request.py tests/clinic/test_wp_mount_correction.py -q -p no:cacheprovider -n 4 --dist loadfile --timeout=180
```

Exit 0.

```text
bringing up nodes...
bringing up nodes...

.....................                                                    [100%]ℹ️  Inquire Mode: Disabled (set ENABLE_INQUIRE_MODE=true to enable)
ℹ️  Auto-deletion: Disabled (set ENABLE_AUTO_DELETION=true to enable)
ℹ️  User deletion: Enabled (all users can delete their recordings)
ℹ️  Video retention: Disabled (video uploads extract audio only)
2026-11-29 18:34:33,187 - src.utils.proxy - WARNING - X-Forwarded-For/-Proto/-Host are trusted from any client (TRUSTED_PROXY_HOPS=1, TRUSTED_PROXIES unset). Behind a reverse proxy, set TRUSTED_PROXIES to its address or network; with no proxy in front of Speakr, set TRUSTED_PROXY_HOPS=0.
2026-11-29 18:34:33,187 - src.app - INFO - Session cookies are NOT marked Secure. Set SESSION_COOKIE_SECURE=true for production HTTPS deployments.
2026-11-29 18:34:33,459 - src.services.llm - INFO - LLM client configured: read_timeout=600s, connect_timeout=30.0s, write_timeout=30.0s, max_retries=2
2026-11-29 18:34:33,686 - src.services.job_queue - INFO - FairJobQueue initialized: 0 transcription workers, 0 summary workers
2026-11-29 18:34:34,240 - src.app - INFO - SQLite WAL mode enabled for better concurrency
2026-11-29 18:34:34,240 - src.app - INFO - Removed world read access from /tmp/speakr_pytest_dc0p564x/test.db
2026-11-29 18:34:34,427 - src.app - INFO - Applied one-shot migration '0002_backfill_recording_updated_at'
2026-11-29 18:34:34,457 - src.app - INFO - Updated order values for 0 existing tag associations
2026-11-29 18:34:34,458 - src.app - INFO - meeting_date already in DATETIME format, skipping migration
2026-11-29 18:34:34,465 - src.app - INFO - Created unique index ix_user_sso_subject on user.sso_subject
2026-11-29 18:34:34,467 - src.app - INFO - Created index ix_recording_user_file_hash on recording (user_id, file_hash)
2026-11-29 18:34:34,479 - src.app - INFO - Applied one-shot migration 'v8_146_notice_handoff'
2026-11-29 18:34:34,480 - src.app - INFO - Initialized default transcript_length_limit setting
2026-11-29 18:34:34,481 - src.app - INFO - Initialized default default_storage_quota_mb setting
2026-11-29 18:34:34,482 - src.app - INFO - Initialized default max_file_size_mb setting
2026-11-29 18:34:34,483 - src.app - INFO - Initialized default login_max_failed_attempts setting
2026-11-29 18:34:34,484 - src.app - INFO - Initialized default login_lockout_minutes setting
2026-11-29 18:34:34,485 - src.app - INFO - Initialized default max_audio_only_video_size_mb setting
2026-11-29 18:34:34,486 - src.app - INFO - Initialized default asr_timeout_seconds setting
2026-11-29 18:34:34,487 - src.app - INFO - Initialized admin_default_summary_prompt setting
2026-11-29 18:34:34,488 - src.app - INFO - Initialized admin_default_title_prompt setting
2026-11-29 18:34:34,489 - src.app - INFO - Initialized admin_default_contextual_speaker_prompt setting
2026-11-29 18:34:34,491 - src.app - INFO - Initialized recording_disclaimer setting
2026-11-29 18:34:34,491 - src.app - INFO - Initialized upload_disclaimer setting
2026-11-29 18:34:34,493 - src.app - INFO - Initialized custom_banner setting
2026-11-29 18:34:34,493 - src.app - INFO - Initialized disable_auto_summarization setting
2026-11-29 18:34:34,494 - src.app - INFO - Initialized disable_auto_translation setting
2026-11-29 18:34:34,495 - src.app - INFO - Initialized admin_default_hotwords setting
2026-11-29 18:34:34,496 - src.app - INFO - Initialized admin_default_initial_prompt setting
2026-11-29 18:34:34,497 - src.app - INFO - Initialized enable_folders setting
2026-11-29 18:34:34,498 - src.app - INFO - Initialized default_timezone setting
2026-11-29 18:34:34,499 - src.app - INFO - Initialized permission_create_groups setting
2026-11-29 18:34:34,500 - src.app - INFO - Initialized audit_log_notice_dismissed setting
2026-11-29 18:34:34,500 - src.app - INFO - Initialized users_can_delete setting
2026-11-29 18:34:34,501 - src.app - INFO - Initialized enable_auto_deletion setting
2026-11-29 18:34:34,502 - src.app - INFO - Initialized global_retention_days setting
2026-11-29 18:34:34,503 - src.app - INFO - Initialized deletion_mode setting
2026-11-29 18:34:34,504 - src.app - INFO - Initialized recording_tombstone_days setting
2026-11-29 18:34:34,504 - src.app - INFO - Initialized video_retention setting
2026-11-29 18:34:34,505 - src.app - INFO - Initialized video_passthrough_asr setting
2026-11-29 18:34:34,506 - src.app - INFO - Initialized asr_async_jobs setting
2026-11-29 18:34:34,507 - src.app - INFO - Initialized help_center_url setting
2026-11-29 18:34:34,508 - src.app - INFO - Initialized help_center_label setting
2026-11-29 18:34:34,509 - src.app - INFO - Initialized default_ui_theme setting
2026-11-29 18:34:34,510 - src.app - INFO - Initialized default_color_scheme setting
2026-11-29 18:34:34,511 - src.app - INFO - Initialized default_audio_player_position setting
2026-11-29 18:34:34,512 - src.app - INFO - Initialized max_concurrent_uploads setting
2026-11-29 18:34:34,513 - src.app - INFO - Initialized session_idle_timeout_minutes setting
2026-11-29 18:34:34,514 - src.app - INFO - Initialized api_query_tokens_enabled setting
2026-11-29 18:34:34,515 - src.app - INFO - Initialized sso_api_tokens_enabled setting
2026-11-29 18:34:34,516 - src.app - INFO - Initialized sso_api_allowed_clients setting
2026-11-29 18:34:34,516 - src.app - INFO - Initialized sso_api_exchange_clients setting
2026-11-29 18:34:34,517 - src.app - INFO - Initialized sso_api_scopes setting
2026-11-29 18:34:34,519 - src.app - INFO - Initialized sso_api_client_scopes setting
2026-11-29 18:34:34,520 - src.app - INFO - Initialized sso_api_client_names setting
2026-11-29 18:34:34,521 - src.app - INFO - Initialized audit_log_enabled setting
2026-11-29 18:34:34,522 - src.app - INFO - Initialized audit_log_retention_days setting
2026-11-29 18:34:34,523 - src.app - INFO - Initialized audit_log_store_ip setting
2026-11-29 18:34:34,523 - src.app - INFO - Initialized audit_log_record_views setting
2026-11-29 18:34:34,541 - src.app - INFO - Applied one-shot migration '0001_normalize_transcription_language'
2026-11-29 18:34:34,545 - src.app - INFO - Linked transcript speakers to saved speakers in 0 recording(s)
2026-11-29 18:34:34,546 - src.app - INFO - Applied one-shot migration '0003_link_transcript_speakers'
2026-11-29 18:34:34,546 - src.app - INFO - Applied one-shot migration '0004_remove_orphaned_speaker_rows'
2026-11-29 18:34:34,547 - src.app - INFO - Applied one-shot migration '0005_clear_stale_session_links'
2026-11-29 18:34:34,547 - src.app - INFO - Applied one-shot migration '0006_folder_group_name_index'
2026-11-29 18:34:34,553 - src.app - INFO - Applied one-shot migration '0008_remove_generic_speaker_labels'
2026-11-29 18:34:34,554 - src.app - INFO - Applied one-shot migration '0010_clear_ended_session_text'
2026-11-29 18:34:34,562 - src.app - INFO - LLM client initialized:  / 
2026-11-29 18:34:34,563 - src.app - INFO - === Speakr v0.11.1 Starting Up ===
2026-11-29 18:34:34,572 - src.services.transcription.registry - INFO - Initialized transcription connector: openai_whisper
2026-11-29 18:34:34,572 - src.services.transcription.registry - INFO - Capabilities: ['CHUNKING', 'LANGUAGE_DETECTION', 'HOTWORDS', 'INITIAL_PROMPT', 'TIMESTAMPS']
2026-11-29 18:34:34,572 - src.app - INFO - Transcription connector initialized: openai_whisper
2026-11-29 18:34:34,572 - src.app - INFO - Connector capabilities: ['CHUNKING', 'LANGUAGE_DETECTION', 'HOTWORDS', 'INITIAL_PROMPT', 'TIMESTAMPS']
2026-11-29 18:34:34,572 - src.app - INFO - Speaker diarization: NOT AVAILABLE (connector does not support it)
2026-11-29 18:34:34,906 - src.app - INFO - Set MAX_CONTENT_LENGTH to 1000MB (max_file_size_mb=250, max_audio_only_video_size_mb=1000)
2026-11-29 18:34:34,906 - src.app - INFO - Singleton 'speakr.job_queue_owner': this process holds it
2026-11-29 18:34:34,910 - src.services.job_queue - INFO - Started 0 transcription workers, 0 summary workers, 0 index workers and 0 convert workers
2026-11-29 18:34:34,917 - src.app - INFO - Job queues started: transcription (0 workers, 0 queued), summary (0 workers, 0 queued), index (0 workers, 0 queued), convert (0 workers, 0 queued)
2026-11-29 18:34:34,917 - src.app - INFO - Singleton 'speakr.auto_deletion_owner': this process holds it
2026-11-29 18:34:34,917 - src.app - INFO - Archival scheduler started - will run daily at 2:00 AM
2026-11-29 18:34:34,917 - src.app - INFO - Archival scheduler initialized - running daily at 2:00 AM
2026-11-29 18:34:34,917 - src.app - INFO - Next archival scheduled for: 2026-11-30 02:00:00 (in 7.4 hours)
2026-11-29 18:34:34,918 - src.app - INFO - Singleton 'speakr.session_cleanup_owner': this process holds it
2026-11-29 18:34:34,918 - src.app - INFO - Recording-session cleanup scheduler started (interval=3600s)
2026-11-29 18:34:34,918 - src.app - INFO - ✅ Recording-session cleanup scheduler initialized
2026-11-29 18:34:34,918 - src.app - INFO - Singleton 'speakr.voice_embedding_check_owner': this process holds it
2026-11-29 18:34:34,918 - src.app - INFO - Voice embedding check disabled (DISABLE_VOICE_EMBEDDING_CHECK=true)

21 passed in 87.65s (0:01:27)
```

### Paketverifier

```sh
rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec
```

Exit 0.

```text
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

WP-REPORT: DONE — Vier Pakete integriert. Alle im Brief vereinbarten Prüfungen bestanden.
