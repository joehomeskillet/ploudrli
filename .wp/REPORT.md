# Design-Preview für Ploudrli

Worktree `/nvmetank1/projects/speakr/.claude/worktrees/design-preview`  
Branch `preview/design-20261129`  
Basis `fork/dev` bei `25ebd005a7c4096597ad0acca499bb1528771b3b`

## Merge-Commits

| Paket | Paket-Commit | Lokaler Merge-Commit |
| --- | --- | --- |
| LY-01 | `e1414caa6731cb195e5a04c56cec6819222b512a` | `6b8385d7bf47fb34002dd730a859f95f12182a99` |
| MB-02 | `07e7648f44b2d8a02922a0bc369e95f50eb19357` | `0604a9ade0e3ba39f4e95e62fcca11c6557a058d` |
| LY-06 | `c864e9169bf28344d5c380d1581f6a59d4fb457b` | `73920e07b591861e897b43b6e9de6196f09f51e4` |
| LY-03 | `861125ba29c66d824f0628d463d767273ef7b115` | `0d102d0c137d1d1fd5626908b83aa2cba9ef6b21` |
| LY-05 | `2f49f7c1cde0bbc82fecf110fbe2a52af166c82f` | `e84d75c6d4bac9991a85b9757436eee4744dda3e` |
| LY-09 | `1c2be8bc9b036201e998a2e3de97247f01a6b7ff` | `88ee219ac38649b6f134809c98e3d867378eb52b` |
| LY-13 | `a09e85cb0d7995b298b321d176e131d36fdcd090` | `97423e5855e1560111ac24bc6286f988fbc4c8d0` |
| LY-15 | `11e4ffaa75fb0b799f85c9e8407a62e25370b563` | `27b3abfea9b637ae4a844f9f1c0bf17a03b89d49` |
| LY-14 | `c3de1d11ef773a18fc02aba0acfb776c4cbfdc50` | `6719551f2459a9fa80dfaf19dacb7b1d55130a1f` |
| LY-17 | `57579c6a0ce23a4dbbbe205839f0a87f89a3098b` | `fd9ef4b5094a4ebd54911dcf2a495a67b32e2f0d` |

## Konfliktauflösung

Die Layoutpakete bestimmen Aufbau, Navigation und Darstellung. Fachlogik, Schutzprüfungen, API-Verträge und Datenverarbeitung folgen dev. Bei Testkonflikten wurden die Erwartungen zum zusammengeführten Code gewählt.

### LY-01

Flacher Header, Profilnavigation und mobiler Recorder aus LY. Live-Entwurfskomponente, Browser-History beim Verlassen, Upload-Beleg, Idempotenz, Einwilligung und Eingabebindungen aus dev erhalten. Browser-Erwartungen an Routen, Sichtbarkeit und Typfilter angepasst.

Konfliktdateien

  - `static/js/app.modular.js`
  - `static/js/clinic/compose-recording.js`
  - `static/js/clinic/recorder-phases-ui.js`
  - `templates/index.html`
  - `tests/clinic/browser/test_recordings_filters.py`
  - `tests/clinic/browser/test_v8_browser_pages.py`
  - `tests/clinic/browser/test_v8_header_menus.py`
  - `tests/clinic/browser/test_v8_recorder_adapter.py`
  - `tests/clinic/browser/test_v8_registry.py`
  - `tests/clinic/browser/v8_browser_support.py`
  - `tests/clinic/browser/v8_page_navigation.py`

### MB-02

Recorder-Ansicht und mobile Routen übernommen. Flachen Header, Sendebestätigung mit Empfängervorschau, private Takes, Papierkorb, Typfilter, offene Übergaben und einheitliche Fehlerseite erhalten.

Konfliktdateien

  - `static/css/clinic-admin.css`
  - `static/css/clinic-lists.css`
  - `static/css/clinic-v8.css`
  - `static/js/app.modular.js`
  - `static/js/clinic/compose-recording.js`
  - `static/js/clinic/compose-recordings.js`
  - `static/js/clinic/recorder-phases-ui.js`
  - `static/js/clinic/recordings-ui.js`
  - `templates/errors/minimal.html`
  - `templates/index.html`
  - `tests/clinic/browser/test_import_source_routing.py`
  - `tests/clinic/browser/test_recordings_filters.py`
  - `tests/clinic/test_wp_v8_shell_mount_menu.py`

### LY-06

Editor bei schmaler Ansicht ausblenden und Autosave aussetzen. Ungespeicherten Text im Arbeitsspeicher erhalten. Kontowechsel, zeitlich begrenzte Saves und Live-Prüfschritt aus dev beibehalten.

Konfliktdateien

  - `static/css/clinic-v8.css`
  - `static/js/app.modular.js`
  - `static/js/clinic/compose-correction.js`
  - `static/js/clinic/compose-recording.js`
  - `static/js/clinic/correction-save-ui.js`
  - `templates/index.html`
  - `tests/clinic/browser/test_import_source_routing.py`
  - `tests/clinic/test_audit_live_handoff_browser.py`

### LY-03

Aufnahmezeiten und Fortsetzung bestehender Entwürfe übernommen. Aufnahmetypen, Spracherkennungsfluss und idempotenten Upload aus dev erhalten.

Konfliktdateien

  - `static/js/app.modular.js`
  - `static/js/clinic/compose-recording.js`
  - `static/js/clinic/recorder-phases-ui.js`
  - `templates/index.html`
  - `tests/clinic/browser/test_v8_recorder_adapter.py`

### LY-05

Filterraster, Aufnahmeeinstieg im Listenkopf und vereinfachte Liste übernommen. Typfilter, Papierkorb, offene Übergaben und separate Sendebestätigung aus dev erhalten. Recorder-Modul bei Bedarf geladen.

Konfliktdateien

  - `static/css/clinic-lists.css`
  - `static/js/app.modular.js`
  - `static/js/clinic/compose-recording.js`
  - `static/js/clinic/compose-recordings.js`
  - `static/js/clinic/recorder-phases-ui.js`
  - `static/js/clinic/recordings-ui.js`
  - `templates/index.html`
  - `tests/clinic/browser/test_recordings_filters.py`
  - `tests/clinic/browser/test_v8_recorder_adapter.py`
  - `tests/clinic/test_wp_fx_firstword_browser.py`
  - `tests/clinic/test_wp_v8_130_release_browser.py`
  - `tests/clinic/test_wp_v8_149_entry_points.py`
  - `tests/clinic/test_wp_v8_99_admin_shell.py`
  - `tests/clinic/test_wp_v8_p02_case_display.py`
  - `tests/clinic/test_wp_v8_proto_specificity.py`
  - `tests/clinic/test_wp_v8_shell_mount_menu.py`
  - `tests/clinic/test_wp_v8_verwaltung_shell.py`
  - `tests/clinic/ui/list-views-visual.test.js`

### LY-09

Zeilenraster und getrennte Angaben zu Status und nächstem Schritt übernommen. Angaben zu Ablage und Sichtbarkeit nur bei vorhandenen Daten anzeigen. Berechtigungen, fehlgeschlagene Transkriptionen, offene Übergaben, Idempotenz und die einheitliche Fehlerseite erhalten.

Konfliktdateien

  - `src/clinic/guard.py`
  - `src/clinic/recordings_list.py`
  - `static/css/clinic-lists.css`
  - `static/js/app.modular.js`
  - `static/js/clinic/api-client.js`
  - `static/js/clinic/compose-recording.js`
  - `static/js/clinic/compose-recordings.js`
  - `static/js/clinic/recorder-phases-ui.js`
  - `static/js/clinic/recordings-ui.js`
  - `templates/index.html`
  - `tests/clinic/browser/test_recordings_filters.py`
  - `tests/clinic/browser/test_v8_recorder_adapter.py`
  - `tests/clinic/test_wp_v8_p02_case_display.py`
  - `tests/clinic/ui/compose-recording.test.js`
  - `tests/clinic/ui/neu-one-button.test.js`
  - `tests/clinic/ui/recordings-v8-look.test.js`

### LY-13

Verdeckten Recorder gegen HID-Eingaben geschützt. Serverseitige Validierung weist Requests mit `take_id` und `live_revision` gemeinsam zurück. Versionierte Versandvorgaben und explizite Vorlagenauswahl bleiben wirksam.

Konfliktdateien

  - `src/clinic/routes_workflow.py`
  - `static/js/app.modular.js`
  - `static/js/clinic/compose-recording.js`
  - `static/js/clinic/compose-recordings.js`
  - `static/js/clinic/recordings-ui.js`
  - `templates/index.html`
  - `tests/clinic/ui/compose-recording.test.js`
  - `tests/clinic/ui/handmic-webhid.test.js`

### LY-15

Direkte Zeilenaktivierung, Rückkehr mit Fokus und Scrollposition sowie UUID-Editorlinks übernommen. Browser-History und Editor-Navigation mit dev-Schutz für ungespeicherte Live-Diktate verbunden. Empfängerprüfung und Idempotenz erhalten.

Konfliktdateien

  - `clinic-evidence/PROGRESS.md`
  - `src/api/system.py`
  - `src/clinic/routes_workflow.py`
  - `static/css/clinic-lists.css`
  - `static/js/app.modular.js`
  - `static/js/clinic/compose-correction.js`
  - `static/js/clinic/compose-live.js`
  - `static/js/clinic/compose-recording.js`
  - `static/js/clinic/compose-recordings.js`
  - `static/js/clinic/compose-worklist.js`
  - `static/js/clinic/recorder-phases-ui.js`
  - `static/js/clinic/recordings-ui.js`
  - `templates/index.html`
  - `tests/clinic/browser/test_editor_resize_draft.py`
  - `tests/clinic/browser/test_recordings_filters.py`
  - `tests/clinic/browser/test_v8_recorder_adapter.py`
  - `tests/clinic/test_wp_mount_worklist.py`
  - `tests/clinic/test_wp_v8_p02_case_display.py`
  - `tests/clinic/test_wp_v8_shell_mount_menu.py`
  - `tests/clinic/ui/compose-recording.test.js`
  - `tests/clinic/ui/handmic-webhid.test.js`
  - `tests/clinic/ui/neu-one-button.test.js`

### LY-14

Prüfschritt und geschützte Editor-Navigation integriert. Live-Empfängerauswahl, History und dev-API-Handler erhalten. Detailaktionen lösen nach Metadatenänderungen eine Aktualisierung aus.

Konfliktdateien

  - `src/clinic/routes_workflow.py`
  - `static/css/clinic-admin.css`
  - `static/js/app.modular.js`
  - `static/js/clinic/compose-correction.js`
  - `static/js/clinic/compose-live.js`
  - `static/js/clinic/compose-recording.js`
  - `static/js/clinic/recorder-phases-ui.js`
  - `templates/index.html`
  - `tests/clinic/browser/test_import_source_routing.py`
  - `tests/clinic/browser/test_v8_recorder_adapter.py`
  - `tests/clinic/ui/compose-recording.test.js`
  - `tests/clinic/ui/neu-one-button.test.js`

### LY-17

Editor-Entwurf beim Öffnen der Details behalten. Wechsel vor Sperr- und Metadatenaktionen absichern. Arbeitslistenlink und Reload-Schutz übernommen. Optionale Einstellungen beim erneuten Senden ausgeblendet. Sendebestätigung, Upload-Fortschritt und Tastaturbelegung aus dev erhalten.

Konfliktdateien

  - `clinic-evidence/PROGRESS.md`
  - `src/api/system.py`
  - `src/clinic/routes_workflow.py`
  - `static/css/clinic-v8.css`
  - `static/js/app.modular.js`
  - `static/js/clinic/compose-correction.js`
  - `static/js/clinic/compose-detail.js`
  - `static/js/clinic/compose-live.js`
  - `static/js/clinic/compose-recording.js`
  - `static/js/clinic/compose-recordings.js`
  - `static/js/clinic/compose-worklist.js`
  - `static/js/clinic/recorder-phases-ui.js`
  - `static/js/clinic/recordings-ui.js`
  - `tests/clinic/browser/test_adm_recipient_choices.py`
  - `tests/clinic/browser/test_editor_resize_draft.py`
  - `tests/clinic/browser/test_v8_browser_pages.py`
  - `tests/clinic/browser/test_v8_recorder_adapter.py`
  - `tests/clinic/browser/test_v8_registry.py`
  - `tests/clinic/browser/v8_browser_support.py`
  - `tests/clinic/test_audit_live_handoff_browser.py`
  - `tests/clinic/test_wp_v8_130_release_browser.py`
  - `tests/clinic/test_wp_v8_recordings_api.py`
  - `tests/clinic/test_wp_v8_shell_mount_dictation.py`
  - `tests/clinic/ui/compose-recording.test.js`
  - `tests/clinic/ui/neu-one-button.test.js`

## Angeforderte Checks

### Konfliktmarkierungen

Befehl

```sh
rtk git grep -n '^<<<<<<<'
```

Exitcode `1`. Keine Ausgabe.

Exitcode `1` bedeutet hier, dass Git keine Treffer fand.

### CSS-Build

Befehl

```sh
rtk scripts/build_css.sh
```

Exitcode `0`.

```text
Downloading https://github.com/tailwindlabs/tailwindcss/releases/download/v3.4.19/tailwindcss-linux-x64
Browserslist: caniuse-lite is outdated. Please run:
  npx update-browserslist-db@latest
  Why you should do it regularly: https://github.com/browserslist/update-db#readme

Rebuilding...

Done in 7228ms.
```

### Python-Kompilierung

Befehl

```sh
rtk venv/bin/python -m compileall -q src
```

Exitcode `0`. Keine Ausgabe.

### JavaScript-Syntax

Die folgenden 31 Befehle wurden einzeln ausgeführt. Jeder endete mit Exitcode `0` und lieferte keine Ausgabe.

```sh
rtk node --check static/js/app.modular.js
rtk node --check static/js/clinic/accounts-ui.js
rtk node --check static/js/clinic/audio-edit-ui.js
rtk node --check static/js/clinic/columns-ui.js
rtk node --check static/js/clinic/compose-admin-pools.js
rtk node --check static/js/clinic/compose-archive.js
rtk node --check static/js/clinic/compose-authors.js
rtk node --check static/js/clinic/compose-correction.js
rtk node --check static/js/clinic/compose-detail.js
rtk node --check static/js/clinic/compose-import.js
rtk node --check static/js/clinic/compose-jobs.js
rtk node --check static/js/clinic/compose-live.js
rtk node --check static/js/clinic/compose-offline.js
rtk node --check static/js/clinic/compose-output.js
rtk node --check static/js/clinic/compose-recording.js
rtk node --check static/js/clinic/compose-recordings.js
rtk node --check static/js/clinic/compose-settings.js
rtk node --check static/js/clinic/compose-worklist.js
rtk node --check static/js/clinic/correction-editor-ui.js
rtk node --check static/js/clinic/correction-save-ui.js
rtk node --check static/js/clinic/finish-options-ui.js
rtk node --check static/js/clinic/managed-recorder-drafts.js
rtk node --check static/js/clinic/metadata-edit-ui.js
rtk node --check static/js/clinic/record-level-ui.js
rtk node --check static/js/clinic/recorder-only.js
rtk node --check static/js/clinic/recorder-phases-ui.js
rtk node --check static/js/clinic/recordings-ui.js
rtk node --check static/js/clinic/vocabulary-review-ui.js
rtk node --check static/js/clinic/worklist-filters-ui.js
rtk node --check static/js/modules/composables/audio.js
rtk node --check static/js/modules/composables/ui.js
```

### App-Import

Der Import nutzte eine temporäre SQLite-Datenbank, einen generierten Testschlüssel und deaktivierte Hintergrundaufgaben. Der erste Lauf scheiterte an der fehlenden lokalen ASR-Adresse. Der zweite Lauf fand die Adresse und verlangte einen Schlüssel. Mit synthetischer Konfiguration startete die App beim dritten Import. Die Loopback-Adressen dienten der Initialisierung von Clients.

#### Erster Lauf

Befehl

```sh
rtk venv/bin/python -c 'import os
import secrets
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory(prefix="ploudrli-preview-import-") as directory:
    root = Path(directory)
    os.environ.update(
        PYTHON_DOTENV_DISABLED="1",
        CLINIC_MODE="1",
        CLINIC_WEB_ONLY="0",
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{root / '"'"'import.sqlite3'"'"'}",
        UPLOAD_FOLDER=str(root / "uploads"),
        SECRET_KEY=secrets.token_hex(32),
        SPEAKR_SKIP_BACKGROUND_TASKS="true",
        DISABLE_VOICE_EMBEDDING_CHECK="true",
        ENABLE_AUTO_PROCESSING="false",
        RATELIMIT_ENABLED="false",
    )
    sys.path.insert(0, ".")
    import src.app'
```

Exitcode `1`.

```text
ℹ️  Inquire Mode: Disabled (set ENABLE_INQUIRE_MODE=true to enable)
ℹ️  Auto-deletion: Disabled (set ENABLE_AUTO_DELETION=true to enable)
ℹ️  User deletion: Enabled (all users can delete their recordings)
ℹ️  Video retention: Disabled (video uploads extract audio only)
2026-11-29 09:20:43,450 - src.utils.proxy - WARNING - X-Forwarded-For/-Proto/-Host are trusted from any client (TRUSTED_PROXY_HOPS=1, TRUSTED_PROXIES unset). Behind a reverse proxy, set TRUSTED_PROXIES to its address or network; with no proxy in front of Speakr, set TRUSTED_PROXY_HOPS=0.
2026-11-29 09:20:43,451 - src.app - INFO - Session cookies are NOT marked Secure. Set SESSION_COOKIE_SECURE=true for production HTTPS deployments.
2026-11-29 09:20:44,198 - src.services.job_queue - INFO - FairJobQueue initialized: 2 transcription workers, 2 summary workers
2026-11-29 09:20:44,482 - src.app - INFO - SQLite WAL mode enabled for better concurrency
2026-11-29 09:20:44,482 - src.app - INFO - Removed world read access from /tmp/ploudrli-preview-import-6b_ao611/import.sqlite3
2026-11-29 09:20:44,554 - src.app - INFO - Applied one-shot migration '0002_backfill_recording_updated_at'
2026-11-29 09:20:44,585 - src.app - INFO - Updated order values for 0 existing tag associations
2026-11-29 09:20:44,586 - src.app - INFO - meeting_date already in DATETIME format, skipping migration
2026-11-29 09:20:44,592 - src.app - INFO - Created unique index ix_user_sso_subject on user.sso_subject
2026-11-29 09:20:44,594 - src.app - INFO - Created index ix_recording_user_file_hash on recording (user_id, file_hash)
2026-11-29 09:20:44,606 - src.app - INFO - Applied one-shot migration 'v8_146_notice_handoff'
2026-11-29 09:20:44,608 - src.app - INFO - Initialized default transcript_length_limit setting
2026-11-29 09:20:44,609 - src.app - INFO - Initialized default default_storage_quota_mb setting
2026-11-29 09:20:44,610 - src.app - INFO - Initialized default max_file_size_mb setting
2026-11-29 09:20:44,611 - src.app - INFO - Initialized default login_max_failed_attempts setting
2026-11-29 09:20:44,612 - src.app - INFO - Initialized default login_lockout_minutes setting
2026-11-29 09:20:44,614 - src.app - INFO - Initialized default max_audio_only_video_size_mb setting
2026-11-29 09:20:44,615 - src.app - INFO - Initialized default asr_timeout_seconds setting
2026-11-29 09:20:44,616 - src.app - INFO - Initialized admin_default_summary_prompt setting
2026-11-29 09:20:44,617 - src.app - INFO - Initialized admin_default_title_prompt setting
2026-11-29 09:20:44,619 - src.app - INFO - Initialized admin_default_contextual_speaker_prompt setting
2026-11-29 09:20:44,620 - src.app - INFO - Initialized recording_disclaimer setting
2026-11-29 09:20:44,621 - src.app - INFO - Initialized upload_disclaimer setting
2026-11-29 09:20:44,622 - src.app - INFO - Initialized custom_banner setting
2026-11-29 09:20:44,622 - src.app - INFO - Initialized disable_auto_summarization setting
2026-11-29 09:20:44,623 - src.app - INFO - Initialized disable_auto_translation setting
2026-11-29 09:20:44,624 - src.app - INFO - Initialized admin_default_hotwords setting
2026-11-29 09:20:44,625 - src.app - INFO - Initialized admin_default_initial_prompt setting
2026-11-29 09:20:44,626 - src.app - INFO - Initialized enable_folders setting
2026-11-29 09:20:44,627 - src.app - INFO - Initialized default_timezone setting
2026-11-29 09:20:44,628 - src.app - INFO - Initialized permission_create_groups setting
2026-11-29 09:20:44,629 - src.app - INFO - Initialized audit_log_notice_dismissed setting
2026-11-29 09:20:44,630 - src.app - INFO - Initialized users_can_delete setting
2026-11-29 09:20:44,631 - src.app - INFO - Initialized enable_auto_deletion setting
2026-11-29 09:20:44,632 - src.app - INFO - Initialized global_retention_days setting
2026-11-29 09:20:44,633 - src.app - INFO - Initialized deletion_mode setting
2026-11-29 09:20:44,634 - src.app - INFO - Initialized recording_tombstone_days setting
2026-11-29 09:20:44,635 - src.app - INFO - Initialized webhook_delivery_retention_days setting
2026-11-29 09:20:44,636 - src.app - INFO - Initialized webhook_omit_titles setting
2026-11-29 09:20:44,637 - src.app - INFO - Initialized auto_export_delete_with_recording setting
2026-11-29 09:20:44,638 - src.app - INFO - Initialized video_retention setting
2026-11-29 09:20:44,639 - src.app - INFO - Initialized video_passthrough_asr setting
2026-11-29 09:20:44,640 - src.app - INFO - Initialized asr_async_jobs setting
2026-11-29 09:20:44,641 - src.app - INFO - Initialized help_center_url setting
2026-11-29 09:20:44,642 - src.app - INFO - Initialized help_center_label setting
2026-11-29 09:20:44,643 - src.app - INFO - Initialized default_ui_theme setting
2026-11-29 09:20:44,644 - src.app - INFO - Initialized default_color_scheme setting
2026-11-29 09:20:44,645 - src.app - INFO - Initialized default_audio_player_position setting
2026-11-29 09:20:44,646 - src.app - INFO - Initialized max_concurrent_uploads setting
2026-11-29 09:20:44,647 - src.app - INFO - Initialized session_idle_timeout_minutes setting
2026-11-29 09:20:44,648 - src.app - INFO - Initialized api_query_tokens_enabled setting
2026-11-29 09:20:44,649 - src.app - INFO - Initialized sso_api_tokens_enabled setting
2026-11-29 09:20:44,650 - src.app - INFO - Initialized sso_api_allowed_clients setting
2026-11-29 09:20:44,651 - src.app - INFO - Initialized sso_api_exchange_clients setting
2026-11-29 09:20:44,652 - src.app - INFO - Initialized sso_api_scopes setting
2026-11-29 09:20:44,652 - src.app - INFO - Initialized sso_api_client_scopes setting
2026-11-29 09:20:44,653 - src.app - INFO - Initialized sso_api_client_names setting
2026-11-29 09:20:44,654 - src.app - INFO - Initialized audit_log_enabled setting
2026-11-29 09:20:44,655 - src.app - INFO - Initialized audit_log_retention_days setting
2026-11-29 09:20:44,656 - src.app - INFO - Initialized audit_log_store_ip setting
2026-11-29 09:20:44,657 - src.app - INFO - Initialized audit_log_record_views setting
2026-11-29 09:20:44,674 - src.app - INFO - Applied one-shot migration '0001_normalize_transcription_language'
2026-11-29 09:20:44,681 - src.app - INFO - Linked transcript speakers to saved speakers in 0 recording(s)
2026-11-29 09:20:44,682 - src.app - INFO - Applied one-shot migration '0003_link_transcript_speakers'
2026-11-29 09:20:44,682 - src.app - INFO - Applied one-shot migration '0004_remove_orphaned_speaker_rows'
2026-11-29 09:20:44,683 - src.app - INFO - Applied one-shot migration '0005_clear_stale_session_links'
2026-11-29 09:20:44,684 - src.app - INFO - Applied one-shot migration '0006_folder_group_name_index'
2026-11-29 09:20:44,690 - src.app - INFO - Applied one-shot migration '0008_remove_generic_speaker_labels'
2026-11-29 09:20:44,690 - src.app - INFO - Applied one-shot migration '0010_clear_ended_session_text'
2026-11-29 09:20:44,691 - src.app - INFO - Clinic original sweep: scanned=0 removed_leftovers=0 incomplete=0 awaiting_row=0 errors=0
2026-11-29 09:20:44,698 - src.app - ERROR - Failed to initialize LLM client: no text model configured (set TEXT_MODEL_BASE_URL, and TEXT_MODEL_API_KEY for a hosted service)
2026-11-29 09:20:44,698 - src.app - INFO - === Speakr v0.11.1 Starting Up ===
2026-11-29 09:20:44,698 - src.services.transcription.registry - ERROR - Failed to initialize connector 'openai_whisper': Transcription base URL must be an http(s) URL of a local or private service (loopback, RFC1918, ULA, or single-label container name).
Traceback (most recent call last):
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/registry.py", line 141, in initialize_from_env
    self._active_connector = self.create_connector(connector_name, config)
                             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/registry.py", line 94, in create_connector
    connector = connector_class(config)
                ^^^^^^^^^^^^^^^^^^^^^^^
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/connectors/openai_whisper.py", line 61, in __init__
    super().__init__(config)
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/base.py", line 261, in __init__
    self._validate_config()
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/connectors/openai_whisper.py", line 92, in _validate_config
    validate_clinic_base_url(self.config.get('base_url'))
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/local_only.py", line 95, in validate_clinic_base_url
    raise ConfigurationError(
src.services.transcription.exceptions.ConfigurationError: Transcription base URL must be an http(s) URL of a local or private service (loopback, RFC1918, ULA, or single-label container name).

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "<string>", line 22, in <module>
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/app.py", line 1118, in <module>
    client, chunking_service, version = initialize_config(app)
                                        ^^^^^^^^^^^^^^^^^^^^^^
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/config/app_config.py", line 159, in initialize_config
    connector = registry.initialize_from_env()
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/registry.py", line 151, in initialize_from_env
    raise ConfigurationError(f"Failed to initialize connector '{connector_name}': {e}") from e
src.services.transcription.exceptions.ConfigurationError: Failed to initialize connector 'openai_whisper': Transcription base URL must be an http(s) URL of a local or private service (loopback, RFC1918, ULA, or single-label container name).
```

#### Zweiter Lauf

Befehl

```sh
rtk venv/bin/python -c 'import os
import secrets
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory(prefix="ploudrli-preview-import-") as directory:
    root = Path(directory)
    os.environ.update(
        PYTHON_DOTENV_DISABLED="1",
        CLINIC_MODE="1",
        CLINIC_WEB_ONLY="0",
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{root / '"'"'import.sqlite3'"'"'}",
        UPLOAD_FOLDER=str(root / "uploads"),
        SECRET_KEY=secrets.token_hex(32),
        SPEAKR_SKIP_BACKGROUND_TASKS="true",
        DISABLE_VOICE_EMBEDDING_CHECK="true",
        ENABLE_AUTO_PROCESSING="false",
        RATELIMIT_ENABLED="false",
        TRANSCRIPTION_CONNECTOR="openai_whisper",
        TRANSCRIPTION_BASE_URL="http://127.0.0.1:9/v1",
        TEXT_MODEL_BASE_URL="http://127.0.0.1:9/v1",
    )
    sys.path.insert(0, ".")
    import src.app'
```

Exitcode `1`.

```text
ℹ️  Inquire Mode: Disabled (set ENABLE_INQUIRE_MODE=true to enable)
ℹ️  Auto-deletion: Disabled (set ENABLE_AUTO_DELETION=true to enable)
ℹ️  User deletion: Enabled (all users can delete their recordings)
ℹ️  Video retention: Disabled (video uploads extract audio only)
2026-11-29 09:21:15,439 - src.utils.proxy - WARNING - X-Forwarded-For/-Proto/-Host are trusted from any client (TRUSTED_PROXY_HOPS=1, TRUSTED_PROXIES unset). Behind a reverse proxy, set TRUSTED_PROXIES to its address or network; with no proxy in front of Speakr, set TRUSTED_PROXY_HOPS=0.
2026-11-29 09:21:15,439 - src.app - INFO - Session cookies are NOT marked Secure. Set SESSION_COOKIE_SECURE=true for production HTTPS deployments.
2026-11-29 09:21:15,482 - src.services.llm - INFO - LLM client configured: read_timeout=600s, connect_timeout=30.0s, write_timeout=30.0s, max_retries=2
2026-11-29 09:21:16,375 - src.services.job_queue - INFO - FairJobQueue initialized: 2 transcription workers, 2 summary workers
2026-11-29 09:21:16,668 - src.app - INFO - SQLite WAL mode enabled for better concurrency
2026-11-29 09:21:16,669 - src.app - INFO - Removed world read access from /tmp/ploudrli-preview-import-gjiul9cj/import.sqlite3
2026-11-29 09:21:16,739 - src.app - INFO - Applied one-shot migration '0002_backfill_recording_updated_at'
2026-11-29 09:21:16,775 - src.app - INFO - Updated order values for 0 existing tag associations
2026-11-29 09:21:16,776 - src.app - INFO - meeting_date already in DATETIME format, skipping migration
2026-11-29 09:21:16,782 - src.app - INFO - Created unique index ix_user_sso_subject on user.sso_subject
2026-11-29 09:21:16,784 - src.app - INFO - Created index ix_recording_user_file_hash on recording (user_id, file_hash)
2026-11-29 09:21:16,794 - src.app - INFO - Applied one-shot migration 'v8_146_notice_handoff'
2026-11-29 09:21:16,796 - src.app - INFO - Initialized default transcript_length_limit setting
2026-11-29 09:21:16,797 - src.app - INFO - Initialized default default_storage_quota_mb setting
2026-11-29 09:21:16,798 - src.app - INFO - Initialized default max_file_size_mb setting
2026-11-29 09:21:16,800 - src.app - INFO - Initialized default login_max_failed_attempts setting
2026-11-29 09:21:16,801 - src.app - INFO - Initialized default login_lockout_minutes setting
2026-11-29 09:21:16,802 - src.app - INFO - Initialized default max_audio_only_video_size_mb setting
2026-11-29 09:21:16,803 - src.app - INFO - Initialized default asr_timeout_seconds setting
2026-11-29 09:21:16,805 - src.app - INFO - Initialized admin_default_summary_prompt setting
2026-11-29 09:21:16,806 - src.app - INFO - Initialized admin_default_title_prompt setting
2026-11-29 09:21:16,808 - src.app - INFO - Initialized admin_default_contextual_speaker_prompt setting
2026-11-29 09:21:16,809 - src.app - INFO - Initialized recording_disclaimer setting
2026-11-29 09:21:16,810 - src.app - INFO - Initialized upload_disclaimer setting
2026-11-29 09:21:16,810 - src.app - INFO - Initialized custom_banner setting
2026-11-29 09:21:16,811 - src.app - INFO - Initialized disable_auto_summarization setting
2026-11-29 09:21:16,812 - src.app - INFO - Initialized disable_auto_translation setting
2026-11-29 09:21:16,813 - src.app - INFO - Initialized admin_default_hotwords setting
2026-11-29 09:21:16,814 - src.app - INFO - Initialized admin_default_initial_prompt setting
2026-11-29 09:21:16,815 - src.app - INFO - Initialized enable_folders setting
2026-11-29 09:21:16,816 - src.app - INFO - Initialized default_timezone setting
2026-11-29 09:21:16,817 - src.app - INFO - Initialized permission_create_groups setting
2026-11-29 09:21:16,818 - src.app - INFO - Initialized audit_log_notice_dismissed setting
2026-11-29 09:21:16,819 - src.app - INFO - Initialized users_can_delete setting
2026-11-29 09:21:16,820 - src.app - INFO - Initialized enable_auto_deletion setting
2026-11-29 09:21:16,821 - src.app - INFO - Initialized global_retention_days setting
2026-11-29 09:21:16,822 - src.app - INFO - Initialized deletion_mode setting
2026-11-29 09:21:16,823 - src.app - INFO - Initialized recording_tombstone_days setting
2026-11-29 09:21:16,824 - src.app - INFO - Initialized webhook_delivery_retention_days setting
2026-11-29 09:21:16,825 - src.app - INFO - Initialized webhook_omit_titles setting
2026-11-29 09:21:16,826 - src.app - INFO - Initialized auto_export_delete_with_recording setting
2026-11-29 09:21:16,827 - src.app - INFO - Initialized video_retention setting
2026-11-29 09:21:16,828 - src.app - INFO - Initialized video_passthrough_asr setting
2026-11-29 09:21:16,829 - src.app - INFO - Initialized asr_async_jobs setting
2026-11-29 09:21:16,830 - src.app - INFO - Initialized help_center_url setting
2026-11-29 09:21:16,832 - src.app - INFO - Initialized help_center_label setting
2026-11-29 09:21:16,833 - src.app - INFO - Initialized default_ui_theme setting
2026-11-29 09:21:16,834 - src.app - INFO - Initialized default_color_scheme setting
2026-11-29 09:21:16,835 - src.app - INFO - Initialized default_audio_player_position setting
2026-11-29 09:21:16,836 - src.app - INFO - Initialized max_concurrent_uploads setting
2026-11-29 09:21:16,837 - src.app - INFO - Initialized session_idle_timeout_minutes setting
2026-11-29 09:21:16,838 - src.app - INFO - Initialized api_query_tokens_enabled setting
2026-11-29 09:21:16,839 - src.app - INFO - Initialized sso_api_tokens_enabled setting
2026-11-29 09:21:16,841 - src.app - INFO - Initialized sso_api_allowed_clients setting
2026-11-29 09:21:16,842 - src.app - INFO - Initialized sso_api_exchange_clients setting
2026-11-29 09:21:16,844 - src.app - INFO - Initialized sso_api_scopes setting
2026-11-29 09:21:16,845 - src.app - INFO - Initialized sso_api_client_scopes setting
2026-11-29 09:21:16,846 - src.app - INFO - Initialized sso_api_client_names setting
2026-11-29 09:21:16,847 - src.app - INFO - Initialized audit_log_enabled setting
2026-11-29 09:21:16,848 - src.app - INFO - Initialized audit_log_retention_days setting
2026-11-29 09:21:16,849 - src.app - INFO - Initialized audit_log_store_ip setting
2026-11-29 09:21:16,850 - src.app - INFO - Initialized audit_log_record_views setting
2026-11-29 09:21:16,865 - src.app - INFO - Applied one-shot migration '0001_normalize_transcription_language'
2026-11-29 09:21:16,872 - src.app - INFO - Linked transcript speakers to saved speakers in 0 recording(s)
2026-11-29 09:21:16,872 - src.app - INFO - Applied one-shot migration '0003_link_transcript_speakers'
2026-11-29 09:21:16,873 - src.app - INFO - Applied one-shot migration '0004_remove_orphaned_speaker_rows'
2026-11-29 09:21:16,874 - src.app - INFO - Applied one-shot migration '0005_clear_stale_session_links'
2026-11-29 09:21:16,875 - src.app - INFO - Applied one-shot migration '0006_folder_group_name_index'
2026-11-29 09:21:16,880 - src.app - INFO - Applied one-shot migration '0008_remove_generic_speaker_labels'
2026-11-29 09:21:16,880 - src.app - INFO - Applied one-shot migration '0010_clear_ended_session_text'
2026-11-29 09:21:16,881 - src.app - INFO - Clinic original sweep: scanned=0 removed_leftovers=0 incomplete=0 awaiting_row=0 errors=0
2026-11-29 09:21:16,888 - src.app - INFO - LLM client initialized: http://127.0.0.1:9/v1 / openai/gpt-3.5-turbo
2026-11-29 09:21:16,888 - src.app - INFO - === Speakr v0.11.1 Starting Up ===
2026-11-29 09:21:16,888 - src.services.transcription.registry - ERROR - Failed to initialize connector 'openai_whisper': api_key is required for OpenAI Whisper connector
Traceback (most recent call last):
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/registry.py", line 141, in initialize_from_env
    self._active_connector = self.create_connector(connector_name, config)
                             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/registry.py", line 94, in create_connector
    connector = connector_class(config)
                ^^^^^^^^^^^^^^^^^^^^^^^
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/connectors/openai_whisper.py", line 61, in __init__
    super().__init__(config)
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/base.py", line 261, in __init__
    self._validate_config()
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/connectors/openai_whisper.py", line 95, in _validate_config
    raise ConfigurationError("api_key is required for OpenAI Whisper connector")
src.services.transcription.exceptions.ConfigurationError: api_key is required for OpenAI Whisper connector

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
  File "<string>", line 25, in <module>
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/app.py", line 1118, in <module>
    client, chunking_service, version = initialize_config(app)
                                        ^^^^^^^^^^^^^^^^^^^^^^
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/config/app_config.py", line 159, in initialize_config
    connector = registry.initialize_from_env()
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/nvmetank1/projects/speakr/.claude/worktrees/design-preview/src/services/transcription/registry.py", line 151, in initialize_from_env
    raise ConfigurationError(f"Failed to initialize connector '{connector_name}': {e}") from e
src.services.transcription.exceptions.ConfigurationError: Failed to initialize connector 'openai_whisper': api_key is required for OpenAI Whisper connector
```

#### Erfolgreicher Lauf

Befehl

```sh
rtk venv/bin/python -c 'import os
import secrets
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory(prefix="ploudrli-preview-import-") as directory:
    root = Path(directory)
    os.environ.update(
        PYTHON_DOTENV_DISABLED="1",
        CLINIC_MODE="1",
        CLINIC_WEB_ONLY="0",
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{root / '"'"'import.sqlite3'"'"'}",
        UPLOAD_FOLDER=str(root / "uploads"),
        SECRET_KEY=secrets.token_hex(32),
        SPEAKR_SKIP_BACKGROUND_TASKS="true",
        DISABLE_VOICE_EMBEDDING_CHECK="true",
        ENABLE_AUTO_PROCESSING="false",
        RATELIMIT_ENABLED="false",
        TRANSCRIPTION_CONNECTOR="openai_whisper",
        TRANSCRIPTION_API_KEY="synthetic-preview-import",
        TRANSCRIPTION_BASE_URL="http://127.0.0.1:9/v1",
        TEXT_MODEL_BASE_URL="http://127.0.0.1:9/v1",
    )
    sys.path.insert(0, ".")
    import src.app'
```

Exitcode `0`.

```text
ℹ️  Inquire Mode: Disabled (set ENABLE_INQUIRE_MODE=true to enable)
ℹ️  Auto-deletion: Disabled (set ENABLE_AUTO_DELETION=true to enable)
ℹ️  User deletion: Enabled (all users can delete their recordings)
ℹ️  Video retention: Disabled (video uploads extract audio only)
2026-11-29 09:21:30,651 - src.utils.proxy - WARNING - X-Forwarded-For/-Proto/-Host are trusted from any client (TRUSTED_PROXY_HOPS=1, TRUSTED_PROXIES unset). Behind a reverse proxy, set TRUSTED_PROXIES to its address or network; with no proxy in front of Speakr, set TRUSTED_PROXY_HOPS=0.
2026-11-29 09:21:30,652 - src.app - INFO - Session cookies are NOT marked Secure. Set SESSION_COOKIE_SECURE=true for production HTTPS deployments.
2026-11-29 09:21:30,680 - src.services.llm - INFO - LLM client configured: read_timeout=600s, connect_timeout=30.0s, write_timeout=30.0s, max_retries=2
2026-11-29 09:21:31,414 - src.services.job_queue - INFO - FairJobQueue initialized: 2 transcription workers, 2 summary workers
2026-11-29 09:21:31,702 - src.app - INFO - SQLite WAL mode enabled for better concurrency
2026-11-29 09:21:31,702 - src.app - INFO - Removed world read access from /tmp/ploudrli-preview-import-e0a4yd8h/import.sqlite3
2026-11-29 09:21:31,761 - src.app - INFO - Applied one-shot migration '0002_backfill_recording_updated_at'
2026-11-29 09:21:31,786 - src.app - INFO - Updated order values for 0 existing tag associations
2026-11-29 09:21:31,786 - src.app - INFO - meeting_date already in DATETIME format, skipping migration
2026-11-29 09:21:31,791 - src.app - INFO - Created unique index ix_user_sso_subject on user.sso_subject
2026-11-29 09:21:31,793 - src.app - INFO - Created index ix_recording_user_file_hash on recording (user_id, file_hash)
2026-11-29 09:21:31,803 - src.app - INFO - Applied one-shot migration 'v8_146_notice_handoff'
2026-11-29 09:21:31,805 - src.app - INFO - Initialized default transcript_length_limit setting
2026-11-29 09:21:31,806 - src.app - INFO - Initialized default default_storage_quota_mb setting
2026-11-29 09:21:31,807 - src.app - INFO - Initialized default max_file_size_mb setting
2026-11-29 09:21:31,808 - src.app - INFO - Initialized default login_max_failed_attempts setting
2026-11-29 09:21:31,809 - src.app - INFO - Initialized default login_lockout_minutes setting
2026-11-29 09:21:31,811 - src.app - INFO - Initialized default max_audio_only_video_size_mb setting
2026-11-29 09:21:31,812 - src.app - INFO - Initialized default asr_timeout_seconds setting
2026-11-29 09:21:31,813 - src.app - INFO - Initialized admin_default_summary_prompt setting
2026-11-29 09:21:31,814 - src.app - INFO - Initialized admin_default_title_prompt setting
2026-11-29 09:21:31,816 - src.app - INFO - Initialized admin_default_contextual_speaker_prompt setting
2026-11-29 09:21:31,816 - src.app - INFO - Initialized recording_disclaimer setting
2026-11-29 09:21:31,817 - src.app - INFO - Initialized upload_disclaimer setting
2026-11-29 09:21:31,818 - src.app - INFO - Initialized custom_banner setting
2026-11-29 09:21:31,819 - src.app - INFO - Initialized disable_auto_summarization setting
2026-11-29 09:21:31,820 - src.app - INFO - Initialized disable_auto_translation setting
2026-11-29 09:21:31,821 - src.app - INFO - Initialized admin_default_hotwords setting
2026-11-29 09:21:31,822 - src.app - INFO - Initialized admin_default_initial_prompt setting
2026-11-29 09:21:31,823 - src.app - INFO - Initialized enable_folders setting
2026-11-29 09:21:31,824 - src.app - INFO - Initialized default_timezone setting
2026-11-29 09:21:31,825 - src.app - INFO - Initialized permission_create_groups setting
2026-11-29 09:21:31,826 - src.app - INFO - Initialized audit_log_notice_dismissed setting
2026-11-29 09:21:31,827 - src.app - INFO - Initialized users_can_delete setting
2026-11-29 09:21:31,828 - src.app - INFO - Initialized enable_auto_deletion setting
2026-11-29 09:21:31,829 - src.app - INFO - Initialized global_retention_days setting
2026-11-29 09:21:31,830 - src.app - INFO - Initialized deletion_mode setting
2026-11-29 09:21:31,831 - src.app - INFO - Initialized recording_tombstone_days setting
2026-11-29 09:21:31,832 - src.app - INFO - Initialized webhook_delivery_retention_days setting
2026-11-29 09:21:31,832 - src.app - INFO - Initialized webhook_omit_titles setting
2026-11-29 09:21:31,833 - src.app - INFO - Initialized auto_export_delete_with_recording setting
2026-11-29 09:21:31,834 - src.app - INFO - Initialized video_retention setting
2026-11-29 09:21:31,835 - src.app - INFO - Initialized video_passthrough_asr setting
2026-11-29 09:21:31,836 - src.app - INFO - Initialized asr_async_jobs setting
2026-11-29 09:21:31,837 - src.app - INFO - Initialized help_center_url setting
2026-11-29 09:21:31,838 - src.app - INFO - Initialized help_center_label setting
2026-11-29 09:21:31,839 - src.app - INFO - Initialized default_ui_theme setting
2026-11-29 09:21:31,840 - src.app - INFO - Initialized default_color_scheme setting
2026-11-29 09:21:31,841 - src.app - INFO - Initialized default_audio_player_position setting
2026-11-29 09:21:31,842 - src.app - INFO - Initialized max_concurrent_uploads setting
2026-11-29 09:21:31,842 - src.app - INFO - Initialized session_idle_timeout_minutes setting
2026-11-29 09:21:31,843 - src.app - INFO - Initialized api_query_tokens_enabled setting
2026-11-29 09:21:31,844 - src.app - INFO - Initialized sso_api_tokens_enabled setting
2026-11-29 09:21:31,845 - src.app - INFO - Initialized sso_api_allowed_clients setting
2026-11-29 09:21:31,846 - src.app - INFO - Initialized sso_api_exchange_clients setting
2026-11-29 09:21:31,847 - src.app - INFO - Initialized sso_api_scopes setting
2026-11-29 09:21:31,848 - src.app - INFO - Initialized sso_api_client_scopes setting
2026-11-29 09:21:31,849 - src.app - INFO - Initialized sso_api_client_names setting
2026-11-29 09:21:31,850 - src.app - INFO - Initialized audit_log_enabled setting
2026-11-29 09:21:31,851 - src.app - INFO - Initialized audit_log_retention_days setting
2026-11-29 09:21:31,852 - src.app - INFO - Initialized audit_log_store_ip setting
2026-11-29 09:21:31,853 - src.app - INFO - Initialized audit_log_record_views setting
2026-11-29 09:21:31,868 - src.app - INFO - Applied one-shot migration '0001_normalize_transcription_language'
2026-11-29 09:21:31,874 - src.app - INFO - Linked transcript speakers to saved speakers in 0 recording(s)
2026-11-29 09:21:31,874 - src.app - INFO - Applied one-shot migration '0003_link_transcript_speakers'
2026-11-29 09:21:31,875 - src.app - INFO - Applied one-shot migration '0004_remove_orphaned_speaker_rows'
2026-11-29 09:21:31,876 - src.app - INFO - Applied one-shot migration '0005_clear_stale_session_links'
2026-11-29 09:21:31,876 - src.app - INFO - Applied one-shot migration '0006_folder_group_name_index'
2026-11-29 09:21:31,881 - src.app - INFO - Applied one-shot migration '0008_remove_generic_speaker_labels'
2026-11-29 09:21:31,882 - src.app - INFO - Applied one-shot migration '0010_clear_ended_session_text'
2026-11-29 09:21:31,882 - src.app - INFO - Clinic original sweep: scanned=0 removed_leftovers=0 incomplete=0 awaiting_row=0 errors=0
2026-11-29 09:21:31,889 - src.app - INFO - LLM client initialized: http://127.0.0.1:9/v1 / openai/gpt-3.5-turbo
2026-11-29 09:21:31,889 - src.app - INFO - === Speakr v0.11.1 Starting Up ===
2026-11-29 09:21:31,896 - src.services.transcription.registry - INFO - Initialized transcription connector: openai_whisper
2026-11-29 09:21:31,896 - src.services.transcription.registry - INFO - Capabilities: ['CHUNKING', 'LANGUAGE_DETECTION', 'INITIAL_PROMPT', 'HOTWORDS', 'TIMESTAMPS']
2026-11-29 09:21:31,896 - src.app - INFO - Transcription connector initialized: openai_whisper
2026-11-29 09:21:31,896 - src.app - INFO - Connector capabilities: ['CHUNKING', 'LANGUAGE_DETECTION', 'INITIAL_PROMPT', 'HOTWORDS', 'TIMESTAMPS']
2026-11-29 09:21:31,896 - src.app - INFO - Speaker diarization: NOT AVAILABLE (connector does not support it)
2026-11-29 09:21:32,357 - src.app - WARNING - Clinic import agent: CLINIC_AGENT_MASTER_SECRET is not set or shorter than 32 bytes
2026-11-29 09:21:32,357 - src.app - WARNING - Clinic import agent: CLINIC_AGENT_PROXY_SECRET is not set or shorter than 32 bytes
2026-11-29 09:21:32,390 - src.app - INFO - Set MAX_CONTENT_LENGTH to 1000MB (max_file_size_mb=250, max_audio_only_video_size_mb=1000)
```

## Abnahmegrenzen

- Der Brief begrenzt die Checks auf die oben genannten Befehle. Pytest, Browser-, UI- und Persona-Prüfungen, npm-Test, Typprüfung, Lint, OCR und Staging-Start wurden nicht ausgeführt.
- Die aus MB-02 übernommene Geräteerkennung aktiviert den Recorder-Modus bei jedem groben Zeiger. Damit fallen auch breite Touch-Tablets in den Recorder-Modus. SDD v1.4 sieht für breite Tablets den Editor und die Arbeitsliste vor.
- Der Branch liegt lokal im angegebenen Worktree. Für dieses Paket gab es keinen Push und kein Deployment.

WP-REPORT: DONE — Zehn Merge-Commits und die angeforderten Checks abgeschlossen.

## LS-152 · Aufnahmen und Arbeitsliste nach Ploudrli v1.5.2

- Worktree `/nvmetank1/projects/speakr/.claude/worktrees/ls-152`
- Branch `clinic/ls-152-lists-prototype`
- Geprüfte Basis `3b853d42a933ca67bd0097ac9dce1a3bb4883c40` (Design-Preview-Merge). Während der Arbeit erhielt `fork/dev` das Recorder-Paket RX-152.

### Umsetzung

- Beide Standardlisten nutzen flache, helle oder dunkle Theme-Flächen, Tagesgruppen und zeilenbreite Schaltflächen. Auf Desktop stehen Zeit, Aufnahme, diktierende Person, Schreibdienst, Status und Dauer in sechs Spalten. Auf schmalen Tablets rückt der Schreibdienst in die Unterzeile.
- Der native Zeilenbutton öffnet denselben berechtigungsgesteuerten Schreibplatz wie bisher. Titel, Verarbeitungsstand und Workflow-Badge bleiben getrennt. Die Aufnahmenummer, Art, Speicherbestätigung und separaten Zeilenaktionen entfallen aus der Aufnahmenliste. Fall-ID und Aufnahmenummer bleiben suchbar.
- Die Aufnahmen behalten die vorhandenen Filter einschliesslich Art und eigenem Zeitraum. Das Feld «Schreibdienst» verwendet den vorhandenen Pool-Filter. Entsprechend der SDD gibt es in Aufnahmen eine feste Zeitreihenfolge. Der Papierkorb bleibt als Textaktion zur Wiederherstellung unterhalb der Liste erreichbar.
- In der Arbeitsliste bleiben Suche, Status, gespeicherte Filter und Filterregeln erreichbar. Die Tabellenansicht bietet weiterhin konfigurierbare Spalten, Vorschau und Auswahl. Ohne gespeichertes Layout verwenden API und Oberfläche die absteigende Erstellungszeit.
- Der Recorder bleibt auf schmalen Viewports und in kurzen Touch-Viewports im Querformat die einzige Arbeitsoberfläche. Breite Touch-Tablets erhalten die Listen gemäss SDD. Das Layout verwendet vorhandene Theme-Tokens.

### Staging und Ladezustand

Der Desktop-Screenshot von `qa-visuell` wurde um `09:26:00.416571864 +0100` gespeichert. Der Staging-Container protokollierte die Antwort rund 22 ms später.

~~~text
2026-11-29T08:26:00.367985787Z /api/clinic/v1/worklist/filters GET 200
2026-11-29T08:26:00.373477426Z /api/clinic/v1/worklist/layout GET 200
2026-11-29T08:26:00.438336637Z /api/clinic/v1/worklist/rows GET 200
~~~

Der Screenshot zeigt den Erstabruf vor der Antwort. Der lokale UI-Test reproduzierte einen dauerhaft sichtbaren Spinner, wenn der erste Abruf abgebrochen wurde. Die Liste zeigt dann «Laden fehlgeschlagen» mit «Erneut versuchen». Ein ausbleibender Abruf endet nach 15 Sekunden im Fehlerzustand. Der Test deckt den Wechsel zum Fehlerzustand und das anschliessende Laden leerer und gefüllter Ergebnisse ab.

### Checks

`rtk scripts/build_css.sh` · Exit 0

~~~text
Browserslist: caniuse-lite is outdated. Please run:
  npx update-browserslist-db@latest
  Why you should do it regularly: https://github.com/browserslist/update-db#readme

Rebuilding...

Done in 13021ms.
~~~

`rtk node --check` für die 18 geänderten JS-Dateien unter `static/js/clinic` und `tests/clinic/ui` · 18 × Exit 0, leere Ausgabe.

`rtk npm test` · Exit 1. Alle 12 geänderten JS-Testsuiten bestanden. Die 10 Fehlschläge der Gesamtsuite reproduzieren sich auf der unveränderten Basis. Baseline-Ausführung im ignorierten Worktree-Cache mit den vorhandenen Vue-Assets und der vorhandenen Node-Toolchain.

~~~text
 Test Files  5 failed | 208 passed (213)
      Tests  10 failed | 3073 passed (3083)
   Start at  09:46:58
   Duration  25.80s (transform 133.58s, setup 0ms, collect 540.79s, tests 29.34s, environment 186ms, prepare 116.80s)
~~~

ESCALATE · Die vollständige JS-Suite bleibt mit fünf roten Baseline-Suiten ausserhalb dieses Listenpakets offen. Beim Wiederholungslauf traten dieselben Fehlschläge auf.

~~~text
 FAIL  tests/clinic/ui/compose-recording.test.js > view registration and setup > shows consent and privacy hints on the tiles and on the selected recording
 FAIL  tests/clinic/ui/compose-recording.test.js > view registration and setup > starts the bericht tile and keeps its type while recording
 FAIL  tests/clinic/ui/compose-recording.test.js > view registration and setup > starts the notiz tile and keeps its type while recording
 FAIL  tests/clinic/ui/compose-recording.test.js > view registration and setup > starts the sitzung tile and keeps its type while recording
 FAIL  tests/clinic/ui/compose-recording.test.js > view registration and setup > starts the patientengespraech tile and keeps its type while recording
 FAIL  tests/clinic/ui/compose-recording.test.js > view registration and setup > shows consent and privacy hints on the tiles and on the selected recording
 FAIL  tests/clinic/ui/p04-submit-draft.test.js > P04 draft submission > stops locally, saves a draft, then submits the confirmed dictation once
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
~~~

Vollständige wortgetreue Ausgaben auf diesem Host. [Finaler npm-Lauf](/tmp/ls-152-npm-test-final.log), [erster Vergleichslauf](/tmp/ls-152-npm-test-first.log), [Wiederholung](/tmp/ls-152-npm-test.log), [unveränderte Basis](/tmp/ls-152-baseline.log), [CSS-Build](/tmp/ls-152-build-css.log)

Der Brief begrenzt die Ausführung auf CSS-Build, JS-Syntax und npm. Browser- und Dark-Mode-Abnahme, Persona-Panel, Python-Gates, Lint, Typprüfung und OCR wurden nicht ausgeführt. Ältere Playwright-Assertions referenzieren zum Teil entfernte Zeilenaktionen und frühere Standardtabellen-Selektoren. Staging wurde für die Diagnose gelesen. Der Kandidat liegt als lokaler Commit vor.

WP-REPORT: DONE — Listenlayout und Ladezustände umgesetzt, die geänderten JS-Testsuiten bestanden.


## AD-S4 · Systemverwaltung

- Worktree `/nvmetank1/projects/speakr/.claude/worktrees/ad-s4`, Branch `clinic/ad-s4-admin-cleanup`, Basis `51f7aa3a5099f2a57ea8a83316c31885279509db`.
- Die Änderung umfasst die Ansichten für Statistik, Einstellungen, Modellwahl und Audit samt Einstellungsdialog. Die zugewiesene Basis enthält keinen separaten Bereich «Ploudrli». Die wiederholten Speakr-Fusszeilen in den bearbeiteten Klinikansichten entfallen. Der vorhandene Zugang zur Navigation bleibt bestehen.
- Nutzung und Kosten, technische Angaben zu Stimmprofilen, fehlgeschlagene Vorgänge und seltene Auditfilter sind aufklappbar. Die Einstellungen hinter «Weitere Einstellungen» behalten ihre Bearbeitungsfunktionen. Sichtbare manuell hinzugefügte Modelle erscheinen auch bei leerem Katalog.
- Die Änderung verwendet die vorhandenen Theme-Farben. Backend, Berechtigungsprüfungen, Routen und API-Aufrufe behalten ihr Verhalten.

### Texte vorher und nachher

| Bereich | Vorher | Nachher |
| --- | --- | --- |
| Statistik | Systemstatistiken | Systemstatistik |
| Statistik | «[Start] bis [Ende], verglichen mit den [Anzahl] Tagen davor» | «[Start] – [Ende]». Die Kennzahlen zeigen den Vergleich weiterhin. |
| Statistik | Zustand | Verarbeitung |
| Statistik | `#<id>` bei Fehlern | «Vorgang <Nummer>» in «Zuletzt fehlgeschlagene Aufnahmen» |
| Statistik | Kompatibilität der Stimm-Embeddings | Stimmprofile |
| Statistik | «Beim Start wird ein kurzer mitgelieferter Clip …» | Entfällt. Prüfergebnis und Prüfaktionen bleiben sichtbar. |
| Statistik | Stimmräume (einer je Embedding-Modell) | Technische Details |
| Statistik | Sprachmodell-Tokens pro Tag, nach Aufgabe | Sprachmodell: Tokens pro Tag |
| Statistik | Embedding-Tokens pro Tag | Textsuche: Tokens pro Tag |
| Statistik | Hinweis zu Monatsbudgets und Speicher unter der Tabelle | Entfällt. Die Spalten benennen den Zeitraum. |
| Einstellungen | Modellkatalog für die Aufnahme | Modelle für die Aufnahme |
| Einstellungen | «Sichtbare Modelle und Anzeigenamen für die Aufnahme. Der Katalogstandard gilt für die CPU-Transkription, solange in der Modellwahl keine eigene CPU-Kennung festgelegt ist.» | «Die Standardwahl gilt für den Prozessor, bis Sie unter ‹Modellwahl› ein anderes Modell festlegen.» |
| Einstellungen | Erkennen / Wird erkannt… | Modelle suchen / Modelle werden gesucht … |
| Einstellungen | Aktiver Connector / «Für diesen Connector können keine Modelle aufgelistet werden. Fügen Sie Modell-IDs unten hinzu.» | Dienst / «Fügen Sie Modelle von Hand hinzu.» |
| Einstellungen | Modell-ID / Für Benutzer angezeigte Bezeichnung | Modell / Anzeigename |
| Einstellungen | `saved`, `saved + discovered`, `discovered (…)`, `manual` | Gespeichert, Gefunden, Manuell |
| Einstellungen | Keine Modelle konfiguriert mit Erläuterung | Keine Modelle eingerichtet. |
| Einstellungen | Modell-ID hinzufügen | Modell hinzufügen |
| Einstellungen | Fehlertext zur Teilnehmerliste beim Speichern der Modellauswahl | Die Auswahl konnte nicht gespeichert werden. |
| Einstellungen | Interne Schlüssel, Beschreibung, Datentyp und Änderungszeit jeweils auf einer Karte | Lesbare Zeilen unter «Weitere Einstellungen». Die Zuordnung der Schlüssel steht unten. |
| Einstellungen | In .env festgelegt / .env-Wert verwenden | Systemvorgabe / Systemvorgabe verwenden |
| Einstellungen | `off`, `truncated`, `full` beim Anzeigen der IP-Speicherung | Aus, Gekürzt, Vollständig |
| Einstellungsdialog | Generischer Titel, Schlüssel, Beschreibung und Datentyp | Name der Einstellung als Titel. Kurze Hinweise zu Eingabewerten mit besonderen Folgen bleiben sichtbar. |
| Einstellungsdialog | `Enter <setting_type> value` | Wert eingeben |
| Modellwahl | Speakr › Verwaltung › Modellwahl | Überschrift «Modellwahl» |
| Modellwahl | «Lokale Modelle für neue Verarbeitungsaufträge festlegen.» / «Überträgt die Aufnahme in Text.» / «Fasst das gespeicherte Transkript zusammen.» | Entfallen. Überschriften benennen die Aufgaben. |
| Modellwahl | GPU-Modell / CPU-Modell | Modell für die Grafikkarte / Modell für den Prozessor |
| Modellwahl | Installationsvorgabe / Vom lokalen Dienst / Bestehender Standard | Systemvorgabe / Vorgabe des lokalen Dienstes / Standardmodell |
| Modellwahl | Wirksam / Derzeit inaktiv / Keine Modellkennung gemeldet | In Gebrauch / Nicht in Gebrauch / Modell unbekannt |
| Modellwahl | «Ohne eigene Auswahl gilt die Vorgabe der Installation oder des lokalen Dienstes.» | Entfällt. Die Felder bieten «Vorgabe übernehmen» an. |
| Modellwahl | «Bitte den aktuellen Stand neu laden.» | «Bitte laden Sie den aktuellen Stand neu.» |
| Modellwahl | «Für die Modellwahl fehlt die Administratorberechtigung.» | «Sie haben keinen Zugriff auf die Modellwahl.» |
| Modellwahl | «Mindestens eine Modellkennung ist für den lokalen Dienst ungültig.» | «Der lokale Dienst akzeptiert mindestens eines der Modelle nicht.» |
| Audit | Audit-Protokoll | System-Auditprotokoll |
| Audit | Schließen / Benutzername oder ID / Aufnahme-ID / User-Agent | Schliessen / Name oder Kontonummer / Aufnahmenummer / Browserkennung |
| Audit | Technische Ereigniscodes in den Tabellenzeilen | Deutsche Ereignisnamen. Die Rohcodes stehen unter «Ereigniscode» in den Zeilendetails. |

Die Klinik blendet die doppelte Einstellung zum Schliessen des Audithinweises, interne Embedding-Schlüssel, die ungenutzte Ordneroption sowie die gesperrten Token- und Webhook-Optionen aus. Der gemeinsame Eingabedialog für manuell hinzugefügte Modelle verwendet weiter seinen bestehenden übersetzten Prompt. Er liegt ausserhalb der zugewiesenen Ansichten.

### Angepasste Testtexte

In `tests/clinic/test_admin_task_models_page.py`, `test_model_selection_reachable_and_saved`:

- Sichtbarkeits-Assertion für «GPU-Modell» verwendet «Modell für die Grafikkarte».
- Sichtbarkeits-Assertion für «CPU-Modell» verwendet «Modell für den Prozessor».
- Locator für Eingabe und Persistenzprüfung verwendet «Modell für den Prozessor».

#### Einstellungsnamen

- `asr_async_jobs` → «Transkription im Hintergrund»
- `asr_timeout_seconds` → «Zeitlimit für die Transkription»
- `audit_log_enabled` → «Protokollierung»
- `audit_log_record_views` → «Aufrufe und Wiedergaben protokollieren»
- `audit_log_retention_days` → «Aufbewahrung des Protokolls (Tage)»
- `audit_log_store_ip` → «IP-Adressen im Protokoll»
- `auto_export_delete_with_recording` → «Automatisch exportierte Datei mitlöschen»
- `custom_banner` → «Hinweis auf der Startseite»
- `default_audio_player_position` → «Position des Audioplayers»
- `default_color_scheme` → «Standard-Farbschema»
- `default_storage_quota_mb` → «Speicherlimit für neue Konten (MB)»
- `default_timezone` → «Standard-Zeitzone»
- `default_ui_theme` → «Standard-Ansicht»
- `disable_auto_summarization` → «Automatische Zusammenfassung ausschalten»
- `disable_auto_translation` → «Automatische Übersetzung ausschalten»
- `help_center_label` → «Name des Hilfelinks»
- `help_center_url` → «Adresse des Hilfelinks»
- `login_lockout_minutes` → «Dauer der Anmeldesperre (Min.)»
- `login_max_failed_attempts` → «Fehlversuche bis zur Anmeldesperre»
- `max_audio_only_video_size_mb` → «Dateilimit für Videos ohne Bildspeicherung (MB)»
- `max_concurrent_uploads` → «Gleichzeitige Uploads»
- `max_file_size_mb` → «Dateilimit für Audio»
- `permission_create_groups` → «Wer Gruppen anlegen darf»
- `recording_disclaimer` → «Hinweis vor der Aufnahme»
- `recording_tombstone_days` → «Aufbewahrung der Löschvermerke (Tage)»
- `session_idle_timeout_minutes` → «Automatisch abmelden nach (Min.)»
- `transcript_length_limit` → «Maximale Textlänge für das Sprachmodell»
- `upload_disclaimer` → «Hinweis vor dem Upload»
- `user_search_scope` → «Wer bei der Benutzersuche angezeigt wird»
- `users_can_delete` → «Benutzer dürfen eigene Aufnahmen löschen»
- `video_passthrough_asr` → «Video an den Transkriptionsdienst senden»
- `video_retention` → «Originalvideo behalten»

#### Ereignisnamen

- `auth.login.succeeded` → «Angemeldet»
- `auth.login.failed` → «Anmeldung fehlgeschlagen»
- `auth.login.locked` → «Anmeldung gesperrt»
- `auth.logout` → «Abgemeldet»
- `auth.password.changed` → «Passwort geändert»
- `auth.sso.linked` → «Externe Anmeldung verknüpft»
- `auth.sso.unlinked` → «Externe Anmeldung gelöst»
- `auth.sso.link_requested` → «Verknüpfung beantragt»
- `token.created` → «Zugangsschlüssel erstellt»
- `token.changed` → «Zugangsschlüssel geändert»
- `token.revoked` → «Zugangsschlüssel widerrufen»
- `token.first_used` → «Zugangsschlüssel erstmals verwendet»
- `recording.viewed` → «Aufnahme geöffnet»
- `recording.content.read` → «Aufnahmeinhalt gelesen»
- `clinic.kis.case_handoff` → «Fall im Kliniksystem geöffnet»
- `recording.media.played` → «Aufnahme abgespielt»
- `recording.media.downloaded` → «Audio heruntergeladen»
- `recording.downloaded` → «Aufnahme heruntergeladen»
- `recording.exported` → «Aufnahme exportiert»
- `recording.edited` → «Aufnahme bearbeitet»
- `recording.deleted` → «Aufnahme gelöscht»
- `recording.audio.deleted` → «Audio gelöscht»
- `recording.archived` → «Aufnahme archiviert»
- `recording.unarchived` → «Aufnahme aus Archiv geholt»
- `recording.reprocessed` → «Verarbeitung erneut gestartet»
- `recording.job.canceled` → «Verarbeitung abgebrochen»
- `admin.user.created` → «Konto angelegt»
- `admin.user.changed` → «Konto geändert»
- `admin.user.password_set` → «Passwort gesetzt»
- `admin.user.unlocked` → «Konto entsperrt»
- `admin.user.role_changed` → «Rolle geändert»
- `admin.user.deleted` → «Konto gelöscht»
- `admin.setting.changed` → «Einstellung geändert»
- `admin.retention.run` → «Archivierung ausgeführt»
- `admin.inquire.processed` → «Aufnahmen für die Suche verarbeitet»
- `group.created` → «Gruppe angelegt»
- `group.changed` → «Gruppe geändert»
- `group.deleted` → «Gruppe gelöscht»
- `group.member.added` → «Gruppenmitglied hinzugefügt»
- `group.member.role_changed` → «Gruppenrolle geändert»
- `group.member.removed` → «Gruppenmitglied entfernt»
- `audit.viewed` → «Protokoll geöffnet»
- `audit.exported` → «Protokoll exportiert»
- `audit.pruned` → «Alte Protokolleinträge entfernt»
- `audit.write_failed` → «Protokollierung fehlgeschlagen»

### Prüfungen

`rtk node --check static/js/clinic/admin-task-models.js` · Exit 0, leere Ausgabe.

`rtk npm test` · Zwei Ausführungen mit Exit 1.

#### Erster Lauf

~~~text
> vitest run
 RUN  v2.1.9 /nvmetank1/projects/speakr/.claude/worktrees/ad-s4
 Test Files  6 failed | 207 passed (213)
      Tests  4 failed | 3064 passed (3068)
   Start at  10:10:00
   Duration  34.72s (transform 126.98s, setup 0ms, collect 557.03s, tests 33.18s, environment 179ms, prepare 121.27s)

 FAIL  tests/clinic/ui/session-transport-ui.test.js [ tests/clinic/ui/session-transport-ui.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/ad-s4/static/vendor/js/vue.global.js'
 FAIL  tests/clinic/ui/worklist-load-states.test.js [ tests/clinic/ui/worklist-load-states.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/ad-s4/static/vendor/js/vue.global.js'
 FAIL  tests/clinic/ui/p04-submit-draft.test.js > P04 draft submission > stops locally, saves a draft, then submits the confirmed dictation once
AssertionError: expected '\n<CorrectionView v-if="editingDraft"…' to contain 'v-if="m.canSubmit && !m.sendPreview" …'
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
AssertionError: expected 'const { createApp, ref, shallowRef, r…' to contain 'currentView.value = \'clinic-detail\''
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
AssertionError: expected 1 to be null
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
AssertionError: expected [ [ { title: 'Test', …(1) } ], …(1) ] to deeply equal [ [ { title: 'Test', …(1) } ], …(1) ]
~~~

[Vollständige wortgetreue Ausgabe](/tmp/ad-s4-npm-test-first.log).

#### Identische Wiederholung

~~~text
> vitest run
 RUN  v2.1.9 /nvmetank1/projects/speakr/.claude/worktrees/ad-s4
 Test Files  6 failed | 207 passed (213)
      Tests  4 failed | 3064 passed (3068)
   Start at  10:11:25
   Duration  27.96s (transform 113.75s, setup 0ms, collect 425.84s, tests 29.02s, environment 193ms, prepare 106.88s)

 FAIL  tests/clinic/ui/session-transport-ui.test.js [ tests/clinic/ui/session-transport-ui.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/ad-s4/static/vendor/js/vue.global.js'
 FAIL  tests/clinic/ui/worklist-load-states.test.js [ tests/clinic/ui/worklist-load-states.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/ad-s4/static/vendor/js/vue.global.js'
 FAIL  tests/clinic/ui/p04-submit-draft.test.js > P04 draft submission > stops locally, saves a draft, then submits the confirmed dictation once
AssertionError: expected '\n<CorrectionView v-if="editingDraft"…' to contain 'v-if="m.canSubmit && !m.sendPreview" …'
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
AssertionError: expected 'const { createApp, ref, shallowRef, r…' to contain 'currentView.value = \'clinic-detail\''
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
AssertionError: expected 1 to be null
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
AssertionError: expected [ [ { title: 'Test', …(1) } ], …(1) ] to deeply equal [ [ { title: 'Test', …(1) } ], …(1) ]
~~~

[Vollständige wortgetreue Ausgabe](/tmp/ad-s4-npm-test.log).

ESCALATE · Beide Läufe melden dieselben vier Assertions in Aufnahme- und Editor-Suiten. Zwei weitere Suiten können ohne die Vue-Datei im Worktree nicht starten. Die fehlschlagenden Pfade liegen ausserhalb des Systempakets. Ein Vergleichslauf auf der Basis wurde nicht ausgeführt.

Der Brief begrenzt die Checks auf JS-Syntax und npm. Abhängigkeitsinstallation, CSS-Build, vollständige und Klinik-Pytest-Suite, Paketvalidator, Playwright, Browser- und Dark-Mode-Abnahme, Persona-Panel, Lint, Typprüfung und OCR wurden nicht ausgeführt.

WP-REPORT: BLOCKED — npm test scheitert in sechs Suiten.

---

# SB-01 · Aufnahme speichern, Transkript öffnen und Bericht versenden

Worktree `/nvmetank1/projects/speakr/.claude/worktrees/sb-01`  
Branch `clinic/sb-01-simple-submit`  
Basis `fork/dev` bei `deacae3b352f09af917c244a516fc37fda02bb8b`

Der Vergleich verwendet den festgehaltenen Ausgangscommit. `fork/dev` wurde während der Arbeit weitergeführt und hat ebenfalls Änderungen an `.wp/REPORT.md`.

Die Entscheidungen von 11:00 und 11:06 bestimmen den Ablauf. Grundlage für die Gestaltung waren das Abschlussbild 16, REC-05/06/07/09/10 und die Top Findings des Panels mit zwölf Personas. Alle zwölf brauchten vor einer bewussten Übergabe das tatsächliche Ziel und die Zugriffe.

## Vorher und nachher

| Bildschirm | Vorher | SB-01 |
| --- | --- | --- |
| Neue Aufnahme | Vier Typen mit Beschreibung zum ausgewählten Typ. | «Bericht» zeigt das Sendesymbol und «Geht ans Sekretariat». Bei Sitzung, Patientengespräch und persönlichen Notizen steht auf jeder Kachel ein Schloss mit «Nur für Sie». |
| Aufnahme beendet | Prüfansicht mit «Entwurf sichern», Wiedergabe, Gerätekacheln und mehreren Aktionen. | Automatische Speicherung. Während der Übertragung erscheint «Wird gespeichert …». Erst die bestätigte Diktat-ID zeigt den grossen Haken, «Gespeichert» und die Dauer. Bei Speicherfehler bleiben Wiedergabe, Wiederholung und bestätigte Neuaufnahme verfügbar. Die Geräteausgabe ist eine Auswahl unter «Weitere Einstellungen». |
| Desktop und Tablet nach dem Speichern | Separates Versanddatenformular und danach Empfängerdialog. | Nach rund 1,5 Sekunden öffnet der bestehende Editor für alle vier Typen. Laufende Spracherkennung erscheint im Editor. Bei ausgeschalteter Erkennung bleibt das Textfeld leer und die Wiedergabe verfügbar. |
| Bericht im Desktop-Editor | Die Einreichung war vom Recorder aus erreichbar. | «Geht an» und die freigegebenen Zugriffe auf Ton und Text stehen über «Ans Sekretariat senden». «Ändern» öffnet die erlaubten Ziele inline. Die Checkbox speichert das ausgewählte Ziel als Standard. Die Versanddaten stehen unter «Details (optional)» mit TT.MM.JJJJ und Priorität gemäss Berechtigung. «Später senden» führt zu «Aufnahmen» und bestätigt, dass der Entwurf erhalten bleibt. Die Sende-Taste folgt der bestehenden Tastenbelegung. |
| Privat im Desktop-Editor | Der gespeicherte Take konnte separat geöffnet werden. | Der Haken zeigt «Nur für Sie sichtbar». Der bestehende Autoreneditor öffnet ohne Versandbereich. |
| Telefon nach dem Speichern | Formular und Versand per zusätzlicher Aktion. Der nächste Recorderstart fehlte in der Abschlussansicht. | Ein Bericht wird nach dem Speicherbeleg ausschliesslich über den geprüften, hinterlegten Standard versendet. Private Takes bleiben gespeichert. Ohne hinterlegtes Sekretariat bleibt der Bericht als Entwurf erhalten. Der Haken zeigt den Versandstatus oder den privaten Zugriff sowie den Speicherort. «Weitere Aufnahme starten» führt direkt zur Startansicht. Nach Abschluss der Speicher- und gegebenenfalls Versandprüfung geschieht das nach rund drei Sekunden auch automatisch. Die nächste Aufnahme beginnt mit einer bewussten Startaktion. |
| Bericht gesendet | «Eingereicht.» | Desktop und Tablet zeigen im Editor den Haken «Gesendet», Ziel, Dauer, «Weitere Aufnahme starten» und «Zur Übersicht». Das Telefon bestätigt «Ans Sekretariat gesendet» unter «Gespeichert». |

## Routing und Annahmen

- Die bestehende UI behandelte Sitzung, Patientengespräch und persönliche Notizen über `privateTake` und `author_case`. In diesem Ablauf gab es keinen Versandpfad für diese Typen. Die neue Berichtsaktion verlangt zusätzlich zum lokalen Typ die serverseitige Bestätigung `recording_type: bericht` und `allowed_actions: send`. Das Backend blieb unverändert.
- Version 0 in der Zielvorschau bedeutet die serverseitige Rückfallvorgabe «Alle berechtigten Schreibkräfte». Das Telefon behandelt diese als fehlenden hinterlegten Standard. Ein Desktop-Benutzer kann ein verifiziertes Ziel mit sichtbaren Zugriffsrechten bewusst bestätigen. Ein Standard «Selbst korrigieren» ist kein Sekretariatsziel.
- Die Tablet-Grenze folgt der bestehenden Recorder-only-Erkennung des App-Shells. Eine schmale oder niedrige Touch-Ansicht, die der Shell als Recorder-only gilt, bleibt auf dem Telefonpfad.
- Der Editor gibt nach bestätigtem Versand seine Bearbeitungssperre über den bestehenden Lease-Ablauf frei. Beim Verlassen der Abschlussansicht bleibt ein etwaiger Freigabefehler sichtbar.
- Die Kontrollfälle gehören zur synthetischen UI-Suite. Staging, Browser-Layout bei 390 × 844 px, iPhone-Mikrofon, echter Versand und Dark Mode wurden im Auftrag mit den vorgegebenen Checks nicht live geprüft.

## Geänderte Test-Erwartungen

- `compose-recording.test.js` erwartet beim Öffnen eines gespeicherten Mikrofondiktats den Autorenmodus mit Diktat-ID. Die Auswahlliste enthält jetzt auch das schlichte Wiedergabegerät. Die Wiedergabe- und Shortcut-Tests prüfen die weiter verfügbare Prüfung nach fehlgeschlagener automatischer Speicherung. Die Finish-Taste prüft jetzt den verifizierten Bericht im Editor einschliesslich Sperre bei laufender Bearbeitung oder Schutzänderung.
- Weitere Fälle prüfen den verzögerten Editorstart für alle Typen, die autoritative Diktat-ID, private Speicherung mit Rückkehr in den Telefon-Recorder, den Standardversand und die Entwurfserhaltung bei fehlender Vorgabe oder Ablehnung.
- `compose-correction.test.js` prüft den Verarbeitungsstatus beim Öffnen eines gespeicherten Berichts und die leere Texteingabe bei einer privaten Aufnahme mit ausgeschalteter Erkennung. Bestehende Assertions in dieser Suite blieben erhalten.

## Checks

Alle vier Syntaxprüfungen endeten mit Exit 0 und leerer Ausgabe.

~~~sh
rtk node --check static/js/clinic/compose-recording.js
rtk node --check static/js/clinic/compose-correction.js
rtk node --check static/js/clinic/recorder-phases-ui.js
rtk node --check static/js/clinic/playback-gain-ui.js
~~~

`rtk npx vitest run tests/clinic/ui`, Exit 1. Wortgetreuer Auszug.

~~~text
 RUN  v2.1.9 /nvmetank1/projects/speakr/.claude/worktrees/sb-01
 ✓ tests/clinic/ui/compose-correction.test.js (56 tests) 293ms
 ✓ tests/clinic/ui/compose-recording.test.js (110 tests) 630ms
 Test Files  3 failed | 142 passed (145)
      Tests  3 failed | 2011 passed (2014)
   Start at  11:24:37
   Duration  6.62s (transform 38.43s, setup 0ms, collect 156.95s, tests 8.04s, environment 41ms, prepare 25.57s)
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
AssertionError: expected 'const { createApp, ref, shallowRef, r…' to contain 'currentView.value = \'clinic-detail\''
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
AssertionError: expected 1 to be null
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
AssertionError: expected [ [ { title: 'Test', …(1) } ], …(1) ] to deeply equal [ [ { title: 'Test', …(1) } ], …(1) ]
~~~

[Vollständige Ausgabe](/tmp/sb-01-vitest-final-first.log).

Identische Wiederholung, Exit 1. Wortgetreuer Auszug.

~~~text
 RUN  v2.1.9 /nvmetank1/projects/speakr/.claude/worktrees/sb-01
 ✓ tests/clinic/ui/compose-correction.test.js (56 tests) 283ms
 ✓ tests/clinic/ui/compose-recording.test.js (110 tests) 596ms
 Test Files  3 failed | 142 passed (145)
      Tests  3 failed | 2011 passed (2014)
   Start at  11:24:58
   Duration  6.50s (transform 43.66s, setup 0ms, collect 164.04s, tests 7.39s, environment 37ms, prepare 21.49s)
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
AssertionError: expected 'const { createApp, ref, shallowRef, r…' to contain 'currentView.value = \'clinic-detail\''
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
AssertionError: expected 1 to be null
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
AssertionError: expected [ [ { title: 'Test', …(1) } ], …(1) ] to deeply equal [ [ { title: 'Test', …(1) } ], …(1) ]
~~~

[Vollständige Ausgabe](/tmp/sb-01-vitest-final-retry.log).

Dieselbe Suite auf dem unveränderten Basisstand, Exit 1. Wortgetreuer Auszug.

~~~text
 RUN  v2.1.9 /tmp/sb-01-baseline.4J9Dal
 Test Files  4 failed | 141 passed (145)
      Tests  4 failed | 1995 passed (1999)
   Start at  11:15:57
   Duration  5.23s (transform 28.23s, setup 0ms, collect 119.00s, tests 6.61s, environment 36ms, prepare 20.37s)
 FAIL  tests/clinic/ui/p04-submit-draft.test.js > P04 draft submission > stops locally, saves a draft, then submits the confirmed dictation once
AssertionError: expected '\n<CorrectionView v-if="editingDraft"…' to contain 'v-if="m.canSubmit && !m.sendPreview" …'
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
AssertionError: expected 'const { createApp, ref, shallowRef, r…' to contain 'currentView.value = \'clinic-detail\''
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
AssertionError: expected 1 to be null
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
AssertionError: expected [ [ { title: 'Test', …(1) } ], …(1) ] to deeply equal [ [ { title: 'Test', …(1) } ], …(1) ]
~~~

[Vollständige Basisausgabe](/tmp/sb-01-baseline-vitest.log).

ESCALATE · Die drei verbleibenden Fehler reproduzieren sich auf der Basis. Der vierte Basisfehler zur P04-Schutzanzeige tritt auf SB-01 nicht mehr auf. Die Assertions der drei verbleibenden Fehler blieben unangetastet.

Der Auftrag begrenzt die Checks auf JavaScript-Syntax und die Klinik-UI-Suite. Pytest, CSS-Build, Paketvalidator, vollständige npm-Suite, Browser, Persona-Panel, Lint, Typprüfung und OCR wurden nicht ausgeführt.

WP-REPORT: BLOCKED — Drei reproduzierte Basisfehler halten das Klinik-UI-Gate rot.

## SB-02 · Ziel und automatische Textumwandlung

- Worktree `/nvmetank1/projects/speakr/.claude/worktrees/sb-02`
- Branch `clinic/sb-02-start-choices`
- Ausgangscommit `d0f58613b55a6c95472016890477522185dc1426` auf `fork/dev` mit SB-01 und LS-153

- «Bericht» ist vorausgewählt, zeigt den Umschlag und nennt das Sekretariat. Die drei privaten Typen zeigen ein Schloss und erklären, dass kein Versand erfolgt. Das Ziel steht erneut am Startknopf. Das Telefon sendet Berichte nach dem Speicherbeleg über das vorhandene Standardziel. Am Computer erfolgt der Versand im Editor.
- «Automatisch in Text umwandeln?» bietet zwei native Radiobuttons. Jeder Typwechsel setzt die Wahl zurück. «Bericht» startet mit «Ja», die privaten Typen mit «Nein». Stimmsteuerung bleibt separat. Während Aufnahme und Pause stehen Ziel und eingefrorene Wahl beim Timer.
- Der Browser-Take-Pfad berücksichtigt die Wahl auch für Sitzungen und Patientengespräche. Bei «Nein» speichert er den Opt-out im Beleg und legt keinen Transkriptionsjob an. Bei «Ja» bleiben die Sprecherparameter des Typs wirksam. Die verschlüsselte Offline-Wiederaufnahme übernimmt die gespeicherte Wahl. Beim Anhängen an einen bestehenden Bericht löst das neue Segment keine separate Erkennung aus.
- Die Abschlussansichten zeigen Speicherung, bestätigten Versand oder privaten Zugriff sowie den Textstatus getrennt. Die Textanzeige liest den serverseitigen Verarbeitungsstatus, solange der Recorderabschluss sichtbar ist. Die Telefonliste verwendet dieselbe Typ- und Zielanzeige wie die Desktopliste. Private Zeilen sind auf dem Telefon reine Statusanzeigen.
- Der Hinweis nennt die lokale Verarbeitung auf dem Klinikserver. Der vorhandene Browser-Take lädt an `/upload` hoch, und der Server stellt den Auftrag in die lokale Warteschlange. Die Formulierung «auf diesem Gerät» aus dem Brief würde Verarbeitung auf dem Telefon oder Desktop versprechen.

## SB-02 · Prüfungen

Alle elf Syntaxprüfungen endeten mit Exit 0 und leerer Ausgabe.

~~~sh
rtk node --check static/js/app.modular.js
rtk node --check static/js/clinic/compose-recording.js
rtk node --check static/js/clinic/compose-recordings.js
rtk node --check static/js/clinic/managed-recorder-drafts.js
rtk node --check static/js/clinic/recorder-only.js
rtk node --check static/js/clinic/recorder-phases-ui.js
rtk node --check static/js/clinic/recordings-ui.js
rtk node --check tests/clinic/ui/compose-recording.test.js
rtk node --check tests/clinic/ui/par-recognition-choice.test.js
rtk node --check tests/clinic/ui/recorder-only.test.js
rtk node --check tests/clinic/ui/recordings-v8-look.test.js
~~~

Für die Vue-basierten Tests verwendet der Worktree einen ignorierten Symlink zur bereits vorhandenen Vue-Datei des Projekts. SHA-256 `b191cf809aa83452971804f9df2d8c67de65de34caa40f0fcf828c508c7099e2` entspricht dem Pin in `scripts/download_offline_deps.py`.

`rtk npx vitest run tests/clinic/ui`, Exit 1. Wortgetreuer Auszug.

~~~text
 Test Files  3 failed | 142 passed (145)
      Tests  3 failed | 2014 passed (2017)
   Start at  11:38:09
   Duration  6.10s (transform 31.00s, setup 0ms, collect 143.89s, tests 7.57s, environment 40ms, prepare 23.56s)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 3 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
AssertionError: expected 'const { createApp, ref, shallowRef, r…' to contain 'currentView.value = \'clinic-detail\''
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
AssertionError: expected 1 to be null
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
AssertionError: expected [ [ { title: 'Test', …(1) } ], …(1) ] to deeply equal [ [ { title: 'Test', …(1) } ], …(1) ]
~~~

[Vollständige Ausgabe](/tmp/sb-02-vitest-final.log).

Identische Wiederholung, Exit 1. Wortgetreuer Auszug.

~~~text
 Test Files  3 failed | 142 passed (145)
      Tests  3 failed | 2014 passed (2017)
   Start at  11:38:35
   Duration  5.82s (transform 35.25s, setup 0ms, collect 141.49s, tests 7.01s, environment 38ms, prepare 21.23s)
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 3 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
AssertionError: expected 'const { createApp, ref, shallowRef, r…' to contain 'currentView.value = \'clinic-detail\''
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
AssertionError: expected 1 to be null
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
AssertionError: expected [ [ { title: 'Test', …(1) } ], …(1) ] to deeply equal [ [ { title: 'Test', …(1) } ], …(1) ]
~~~

[Vollständige Wiederholung](/tmp/sb-02-vitest-retry.log).

ESCALATE · Beide Läufe zeigen dieselben drei Fehler wie SB-01. Deren Assertions blieben unangetastet. Die geänderten Recorder-, Opt-out- und Listentests bestanden.

Der Brief begrenzt die Prüfungen auf JavaScript-Syntax und die Klinik-UI-Suite. Pytest einschliesslich des neuen Browser-Upload-Vertragstests, CSS-Build, Paketvalidator, vollständige npm-Suite, Browser und Dark Mode, Live-ASR, echter Versand, erneuter Persona-Panel-Lauf, Lint, Typprüfung und OCR wurden nicht ausgeführt. Die Umsetzung verwendet das bereitgestellte Panel mit zwölf Personas.

WP-REPORT: BLOCKED — Drei geerbte Vitest-Fehler halten das Klinik-UI-Gate rot.

## SB-04 · Aufnahme-Ablauf nach Persona-Runde 2

Worktree `/nvmetank1/projects/speakr/.claude/worktrees/sb-04`  
Branch `clinic/sb-04-recorder-polish`  
Basis `fork/dev` bei `0fd858678d6de04f72f5244723a9fdb47963eef9`

- Auf dem Telefon steht beim Bericht der aufgelöste Standard-Schreibpool vor «Aufnahme starten». Ohne Standard oder nach einem Wechsel der Standardversion bleibt die Aufnahme ein Entwurf. Der Abschluss verweist auf «Aufnahmen» am Computer, weil die Telefonansicht keinen Bericht im Schreibplatz oder in Statusdetails öffnet.
- Der bestehende GET `/api/clinic/v1/recording-takes/preflight` liefert bei einem aufgelösten Standard `default_secretariat` mit Poolnamen und Standardversion. `can_save_report` unterscheidet einen berechtigten Autor ohne routbaren Schreibpool von einem Konto ohne Autorenpool. Der GET schreibt keine Daten. Der Schreibplatz bezieht Poolnamen und Zugriffe aus den bestehenden Detail- und Vorschauantworten. Ein separat gepflegtes Standortfeld gibt es im Poolmodell nicht. Ortsnamen im Poolnamen werden angezeigt.
- Neben der Auswahl zur Textumwandlung steht genau ein Standort-Hinweis. `docs/recorder/PLAN.md` (FR-07) dokumentiert den bestehenden Status als unbestätigt. Der Zustand bleibt ohne bestätigte Standortquelle auf «Verarbeitungsort noch nicht bestätigt.».
- Speichern und Transkript-Wartezustand erläutern die Hintergrundverarbeitung. Der Recorder und der Schreibplatz verwenden die vereinfachten Hinweise und die Bezeichnung «Schreibplatz». Die Gerätebox wurde aus den betroffenen Ansichten entfernt. Die Einstellung «Automatisch» steht im Formatmenü.
- Die private Leseansicht erklärt den Zugriff in Ploudrli und weist auf die lokale Datei beim Download hin. «Aufnahme löschen» verwendet den vorhandenen Bestätigungsdialog und `POST /recordings/<id>/trash`. Die Aktion ist auf geladene eigene private Aufnahmen beschränkt. Die serverseitige Zugriffsaussage stammt aus `src/clinic/policy.py::recording_type_denial`.

### JavaScript-Syntax

Alle folgenden Befehle lieferten Exit `0` bei leerer Ausgabe. `compose-recording.js` wurde nach der letzten Änderung erneut geprüft.

```text
rtk node --check static/js/clinic/compose-recording.js
rtk node --check static/js/clinic/recorder-phases-ui.js
rtk node --check static/js/clinic/record-level-ui.js
rtk node --check static/js/clinic/private-recording-view.js
rtk node --check static/js/clinic/compose-correction.js
rtk node --check tests/clinic/ui/compose-recording.test.js
rtk node --check tests/clinic/ui/compose-correction.test.js
rtk node --check tests/clinic/ui/par-open-dispatch.test.js
rtk node --check tests/clinic/ui/record-level-ui.test.js
rtk node --check tests/clinic/ui/session-transport-ui.test.js
```

### Klinik-UI-Suite

`rtk npx vitest run tests/clinic/ui`, erster Lauf, Exit `1`. Auszug aus der Tool-Ausgabe. Die Tool-Ausgabe hat den grossen Diff der Shell-Assertion gekürzt.

```text
 Test Files  6 failed | 139 passed (145)
      Tests  4 failed | 2008 passed (2012)
 FAIL  tests/clinic/ui/session-transport-ui.test.js [ tests/clinic/ui/session-transport-ui.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/sb-04/static/vendor/js/vue.global.js'
 FAIL  tests/clinic/ui/worklist-load-states.test.js [ tests/clinic/ui/worklist-load-states.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/sb-04/static/vendor/js/vue.global.js'
 FAIL  tests/clinic/ui/compose-correction.test.js > compose-correction contract > composes the editor and finish building blocks and reuses tokens, api-client and key bindings
AssertionError: expected [ './api-client.js', …(20) ] to deeply equal [ './api-client.js', …(20) ]
```

Für die Wiederholung wurde die vorhandene Vue-Datei 3.5.43 im ignorierten Vendor-Verzeichnis des Worktrees verlinkt. Die Import-Assertion wurde an den geänderten Import angepasst.

`rtk npx vitest run tests/clinic/ui`, Wiederholung, Exit `1`. Vollständige [Ausgabe der Wiederholung](/tmp/sb-04-vitest-retry.log).

```text
 ✓ tests/clinic/ui/record-level-ui.test.js (6 tests) 7ms
 ✓ tests/clinic/ui/compose-correction.test.js (56 tests) 222ms
 ❯ tests/clinic/ui/par-open-dispatch.test.js (9 tests | 1 failed) 52ms
 ✓ tests/clinic/ui/worklist-load-states.test.js (1 test) 217ms
 ✓ tests/clinic/ui/compose-recording.test.js (115 tests) 568ms
 ✓ tests/clinic/ui/session-transport-ui.test.js (8 tests) 22ms
 Test Files  3 failed | 142 passed (145)
      Tests  3 failed | 2018 passed (2021)
   Start at  12:03:48
   Duration  3.50s (transform 19.02s, setup 0ms, collect 79.22s, tests 5.80s, environment 29ms, prepare 13.30s)
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
AssertionError: expected 'const { createApp, ref, shallowRef, r…' to contain 'currentView.value = \'clinic-detail\''
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
AssertionError: expected 1 to be null
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
AssertionError: expected [ [ { title: 'Test', …(1) } ], …(1) ] to deeply equal [ [ { title: 'Test', …(1) } ], …(1) ]
```

ESCALATE — Die Wiederholung enthält dieselben drei Fehler wie der SB-02-Bericht auf der Basis. Ihre Assertions blieben erhalten. Die beiden neuen Mobilfälle und die Prüfung der Papierkorb-Aktion bestanden.

Der Brief beschränkt die Gates auf die JavaScript-Syntax und die Klinik-UI-Suite. Der Python-Vertragstest zur Vorabprüfung, die übrigen Python- und npm-Gates, der CSS-Build, der Paketvalidator, Lint, Typprüfung und OCR wurden nicht ausgeführt. Browser, Staging, tatsächlicher Versand, Verarbeitungsort und Live-ASR wurden nicht geprüft. Die vorgelegte Persona-Runde 2 war Grundlage der Änderungen.

WP-REPORT: BLOCKED — Drei geerbte Vitest-Fehler halten das Klinik-UI-Gate rot.


## FX-DEBT · Klinik-UI-Tests und temporäre Dateien

Worktree `/nvmetank1/projects/speakr/.claude/worktrees/fx-debt`  
Branch `clinic/fx-debt-tests-tmp`  
Basis `fork/dev` bei `a6cc22fb44cbfdd1ea10648524179b3ff04c8ad9`

### Drei reproduzierte Vitest-Fehler

- `par-open-dispatch.test.js` (PAR-WF-001). LY-14 (`96fedc7a8`) ersetzte die direkte Zuweisung an `currentView` durch `navigateClinic` für die Browser-History. Nur die Shell-Assertion wurde auf diese Verdrahtung angepasst. Sie prüft den Detailpfad und den direkten Editorpfad aus LY-10 (`d4cccce7e`). Die private Leseansicht und ihre bestehenden Tests aus SB-03 (`f8caaa85f`) bleiben erhalten.
- `par-open-lease.test.js` (PAR-WF-007). P-211 (`0dd44f1ef`) machte die Lease-Freigabe vor der Navigation vom optionalen Session-Review abhängig. LY-14 (`96fedc7a8`) ergänzte den bestätigten Freigabepfad für den History-Wechsel, der normale Close ohne Review blieb betroffen. Der Controller wartet bei Close auf den Save und die bestätigte Lease-Freigabe vor `onClose`. Ein unbestätigtes Release kann erneut versucht werden. Der Test blieb unverändert und prüft Save vor Release, Freigabe vor Close und anschliessende Schreibberechtigung für die zweite Person.
- `recorder-phases-ui.test.js`. RT-03 (`13da12866a`) erwartete `recording_type` im internen Upload-Aufruf. Die bewusste Zusammenführung in LY-08 (`1e583253b`) vereinheitlichte diesen JavaScript-Aufruf auf `recordingType`. Nur die Payload-Assertion für beide Versuche wurde aktualisiert. Der Beleg verwendet weiterhin `recording_type`. Die VOX-Prüfung und die in SB-02 (`d9a3e62e3`) ergänzte Übermittlung der vor der Aufnahme getroffenen Transkriptionswahl bleiben erhalten.

### Temporäre Dateien

- `src/utils/database.py`. Seit `e3c0bc4e6` erzeugte jeder neue dateibasierte SQLite-URL eine Digest-Lockdatei im globalen Temp-Verzeichnis. Dateibasierte SQLite-Datenbanken verwenden nun `<db file>.migration.lock` neben der DB. In-Memory-SQLite und der übrige Dateilock-Fallback verwenden weiter den Temp-Digest. PostgreSQL verwendet weiterhin Advisory Locks. `O_NOFOLLOW` und `0o600` bleiben erhalten. Die Lockdatei bleibt bestehen, damit wartende Prozesse denselben Inode sperren. Der neue Pytest prüft, dass der Lock neben der DB liegt und im Temp-Verzeichnis kein Digest-Lock angelegt wurde. Vor der Korrektur schlug der Test an der fehlenden benachbarten Lockdatei fehl.
- `tests/test_recording_stitch.py` erzeugte `_webmprobe_*.webm` (`10e1d577d`) und `_webmvprobe_*.webm` (`77bdebb25`). `tests/test_stitch_conversion.py` erzeugte `_probe_*.webm` (`407488dd5`). Alle drei FFmpeg-Probes löschen ihre Ausgabedatei in `finally`. Die Suche in `tests/`, `src/` und `scripts/` fand genau diese drei Erzeuger. Der vorhandene Hostbestand blieb unberührt.
- Worker mit dem alten und dem neuen SQLite-Lockpfad synchronisieren sich während überlappender Startmigrationen nicht miteinander.

### Beauftragte Prüfungen

`rtk node --check static/js/clinic/compose-correction.js`, Exit `0`. Leere Ausgabe.

`rtk node --check tests/clinic/ui/par-open-dispatch.test.js`, Exit `0`. Leere Ausgabe.

`rtk node --check tests/clinic/ui/recorder-phases-ui.test.js`, Exit `0`. Leere Ausgabe.

`rtk npx vitest run tests/clinic/ui`, Exit `0`.

~~~text
 RUN  v2.1.9 /nvmetank1/projects/speakr/.claude/worktrees/fx-debt
 ✓ tests/clinic/ui/correction-toolbar-ui.test.js (27 tests) 21ms
 ✓ tests/clinic/ui/vocabulary-ui.test.js (30 tests) 25ms
 ✓ tests/clinic/ui/vocabulary-review-ui.test.js (19 tests) 21ms
 ✓ tests/clinic/ui/preferences-panel.test.js (13 tests) 22ms
 ✓ tests/clinic/ui/clipboard-ui.test.js (19 tests) 20ms
 ✓ tests/clinic/ui/voice-commands-ui.test.js (11 tests) 12ms
 ✓ tests/clinic/ui/worklist-filters-ui.test.js (12 tests) 13ms
 ✓ tests/clinic/ui/regex-ui.test.js (14 tests) 13ms
 ✓ tests/clinic/ui/ui-api-client.test.js (22 tests) 25ms
 ✓ tests/clinic/ui/alignment-binding.test.js (49 tests) 56ms
 ✓ tests/clinic/ui/v8-alignment-ui.test.js (18 tests) 33ms
 ✓ tests/clinic/ui/worklist-ui.test.js (22 tests) 18ms
 ✓ tests/clinic/ui/columns-ui.test.js (17 tests) 19ms
 ✓ tests/clinic/ui/grants-ui.test.js (14 tests) 23ms
 ✓ tests/clinic/ui/recordings-ui.test.js (53 tests) 33ms
 ✓ tests/clinic/ui/v8-word-highlight.test.js (19 tests) 78ms
 ✓ tests/clinic/ui/compose-archive.test.js (16 tests) 18ms
 ✓ tests/clinic/ui/recordings-v8-look.test.js (15 tests) 20ms
 ✓ tests/clinic/ui/worklist-refresh-ui.test.js (15 tests) 24ms
 ✓ tests/clinic/ui/lease-ui.test.js (17 tests) 43ms
 ✓ tests/clinic/ui/templates-ui.test.js (26 tests) 232ms
 ✓ tests/clinic/ui/clinic-recorder-adapter.test.js (15 tests) 27ms
 ✓ tests/clinic/ui/compose-vocabulary.test.js (18 tests) 42ms
 ✓ tests/clinic/ui/correction-waveform-controls.test.js (7 tests) 22ms
 ✓ tests/clinic/ui/compose-admin-pools.test.js (31 tests) 33ms
 ✓ tests/clinic/ui/compose-asr-profiles.test.js (19 tests) 32ms
 ✓ tests/clinic/ui/compose-import.test.js (38 tests) 41ms
 ✓ tests/clinic/ui/asr-profiles-ui.test.js (17 tests) 16ms
 ✓ tests/clinic/ui/compose-authors.test.js (17 tests) 30ms
 ✓ tests/clinic/ui/compose-output.test.js (46 tests) 93ms
 ✓ tests/clinic/ui/compose-activity.test.js (53 tests) 42ms
 ✓ tests/clinic/ui/compose-settings.test.js (12 tests) 24ms
 ✓ tests/clinic/ui/compose-offline.test.js (28 tests) 251ms
 ✓ tests/clinic/ui/live-session-ui.test.js (13 tests) 15ms
 ✓ tests/clinic/ui/repeat-transcription.test.js (36 tests) 36ms
 ✓ tests/clinic/ui/compose-users.test.js (18 tests) 20ms
 ✓ tests/clinic/ui/correction-modes-ui.test.js (14 tests) 23ms
 ✓ tests/clinic/ui/audio-markers-ui.test.js (9 tests) 15ms
 ✓ tests/clinic/ui/audio-edit-ui.test.js (12 tests) 15ms
 ✓ tests/clinic/ui/worklist-layout-ui.test.js (10 tests) 15ms
 ✓ tests/clinic/ui/compose-resources.test.js (12 tests) 26ms
 ✓ tests/clinic/ui/correction-editor-ui.test.js (15 tests) 43ms
 ✓ tests/clinic/ui/preferences-ui.test.js (10 tests) 14ms
 ✓ tests/clinic/ui/correction-alignment-ui.test.js (8 tests) 16ms
 ✓ tests/clinic/ui/correction-document-ui.test.js (7 tests) 25ms
 ✓ tests/clinic/ui/compose-settings-pedal-consent.test.js (9 tests) 14ms
 ✓ tests/clinic/ui/correction-waveform-ui.test.js (11 tests) 21ms
 ✓ tests/clinic/ui/offline-crypto-ui.test.js (12 tests) 58ms
 ✓ tests/clinic/ui/acceptance-policy-ui.test.js (13 tests) 17ms
 ✓ tests/clinic/ui/directory-ui.test.js (13 tests) 20ms
 ✓ tests/clinic/ui/compose-live.test.js (37 tests) 39ms
 ✓ tests/clinic/ui/voice-consent-ui.test.js (8 tests) 15ms
 ✓ tests/clinic/ui/correction-save-ui.test.js (11 tests) 38ms
 ✓ tests/clinic/ui/offline-store-ui.test.js (13 tests) 48ms
 ✓ tests/clinic/ui/accounts-ui.test.js (15 tests) 14ms
 ✓ tests/clinic/ui/categories-ui.test.js (12 tests) 17ms
 ✓ tests/clinic/ui/compose-review.test.js (48 tests) 56ms
 ✓ tests/clinic/ui/playback-gain-ui.test.js (9 tests) 22ms
 ✓ tests/clinic/ui/compose-worklist.test.js (31 tests) 114ms
 ✓ tests/clinic/ui/workflow-actions-ui.test.js (10 tests) 11ms
 ✓ tests/clinic/ui/compose-worklist-open.test.js (13 tests) 24ms
 ✓ tests/clinic/ui/par-pedal-replay.test.js (8 tests) 10ms
 ✓ tests/clinic/ui/key-bindings-ui.test.js (6 tests) 10ms
 ✓ tests/clinic/ui/record-level-ui.test.js (6 tests) 9ms
 ✓ tests/clinic/ui/recorder-phases-ui.test.js (10 tests) 14ms
 ✓ tests/clinic/ui/jobs-ui.test.js (10 tests) 13ms
 ✓ tests/clinic/ui/compose-commands-templates.test.js (12 tests) 119ms
 ✓ tests/clinic/ui/richtext-editor-ui.test.js (10 tests) 12ms
 ✓ tests/clinic/ui/dictation-protection-ui.test.js (11 tests) 13ms
 ✓ tests/clinic/ui/compose-jobs.test.js (19 tests) 23ms
 ✓ tests/clinic/ui/compose-detail.test.js (28 tests) 32ms
 ✓ tests/clinic/ui/v8-worklist-prototype.test.js (19 tests) 30ms
 ✓ tests/clinic/ui/par-worklist-layout.test.js (8 tests) 14ms
 ✓ tests/clinic/ui/par-history-shortcut.test.js (6 tests) 18ms
 ✓ tests/clinic/ui/v8-profile-offline-login.test.js (12 tests) 15ms
stdout | tests/clinic/ui/clinic-recorder-clock.test.js > useAudio clinic recording clock > accumulates subsecond active segments on the same recorder, ignoring pauses and wall-clock jumps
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
 ✓ tests/clinic/ui/list-views-visual.test.js (8 tests) 18ms
 ✓ tests/clinic/ui/vox-gate.test.js (5 tests) 23ms
 ✓ tests/clinic/ui/clinic-recorder-clock.test.js (5 tests) 24ms
 ✓ tests/clinic/ui/ui-token-contract.test.js (7 tests) 11ms
 ✓ tests/clinic/ui/account-pages.test.js (5 tests) 19ms
 ✓ tests/clinic/ui/dictation-properties-ui.test.js (10 tests) 11ms
 ✓ tests/clinic/ui/v8-save-contract.test.js (22 tests) 208ms
 ✓ tests/clinic/ui/pools-ui.test.js (8 tests) 13ms
 ✓ tests/clinic/ui/persistence-gate.test.js (12 tests) 18ms
 ✓ tests/clinic/ui/compose-correction.test.js (56 tests) 236ms
 ✓ tests/clinic/ui/pedal-ui.test.js (22 tests) 41ms
 ✓ tests/clinic/ui/takeover-and-rowfilter.test.js (7 tests) 137ms
 ✓ tests/clinic/ui/p04-submit-draft.test.js (17 tests) 140ms
 ✓ tests/clinic/ui/history-ui.test.js (9 tests) 13ms
 ✓ tests/clinic/ui/playback-tempo-ui.test.js (8 tests) 14ms
 ✓ tests/clinic/ui/par-worklist-filters.test.js (4 tests) 10ms
 ✓ tests/clinic/ui/tooltip.test.js (10 tests) 7ms
 ✓ tests/clinic/ui/par-review-marker-editor.test.js (9 tests) 34ms
 ✓ tests/clinic/ui/pedal-webhid.test.js (3 tests) 11ms
 ✓ tests/clinic/ui/par-open-dispatch.test.js (9 tests) 24ms
 ✓ tests/clinic/ui/audit-live-capture.test.js (9 tests) 440ms
stdout | tests/clinic/ui/worklist-load-states.test.js
You are running a development build of Vue.
Make sure to use the production build (*.prod.js) when deploying for production.
 ✓ tests/clinic/ui/worklist-roles.test.js (8 tests) 19ms
 ✓ tests/clinic/ui/context-bind-ui.test.js (24 tests) 21ms
 ✓ tests/clinic/ui/par-open-lease.test.js (6 tests) 38ms
 ✓ tests/clinic/ui/compose-recordings.test.js (6 tests) 14ms
 ✓ tests/clinic/ui/admin-pool-lead.test.js (10 tests) 20ms
 ✓ tests/clinic/ui/vocabulary-family-v8.test.js (4 tests) 10ms
 ✓ tests/clinic/ui/wfb-finish-options.test.js (7 tests) 12ms
 ✓ tests/clinic/ui/arbeitsseiten-v8.test.js (22 tests) 18ms
 ✓ tests/clinic/ui/correction-recognition-marks.test.js (6 tests) 23ms
 ✓ tests/clinic/ui/par-metadata-fields.test.js (4 tests) 6ms
 ✓ tests/clinic/ui/handmic-webhid.test.js (18 tests) 474ms
 ✓ tests/clinic/ui/assign-ui.test.js (11 tests) 15ms
 ✓ tests/clinic/ui/workflow-contract-v130.test.js (12 tests) 12ms
 ✓ tests/clinic/ui/v8-schreibplatz.test.js (12 tests) 15ms
 ✓ tests/clinic/ui/par-own-enrollment.test.js (4 tests) 22ms
 ✓ tests/clinic/ui/wfb-acceptance-scopes.test.js (6 tests) 9ms
 ✓ tests/clinic/ui/v8-verwaltung-content.test.js (11 tests) 9ms
 ✓ tests/clinic/ui/caution-words.test.js (5 tests) 8ms
 ✓ tests/clinic/ui/compose-scoped-views.test.js (9 tests) 12ms
 ✓ tests/clinic/ui/worklist-load-states.test.js (1 test) 223ms
 ✓ tests/clinic/ui/par-training-capability.test.js (3 tests) 7ms
 ✓ tests/clinic/ui/compose-resources-presentation.test.js (6 tests) 15ms
 ✓ tests/clinic/ui/workflow-actions-v8-130.test.js (4 tests) 9ms
 ✓ tests/clinic/ui/recorder-only.test.js (10 tests) 137ms
 ✓ tests/clinic/ui/history-labels.test.js (3 tests) 6ms
 ✓ tests/clinic/ui/ui-api-client-codes.test.js (17 tests) 19ms
 ✓ tests/clinic/ui/dictation-choices.test.js (3 tests) 13ms
 ✓ tests/clinic/ui/compose-ops-v8.test.js (14 tests) 12ms
 ✓ tests/clinic/ui/compose-recording.test.js (115 tests) 578ms
 ✓ tests/clinic/ui/asr-consent-v8.test.js (4 tests) 13ms
 ✓ tests/clinic/ui/correction-player-position.test.js (5 tests) 10ms
 ✓ tests/clinic/ui/list-safe-headings.test.js (4 tests) 7ms
 ✓ tests/clinic/ui/correction-constituents-v8.test.js (2 tests) 7ms
 ✓ tests/clinic/ui/compose-command-catalog.test.js (1 test) 4ms
 ✓ tests/clinic/ui/par-worklist-refresh.test.js (3 tests) 26ms
 ✓ tests/clinic/ui/no-auto-open-last-recording.test.js (3 tests) 24ms
 ✓ tests/clinic/ui/clinic-recording-formats.test.js (1 test) 3ms
 ✓ tests/clinic/ui/list-references.test.js (4 tests) 15ms
 ✓ tests/clinic/ui/par-worklist-search.test.js (4 tests) 12ms
 ✓ tests/clinic/ui/par-asr-skip.test.js (4 tests) 29ms
 ✓ tests/clinic/ui/v8-peaks-wiring.test.js (4 tests) 23ms
 ✓ tests/clinic/ui/par-source-boundary.test.js (8 tests) 18ms
 ✓ tests/clinic/ui/discovery.test.js (2 tests) 3ms
 ✓ tests/clinic/ui/neu-one-button.test.js (3 tests) 26ms
 ✓ tests/clinic/ui/par-recognition-choice.test.js (2 tests) 21ms
 ✓ tests/clinic/ui/processing-state.test.js (6 tests) 8ms
 ✓ tests/clinic/ui/v8-small-fixes.test.js (3 tests) 15ms
 ✓ tests/clinic/ui/recordings-text-pruefen.test.js (1 test) 6ms
 ✓ tests/clinic/ui/session-transport-ui.test.js (8 tests) 20ms
 Test Files  145 passed (145)
      Tests  2021 passed (2021)
   Start at  14:00:14
   Duration  4.24s (transform 23.99s, setup 0ms, collect 102.66s, tests 6.07s, environment 36ms, prepare 14.83s)
~~~

`rtk venv/bin/python -m pytest tests/test_recording_stitch.py tests/test_migration_infrastructure.py tests/test_generic_speaker_cleanup.py -q -p no:cacheprovider`, Exit `0`.

~~~text
.............................sss.........                                [100%]
38 passed, 3 skipped in 9.86s
~~~

Die drei PostgreSQL-spezifischen Pytests wurden mangels `TEST_DATABASE_URI` für PostgreSQL übersprungen. `tests/test_stitch_conversion.py` war kein angefordertes Gate. Die vollständigen Python- und npm-Gates, CSS-Build, Paketvalidator, Lint, Typprüfung, OCR, Browser und Staging lagen ausserhalb der beauftragten Prüfungen.

WP-REPORT: DONE — Alle beauftragten Prüfungen bestanden.

## GR-LS · Aufnahmen, Arbeitsliste und Fertigstellen

Worktree `/nvmetank1/projects/speakr/.claude/worktrees/gr-ls`, Branch `clinic/fx-green-lists`, Basis `clinic/int-dev-green` bei `c047afba5fa6ee6d7b9df542aab55be2ea8c5702`.

### Reproduzierte Fehler und Änderungen

| Test | Ursache auf der Basis | Änderung |
| --- | --- | --- |
| `test_keyboard_lookup_and_return_preserve_worklist_context` | LS-152 (`941a8f0a7`) entfernte die separaten Aktionen der Aufnahmenzeile und damit auch den Einstieg zur exakten Suche aus LY-16 (`07f076a4c`). Die exakte Arbeitsliste nutzt seither eine Zeilenschaltfläche ohne Tabellen-Auswahl. | «In Arbeitsliste anzeigen» erscheint in den Diktatdetails für Aufnahmen, die die API als Teil der Arbeitsliste ausweist. Die Suche über die Diktat-ID, der Browser-Verlauf und die Wiederherstellung der Arbeitsliste bleiben geprüft. Die exakte Ansicht öffnet weder Vorschau noch Schreibplatz und hat keine Mehrfachauswahl. Aus der bereits geöffneten Detailsicht darf die Navigation eine bestehende Editorsperre freigeben. Für private Notizen prüft der Test die Kennzeichnung aus LS-153 (`43c65d247`) und die fehlende Arbeitslistenaktion in der Privatansicht aus SB-03 (`f8caaa85f`). |
| `test_revoked_assignment_uses_current_scope_and_network_errors_are_distinct` | LS-152 (`941a8f0a7`) entfernte den Zeilenlink. | Der Test nutzt den Link in den Diktatdetails. Er prüft weiterhin Netzwerkabbruch, einen verspäteten Abruf nach der Rückkehr, Fokus, den serverseitigen 404 nach Entzug der Zuteilung und den fortbestehenden Zugriff der diktierenden Person. |
| `test_recordings_worklist_layout` für Light und Dark in 1440 × 900 und 1280 × 720 | LS-152 (`941a8f0a7`) ersetzte die separaten Zeilenaktionen durch eine Zeilenschaltfläche. | Die vier Desktop-Fälle prüfen den Fokus der Aufnahmenzeile und danach den erreichbaren Link in den Details. Die Prüfungen für Fokusrahmen, Zeilenumbruch, horizontales Überlaufen sowie gefüllte und leere Listen bleiben erhalten. |
| `test_p01_pending_start_page` mit Aufnahmen für Light und Dark in 1440 × 900 und 1280 × 720 | LS-152 (`941a8f0a7`) ersetzte die Langtexte für den nächsten Schritt durch Status-Badges und entfernte die sichtbare Fallnummer aus der Zeile. | Die vier Fälle prüfen «Empfang offen» und «Nicht gesendet» in Reihenfolge. Die Fallnummer filtert weiterhin auf genau die zwei zugehörigen Aufnahmen. |
| `test_open_recordings_follows_recognition` | LS-152 (`941a8f0a7`) ersetzte den Langtext durch den Arbeitsstand. | Der Test trennt den Arbeitsstand «In Vorbereitung [Online]» und danach «Zu korrigieren» vom ASR-Stand «Text wird erstellt» und danach «Text erstellt». Er prüft weiterhin Fokus, Polling nur in der aktiven Liste, ausbleibende Navigation und das Ende des Pollings. |
| `test_finish_dialog[review-False]` und `test_finish_dialog[correction-True]` | LS-152 (`941a8f0a7`) ersetzte den Langtext in der Aufnahmenliste. | Nach Abschluss prüft der Browser «Fertiggestellt». Abbruch, Freigabe, Revisionsbindung sowie erfolgreiche und fehlgeschlagene Ausgaben bleiben geprüft. |
| `test_shell_limits_aufnahmen_and_explains_offline_denial[1280-720]` | AD-S3 (`17a679f6f`) änderte den Texthinweis und benannte den stets sichtbaren Abschnitt «Lokale Entwürfe». | Der Test prüft die neue Meldung, die sichtbare Nichtverfügbarkeit sowie das Fehlen von Entwurfstabelle und Entsperraktion. |
| `test_g7_asr_consent_desktop_and_denied` | AD-S3 (`17a679f6f`) änderte «Negativlexikon» zu «Ausgeschlossene Wörter». | Aktualisierte Zellbeschriftung. Profilwahl per Tastatur, Payload, Einwilligung, Widerruf, Abbruch und verweigerter Zugriff bleiben geprüft. |
| `test_review_and_release_current_bound_versions` | AD-S3 (`17a679f6f`) änderte «Abnahmestand» zu «Abnahme» und «Prüfentscheidung» zu «Entscheidung». Der Abschlussstatus in Aufnahmen änderte sich mit LS-152 (`941a8f0a7`). | Aktualisierte ARIA-Namen und Prüfung auf «Fertiggestellt». Sperren, Konflikte, Revisionsbindung, Auditereignisse und Ausgabe bleiben Teil des Tests. |

### Prüfungen GR-LS

Die Basismessung erfolgte vor Änderungen am Code und an den Tests. Die vollständigen Ausgaben liegen in den lokalen Laufprotokollen. [Basislauf](/tmp/gr-ls-baseline-c047afba.log), [fehlender Link in Details](/tmp/gr-ls-lookup-red.log), [erste Korrektur](/tmp/gr-ls-pytest-1.log), [zweite Korrektur](/tmp/gr-ls-pytest-2.log), [erster grüner Lauf](/tmp/gr-ls-pytest-3.log)

~~~
16 failed, 14 passed, 24 skipped in 171.29s (0:02:51)
~~~

Nach einem Browser-Zurück kehrt der Fokus zum Link zurück. Der Browser-Test prüft zusätzlich, dass der Link weiterhin per Tab erreichbar ist.

`rtk scripts/build_css.sh`, Exit `0`.

~~~text
Downloading https://github.com/tailwindlabs/tailwindcss/releases/download/v3.4.19/tailwindcss-linux-x64
Browserslist: caniuse-lite is outdated. Please run:
  npx update-browserslist-db@latest
  Why you should do it regularly: https://github.com/browserslist/update-db#readme

Rebuilding...

Done in 4673ms.
~~~

`rtk node --check static/js/app.modular.js`, Exit `0`, keine Ausgabe.

`rtk node --check static/js/clinic/compose-recordings.js`, Exit `0`, keine Ausgabe.

`rtk npx vitest run tests/clinic/ui`, Exit `0`.

~~~text
 RUN  v2.1.9 /nvmetank1/projects/speakr/.claude/worktrees/gr-ls
 ✓ tests/clinic/ui/correction-toolbar-ui.test.js (27 tests) 23ms
 ✓ tests/clinic/ui/alignment-binding.test.js (49 tests) 60ms
 ✓ tests/clinic/ui/voice-commands-ui.test.js (11 tests) 11ms
 ✓ tests/clinic/ui/clipboard-ui.test.js (19 tests) 19ms
 ✓ tests/clinic/ui/preferences-panel.test.js (13 tests) 22ms
 ✓ tests/clinic/ui/vocabulary-ui.test.js (30 tests) 26ms
 ✓ tests/clinic/ui/regex-ui.test.js (14 tests) 13ms
 ✓ tests/clinic/ui/vocabulary-review-ui.test.js (19 tests) 26ms
 ✓ tests/clinic/ui/worklist-filters-ui.test.js (12 tests) 13ms
 ✓ tests/clinic/ui/ui-api-client.test.js (22 tests) 25ms
 ✓ tests/clinic/ui/columns-ui.test.js (17 tests) 17ms
 ✓ tests/clinic/ui/worklist-refresh-ui.test.js (15 tests) 27ms
 ✓ tests/clinic/ui/v8-alignment-ui.test.js (18 tests) 37ms
 ✓ tests/clinic/ui/worklist-ui.test.js (22 tests) 21ms
 ✓ tests/clinic/ui/grants-ui.test.js (14 tests) 23ms
 ✓ tests/clinic/ui/recordings-ui.test.js (53 tests) 31ms
 ✓ tests/clinic/ui/recordings-v8-look.test.js (15 tests) 20ms
 ✓ tests/clinic/ui/v8-word-highlight.test.js (19 tests) 83ms
 ✓ tests/clinic/ui/compose-archive.test.js (16 tests) 17ms
 ✓ tests/clinic/ui/lease-ui.test.js (17 tests) 42ms
 ✓ tests/clinic/ui/compose-vocabulary.test.js (18 tests) 27ms
 ✓ tests/clinic/ui/templates-ui.test.js (26 tests) 237ms
 ✓ tests/clinic/ui/compose-admin-pools.test.js (31 tests) 36ms
 ✓ tests/clinic/ui/clinic-recorder-adapter.test.js (15 tests) 20ms
 ✓ tests/clinic/ui/compose-authors.test.js (17 tests) 30ms
 ✓ tests/clinic/ui/correction-waveform-controls.test.js (7 tests) 15ms
 ✓ tests/clinic/ui/asr-profiles-ui.test.js (17 tests) 18ms
 ✓ tests/clinic/ui/compose-asr-profiles.test.js (19 tests) 25ms
 ✓ tests/clinic/ui/compose-import.test.js (38 tests) 36ms
 ✓ tests/clinic/ui/compose-settings.test.js (12 tests) 18ms
 ✓ tests/clinic/ui/compose-users.test.js (18 tests) 18ms
 ✓ tests/clinic/ui/compose-output.test.js (46 tests) 94ms
 ✓ tests/clinic/ui/compose-offline.test.js (28 tests) 208ms
 ✓ tests/clinic/ui/compose-activity.test.js (53 tests) 34ms
 ✓ tests/clinic/ui/repeat-transcription.test.js (36 tests) 35ms
 ✓ tests/clinic/ui/worklist-layout-ui.test.js (10 tests) 11ms
 ✓ tests/clinic/ui/correction-modes-ui.test.js (14 tests) 21ms
 ✓ tests/clinic/ui/live-session-ui.test.js (13 tests) 19ms
 ✓ tests/clinic/ui/audio-edit-ui.test.js (12 tests) 15ms
 ✓ tests/clinic/ui/audio-markers-ui.test.js (9 tests) 14ms
 ✓ tests/clinic/ui/compose-resources.test.js (12 tests) 17ms
 ✓ tests/clinic/ui/correction-editor-ui.test.js (15 tests) 38ms
 ✓ tests/clinic/ui/preferences-ui.test.js (10 tests) 15ms
 ✓ tests/clinic/ui/correction-alignment-ui.test.js (8 tests) 15ms
 ✓ tests/clinic/ui/directory-ui.test.js (13 tests) 17ms
 ✓ tests/clinic/ui/correction-waveform-ui.test.js (11 tests) 19ms
 ✓ tests/clinic/ui/correction-document-ui.test.js (7 tests) 20ms
 ✓ tests/clinic/ui/compose-settings-pedal-consent.test.js (9 tests) 14ms
 ✓ tests/clinic/ui/correction-save-ui.test.js (11 tests) 42ms
 ✓ tests/clinic/ui/offline-crypto-ui.test.js (12 tests) 42ms
 ✓ tests/clinic/ui/offline-store-ui.test.js (13 tests) 42ms
 ✓ tests/clinic/ui/compose-live.test.js (37 tests) 34ms
 ✓ tests/clinic/ui/acceptance-policy-ui.test.js (13 tests) 16ms
 ✓ tests/clinic/ui/accounts-ui.test.js (15 tests) 12ms
 ✓ tests/clinic/ui/voice-consent-ui.test.js (8 tests) 17ms
 ✓ tests/clinic/ui/categories-ui.test.js (12 tests) 13ms
 ✓ tests/clinic/ui/playback-gain-ui.test.js (9 tests) 23ms
 ✓ tests/clinic/ui/compose-worklist-open.test.js (13 tests) 25ms
 ✓ tests/clinic/ui/key-bindings-ui.test.js (6 tests) 10ms
 ✓ tests/clinic/ui/recorder-phases-ui.test.js (10 tests) 12ms
 ✓ tests/clinic/ui/jobs-ui.test.js (10 tests) 10ms
 ✓ tests/clinic/ui/compose-review.test.js (48 tests) 57ms
 ✓ tests/clinic/ui/par-pedal-replay.test.js (8 tests) 10ms
 ✓ tests/clinic/ui/workflow-actions-ui.test.js (10 tests) 12ms
 ✓ tests/clinic/ui/compose-commands-templates.test.js (12 tests) 116ms
 ✓ tests/clinic/ui/compose-worklist.test.js (31 tests) 103ms
 ✓ tests/clinic/ui/richtext-editor-ui.test.js (10 tests) 12ms
 ✓ tests/clinic/ui/record-level-ui.test.js (6 tests) 8ms
 ✓ tests/clinic/ui/dictation-protection-ui.test.js (11 tests) 11ms
 ✓ tests/clinic/ui/compose-jobs.test.js (19 tests) 19ms
 ✓ tests/clinic/ui/v8-worklist-prototype.test.js (19 tests) 29ms
 ✓ tests/clinic/ui/compose-detail.test.js (28 tests) 29ms
 ✓ tests/clinic/ui/par-worklist-layout.test.js (8 tests) 14ms
 ✓ tests/clinic/ui/vox-gate.test.js (5 tests) 23ms
 ✓ tests/clinic/ui/par-history-shortcut.test.js (6 tests) 17ms
 ✓ tests/clinic/ui/ui-token-contract.test.js (7 tests) 9ms
 ✓ tests/clinic/ui/account-pages.test.js (5 tests) 13ms
 ✓ tests/clinic/ui/v8-profile-offline-login.test.js (12 tests) 12ms
 ✓ tests/clinic/ui/persistence-gate.test.js (12 tests) 12ms
stdout | tests/clinic/ui/clinic-recorder-clock.test.js > useAudio clinic recording clock > accumulates subsecond active segments on the same recorder, ignoring pauses and wall-clock jumps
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
 ✓ tests/clinic/ui/list-views-visual.test.js (8 tests) 17ms
 ✓ tests/clinic/ui/clinic-recorder-clock.test.js (5 tests) 29ms
 ✓ tests/clinic/ui/dictation-properties-ui.test.js (10 tests) 9ms
 ✓ tests/clinic/ui/pedal-ui.test.js (22 tests) 37ms
 ✓ tests/clinic/ui/v8-save-contract.test.js (22 tests) 195ms
 ✓ tests/clinic/ui/history-ui.test.js (9 tests) 9ms
 ✓ tests/clinic/ui/pools-ui.test.js (8 tests) 9ms
 ✓ tests/clinic/ui/compose-correction.test.js (56 tests) 227ms
 ✓ tests/clinic/ui/p04-submit-draft.test.js (17 tests) 137ms
 ✓ tests/clinic/ui/takeover-and-rowfilter.test.js (7 tests) 134ms
 ✓ tests/clinic/ui/par-worklist-filters.test.js (4 tests) 13ms
 ✓ tests/clinic/ui/worklist-roles.test.js (8 tests) 18ms
 ✓ tests/clinic/ui/playback-tempo-ui.test.js (8 tests) 19ms
 ✓ tests/clinic/ui/tooltip.test.js (10 tests) 8ms
 ✓ tests/clinic/ui/par-review-marker-editor.test.js (9 tests) 29ms
 ✓ tests/clinic/ui/admin-pool-lead.test.js (10 tests) 16ms
 ✓ tests/clinic/ui/pedal-webhid.test.js (3 tests) 9ms
 ✓ tests/clinic/ui/context-bind-ui.test.js (24 tests) 15ms
 ✓ tests/clinic/ui/par-open-lease.test.js (6 tests) 25ms
 ✓ tests/clinic/ui/compose-recordings.test.js (6 tests) 14ms
stdout | tests/clinic/ui/worklist-load-states.test.js
You are running a development build of Vue.
Make sure to use the production build (*.prod.js) when deploying for production.
 ✓ tests/clinic/ui/par-open-dispatch.test.js (9 tests) 27ms
 ✓ tests/clinic/ui/audit-live-capture.test.js (9 tests) 429ms
 ✓ tests/clinic/ui/wfb-finish-options.test.js (7 tests) 12ms
 ✓ tests/clinic/ui/vocabulary-family-v8.test.js (4 tests) 13ms
 ✓ tests/clinic/ui/par-own-enrollment.test.js (4 tests) 18ms
 ✓ tests/clinic/ui/wfb-acceptance-scopes.test.js (6 tests) 8ms
 ✓ tests/clinic/ui/par-metadata-fields.test.js (4 tests) 7ms
 ✓ tests/clinic/ui/workflow-contract-v130.test.js (12 tests) 12ms
 ✓ tests/clinic/ui/handmic-webhid.test.js (18 tests) 460ms
 ✓ tests/clinic/ui/v8-schreibplatz.test.js (12 tests) 9ms
 ✓ tests/clinic/ui/compose-ops-v8.test.js (14 tests) 11ms
 ✓ tests/clinic/ui/compose-resources-presentation.test.js (6 tests) 21ms
 ✓ tests/clinic/ui/assign-ui.test.js (11 tests) 19ms
 ✓ tests/clinic/ui/correction-recognition-marks.test.js (6 tests) 20ms
 ✓ tests/clinic/ui/v8-verwaltung-content.test.js (11 tests) 10ms
 ✓ tests/clinic/ui/caution-words.test.js (5 tests) 7ms
 ✓ tests/clinic/ui/par-training-capability.test.js (3 tests) 7ms
 ✓ tests/clinic/ui/ui-api-client-codes.test.js (17 tests) 12ms
 ✓ tests/clinic/ui/workflow-actions-v8-130.test.js (4 tests) 11ms
 ✓ tests/clinic/ui/compose-scoped-views.test.js (9 tests) 12ms
 ✓ tests/clinic/ui/arbeitsseiten-v8.test.js (22 tests) 17ms
 ✓ tests/clinic/ui/worklist-load-states.test.js (1 test) 219ms
 ✓ tests/clinic/ui/history-labels.test.js (3 tests) 5ms
 ✓ tests/clinic/ui/dictation-choices.test.js (3 tests) 8ms
 ✓ tests/clinic/ui/recorder-only.test.js (10 tests) 117ms
 ✓ tests/clinic/ui/compose-recording.test.js (115 tests) 554ms
 ✓ tests/clinic/ui/asr-consent-v8.test.js (4 tests) 8ms
 ✓ tests/clinic/ui/list-safe-headings.test.js (4 tests) 7ms
 ✓ tests/clinic/ui/correction-player-position.test.js (5 tests) 5ms
 ✓ tests/clinic/ui/compose-command-catalog.test.js (1 test) 4ms
 ✓ tests/clinic/ui/par-worklist-search.test.js (4 tests) 12ms
 ✓ tests/clinic/ui/list-references.test.js (4 tests) 14ms
 ✓ tests/clinic/ui/correction-constituents-v8.test.js (2 tests) 8ms
 ✓ tests/clinic/ui/clinic-recording-formats.test.js (1 test) 3ms
 ✓ tests/clinic/ui/par-worklist-refresh.test.js (3 tests) 28ms
 ✓ tests/clinic/ui/no-auto-open-last-recording.test.js (3 tests) 22ms
 ✓ tests/clinic/ui/par-source-boundary.test.js (8 tests) 15ms
 ✓ tests/clinic/ui/discovery.test.js (2 tests) 3ms
 ✓ tests/clinic/ui/v8-peaks-wiring.test.js (4 tests) 15ms
 ✓ tests/clinic/ui/processing-state.test.js (6 tests) 7ms
 ✓ tests/clinic/ui/par-asr-skip.test.js (4 tests) 23ms
 ✓ tests/clinic/ui/neu-one-button.test.js (3 tests) 24ms
 ✓ tests/clinic/ui/par-recognition-choice.test.js (2 tests) 18ms
 ✓ tests/clinic/ui/v8-small-fixes.test.js (3 tests) 11ms
 ✓ tests/clinic/ui/recordings-text-pruefen.test.js (1 test) 5ms
 ✓ tests/clinic/ui/session-transport-ui.test.js (8 tests) 20ms
 Test Files  145 passed (145)
      Tests  2021 passed (2021)
   Start at  14:15:07
   Duration  3.77s (transform 25.02s, setup 0ms, collect 92.76s, tests 5.72s, environment 33ms, prepare 13.65s)
~~~

`rtk venv/bin/python -m pytest tests/clinic/browser/test_recording_worklist_link.py tests/clinic/browser/test_wfb_finish_dialog.py tests/clinic/browser/test_recordings_pending.py tests/clinic/test_wp_v8_152_small_hardening.py tests/clinic/browser/test_recordings_processing.py tests/clinic/test_wp_v8_150b_visual.py tests/clinic/test_wp_v8_130_release_browser.py -q -p no:cacheprovider -n 4 --dist loadfile --timeout=180`, Exit `0`.

~~~text
bringing up nodes...
bringing up nodes...

.................ssssssssssssssssssssssss.............                   [100%]ℹ️  Inquire Mode: Disabled (set ENABLE_INQUIRE_MODE=true to enable)
ℹ️  Auto-deletion: Disabled (set ENABLE_AUTO_DELETION=true to enable)
ℹ️  User deletion: Enabled (all users can delete their recordings)
ℹ️  Video retention: Disabled (video uploads extract audio only)
2026-11-29 14:15:08,653 - src.utils.proxy - WARNING - X-Forwarded-For/-Proto/-Host are trusted from any client (TRUSTED_PROXY_HOPS=1, TRUSTED_PROXIES unset). Behind a reverse proxy, set TRUSTED_PROXIES to its address or network; with no proxy in front of Speakr, set TRUSTED_PROXY_HOPS=0.
2026-11-29 14:15:08,654 - src.app - INFO - Session cookies are NOT marked Secure. Set SESSION_COOKIE_SECURE=true for production HTTPS deployments.
2026-11-29 14:15:08,679 - src.services.llm - INFO - LLM client configured: read_timeout=600s, connect_timeout=30.0s, write_timeout=30.0s, max_retries=2
2026-11-29 14:15:09,126 - src.services.job_queue - INFO - FairJobQueue initialized: 0 transcription workers, 0 summary workers
2026-11-29 14:15:09,432 - src.app - INFO - SQLite WAL mode enabled for better concurrency
2026-11-29 14:15:09,432 - src.app - INFO - Removed world read access from /tmp/speakr_pytest_zhmqpxcj/test.db
2026-11-29 14:15:09,828 - src.app - INFO - Applied one-shot migration '0002_backfill_recording_updated_at'
2026-11-29 14:15:09,855 - src.app - INFO - Updated order values for 0 existing tag associations
2026-11-29 14:15:09,856 - src.app - INFO - meeting_date already in DATETIME format, skipping migration
2026-11-29 14:15:09,860 - src.app - INFO - Created unique index ix_user_sso_subject on user.sso_subject
2026-11-29 14:15:09,862 - src.app - INFO - Created index ix_recording_user_file_hash on recording (user_id, file_hash)
2026-11-29 14:15:09,870 - src.app - INFO - Applied one-shot migration 'v8_146_notice_handoff'
2026-11-29 14:15:09,872 - src.app - INFO - Initialized default transcript_length_limit setting
2026-11-29 14:15:09,873 - src.app - INFO - Initialized default default_storage_quota_mb setting
2026-11-29 14:15:09,874 - src.app - INFO - Initialized default max_file_size_mb setting
2026-11-29 14:15:09,875 - src.app - INFO - Initialized default login_max_failed_attempts setting
2026-11-29 14:15:09,876 - src.app - INFO - Initialized default login_lockout_minutes setting
2026-11-29 14:15:09,877 - src.app - INFO - Initialized default max_audio_only_video_size_mb setting
2026-11-29 14:15:09,878 - src.app - INFO - Initialized default asr_timeout_seconds setting
2026-11-29 14:15:09,879 - src.app - INFO - Initialized admin_default_summary_prompt setting
2026-11-29 14:15:09,880 - src.app - INFO - Initialized admin_default_title_prompt setting
2026-11-29 14:15:09,881 - src.app - INFO - Initialized admin_default_contextual_speaker_prompt setting
2026-11-29 14:15:09,882 - src.app - INFO - Initialized recording_disclaimer setting
2026-11-29 14:15:09,883 - src.app - INFO - Initialized upload_disclaimer setting
2026-11-29 14:15:09,884 - src.app - INFO - Initialized custom_banner setting
2026-11-29 14:15:09,885 - src.app - INFO - Initialized disable_auto_summarization setting
2026-11-29 14:15:09,885 - src.app - INFO - Initialized disable_auto_translation setting
2026-11-29 14:15:09,886 - src.app - INFO - Initialized admin_default_hotwords setting
2026-11-29 14:15:09,887 - src.app - INFO - Initialized admin_default_initial_prompt setting
2026-11-29 14:15:09,888 - src.app - INFO - Initialized enable_folders setting
2026-11-29 14:15:09,889 - src.app - INFO - Initialized default_timezone setting
2026-11-29 14:15:09,890 - src.app - INFO - Initialized permission_create_groups setting
2026-11-29 14:15:09,891 - src.app - INFO - Initialized audit_log_notice_dismissed setting
2026-11-29 14:15:09,892 - src.app - INFO - Initialized users_can_delete setting
2026-11-29 14:15:09,893 - src.app - INFO - Initialized enable_auto_deletion setting
2026-11-29 14:15:09,894 - src.app - INFO - Initialized global_retention_days setting
2026-11-29 14:15:09,895 - src.app - INFO - Initialized deletion_mode setting
2026-11-29 14:15:09,896 - src.app - INFO - Initialized recording_tombstone_days setting
2026-11-29 14:15:09,897 - src.app - INFO - Initialized webhook_delivery_retention_days setting
2026-11-29 14:15:09,897 - src.app - INFO - Initialized webhook_omit_titles setting
2026-11-29 14:15:09,898 - src.app - INFO - Initialized auto_export_delete_with_recording setting
2026-11-29 14:15:09,899 - src.app - INFO - Initialized video_retention setting
2026-11-29 14:15:09,900 - src.app - INFO - Initialized video_passthrough_asr setting
2026-11-29 14:15:09,901 - src.app - INFO - Initialized asr_async_jobs setting
2026-11-29 14:15:09,901 - src.app - INFO - Initialized help_center_url setting
2026-11-29 14:15:09,902 - src.app - INFO - Initialized help_center_label setting
2026-11-29 14:15:09,903 - src.app - INFO - Initialized default_ui_theme setting
2026-11-29 14:15:09,904 - src.app - INFO - Initialized default_color_scheme setting
2026-11-29 14:15:09,905 - src.app - INFO - Initialized default_audio_player_position setting
2026-11-29 14:15:09,906 - src.app - INFO - Initialized max_concurrent_uploads setting
2026-11-29 14:15:09,906 - src.app - INFO - Initialized session_idle_timeout_minutes setting
2026-11-29 14:15:09,907 - src.app - INFO - Initialized api_query_tokens_enabled setting
2026-11-29 14:15:09,908 - src.app - INFO - Initialized sso_api_tokens_enabled setting
2026-11-29 14:15:09,909 - src.app - INFO - Initialized sso_api_allowed_clients setting
2026-11-29 14:15:09,910 - src.app - INFO - Initialized sso_api_exchange_clients setting
2026-11-29 14:15:09,910 - src.app - INFO - Initialized sso_api_scopes setting
2026-11-29 14:15:09,911 - src.app - INFO - Initialized sso_api_client_scopes setting
2026-11-29 14:15:09,912 - src.app - INFO - Initialized sso_api_client_names setting
2026-11-29 14:15:09,913 - src.app - INFO - Initialized audit_log_enabled setting
2026-11-29 14:15:09,914 - src.app - INFO - Initialized audit_log_retention_days setting
2026-11-29 14:15:09,915 - src.app - INFO - Initialized audit_log_store_ip setting
2026-11-29 14:15:09,915 - src.app - INFO - Initialized audit_log_record_views setting
2026-11-29 14:15:09,929 - src.app - INFO - Applied one-shot migration '0001_normalize_transcription_language'
2026-11-29 14:15:09,933 - src.app - INFO - Linked transcript speakers to saved speakers in 0 recording(s)
2026-11-29 14:15:09,934 - src.app - INFO - Applied one-shot migration '0003_link_transcript_speakers'
2026-11-29 14:15:09,934 - src.app - INFO - Applied one-shot migration '0004_remove_orphaned_speaker_rows'
2026-11-29 14:15:09,935 - src.app - INFO - Applied one-shot migration '0005_clear_stale_session_links'
2026-11-29 14:15:09,935 - src.app - INFO - Applied one-shot migration '0006_folder_group_name_index'
2026-11-29 14:15:09,942 - src.app - INFO - Applied one-shot migration '0008_remove_generic_speaker_labels'
2026-11-29 14:15:09,943 - src.app - INFO - Applied one-shot migration '0010_clear_ended_session_text'
2026-11-29 14:15:09,950 - src.app - INFO - LLM client initialized:  /
2026-11-29 14:15:09,950 - src.app - INFO - === Speakr v0.11.1 Starting Up ===
2026-11-29 14:15:09,957 - src.services.transcription.registry - INFO - Initialized transcription connector: openai_whisper
2026-11-29 14:15:09,957 - src.services.transcription.registry - INFO - Capabilities: ['LANGUAGE_DETECTION', 'CHUNKING', 'INITIAL_PROMPT', 'TIMESTAMPS', 'HOTWORDS']
2026-11-29 14:15:09,957 - src.app - INFO - Transcription connector initialized: openai_whisper
2026-11-29 14:15:09,957 - src.app - INFO - Connector capabilities: ['LANGUAGE_DETECTION', 'CHUNKING', 'INITIAL_PROMPT', 'TIMESTAMPS', 'HOTWORDS']
2026-11-29 14:15:09,957 - src.app - INFO - Speaker diarization: NOT AVAILABLE (connector does not support it)
2026-11-29 14:15:10,033 - src.app - INFO - Set MAX_CONTENT_LENGTH to 1000MB (max_file_size_mb=250, max_audio_only_video_size_mb=1000)
2026-11-29 14:15:10,034 - src.app - INFO - Singleton 'speakr.job_queue_owner': this process holds it
2026-11-29 14:15:10,040 - src.services.job_queue - INFO - Started 0 transcription workers, 0 summary workers, 0 index workers and 0 convert workers
2026-11-29 14:15:10,046 - src.app - INFO - Job queues started: transcription (0 workers, 0 queued), summary (0 workers, 0 queued), index (0 workers, 0 queued), convert (0 workers, 0 queued)
2026-11-29 14:15:10,047 - src.app - INFO - Singleton 'speakr.auto_deletion_owner': this process holds it
2026-11-29 14:15:10,047 - src.app - INFO - Archival scheduler started - will run daily at 2:00 AM
2026-11-29 14:15:10,047 - src.app - INFO - Archival scheduler initialized - running daily at 2:00 AM
2026-11-29 14:15:10,047 - src.app - INFO - Next archival scheduled for: 2026-11-30 02:00:00 (in 11.7 hours)
2026-11-29 14:15:10,047 - src.app - INFO - Singleton 'speakr.session_cleanup_owner': this process holds it
2026-11-29 14:15:10,048 - src.app - INFO - Recording-session cleanup scheduler started (interval=3600s)
2026-11-29 14:15:10,048 - src.app - INFO - ✅ Recording-session cleanup scheduler initialized
2026-11-29 14:15:10,048 - src.app - INFO - Singleton 'speakr.webhook_dispatcher_owner': this process holds it
2026-11-29 14:15:10,052 - src.app - INFO - Webhook dispatcher started (interval=86400s)
2026-11-29 14:15:10,052 - src.app - INFO - ✅ Webhook dispatcher thread initialized
2026-11-29 14:15:10,052 - src.app - INFO - Singleton 'speakr.voice_embedding_check_owner': this process holds it
2026-11-29 14:15:10,052 - src.app - INFO - Voice embedding check disabled (DISABLE_VOICE_EMBEDDING_CHECK=true)
2026-11-29 14:15:10,053 - src.app - INFO - ℹ️  Auto-export: Disabled (set ENABLE_AUTO_EXPORT=true to enable)

30 passed, 24 skipped in 69.71s (0:01:09)
~~~

Die eingebettete Pytest-Ausgabe kürzt ein Leerzeichen am Zeilenende. [Originalprotokoll](/tmp/gr-ls-pytest-final.log)

Die 24 unveränderten, per `P107_VISUAL=1` aktivierbaren Screenshot-Fälle wurden übersprungen. Die übrigen Projekt-Gates, das Persona-Panel, OCR und Staging lagen ausserhalb dieses Work Packages.

WP-REPORT: DONE — Alle beauftragten Prüfungen bestanden.
