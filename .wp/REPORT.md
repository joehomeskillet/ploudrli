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

---

# AD-S1 — Konten und Pools

Worktree `/nvmetank1/projects/speakr/.claude/worktrees/ad-s1`  
Branch `clinic/ad-s1-admin-cleanup`  
Ausgangsbasis `fork/dev` bei `51f7aa3a5099f2a57ea8a83316c31885279509db`

Die Ansichten für Konten, Schreibkräfte-Pools, Diktierende und Verzeichnis folgen der flacheren Ploudrli-Referenz. Die Kontolimits, Nutzungswerte, Poolgültigkeit und erweiterte Poolpflege sind über «Weitere Einstellungen» erreichbar. Die Kennzahlen bleiben als Text sichtbar. Mitgliedschaften verwenden den Benutzernamen aus bereits geladenen Konten, mit der Kontonummer als Rückfall, falls kein Name verfügbar ist. Formulare, Aktionshandler, Berechtigungsprüfungen, API-Aufrufe und Theme-Tokens bleiben erhalten. Die übergeordnete Brotkrumennavigation und der Verzeichnis-Ersatzdialog liegen in `templates/admin.html` ausserhalb des Briefs.

## Texte vorher und nachher

### Benutzer und Rollen

| Vorher | Nachher |
| --- | --- |
| Lokale Benutzerkonten, Poolbezüge und Fachrechte getrennt verwalten. | Entfallen. |
| Lokale Konten | Visuell entfallen. Die Region heisst für Screenreader «Konten». |
| Poolbezüge, Fachrechte und Statistikzugriff nochmals als Abschnittsüberschrift | Tabname benennt die Region. |
| Mitgliedschaften werden unter «Pools verwalten» geändert. | Entfallen. |
| Der Zugriff auf ein konkretes Diktat bleibt zusätzlich an Benutzer, Pools und Objektberechtigungen gebunden. Eine Identitätsrolle gibt keinen Diktatzugriff. | Administrationsrollen geben keinen Zugriff auf Diktate. |
| Kein Zugriff. Die Benutzerverwaltung ist für dieses Konto nicht freigegeben. | Dieses Konto hat keinen Zugriff auf die Benutzerverwaltung. |
| Kein Zugriff. Bitte anmelden. | Bitte melden Sie sich an. |
| Keine Benutzer vorhanden. Mit «Konto anlegen» kann ein lokaler Benutzer angelegt werden. | Keine Benutzer vorhanden. Die Kontenliste zeigt ihren eigenen Leerzustand einmal. |
| Benutzer werden geladen. | Konten werden geladen … |
| Bitte einen Benutzer wählen. | Wählen Sie einen Benutzer. |
| Konten der Autoren und Schreibkräfte | Konten |
| Anmeldekonten anlegen, bearbeiten, sperren und Einmalcodes ausstellen. Diktate und Pools werden hier nicht vergeben. | Entfallen. |
| Identitätsrollen geben keinen Zugriff auf Diktate. Fachrechte werden separat erteilt. | Administrationsrollen geben keinen Zugriff auf Diktate. |
| Anmeldename oder E-Mail | Benutzername oder E-Mail |
| Einmalcode (wird nur jetzt angezeigt) | Dieser Einmalcode wird nur einmal angezeigt. |
| Entra ist vorbereitet, aber noch nicht aktiviert. | Die Anmeldung mit Entra ist noch nicht verfügbar. |
| Administratorkonten werden nur über die Serverkonsole wiederhergestellt. Ein Einmalcode kann hier nicht ausgestellt werden. | Wenden Sie sich für die Wiederherstellung eines Administratorkontos an die IT. |
| Das Konto wurde inzwischen geändert oder die Änderung ist nicht möglich. Der aktuelle Stand wurde geladen. Ihre Eingaben wurden verworfen. | Der aktuelle Kontostand wurde geladen. Geben Sie Ihre Änderungen erneut ein. |
| Konto „‹Benutzername›“ wirklich deaktivieren? Die Anmeldung wird gesperrt. Diktate und Auditgeschichte bleiben erhalten. | Nach der Deaktivierung kann sich «‹Benutzername›» nicht mehr anmelden. |
| Speichern und schließen | Speichern und schliessen |
| Speicherlimit, Monatslimits und Nutzung offen | Weitere Einstellungen |

### Schreibkräfte-Pools

| Vorher | Nachher |
| --- | --- |
| Zuständige Gruppen und ihre Mitglieder verwalten. Die Zuweisung eines Diktats bezieht sich auf einen Schreibkräfte-Pool. | Entfallen. |
| Gruppe hinzufügen | Schreibkräfte-Pool anlegen |
| Pools und Mitglieder | Visuell entfallen. Der Listenbereich heisst «Schreibkräfte-Pools». |
| Verantwortliche Gruppe unter jedem Poolnamen | Entfallen. |
| Details: ‹Poolname› | ‹Poolname› |
| Aktiv, aktuell ausserhalb der Gültigkeit | Aktiv, derzeit nicht zuweisbar |
| Keine Mitglieder. Der Pool ist nicht besetzt. Neue Diktate an diesen Pool können nicht bearbeitet werden. | Der Pool ist nicht besetzt und kann keine Diktate bearbeiten. |
| Die Kontensuche ist nicht verfügbar. Mitglieder können jetzt nicht hinzugefügt werden. | Die Kontensuche ist nicht verfügbar. |
| Rolleninformation nicht verfügbar. | Rolle nicht verfügbar |
| Keine Einträge für diese Auswahl. Filter zurücksetzen oder Suche anpassen. | Keine passenden Pools. |
| Neue Zuweisungen an diesen Pool werden abgelehnt. Vorhandene Diktate und der Verlauf bleiben erhalten, offene Diktate werden nicht automatisch umverteilt. Diktiert von bleibt unverändert. | Der Pool erhält keine neuen Diktate. Offene Diktate werden nicht automatisch umverteilt. Diktiert von bleibt unverändert. |
| Gültigkeit und Verwendung offen | Weitere Einstellungen |
| Gruppenzuständigkeit, Nehmen neue Diktate an, Mitglieder in Pools, Nicht besetzt | Zusatzzeilen entfallen. Vier Kennzahlen bleiben sichtbar. |
| Zugriff und Bearbeitung mit den drei nummerierten Schritten «Diktat dem Pool zuweisen», «Schreibkraft übernimmt» und «Zurückgeben oder umverteilen» | Erklärungskarte entfällt. |
| Abgrenzung zu Autorenpools mit Erläuterung zur Serverprüfung und Arbeitsübernahme | Erklärungskarte entfällt. Der Link «Diktierende und Autorenpools» bleibt erreichbar. |

### Diktierende und Poolpflege

| Vorher | Nachher |
| --- | --- |
| Diktierende Personen eindeutig ausweisen und ihre Autorenressourcen organisieren. | Entfallen. |
| Zusätzliche Überschriften «Autorenpool anlegen» und «Diktierende» | Die Namen bleiben für Screenreader erhalten. |
| Der Name muss eindeutig sein. Die Mitglieder werden danach in der Karte des Pools zugeordnet. Ein Benutzer kann in mehreren Pools stehen. | Entfallen. Namenskonflikte erscheinen bei der Eingabe. |
| Keine Berechtigung. Autorenverzeichnisse sind nur im zulässigen Bereich sichtbar. | Dieses Konto hat keinen Zugriff auf die Diktierenden. |
| Keine Diktierenden vorhanden. Eine Person wird Diktierende, indem sie einem Autorenpool zugeordnet wird. | Keine Diktierenden. Ordnen Sie ein Konto einem Autorenpool zu. |
| Name, Benutzer-ID oder Pool … | Name, Kontonummer oder Pool |
| Benutzer-ID in jeder Zeile | Entfallen. Die Suche per Kontonummer bleibt verfügbar. |
| Mehrere Autorenpools. Die Ressourcen und Sichtregeln aller dieser Pools gelten zusammen. | Mit der Regel zur Empfängervorgabe zusammengefasst. |
| Hinweise zu Mehrfachmitgliedschaften und Empfänger-Vorgaben | Bei mehreren Autorenpools gelten die Ressourcen und Sichtregeln aller Pools, für die Empfängervorgabe zählt der alphabetisch erste. |
| Autorenpools und Schreibkräfte-Pools | Weitere Einstellungen |
| Autorenpools teilen Ressourcen und Sichtregeln. Schreibkräfte-Pools sind Zuständigkeitsgruppen. Beide Listen sind getrennt. | Entfallen. |
| Diktierende sind bestehende Benutzer. Es gibt keine eigene Personenverwaltung. | Entfallen. |
| Keine Einträge für diese Auswahl. Filter zurücksetzen oder Suche anpassen. | Keine passenden Diktierenden. |
| Diktierende Personen / Mit Autorenpool | Diktierende |
| Autorenpools / Mit Mitgliedern | Autorenpools mit Mitgliedern |
| Zusatzzeilen «Kein Pool zugewiesen» und «Nicht anmeldefähig» bei Kennzahlen | Entfallen. |
| Konflikt (Server): Dieser Name ist bereits vergeben. Bitte einen anderen Namen wählen. | Dieser Name ist bereits vergeben. |
| Der Stand ist veraltet. Die Ansicht wurde neu geladen. Bitte die Änderung wiederholen. | Die Ansicht wurde aktualisiert. Wiederholen Sie die Änderung. |
| Autoren- und Schreibpools mit ihren Mitgliedern. Änderungen gelten sofort und werden mit dem Stand abgeglichen. | Entfallen. |
| Stand: ‹technische Revision› | Entfallen. |
| ID ‹Nummer› | ‹Benutzername› oder «Kontonummer ‹Nummer›». |
| Benutzer-ID des neuen Mitglieds | Kontonummer des neuen Mitglieds |
| Schreibpools in der Poolpflege | Schreibkräfte-Pools |
| Der Stand ist veraltet. Bitte den aktuellen Stand laden und die Änderung wiederholen. | Laden Sie die Pools neu und wiederholen Sie die Änderung. |

### Verzeichnis

| Vorher | Nachher |
| --- | --- |
| Prüfen Sie die Unterschiede zwischen dem Verzeichnis und den Appkonten. Erst Ihre Bestätigung übernimmt die Auswahl. | Entfallen. |
| WG-ADM-009 offen. Lokale Windows-Konten dieses Arbeitsplatzes sind im Browser nicht verfügbar. IWA, LDAP und Entra sind nicht verifiziert. | Lokale Windows-Konten sind im Browser nicht verfügbar. |
| Wählen Sie nur Gruppen, deren Mitglieder dieses Verzeichnis verwaltet. Laden Sie danach die Vorschau. | Wählen Sie nur Gruppen, die dieses Verzeichnis verwaltet. |
| Mitgliedschaften in Arbeitsgruppen | Gruppenmitgliedschaften |
| Das Verzeichnis unterstützt hier keine Kontoanlage. | Für diese Person können Sie hier kein Konto anlegen. |
| Für ‹Person› wird ein Appkonto angelegt und mit dem Verzeichniseintrag verbunden. Das Konto wartet danach auf die Freischaltung. | Für ‹Person› wird ein Konto angelegt, das Sie danach freischalten müssen. |
| Technische Kennungen in der Anzeige, falls die Bezeichnung fehlt | Konto ohne Namen oder ‹Gruppenart› ohne Namen. |
| Zählerbadges bei den Abschnittstiteln | Entfallen. |

## Aktualisierte Texterwartungen

- `tests/clinic/ui/compose-authors.test.js`, `explains multiple memberships as allowed, not as a one-pool rule` prüft die gemeinsame Ressourcen- und Sichtregel am neuen Hinweis.
- `tests/clinic/ui/directory-ui.test.js`, Komponenten-Vertrag prüft den neuen Hinweis zu lokalen Windows-Konten.
- `tests/clinic/browser/test_adm_directory_confirmation.py`, `_open` wartet auf den neuen Hinweis zu lokalen Windows-Konten.
- `tests/clinic/browser/test_adm_author_pool_create.py`, Fehlermeldung beim doppelten Namen prüft «Dieser Name ist bereits vergeben.».
- `tests/clinic/browser/test_adm_account_note.py`, Speichern verwendet «Speichern und schliessen».
- `tests/clinic/test_wp_v8_99_admin_shell.py`, Speichern verwendet «Speichern und schliessen».
- `tests/clinic/test_wp_v8_verwaltung_shell.py`, Sichtbarkeitsprüfung erwartet «Speichern und schliessen».
- `tests/clinic/test_wp_v8_admin_unify.py`, der Test zur Mitgliedschaftspflege öffnet «Weitere Einstellungen».

## Prüfungen

Der Brief begrenzt die Prüfungen auf sechs Syntaxprüfungen und `npm test`. CSS-Build, Python- und Browser-Tests, Browserprüfung im Dunkelmodus, Paketvalidator, Typprüfung, Persona-Panel und OCR wurden nicht ausgeführt. Die ältere Layoutprüfung `test_pools_authors_users_use_the_prototype_page_structure` erwartet noch die entfernte Unterzeile `.pagehead .subline`. Der Brief erlaubt dort nur Änderungen an Texterwartungen.

### JavaScript-Syntax

Die folgenden Befehle endeten jeweils mit Exit 0 und leerer Ausgabe.

~~~text
rtk node --check static/js/clinic/compose-users.js
rtk node --check static/js/clinic/accounts-ui.js
rtk node --check static/js/clinic/pools-ui.js
rtk node --check static/js/clinic/compose-admin-pools.js
rtk node --check static/js/clinic/compose-authors.js
rtk node --check static/js/clinic/directory-ui.js
~~~

### npm test

Beide Läufe endeten mit Exit 1. Die sechs betroffenen Suiten bestanden im Wiederholungslauf mit 102 Tests. Zwei fremde Suiten konnten die lokale Vue-Datei nicht laden. Fünf weitere Tests ausserhalb dieses Arbeitspakets scheiterten. Der erste Tool-Aufruf kürzte die umfangreichen Template-Diffs in seiner Ausgabe. Die folgenden Zeilen des ersten Laufs sind wortgetreu.

~~~text
 Test Files  6 failed | 207 passed (213)
      Tests  4 failed | 3064 passed (3068)
 FAIL  tests/clinic/ui/session-transport-ui.test.js [ tests/clinic/ui/session-transport-ui.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/vendor/js/vue.global.js'
 FAIL  tests/clinic/ui/worklist-load-states.test.js [ tests/clinic/ui/worklist-load-states.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/vendor/js/vue.global.js'
 FAIL  tests/clinic/ui/p04-submit-draft.test.js > P04 draft submission > stops locally, saves a draft, then submits the confirmed dictation once
AssertionError: expected '\n<CorrectionView v-if="editingDraft"…' to contain 'v-if="m.canSubmit && !m.sendPreview" …'
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
AssertionError: expected 1 to be null
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
AssertionError: expected [ [ { title: 'Test', …(1) } ], …(1) ] to deeply equal [ [ { title: 'Test', …(1) } ], …(1) ]
~~~

<details>
<summary>Vollständige Ausgabe des Wiederholungslaufs</summary>

~~~~~~~~text
> vitest run
 RUN  v2.1.9 /nvmetank1/projects/speakr/.claude/worktrees/ad-s1
 ✓ static/js/sw.test.js (34 tests) 97ms
 ✓ static/js/modules/utils/keyboard-shortcuts.test.js (40 tests) 80ms
 ✓ tests/clinic/ui/correction-toolbar-ui.test.js (27 tests) 26ms
 ✓ static/js/modules/utils/toast.test.js (23 tests) 34ms
 ✓ tests/clinic/ui/preferences-panel.test.js (13 tests) 29ms
 ✓ tests/clinic/ui/vocabulary-review-ui.test.js (19 tests) 36ms
 ✓ tests/clinic/ui/alignment-binding.test.js (49 tests) 85ms
 ✓ static/js/service-worker-client.test.js (23 tests) 544ms
 ✓ tests/clinic/ui/ui-api-client.test.js (22 tests) 39ms
 ✓ tests/clinic/ui/worklist-ui.test.js (22 tests) 31ms
 ✓ tests/clinic/ui/vocabulary-ui.test.js (30 tests) 43ms
 ✓ tests/clinic/ui/columns-ui.test.js (17 tests) 64ms
 ✓ tests/clinic/ui/recordings-ui.test.js (53 tests) 83ms
 ✓ tests/clinic/ui/v8-word-highlight.test.js (19 tests) 194ms
 ✓ tests/clinic/ui/v8-alignment-ui.test.js (18 tests) 128ms
 ✓ static/js/modules/db/sliced-file-upload.test.js (35 tests) 93ms
 ✓ tests/clinic/ui/templates-ui.test.js (26 tests) 874ms
 ✓ static/js/i18n.test.js (28 tests) 648ms
 ✓ static/js/modules/asr-editor/helpers.test.js (28 tests) 338ms
 ✓ static/js/modules/utils/queue-view.test.js (24 tests) 17ms
 ✓ tests/clinic/ui/correction-waveform-controls.test.js (7 tests) 45ms
 ✓ tests/clinic/ui/voice-commands-ui.test.js (11 tests) 15ms
 ✓ tests/clinic/ui/recordings-v8-look.test.js (15 tests) 33ms
 ✓ tests/clinic/ui/lease-ui.test.js (17 tests) 171ms
 ✓ tests/clinic/ui/compose-vocabulary.test.js (18 tests) 29ms
 ✓ tests/clinic/ui/compose-admin-pools.test.js (31 tests) 42ms
 ✓ tests/clinic/ui/compose-activity.test.js (53 tests) 60ms
 ✓ tests/clinic/ui/compose-output.test.js (46 tests) 98ms
 ✓ static/js/modules/composables/chat-threads.test.js (16 tests) 93ms
 ✓ tests/clinic/ui/compose-offline.test.js (28 tests) 357ms
 ✓ tests/clinic/ui/compose-asr-profiles.test.js (19 tests) 67ms
stdout | static/js/modules/asr-editor/timeline-geometry.test.js > a 10-hour recording (20,000 segments) > builds the lanes and answers lookups well inside a frame
[asr timeline] 20,000 segments: lanes built in 219.2 ms, a hit test with a snap search and a lane lookup 4.6 µs
 ❯ static/js/modules/asr-editor/timeline-geometry.test.js (42 tests | 1 failed) 503ms
   × a 10-hour recording (20,000 segments) > builds the lanes and answers lookups well inside a frame 445ms
     → expected 219.22632801532745 to be less than 100
 ✓ tests/clinic/ui/compose-import.test.js (38 tests) 69ms
 ✓ static/js/modules/composables/asr-editor.test.js (25 tests) 78ms
 ✓ tests/clinic/ui/clipboard-ui.test.js (19 tests) 34ms
 ✓ tests/clinic/ui/worklist-refresh-ui.test.js (15 tests) 68ms
 ✓ static/js/modules/db/recording-persistence.test.js (34 tests) 4866ms
   ✓ recording-persistence > initDB > opens the database and resolves a handle 707ms
   ✓ recording-persistence > startRecordingSession > stores a session with sensible defaults 1303ms
   ✓ recording-persistence > saveChunk > warns and does nothing when there is no active session 337ms
   ✓ recording-persistence > checkForRecoverableRecording > returns null on store error 833ms
 ✓ tests/clinic/ui/correction-editor-ui.test.js (15 tests) 76ms
stdout | static/js/modules/db/failed-uploads.test.js > IndexedDB transaction lifetime > storeFailedUpload persists a record when the file must be read to an ArrayBuffer
[FailedUploadsDB] Database opened successfully
[FailedUploadsDB] Upload stored for retry: recording.webm
stdout | static/js/modules/db/failed-uploads.test.js > IndexedDB transaction lifetime > updateRetryCount reads and writes in one transaction without a finished transaction
[FailedUploadsDB] Database opened successfully
[FailedUploadsDB] Upload stored for retry: r.webm
[FailedUploadsDB] Updated retry count for upload 1: 2
stdout | static/js/modules/db/failed-uploads.test.js > IndexedDB transaction lifetime > updateRetryCount resolves without writing when the id is absent
[FailedUploadsDB] Database opened successfully
stdout | static/js/modules/db/failed-uploads.test.js > storeFailedUpload structured-clone safety (Proxy metadata) > persists even when tags/asrOptions are reactive proxies
[FailedUploadsDB] Database opened successfully
[FailedUploadsDB] Upload stored for retry: r.webm
 ✓ static/js/modules/db/failed-uploads.test.js (9 tests) 136ms
 ✓ tests/clinic/ui/grants-ui.test.js (14 tests) 35ms
 ✓ tests/clinic/ui/compose-authors.test.js (17 tests) 34ms
 ✓ tests/clinic/ui/worklist-filters-ui.test.js (12 tests) 20ms
 ✓ tests/clinic/ui/compose-settings.test.js (12 tests) 25ms
 ✓ tests/clinic/ui/regex-ui.test.js (14 tests) 26ms
 ✓ tests/clinic/ui/audio-edit-ui.test.js (12 tests) 48ms
 ✓ tests/clinic/ui/live-session-ui.test.js (13 tests) 18ms
 ✓ tests/clinic/ui/clinic-recorder-adapter.test.js (15 tests) 45ms
 ✓ tests/clinic/ui/compose-live.test.js (37 tests) 58ms
 ✓ tests/clinic/ui/asr-profiles-ui.test.js (17 tests) 36ms
 ✓ tests/clinic/ui/correction-modes-ui.test.js (14 tests) 28ms
 ✓ tests/clinic/ui/compose-resources.test.js (12 tests) 19ms
 ✓ tests/clinic/ui/compose-archive.test.js (16 tests) 21ms
stdout | static/js/modules/asr-editor/model.test.js > a 10-hour recording (20,000 segments) > loads quickly
[asr model] load 20,000 segments: 192.3 ms
stdout | static/js/modules/asr-editor/model.test.js > a 10-hour recording (20,000 segments) > runs 1,000 mixed operations well inside a frame each
[asr model] 1,000 mixed operations on 20,000 segments: 1527.7 ms total, 1.528 ms average, 34.59 ms worst
stdout | static/js/modules/asr-editor/model.test.js > a 10-hour recording (20,000 segments) > renames a speaker and replaces text everywhere in one step each
[asr model] 20,000 segments: rename speaker 7.8 ms, replace all 25.8 ms, undo both 7.1 ms, serialize 22.2 ms (3.2 MB)
 ✓ static/js/modules/asr-editor/model.test.js (84 tests) 3058ms
   ✓ undo and redo > survives a long random sequence: sorted, problems current, undo exact 552ms
   ✓ a 10-hour recording (20,000 segments) > runs 1,000 mixed operations well inside a frame each 1905ms
 ✓ tests/clinic/ui/audio-markers-ui.test.js (9 tests) 50ms
 ✓ tests/clinic/ui/compose-worklist.test.js (31 tests) 113ms
 ✓ tests/clinic/ui/repeat-transcription.test.js (36 tests) 55ms
 ✓ tests/clinic/ui/compose-review.test.js (48 tests) 94ms
 ✓ tests/clinic/ui/correction-save-ui.test.js (11 tests) 48ms
 ✓ static/js/modules/utils/transcript-window.test.js (19 tests) 200ms
 ✓ tests/clinic/ui/compose-detail.test.js (28 tests) 36ms
 ✓ tests/clinic/ui/v8-worklist-prototype.test.js (19 tests) 37ms
 ✓ tests/clinic/ui/compose-users.test.js (18 tests) 821ms
 ✓ tests/clinic/ui/pedal-ui.test.js (22 tests) 76ms
 ✓ tests/clinic/ui/v8-save-contract.test.js (22 tests) 266ms
 ✓ tests/clinic/ui/compose-correction.test.js (54 tests) 256ms
 ✓ static/js/modules/utils/queue-data.test.js (31 tests) 79ms
 ❯ tests/clinic/ui/p04-submit-draft.test.js (17 tests | 1 failed) 180ms
   × P04 draft submission > stops locally, saves a draft, then submits the confirmed dictation once 30ms
     → expected '\n<CorrectionView v-if="editingDraft"…' to contain 'v-if="m.canSubmit && !m.sendPreview" …'
 ✓ tests/clinic/ui/handmic-webhid.test.js (18 tests) 478ms
 ✓ tests/clinic/ui/audit-live-capture.test.js (9 tests) 481ms
 ✓ tests/clinic/ui/compose-recording.test.js (97 tests) 490ms
 ✓ static/js/modules/utils/prompt-variables.test.js (32 tests) 312ms
 ✓ tests/clinic/ui/worklist-layout-ui.test.js (10 tests) 14ms
 ✓ tests/clinic/ui/correction-waveform-ui.test.js (11 tests) 27ms
 ✓ tests/clinic/ui/preferences-ui.test.js (10 tests) 17ms
 ✓ tests/clinic/ui/correction-alignment-ui.test.js (8 tests) 21ms
 ✓ tests/clinic/ui/correction-document-ui.test.js (7 tests) 26ms
 ✓ tests/clinic/ui/acceptance-policy-ui.test.js (13 tests) 19ms
 ✓ static/js/modules/asr-editor/timeline-peaks.test.js (13 tests) 97ms
 ✓ tests/clinic/ui/voice-consent-ui.test.js (8 tests) 77ms
 ✓ tests/clinic/ui/directory-ui.test.js (13 tests) 108ms
 ✓ static/js/modules/db/server-recording-sessions.test.js (14 tests) 147ms
 ✓ tests/clinic/ui/accounts-ui.test.js (15 tests) 89ms
 ✓ tests/clinic/ui/categories-ui.test.js (12 tests) 127ms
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
 ✓ tests/clinic/ui/clinic-recorder-clock.test.js (5 tests) 115ms
 ✓ tests/clinic/ui/offline-store-ui.test.js (13 tests) 257ms
 ✓ tests/clinic/ui/par-pedal-replay.test.js (8 tests) 14ms
 ✓ static/js/modules/utils/speaker-modal-model.test.js (24 tests) 40ms
 ✓ tests/clinic/ui/offline-crypto-ui.test.js (12 tests) 461ms
 ✓ tests/clinic/ui/key-bindings-ui.test.js (6 tests) 203ms
 ✓ static/js/modules/utils/shortcut-help.test.js (16 tests) 200ms
 ✓ static/js/app-dialog.test.js (17 tests) 268ms
 ✓ tests/clinic/ui/workflow-actions-ui.test.js (10 tests) 338ms
 ✓ tests/clinic/ui/record-level-ui.test.js (6 tests) 140ms
 ✓ tests/clinic/ui/playback-gain-ui.test.js (9 tests) 708ms
   ✓ playback gain ui > raises a quiet fixture in auto mode, measurably, without touching the source buffer 437ms
 ❯ tests/clinic/ui/recorder-phases-ui.test.js (10 tests | 1 failed) 603ms
   × recorder phases > uploads the successfully started type across retries without changing VOX options 179ms
     → expected [ [ { title: 'Test', …(1) } ], …(1) ] to deeply equal [ [ { title: 'Test', …(1) } ], …(1) ]
 ✓ static/js/modules/composables/recordings-label-filter.test.js (11 tests) 387ms
 ✓ tests/clinic/ui/jobs-ui.test.js (10 tests) 93ms
 ✓ static/js/modules/composables/ui-theme.test.js (8 tests) 56ms
 ✓ tests/clinic/ui/compose-settings-pedal-consent.test.js (9 tests) 26ms
 ✓ tests/clinic/ui/compose-worklist-open.test.js (13 tests) 31ms
 ✓ tests/clinic/ui/compose-commands-templates.test.js (12 tests) 169ms
 ✓ tests/clinic/ui/v8-profile-offline-login.test.js (12 tests) 11ms
 ✓ tests/clinic/ui/compose-jobs.test.js (19 tests) 361ms
 ✓ tests/clinic/ui/richtext-editor-ui.test.js (10 tests) 398ms
 ✓ tests/clinic/ui/dictation-protection-ui.test.js (11 tests) 13ms
 ✓ static/js/modules/csrf.test.js (13 tests) 18ms
 ✓ tests/clinic/ui/vox-gate.test.js (5 tests) 24ms
 ✓ static/js/modules/utils/phone-layout.test.js (18 tests) 28ms
 ✓ tests/clinic/ui/par-history-shortcut.test.js (6 tests) 59ms
 ✓ tests/clinic/ui/list-views-visual.test.js (8 tests) 317ms
 ✓ tests/clinic/ui/dictation-properties-ui.test.js (10 tests) 10ms
 ✓ tests/clinic/ui/ui-token-contract.test.js (7 tests) 10ms
 ✓ tests/clinic/ui/persistence-gate.test.js (12 tests) 15ms
 ✓ tests/clinic/ui/pools-ui.test.js (8 tests) 21ms
 ✓ tests/clinic/ui/par-worklist-layout.test.js (8 tests) 262ms
 ✓ tests/clinic/ui/takeover-and-rowfilter.test.js (7 tests) 137ms
 ✓ tests/clinic/ui/history-ui.test.js (9 tests) 205ms
 ✓ static/js/theme-account.test.js (5 tests) 213ms
 ✓ static/js/modules/utils/response.test.js (15 tests) 199ms
 ✓ tests/clinic/ui/account-pages.test.js (5 tests) 33ms
 ✓ static/js/modules/utils/speaker-save.test.js (8 tests) 10ms
 ✓ tests/clinic/ui/context-bind-ui.test.js (24 tests) 20ms
 ✓ tests/clinic/ui/v8-schreibplatz.test.js (12 tests) 31ms
 ✓ tests/clinic/ui/playback-tempo-ui.test.js (8 tests) 12ms
 ✓ static/js/modules/utils/platform.test.js (21 tests) 19ms
 ✓ tests/clinic/ui/par-worklist-filters.test.js (4 tests) 13ms
 ❯ tests/clinic/ui/worklist-load-states.test.js (0 test)
 ✓ tests/clinic/ui/tooltip.test.js (10 tests) 12ms
 ✓ tests/clinic/ui/correction-recognition-marks.test.js (6 tests) 21ms
 ✓ tests/clinic/ui/worklist-roles.test.js (8 tests) 81ms
stdout | static/js/modules/asr-editor/virtual-list.test.js > row offsets > handles 20,000 rows with measurements in the middle quickly
[asr virtual list] 2,000 measure + lookup rounds on 20,000 rows: 80.7 ms
 ✓ static/js/modules/asr-editor/virtual-list.test.js (15 tests) 105ms
 ✓ tests/clinic/ui/pedal-webhid.test.js (3 tests) 21ms
 ✓ tests/clinic/ui/admin-pool-lead.test.js (10 tests) 19ms
 ✓ tests/clinic/ui/compose-recordings.test.js (6 tests) 21ms
 ✓ tests/clinic/ui/par-review-marker-editor.test.js (9 tests) 64ms
 ✓ tests/clinic/ui/wfb-finish-options.test.js (7 tests) 205ms
 ✓ tests/clinic/ui/assign-ui.test.js (11 tests) 13ms
 ✓ static/js/modules/asr-editor/draft.test.js (7 tests) 12ms
 ✓ static/js/modules/utils/summary-follow-up.test.js (6 tests) 16ms
 ✓ tests/clinic/ui/arbeitsseiten-v8.test.js (22 tests) 28ms
 ✓ static/js/modules/assistant/citations.test.js (6 tests) 9ms
 ✓ static/js/modules/utils/label-links.test.js (17 tests) 16ms
 ✓ static/js/modules/utils/regenerate-summary.test.js (9 tests) 24ms
 ✓ static/js/modules/composables/audio.test.js (13 tests) 60ms
 ✓ tests/clinic/ui/compose-scoped-views.test.js (9 tests) 48ms
 ✓ static/js/asr-languages.test.js (5 tests) 47ms
 ❯ tests/clinic/ui/par-open-lease.test.js (6 tests | 1 failed) 74ms
   × PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing 48ms
     → expected 1 to be null
 ✓ tests/clinic/ui/workflow-contract-v130.test.js (12 tests) 11ms
 ✓ static/js/modules/utils/api.test.js (6 tests) 7ms
 ✓ tests/clinic/ui/compose-resources-presentation.test.js (6 tests) 16ms
 ✓ tests/clinic/ui/vocabulary-family-v8.test.js (4 tests) 17ms
 ✓ static/js/modules/composables/find-replace.test.js (7 tests) 9ms
 ✓ static/js/folder-tree.test.js (7 tests) 57ms
 ✓ tests/clinic/ui/par-worklist-refresh.test.js (3 tests) 27ms
 ✓ tests/clinic/ui/par-metadata-fields.test.js (4 tests) 7ms
 ✓ tests/clinic/ui/par-own-enrollment.test.js (4 tests) 377ms
 ✓ tests/clinic/ui/wfb-acceptance-scopes.test.js (6 tests) 10ms
 ✓ tests/clinic/ui/caution-words.test.js (5 tests) 8ms
 ✓ tests/clinic/ui/v8-verwaltung-content.test.js (11 tests) 18ms
 ✓ tests/clinic/ui/par-source-boundary.test.js (8 tests) 20ms
 ✓ tests/clinic/ui/history-labels.test.js (3 tests) 7ms
 ✓ tests/clinic/ui/neu-one-button.test.js (3 tests) 168ms
 ✓ static/js/modules/composables/chat-download.test.js (4 tests) 11ms
 ✓ static/js/modules/utils/follow-playback.test.js (9 tests) 23ms
 ✓ static/js/modules/utils/upload-file-type.test.js (8 tests) 20ms
 ✓ tests/clinic/ui/compose-ops-v8.test.js (14 tests) 19ms
 ✓ tests/clinic/ui/par-recognition-choice.test.js (2 tests) 19ms
 ✓ tests/clinic/ui/par-training-capability.test.js (3 tests) 10ms
 ✓ static/js/modules/utils/colors.test.js (12 tests) 17ms
 ✓ static/js/modules/assistant/chat.test.js (7 tests) 6ms
 ✓ tests/clinic/ui/par-asr-skip.test.js (4 tests) 29ms
 ✓ tests/clinic/ui/dictation-choices.test.js (3 tests) 43ms
 ✓ static/js/modules/utils/selection-range.test.js (10 tests) 7ms
 ✓ tests/clinic/ui/list-safe-headings.test.js (4 tests) 183ms
 ✓ tests/clinic/ui/recorder-only.test.js (10 tests) 2325ms
   ✓ clinic recorder-only mode > shows only the current author’s unsent drafts across pages 2314ms
 ✓ tests/clinic/ui/par-worklist-search.test.js (4 tests) 146ms
 ✓ tests/clinic/ui/v8-peaks-wiring.test.js (4 tests) 565ms
   ✓ peaks wiring in the correction view > renders peaks fetched from the route of the current audio revision 458ms
 ❯ tests/clinic/ui/par-open-dispatch.test.js (6 tests | 1 failed) 31ms
   × PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell 27ms
     → expected 'const { createApp, ref, shallowRef, r…' to contain 'currentView.value = \'clinic-detail\''
 ✓ tests/clinic/ui/workflow-actions-v8-130.test.js (4 tests) 27ms
 ✓ static/js/modules/utils/upload-timeout.test.js (5 tests) 30ms
 ✓ static/js/modules/utils/upload-join.test.js (10 tests) 11ms
 ✓ static/js/session-hint.test.js (6 tests) 32ms
 ✓ static/js/modules/utils/dialogs.test.js (3 tests) 317ms
 ✓ tests/clinic/ui/correction-player-position.test.js (5 tests) 7ms
 ✓ static/js/modules/utils/speaker-labels.test.js (115 tests) 62ms
 ✓ static/js/modules/utils/chat-turn.test.js (5 tests) 11ms
 ✓ static/js/modules/utils/content-disposition.test.js (8 tests) 42ms
 ✓ static/js/modules/utils/speaker-labels-presence.test.js (5 tests) 28ms
 ✓ tests/clinic/ui/list-references.test.js (4 tests) 61ms
 ✓ static/js/i18n.items.test.js (6 tests) 11ms
 ✓ tests/clinic/ui/compose-command-catalog.test.js (1 test) 14ms
 ✓ tests/clinic/ui/asr-consent-v8.test.js (4 tests) 9ms
 ✓ static/js/modules/utils/close-outside.test.js (3 tests) 48ms
 ✓ static/js/modules/utils/find-replace.test.js (6 tests) 169ms
 ✓ static/js/modules/composables/transcription.test.js (4 tests) 132ms
 ✓ tests/clinic/ui/no-auto-open-last-recording.test.js (3 tests) 355ms
   ✓ restore of the last opened recording on load > clinic mode on: opens no recording 321ms
 ✓ tests/clinic/ui/ui-api-client-codes.test.js (17 tests) 12ms
 ❯ tests/clinic/ui/session-transport-ui.test.js (0 test)
 ✓ static/js/modules/utils/upload-cancel.test.js (6 tests) 8ms
 ✓ static/js/modules/utils/recorder-state.test.js (3 tests) 7ms
 ✓ static/js/token-dates.test.js (5 tests) 40ms
 ✓ tests/clinic/ui/correction-constituents-v8.test.js (2 tests) 12ms
 ✓ static/js/modules/utils/sort-preference.test.js (4 tests) 22ms
 ✓ static/js/modules/utils/error-patterns.test.js (4 tests) 181ms
 ✓ static/js/modules/utils/upload-errors.test.js (5 tests) 13ms
 ✓ static/js/modules/utils/theme-defaults.test.js (4 tests) 54ms
 ✓ static/js/modules/utils/tabs-bar-fit.test.js (6 tests) 6ms
 ✓ static/js/modules/composables/ui-color-scheme.test.js (4 tests) 10ms
 ✓ tests/clinic/ui/discovery.test.js (2 tests) 43ms
 ✓ static/js/modules/composables/ui.test.js (5 tests) 5ms
 ✓ tests/clinic/ui/processing-state.test.js (6 tests) 19ms
 ✓ tests/clinic/ui/v8-small-fixes.test.js (3 tests) 15ms
 ✓ tests/clinic/ui/recordings-text-pruefen.test.js (1 test) 6ms
 Test Files  7 failed | 206 passed (213)
      Tests  5 failed | 3063 passed (3068)
   Start at  10:10:03
   Duration  31.16s (transform 118.51s, setup 0ms, collect 459.26s, tests 32.12s, environment 212ms, prepare 111.45s)
stderr | static/js/service-worker-client.test.js > registration > survives a registration that is refused
Service worker registration failed (the app works without it): Error: SecurityError
    at /nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/js/service-worker-client.test.js:163:50
    at file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:146:14
    at file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:533:11
    at runWithTimeout (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:39:7)
    at runTest (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1056:17)
    at runSuite (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1205:15)
    at runSuite (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1205:15)
    at runFiles (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1262:5)
    at startTests (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1271:3)
    at file:///nvmetank1/projects/speakr/node_modules/vitest/dist/chunks/runBaseTests.3qpJUEJM.js:126:11
stderr | static/js/modules/composables/asr-editor.test.js > the segment editor session > does not open on text that is not a list of segments
Could not parse transcription as JSON for ASR editor: Error: not a segment list
    at Object.openAsrEditorModal (/nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/js/modules/composables/asr-editor.js:167:49)
    at /nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/js/modules/composables/asr-editor.test.js:102:19
    at file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:146:14
    at file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:533:11
    at runWithTimeout (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:39:7)
    at runTest (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1056:17)
    at processTicksAndRejections (node:internal/process/task_queues:103:5)
    at runSuite (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1205:15)
    at runSuite (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1205:15)
    at runFiles (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1262:5)
stderr | static/js/modules/db/failed-uploads.test.js > triggerLocalDownload > synthesises a click on an anchor for a non-empty blob
[FailedUploadsDB] Triggered local download as safety fallback
stderr | static/js/modules/db/failed-uploads.test.js > triggerLocalDownload > falls back to a generated name when none is supplied
[FailedUploadsDB] Triggered local download as safety fallback
stderr | static/js/modules/db/failed-uploads.test.js > triggerLocalDownload > returns false when DOM access throws
[FailedUploadsDB] Local download fallback failed: Error: boom
    at Object.<anonymous> (/nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/js/modules/db/failed-uploads.test.js:81:58)
    at Object.mockCall (file:///nvmetank1/projects/speakr/node_modules/@vitest/spy/dist/index.js:61:17)
    at Object.spy [as createObjectURL] (file:///nvmetank1/projects/speakr/node_modules/tinyspy/dist/index.js:45:80)
    at Module.triggerLocalDownload (/nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/js/modules/db/failed-uploads.js:288:25)
    at /nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/js/modules/db/failed-uploads.test.js:82:24
    at file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:146:14
    at file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:533:11
    at runWithTimeout (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:39:7)
    at runTest (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1056:17)
    at processTicksAndRejections (node:internal/process/task_queues:103:5)
stderr | static/js/modules/db/failed-uploads.test.js > IndexedDB transaction lifetime > updateRetryCount resolves without writing when the id is absent
[FailedUploadsDB] Upload not found for retry count update
stderr | static/js/modules/utils/colors.test.js > getContrastTextColor > falls back to white when the input throws inside the calculation
Failed to calculate contrast color for: 123 TypeError: hexColor.replace is not a function
    at calculateLuminance (/nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/js/modules/utils/colors.js:13:26)
    at Module.getContrastTextColor (/nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/js/modules/utils/colors.js:41:27)
    at /nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/js/modules/utils/colors.test.js:53:16
    at file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:146:14
    at file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:533:11
    at runWithTimeout (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:39:7)
    at runTest (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1056:17)
    at processTicksAndRejections (node:internal/process/task_queues:103:5)
    at runSuite (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1205:15)
    at runSuite (file:///nvmetank1/projects/speakr/node_modules/@vitest/runner/dist/index.js:1205:15)
⎯⎯⎯⎯⎯⎯ Failed Suites 2 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  tests/clinic/ui/session-transport-ui.test.js [ tests/clinic/ui/session-transport-ui.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/vendor/js/vue.global.js'
 ❯ tests/clinic/ui/session-transport-ui.test.js:9:17
      7| 
      8| const sandbox = {};
      9| runInNewContext(readFileSync(new URL('../../../static/vendor/js/vue.gl…
       |                 ^
     10| const Vue = sandbox.Vue;
     11| 
⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[1/7]⎯
 FAIL  tests/clinic/ui/worklist-load-states.test.js [ tests/clinic/ui/worklist-load-states.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/ad-s1/static/vendor/js/vue.global.js'
 ❯ tests/clinic/ui/worklist-load-states.test.js:7:29
      5| 
      6| const vueSource = new URL('../../../static/vendor/js/vue.global.js', i…
      7| const Vue = runInNewContext(readFileSync(vueSource, 'utf8') + '\nVue',…
       |                             ^
      8| const node = (text = '') => ({ text, children: [], props: {}, style: {…
      9| function remove(item) {
⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[2/7]⎯
⎯⎯⎯⎯⎯⎯⎯ Failed Tests 5 ⎯⎯⎯⎯⎯⎯⎯
 FAIL  static/js/modules/asr-editor/timeline-geometry.test.js > a 10-hour recording (20,000 segments) > builds the lanes and answers lookups well inside a frame
AssertionError: expected 219.22632801532745 to be less than 100
 ❯ static/js/modules/asr-editor/timeline-geometry.test.js:462:23
    460|         console.log(`[asr timeline] 20,000 segments: lanes built in ${…
    461|         expect(hits).toBeGreaterThan(1000);
    462|         expect(build).toBeLessThan(100);
       |                       ^
    463|         expect(each).toBeLessThan(0.5);
    464|     });
⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[3/7]⎯
 FAIL  tests/clinic/ui/p04-submit-draft.test.js > P04 draft submission > stops locally, saves a draft, then submits the confirmed dictation once
AssertionError: expected '\n<CorrectionView v-if="editingDraft"…' to contain 'v-if="m.canSubmit && !m.sendPreview" …'
- Expected
+ Received
- v-if="m.canSubmit && !m.sendPreview" class="draft-protection"
+
+ <CorrectionView v-if="editingDraft" :client="client" :current-user="currentUser" :dictation-id="editingDraft"
+                 open-audio-edits @close="closeAudioEdits">
+   <template #back-action="{ close }">
+     <button type="button" class="button" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" data-testid="close" @click="close()">Zurück zur Aufnahme</button>
+   </template>
+ </CorrectionView>
+ <section v-else ref="root" class="clinic-recording-view v8-page"
+          :class="{ 'ploudrli-recorder': recorderScreen, 'recorder-preparation': preparingRecording }"
+          data-testid="clinic-recording-view" aria-labelledby="crv-title">
+   <div class="clinic-recording-body">
+     <component :is="SessionTransportNotice" :client="client" :vue="vue" class="mb-3" />
+     <h1 id="crv-title" :class="{ 'sr-only': !recorderScreen }">{{ recorderTitle }}</h1>
+     <span v-if="m.phase === 'recording' || m.phase === 'paused'" class="sr-only" data-testid="capture-status">{{ recorderTitle }}</span>
+     <p v-if="!m.showStatusBySend" v-show="status" role="status" aria-live="polite" tabindex="-1" data-testid="status" class="recorder-status"
+        :class="{ 'recorder-status-live': m.phase === 'recording', 'recorder-ready-hint': preparingRecording && !m.starting && !m.startError && !m.message }"
+        :style="m.phase === 'submitted' ? { fontSize: '1.25rem', fontWeight: 650 } : null">{{ status }}<span
+          v-if="m.uploadPercent !== null && status === c.text.sendingBytes" data-testid="upload-percent" aria-hidden="true"
+          style="font-variant-numeric: tabular-nums">{{ ' ' + m.uploadPercent + ' %' }}</span><span
+          v-if="m.slowUpload" data-testid="upload-slow" style="display: block; margin-top: var(--ui-space-2)">{{ m.slowUpload }}</span>
+       <span v-if="m.confirmedTarget" data-testid="send-receipt" style="display: block; font-size: 1rem; font-weight: normal; overflow-wrap: anywhere">{{ ' Ziel: ' + m.confirmedTarget }}</span>
+     </p>
+     <button v-if="!recorderScreen && m.canChangeSpeechRecognition" type="button" role="switch" data-testid="recognition-switch"
+             class="button quiet focus-visible:outline focus-visible:outline-2 focus-visible:outline-ui-text"
+             :aria-checked="m.useSpeechRecognition" @click="c.toggleSpeechRecognition()"
+             style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); border-color: var(--ui-border); margin-bottom: var(--ui-space-3)">
+       {{ c.text.recognition }} <span aria-hidden="true">{{ m.useSpeechRecognition ? c.text.recognitionOn : c.text.recognitionOff }}</span>
+     </button>
+     <p v-else-if="!recorderScreen && m.useSpeechRecognition !== null && (m.created || (!m.routing && ['sending', 'failed'].includes(m.phase)))"
+        data-testid="recognition-status" style="margin: 0 0 var(--ui-space-3)">
+       {{ c.text.recognition }} {{ m.useSpeechRecognition ? c.text.recognitionOn : c.text.recognitionOff }}
+     </p>
+     <div v-if="selectedType && m.mode === 'record' && !preparingRecording"
+          :class="{ 'recorder-template': recorderScreen }" style="margin-bottom: var(--ui-space-4)">
+       <p data-testid="recording-type" style="margin: 0; font-weight: 650">{{ selectedType.label }}</p>
+       <p v-if="selectedType.hint" style="margin: var(--ui-space-2) 0 0">{{ selectedType.hint }}</p>
+     </div>
+     <div v-if="!m.isPrivate && m.recordingReceipt" role="status" style="margin-bottom: var(--ui-space-4); overflow-wrap: anywhere">
+       <p v-if="m.message !== c.text.takeSendUnconfirmed" data-testid="receipt-saved" style="margin: 0; font-weight: 650">Aufnahme gespeichert</p>
+       <p v-if="m.recordingReceipt.title || m.recordingReceipt.duration" style="margin: var(--ui-space-2) 0 0">
+         <span v-if="m.recordingReceipt.title" data-testid="receipt-title">{{ m.recordingReceipt.title }}</span><template v-if="m.recordingReceipt.title && m.recordingReceipt.duration"> · </template><span v-if="m.recordingReceipt.duration" data-testid="receipt-duration" :aria-label="'Aufnahmedauer ' + m.recordingReceipt.duration">{{ m.recordingReceipt.duration }}</span>
+       </p>
+       <p v-if="m.recordingReceipt.availableServices" data-testid="receipt-services" style="margin: var(--ui-space-2) 0 0">{{ m.recordingReceipt.availableServices }}</p>
+     </div>
+     <template v-if="m.mode === 'record' && !m.created">
+         <div v-if="preparingRecording" class="recorder-setup">
+           <div class="recorder-setup-main">
+             <fieldset class="recorder-purposes" :disabled="m.starting" aria-describedby="crv-purpose-note">
+               <legend id="crv-record-types">Was möchten Sie aufnehmen?</legend>
+               <div class="recorder-purpose-grid">
+                 <label v-for="type in purposeTypes" :key="type.id" class="recorder-purpose"
+                        :data-testid="type.id === 'bericht' ? 'rec-start' : 'rec-start-' + type.id">
+                   <input type="radio" name="crv-recording-purpose" :value="type.id" :checked="chosenType === type.id"
+                          :data-recording-type="type.id" @change="chooseType(type.id)">
+                   <span>
+                     <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
+                          stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">
+                       <circle v-if="type.id === 'sitzung'" cx="12" cy="7" r="3" />
+                       <path :d="purposeIcons[type.id]" />
+                     </svg>
+                     {{ type.label }}
+                   </span>
+                 </label>
+               </div>
+             </fieldset>
+             <p id="crv-purpose-note" class="recorder-purpose-note" aria-live="polite">
+               {{ selectedType.description }}<template v-if="selectedType.hint">. {{ selectedType.hint }}</template>
+             </p>
+             <button type="button" class="button recorder-primary recorder-start" data-testid="rec-begin"
+                     :aria-keyshortcuts="shortcuts.start" :disabled="!m.starting && !captureReady"
+                     :aria-describedby="routingHint ? 'crv-record-routing' : undefined"
+                     :aria-disabled="m.starting || undefined" @click="beginRecording">
+               <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="microphoneIcon" /></svg>
+               <span>{{ labels.start }}</span>
+             </button>
+             <p v-if="routingHint" id="crv-record-routing" role="status">{{ routingHint }}</p>
+             <p v-if="!m.captureAvailable">Aufnehmen ist hier nicht möglich.<template v-if="!recorderOnly"> Sie können eine Audiodatei hochladen.</template></p>
+           </div>
+           <aside class="recorder-setup-settings" aria-labelledby="crv-settings-title">
+             <h2 id="crv-settings-title">Einstellungen</h2>
+             <div v-if="microphone" class="field">
+               <label for="crv-microphone">Mikrofon</label>
+               <select id="crv-microphone" :value="m.selectedMicrophoneId" :disabled="m.starting"
+                       @change="c.chooseMicrophone($event.target.value)">
+                 <option value="">Standardmikrofon</option>
+                 <option v-for="device in m.microphoneOptions" :key="device.deviceId" :value="device.deviceId">{{ device.label }}</option>
+               </select>
+             </div>
+             <details class="recorder-settings">
+               <summary>
+                 <span>Weitere Einstellungen</span>
+                 <small class="recorder-settings-summary">Spracherkennung {{ recognitionOn ? 'ein' : 'aus' }} · Stimmsteuerung {{ m.voxEnabled ? 'ein' : 'aus' }} · Format {{ captureFormat }}</small>
+               </summary>
+               <div class="recorder-settings-fields">
+                 <button v-if="m.canChangeSpeechRecognition && !recognitionRequired" type="button" role="switch" class="button quiet"
+                         data-testid="recognition-switch" :disabled="m.starting" :aria-checked="recognitionOn"
+                         @click="c.toggleSpeechRecognition()" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)">
+                   {{ c.text.recognition }} <span aria-hidden="true">{{ recognitionOn ? c.text.recognitionOn : c.text.recognitionOff }}</span>
+                 </button>
+                 <p v-else>Spracherkennung {{ recognitionOn ? 'ein' : 'aus' }}</p>
+                 
+   <button type="button" role="switch" class="button" :class="{ accent: m.voxEnabled }" data-testid="vox-toggle"
+           aria-label="Stimmsteuerung" aria-describedby="vox-status" :aria-checked="m.voxEnabled"
+           :disabled="!m.canToggleVox || m.starting" @click="c.toggleVox()" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)">
+     {{ c.text.vox }}: {{ m.voxEnabled ? 'Ein' : 'Aus' }}
+   </button>
+   <small id="vox-status" class="hint" data-testid="vox-status">{{ m.voxStatus }}</small>
+                 <div v-if="microphone?.formats?.length > 1" class="field" data-testid="capture-format">
+                   <label for="crv-capture-format">Aufnahmeformat</label>
+                   <select id="crv-capture-format" :value="microphone.mimeType || ''" :disabled="m.starting"
+                           @change="microphone.selectFormat($event.target.value)">
+                     <option value="">Automatisch</option>
+                     <option v-for="format in microphone.formats" :key="format.mimeType" :value="format.mimeType">{{ format.label }}</option>
+                   </select>
+                 </div>
+                 <p v-else>Aufnahmeformat · {{ captureFormat }}</p>
+                 <button v-if="microphone && m.needsMicrophoneAccess" type="button" class="button quiet"
+                         :disabled="m.starting" @click="microphone.requestAccess()">Mikrofonzugriff erlauben</button>
+               </div>
+             </details>
+             <a v-if="!recorderOnly" href="#/neu" class="button recorder-upload" data-testid="mode-file"
+                :aria-disabled="!m.canSwitchMode || undefined" @click.prevent="openFileMode">
+               <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 16V3m-5 5l5-5 5 5M4 15v5h16v-5" /></svg>{{ c.text.modeFile }}
+             </a>
+           </aside>
+         </div>
+         <template v-else-if="recorderScreen">
+           <output class="recorder-elapsed" aria-label="Aufnahmedauer" aria-live="off" data-testid="elapsed">{{ elapsed }}</output>
+           <div class="recorder-signal recorder-signal-active">
+             <div class="recorder-meter" aria-hidden="true" data-testid="recorder-meter-bars">
+               <span v-for="step in 24" :key="step" :class="{ 'is-lit': filledMeter >= step }"
+                     :style="filledMeter >= step ? { blockSize: (4 + step * 2) + 'px' } : null"></span>
+             </div>
+             <div class="recorder-level-source">
+   <div style="display: grid; gap: var(--ui-space-2); width: min(100%, 18rem)">
+     <div data-testid="record-level" role="meter" aria-label="Browser-Aufnahmepegel"
+          aria-valuemin="0" aria-valuemax="100" :aria-valuenow="Math.round(level * 100)"
+          :aria-valuetext="levelInactive ? 'Inaktiv' : undefined"
+          aria-describedby="record-level-caption"
+          style="height: .5rem; border-radius: var(--ui-radius-sm); background: var(--ui-border); outline: 1px solid var(--ui-text-muted); overflow: hidden">
+       <span aria-hidden="true"
+             style="display: block; width: 100%; height: 100%; background: var(--brand-accent); transform-origin: left center"
+             :style="{ transform: 'scaleX(' + level + ')' }"></span>
+     </div>
+     <small id="record-level-caption" data-testid="record-level-caption" style="color: var(--ui-text-muted); font-size: .875rem">{{ recorderOnly ? 'Aufnahmepegel' : 'Browser-Aufnahmepegel · nicht der Windows-Mixer' }}</small>
+   </div></div>
+           </div>
+           <div class="recorder-actions">
+             <button v-if="m.phase === 'paused'" type="button" class="button recorder-primary" data-testid="rec-resume" :aria-keyshortcuts="shortcuts.resume" @click="c.resume()">
+               <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="icons.resume" /></svg>{{ labels.resume }}
+             </button>
+             <button type="button" class="button" :class="{ 'recorder-primary': m.phase === 'recording' }" data-testid="rec-stop" :aria-keyshortcuts="shortcuts.stop" @click="c.stop()">
+               <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="icons.stop" /></svg>{{ labels.stop }}
+             </button>
+             <button v-if="m.phase === 'recording'" type="button" class="button" data-testid="rec-pause" :aria-keyshortcuts="shortcuts.pause" @click="c.pause()">
+               <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="icons.pause" /></svg>{{ labels.pause }}
+             </button>
+           </div>
+           <p class="recorder-device-in-use">
+             <svg class="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="microphoneIcon" /></svg>{{ m.activeMicrophone }}
+           </p>
+         </template>
+         <div v-else-if="m.phase === 'review' || m.phase === 'failed'"
+              style="display: grid; justify-items: center; gap: var(--ui-space-3)">
+           <audio v-if="!m.created && previewUrl" :key="previewUrl" :ref="bindReview" controls controlslist="nodownload" preload="metadata" :src="previewUrl" aria-label="Aufnahme anhören"
+                  @contextmenu.prevent @loadedmetadata="loadReview" @durationchange="c.machine.syncPlayback()" @seeked="finishDurationProbe"
+                  @play="c.machine.syncPlayback()" @pause="c.machine.syncPlayback()" @ended="c.machine.syncPlayback()"
+                  @error="c.machine.playbackFailed()" style="width: 100%; min-height: 3rem"></audio>
+           <p v-if="m.plannedDestination" data-testid="send-destination" style="margin: 0; overflow-wrap: anywhere">{{ m.plannedDestination }}</p>
+           <p v-if="m.localVisibility" data-testid="local-visibility" style="margin: 0">{{ m.localVisibility }}</p>
+           <button type="button" class="button primary" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); width: 100%; font-size: 1rem" data-testid="rec-send" :disabled="!!m.routing && !m.isPrivate" :aria-keyshortcuts="shortcuts.send" @click="c.sendRecording()">
+             {{ m.recordActionLabel }}
+           </button>
+           <button v-if="!m.created" type="button" class="button quiet" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); font-size: .875rem"
+                   data-testid="rec-cancel" @click="discard">Neu aufnehmen</button>
+           <div v-if="!m.created && previewUrl" style="display: grid; gap: var(--ui-space-1); width: 100%; text-align: left; font-size: .875rem">
+             <span id="crv-output-label">Wiedergabegerät</span>
+             <div role="group" aria-labelledby="crv-output-label" data-testid="rec-output" style="display: grid; gap: var(--ui-space-1)">
+               <button type="button" class="button" :class="{ accent: outputSupported && outputId === '' }" :aria-pressed="outputId === ''"
+                       :disabled="!outputSupported" data-testid="rec-output-default" @click="chooseOutput('')" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); justify-content: flex-start">Systemstandard</button>
+               <button v-for="(d, i) in outputs" :key="d.deviceId" type="button" class="button" :class="{ accent: outputId === d.deviceId }"
+                       :aria-pressed="outputId === d.deviceId" :disabled="!outputSupported" data-testid="rec-output-device" @click="chooseOutput(d.deviceId)"
+                       style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); justify-content: flex-start; min-width: 0; overflow-wrap: anywhere">{{ d.label || ('Ausgabegerät ' + (i + 1)) }}</button>
+             </div>
+             <p v-if="!outputSupported" data-testid="rec-output-note" style="margin: 0; color: var(--ui-text-muted, var(--ui-text))">Dieser Browser verwendet für die Wiedergabe immer den Systemausgang.</p>
+           </div>
+           <button v-if="m.phase === 'review' && recorder.hasRecoveredAudio?.()" type="button" class="button" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" :disabled="!!m.routing" @click="c.start('bericht')">Weiter aufnehmen</button>
+           <template v-if="!m.isPrivate">
+   <details v-if="!recorderOnly" data-testid="recipient-audience"
+            style="text-align: left; width: 100%; margin-bottom: var(--ui-space-3); overflow-wrap: anywhere">
+     <summary class="focus-visible:outline focus-visible:outline-2 focus-visible:outline-ui-text"
+              style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); cursor: pointer; align-content: center">Wer sieht Ton und Text?</summary>
+     <div style="margin-top: var(--ui-space-3)">
+       <p v-if="m.draftVisibility && m.sendPreview" style="margin: 0 0 var(--ui-space-2)">{{ m.draftVisibility }}</p>
+       <template v-if="m.audience?.length">
+         <p v-if="m.submittedVisibility" data-testid="submitted-visibility" style="margin: 0">{{ m.submittedVisibility }}</p>
+         <p v-else style="margin: 0">Aktuell bestätigte Zugriffe für das gewählte Ziel</p>
+         <ul style="margin: var(--ui-space-2) 0; padding-inline-start: var(--ui-space-6); list-style: disc">
+           <li v-for="(entry, index) in m.audience" :key="index">
+             <strong>{{ entry.name }}</strong><template v-if="entry.teams.length"> ({{ entry.teams.join(', ') }})</template>
+             · {{ entry.audio && entry.text ? 'Ton und Text' : entry.audio ? 'Ton' : 'Text' }}
+           </li>
+         </ul>
+       </template>
+       <p v-else style="margin: 0">{{ c.text.audienceUnknown }}</p>
+     </div>
+   </details></template>
+         </div>
+         <div v-if="!recorderOnly && (m.canOpenLocal || m.canSaveLocal)" class="actions" style="justify-content: center; margin-top: var(--ui-space-3)">
+           <button v-if="m.canSaveLocal" type="button" class="button" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" data-testid="rec-save-file"
+                   aria-describedby="crv-local-hint" @click="c.saveLocal()">Als Datei speichern</button>
+           <button v-if="m.canOpenLocal" type="button" class="button quiet" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" data-testid="rec-open-file"
+                   @click="chooseLocal">Aufnahmedatei öffnen</button>
+           <input v-if="m.canOpenLocal" ref="localPicker" type="file" accept="audio/*,.webm" hidden @change="pickLocal" />
+         </div>
+         <p v-if="!recorderOnly && m.canSaveLocal" id="crv-local-hint" style="margin-top: var(--ui-space-2); font-size: .875rem">{{ c.text.localFileHint }}</p>
+         <details v-if="microphone && m.canSwitchMicrophone" class="recorder-settings"
+              style="display: grid; gap: var(--ui-space-2); width: 100%; max-width: 20rem; margin: var(--ui-space-4) auto 0; text-align: left">
+           <summary>Mikrofon wechseln</summary>
+           <div class="field">
+             <label for="crv-active-microphone">Mikrofon</label>
+             <select id="crv-active-microphone" ref="microphonePicker"
+                     :value="m.pendingMicrophone ?? m.selectedMicrophoneId" :disabled="m.microphoneSwitching"
+                     @change="c.chooseMicrophone($event.target.value)">
+               <option value="">Standardmikrofon</option>
+               <option v-for="device in m.microphoneOptions" :key="device.deviceId" :value="device.deviceId">{{ device.label }}</option>
+             </select>
+           </div>
+           <div v-if="m.canSwitchMicrophone && m.pendingMicrophone !== null" role="group" aria-labelledby="crv-microphone-prompt"
+                @keydown.esc.stop="finishMicrophoneChoice(false)">
+             <p id="crv-microphone-prompt" role="status" style="margin: 0 0 var(--ui-space-2)">
+               Zu „{{ m.pendingMicrophoneLabel }}“ wechseln? Der bisherige Ton bleibt erhalten.
+             </p>
+             <div class="actions">
+               <button type="button" class="button primary" :disabled="m.microphoneSwitching" @click="finishMicrophoneChoice(true)" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)">
+                 {{ m.microphoneSwitching ? 'Mikrofon wird geöffnet …' : 'Mikrofon wechseln' }}
+               </button>
+               <button type="button" class="button quiet" :disabled="m.microphoneSwitching" @click="finishMicrophoneChoice(false)" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)">Abbrechen</button>
+             </div>
+           </div>
+         </details>
+         <details v-if="!preparingRecording" class="recorder-settings">
+           <summary>Aufnahmeeinstellungen</summary>
+           <div class="recorder-settings-fields">
+             
+   <button type="button" role="switch" class="button" :class="{ accent: m.voxEnabled }" data-testid="vox-toggle"
+           aria-label="Stimmsteuerung" aria-describedby="vox-status" :aria-checked="m.voxEnabled"
+           :disabled="!m.canToggleVox || m.starting" @click="c.toggleVox()" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)">
+     {{ c.text.vox }}: {{ m.voxEnabled ? 'Ein' : 'Aus' }}
+   </button>
+   <small id="vox-status" class="hint" data-testid="vox-status">{{ m.voxStatus }}</small>
+           </div>
+         </details>
+         <p v-if="recorderScreen" class="recorder-location">Verarbeitungsort nicht bestätigt</p>
+       </template>
+       <div v-else-if="!m.created && !recorderOnly" style="display: grid; gap: var(--ui-space-3); text-align: left">
+         <h2 v-if="!m.file" id="crv-file-types" tabindex="-1" style="margin: 0; font-size: 1.25rem">Was enthält die Audiodatei?</h2>
+         <p v-if="!m.file && routingHint" id="crv-file-routing" role="status" style="margin: 0">{{ routingHint }}</p>
+         <div v-if="!m.file" class="grid equal" role="group" aria-labelledby="crv-file-types" style="gap: var(--ui-space-2); align-items: stretch; width: 100%">
+           <button v-for="type in recordingTypes" :key="type.id" type="button" class="button"
+                   :class="{ accent: m.recordingType === type.id }" :aria-pressed="m.recordingType === type.id"
+                   :data-testid="'file-type-' + type.id" :disabled="!m.canSelectFile || (type.id === 'bericht' && !!m.routing)"
+                   :aria-describedby="type.id === 'bericht' && routingHint ? 'crv-file-routing' : undefined"
+                   @click="c.selectFileType(type.id)" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); display: grid; align-content: start; justify-items: start; justify-content: stretch; width: 100%; min-width: 0; padding: var(--ui-space-3); gap: var(--ui-space-1); text-align: left; white-space: normal; overflow-wrap: anywhere"><strong>{{ type.label }}</strong>
+               <span style="font-weight: 400">{{ type.description }}</span>
+               <small v-if="type.hint" style="font-weight: 400">{{ type.hint }}</small></button>
+         </div>
+         <input ref="filePicker" id="crv-file" type="file" accept="audio/*,.dss,.ds2" hidden aria-label="Datei auswählen"
+                :disabled="!selectedType || !m.canSelectFile" @change="pick" />
+         <div v-if="m.file" data-testid="file-confirmation" style="display: grid; gap: var(--ui-space-2); min-width: 0">
+           <h2 ref="fileHeading" tabindex="-1" style="margin: 0; font-size: 1.25rem">Ausgewählte Datei</h2>
+           <p data-testid="file-name" style="margin: 0; overflow-wrap: anywhere">{{ m.file.name }}</p>
+           <p style="margin: 0">{{ selectedType.label }}</p>
+           <p data-testid="file-destination" style="margin: 0; overflow-wrap: anywhere">{{ m.fileDestination }}</p>
+           <p v-if="!m.isPrivate" style="margin: 0">Der Bericht wird als Entwurf gespeichert. Sie reichen ihn separat ein.</p>
+         </div>
+         <div v-if="m.file" class="actions">
+           <button type="button" class="button primary" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" data-testid="file-upload"
+                   :disabled="!selectedType || !m.canUpload" @click="c.sendFile()">{{ m.uploadLabel }}</button>
+           <button type="button" class="button quiet" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" data-testid="file-cancel"
+                   :disabled="!m.canCancelFile" @click="cancelSelection">Abbrechen</button>
+         </div>
+         <div v-else class="actions">
+           <button ref="fileChooseButton" type="button" class="button primary" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)"
+                   :disabled="!selectedType || !m.canSelectFile" @click="filePicker?.click()">Datei auswählen</button>
+           <button type="button" class="button quiet" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" data-testid="file-back"
+                   :disabled="!m.canSwitchMode" @click="backToRecorder">Zurück zur Aufnahme</button>
+         </div>
+       </div>
+       <div v-if="m.privateSaved && m.created" data-testid="created" style="display: grid; justify-items: center; gap: var(--ui-space-2)">
+         <span class="sr-only" data-testid="created-id">{{ m.created.dictationId }}</span>
+         <p role="status" data-testid="private-saved" style="margin: 0; font-size: 1.25rem; font-weight: 650">{{ c.text.privateSaved }}</p>
+         <a v-if="!recorderOnly" href="#/diktat" data-testid="open-created" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); display: inline-flex; align-items: center; text-decoration: underline" @click.prevent="c.openCreated()">Aufnahme öffnen</a>
+         <a v-if="!recorderOnly" href="#/neu" data-testid="another" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); display: inline-flex; align-items: center; text-decoration: underline" @click.prevent="c.another()">{{ c.text.another }}</a>
+       </div>
+       <div v-else-if="m.created && !m.isPrivate" data-testid="created">
+         <p v-if="m.showStatusBySend" role="status" aria-live="polite" tabindex="-1" data-testid="status" style="margin: 0 0 var(--ui-space-2)">{{ m.message }}</p>
+         <p v-if="m.draft && !m.sendPreview && m.phase === 'sent' && m.plannedDestination"
+            data-testid="send-destination" style="margin: 0; overflow-wrap: anywhere">{{ m.plannedDestination }}</p>
+         <draft-send-fields v-if="m.draft && !m.sendPreview && !['retryPending', 'submitted', 'notDraft'].includes(m.phase)" :m="m" :c="c" @reload="reloadDraft" />
+         <required-categories v-if="!m.sendPreview && m.categories.length && (m.canSubmit || m.phase === 'checkingTarget')"
+                              :items="m.categories" :disabled="!m.canSelectCategory" @select="c.selectCategory" />
+         <details v-if="m.canSubmit && !m.sendPreview && !m.retryingTake" class="draft-protection" style="margin-bottom: var(--ui-space-3); text-align: left">
+           <summary style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); cursor: pointer; align-content: center">Diktat-Schutz (optional)</summary>
+           <component :is="Protection" ref="protection" :key="m.created.dictationId"
+                      :client="client" :dictation-id="m.created.dictationId" />
+         </details>
+         <span class="sr-only" data-testid="created-id">{{ m.created.dictationId }}</span>
+         <template v-if="!m.privateTake && !m.sendPreview">
+   <details v-if="!recorderOnly" data-testid="recipient-audience"
+            style="text-align: left; width: 100%; margin-bottom: var(--ui-space-3); overflow-wrap: anywhere">
+     <summary class="focus-visible:outline focus-visible:outline-2 focus-visible:outline-ui-text"
+              style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); cursor: pointer; align-content: center">Wer sieht Ton und Text?</summary>
+     <div style="margin-top: var(--ui-space-3)">
+       <p v-if="m.draftVisibility && m.sendPreview" style="margin: 0 0 var(--ui-space-2)">{{ m.draftVisibility }}</p>
+       <template v-if="m.audience?.length">
+         <p v-if="m.submittedVisibility" data-testid="submitted-visibility" style="margin: 0">{{ m.submittedVisibility }}</p>
+         <p v-else style="margin: 0">Aktuell bestätigte Zugriffe für das gewählte Ziel</p>
+         <ul style="margin: var(--ui-space-2) 0; padding-inline-start: var(--ui-space-6); list-style: disc">
+           <li v-for="(entry, index) in m.audience" :key="index">
+             <strong>{{ entry.name }}</strong><template v-if="entry.teams.length"> ({{ entry.teams.join(', ') }})</template>
+             · {{ entry.audio && entry.text ? 'Ton und Text' : entry.audio ? 'Ton' : 'Text' }}
+           </li>
+         </ul>
+       </template>
+       <p v-else style="margin: 0">{{ c.text.audienceUnknown }}</p>
+     </div>
+   </details></template>
+         <p v-if="!recorderOnly" role="status" data-testid="default-notice" style="margin: 0">{{ m.defaultNotice }}</p>
+         <div v-if="m.sendPreview" data-testid="send-preview" style="display: grid; gap: var(--ui-space-3); margin-bottom: var(--ui-space-3)">
+           <h2 ref="previewHeading" tabindex="-1" style="margin: 0">Diktat einreichen</h2>
+           <p v-if="m.sendPreview.default_label" style="margin: 0; overflow-wrap: anywhere">
+             Vorgabe <strong data-testid="send-default">{{ m.sendPreview.default_label }}</strong>
+           </p>
+           <p v-else style="margin: 0">{{ c.text.targetUnavailable }}</p>
+           <template v-if="m.sendPreview.options.length">
+             <label for="crv-send-target" style="text-align: left">{{ m.sendPreview.default_label ? 'Anderes Ziel wählen' : 'Ziel wählen' }}</label>
+             <select id="crv-send-target" :value="m.selectedTarget" :disabled="m.retrySend || m.savingDefault || m.phase === 'submitting'"
+                     @change="c.selectTarget(Number($event.target.value))" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); border-color: var(--ui-text-muted); min-width: 0">
+               <option :value="-1" :disabled="!m.sendPreview.default_label">{{ m.sendPreview.default_label ? 'Vorgabe verwenden' : 'Bitte wählen' }}</option>
+               <option v-for="(target, index) in m.sendPreview.options" :key="index" :value="index">{{ target.label }}</option>
+             </select>
+           </template>
+           
+   <details v-if="!recorderOnly" data-testid="recipient-audience"
+            style="text-align: left; width: 100%; margin-bottom: var(--ui-space-3); overflow-wrap: anywhere">
+     <summary class="focus-visible:outline focus-visible:outline-2 focus-visible:outline-ui-text"
+              style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); cursor: pointer; align-content: center">Wer sieht Ton und Text?</summary>
+     <div style="margin-top: var(--ui-space-3)">
+       <p v-if="m.draftVisibility && m.sendPreview" style="margin: 0 0 var(--ui-space-2)">{{ m.draftVisibility }}</p>
+       <template v-if="m.audience?.length">
+         <p v-if="m.submittedVisibility" data-testid="submitted-visibility" style="margin: 0">{{ m.submittedVisibility }}</p>
+         <p v-else style="margin: 0">Aktuell bestätigte Zugriffe für das gewählte Ziel</p>
+         <ul style="margin: var(--ui-space-2) 0; padding-inline-start: var(--ui-space-6); list-style: disc">
+           <li v-for="(entry, index) in m.audience" :key="index">
+             <strong>{{ entry.name }}</strong><template v-if="entry.teams.length"> ({{ entry.teams.join(', ') }})</template>
+             · {{ entry.audio && entry.text ? 'Ton und Text' : entry.audio ? 'Ton' : 'Text' }}
+           </li>
+         </ul>
+       </template>
+       <p v-else style="margin: 0">{{ c.text.audienceUnknown }}</p>
+     </div>
+   </details>
+           <div class="actions" style="justify-content: center">
+             <button v-if="m.sendPreview.default_label || m.sendPreview.options.length" type="button" class="button primary"
+                     style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" data-testid="confirm-send" :aria-keyshortcuts="shortcuts.send" :disabled="!m.canConfirm" @click="c.submit()">{{ m.retrySend && m.phase !== 'submitting' ? 'Erneut einreichen' : 'Jetzt einreichen' }}</button>
+             <button v-if="!m.retrySend" type="button" class="button quiet" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)"
+                     :disabled="m.phase === 'submitting' || m.savingDefault" @click="c.cancelSubmit()">{{ c.text.cancel }}</button>
+           </div>
+           <div v-if="!recorderOnly && m.sendPreview.options.length && !m.retrySend" class="actions" role="group"
+                aria-label="Standard für künftige Diktate" style="justify-content: center; padding-top: var(--ui-space-3); border-top: 1px solid var(--ui-border)">
+             <button type="button" class="button quiet" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" :disabled="!m.canSaveDefault" @click="c.saveRecipientDefault()">Als Standard speichern</button>
+           </div>
+         </div>
+         <fieldset class="actions" :disabled="protecting()" style="justify-content: center; border: 0; padding: 0; margin: 0; min-inline-size: 0">
+           <button v-if="!m.privateTake && !m.sendPreview && !['submitted', 'notDraft'].includes(m.phase)" ref="submitOpener"
+                   type="button" class="button primary" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" data-testid="submit-draft" :aria-keyshortcuts="shortcuts.send" :disabled="!m.canSubmit || m.categoriesLoading"
+                   @click="c.prepareSubmit()">{{ recorderOnly ? 'Senden' : c.text.submit }}</button>
+           <a v-if="!recorderOnly" href="#/diktat" data-testid="open-created" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); display: inline-flex; align-items: center; text-decoration: underline" @click.prevent="c.openCreated()">{{ m.mode === 'file' ? c.text.open : 'Diktat öffnen' }}</a>
+           <template v-if="!recorderOnly && !m.sendPreview && m.phase !== 'checkingTarget'">
+             <button v-if="m.mode === 'file'" type="button" class="button" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" data-testid="to-worklist" @click="c.toWorklist()">{{ c.text.toWorklist }}</button>
+             <button type="button" class="button" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" data-testid="another" :disabled="m.draft?.saving || m.draft?.loading" @click="c.another()">{{ c.text.title }}</button>
+           </template>
+         </fieldset>
+       </div>
+     <div v-if="m.mode === 'record'" style="margin-block-start: var(--ui-space-3); font-size: .875rem">
+       <button v-if="!m.created && m.handmic.available" type="button" class="button quiet" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)" data-testid="handmic-pair"
+               :disabled="!m.authorized || !m.handmic.canPair" @click="c.handmic.pair()">{{ c.text.pairHandmic }}</button>
+       <p role="status" aria-live="polite" data-testid="handmic-status" style="margin: 0">{{ m.handmic.message }}</p>
+     </div>
+     <div v-if="m.canSaveRecording" style="margin-top: var(--ui-space-3)">
+       <button type="button" class="button" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px); width: 100%" data-testid="rec-save-draft" @click="c.saveRecording()">
+         {{ m.phase === 'review' ? c.text.upload : c.text.retrySave }}
+       </button>
+     </div>
+     <div v-if="!recorderOnly && !m.isPrivate && m.editableDraftId" class="actions" style="justify-content: center; margin-top: var(--ui-space-3)">
+       <button ref="audioEditButton" type="button" class="button" style="min-height: 2.75rem; min-block-size: max(2.75rem, 48px)"
+               data-testid="edit-created-audio" @click="openAudioEdits">Audio bearbeiten</button>
+     </div>
+   </div>
+ </section>
 ❯ tests/clinic/ui/p04-submit-draft.test.js:90:36
     88|         expect(controller.model()).toMatchObject({ canSubmit: true, cr…
     89|         expect(RECORDING_TEMPLATE).toContain(':dictation-id="m.created…
     90|         expect(RECORDING_TEMPLATE).toContain('v-if="m.canSubmit && !m.…
       |                                    ^
     91| 
     92|         let confirmSend;
⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[4/7]⎯
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
AssertionError: expected 'const { createApp, ref, shallowRef, r…' to contain 'currentView.value = \'clinic-detail\''
- Expected
+ Received
- currentView.value = 'clinic-detail'
+ const { createApp, ref, shallowRef, reactive, computed, onMounted, onUnmounted, watch, nextTick } = Vue;
+
+ // Import composables
+ import { useRecordings } from './modules/composables/recordings.js';
+ import { resolveInitialSort } from './modules/utils/sort-preference.js';
+ import { useUpload } from './modules/composables/upload.js';
+ import { clinicRecordingFormats, useAudio } from './modules/composables/audio.js';
+ import { useRecorderOnly, useUI } from './modules/composables/ui.js';
+ import { useUiTheme } from './modules/composables/ui-theme.js';
+ import { useModals } from './modules/composables/modals.js';
+ import { useReprocess } from './modules/composables/reprocess.js';
+ import { useTranscription } from './modules/composables/transcription.js';
+ import { useFindReplace } from './modules/composables/find-replace.js';
+ import { useAsrEditor } from './modules/composables/asr-editor.js';
+ import { createAsrEditorPane } from './modules/asr-editor/pane.js';
+ import { createAsrEditorTimeline } from './modules/asr-editor/timeline.js';
+ import { useSpeakers } from './modules/composables/speakers.js';
+ import { useSpeakerModal } from './modules/composables/speaker-modal.js';
+ import { useChat } from './modules/composables/chat.js';
+ import { createChatThreads, clearThreadsOnSignOut, threadKey } from './modules/composables/chat-threads.js';
+ import { useTags } from './modules/composables/tags.js';
+ import { usePWA } from './modules/composables/pwa.js';
+ import { useNotifications } from './modules/composables/notifications.js';
+ import { scrollSegmentIntoView, useTranscriptView } from './modules/composables/transcript-view.js';
+ import { segmentRuns } from './modules/utils/transcript-window.js';
+ import { hasSpeakerLabels } from './modules/utils/speaker-labels.js';
+ import { useBulkSelection } from './modules/composables/bulk-selection.js';
+ import { useBulkOperations } from './modules/composables/bulk-operations.js';
+ import { useFolders } from './modules/composables/folders.js';
+ import { usePhoneLayout } from './modules/composables/phone-layout.js';
+ import { useAppShortcuts } from './modules/composables/shortcuts.js';
+
+ // Import utilities
+ import { placeToasts, showToast } from './modules/utils/toast.js';
+ import { getContrastTextColor } from './modules/utils/colors.js';
+ import { labelPathForFilter, parseLabelPath } from './modules/utils/label-links.js';
+ import { buildVariableList } from './modules/utils/prompt-variables.js';
+ import {
+     MAX_PROMPT_LENGTH as REGEN_MAX_PROMPT_LENGTH, groupStartFrom, normalizePrompt, optionLabel,
+     promptsDiffer, runVariables, saveLabel, sourceLabel,
+ } from './modules/utils/regenerate-summary.js';
+ import { errorTextMatches } from './modules/utils/error-patterns.js';
+ import { cancelResult, clockOffsetMs, parseServerInstant as parseQueueInstant, queueFieldsFromJob, settledCancels } from './modules/utils/queue-data.js';
+ import {
+     cancelNeedsConfirm, finishedAgo, formatElapsed, groupQueueItems, queueSummary as summarizeQueue,
+     rowMark, rowProgress, stageLabel, summaryParts,
+ } from './modules/utils/queue-view.js';
+ import { canCancelUpload } from './modules/utils/upload-cancel.js';
+ import { installCloseOutside } from './modules/utils/close-outside.js';
+ import { installTabsBarFit } from './modules/utils/tabs-bar-fit.js';
+ import {
+     detectPlatform,
+     getAudioCapabilities,
+     enumerateVirtualAudioDevices,
+     normalizeAudioInputDevices
+ } from './modules/utils/platform.js';
+
+ // Number of speaker colors available in CSS (must match styles.css)
+ const SPEAKER_COLOR_COUNT = 16;
+
+ // Parse transcription text to detect if it's an error message
+ // Remove ANSI terminal colour codes (real ESC or the literal  form that
+ // survives JSON) that some ASR runtimes inject into error bodies. Cleans errors
+ // already stored in the database at display time, complementing the backend
+ // which strips them before storing new ones.
+ const stripAnsi = (s) => typeof s === 'string'
+     ? s.replace(/(?:\x1b|\\x1b|\\u001b)\[[0-9;]*m/g, '')
+     : s;
+
+ const parseTranscriptionError = (text) => {
+     if (!text) return null;
+
+     // Check for JSON-formatted error from backend
+     if (text.startsWith('ERROR_JSON:')) {
+         try {
+             const jsonStr = text.substring(11);
+             const data = JSON.parse(jsonStr);
+             const _t = (key, fb) => (window.i18n && window.i18n.t) ? window.i18n.t(key) : fb;
+             // A canceled first transcription (src/services/job_cancel.py): not
+             // an error, and worded in the language of the interface
+             if (data.y === 'canceled') {
+                 return {
+                     title: _t('errors.canceledTitle', data.t || 'Processing canceled'),
+                     message: _t('errors.canceledMessage', data.m || ''),
+                     guidance: _t('errors.canceledGuidance', data.g || ''),
+                     icon: data.i || 'fa-ban',
+                     type: 'canceled',
+                     level: 'info',
+                     isKnown: true,
+                     technical: ''
+                 };
+             }
+             return {
+                 title: data.t || _t('errors.fallbackTitle', 'Error'),
+                 message: stripAnsi(data.m) || _t('errors.fallbackMessage', 'Something went wrong.'),
+                 guidance: data.g || '',
+                 icon: data.i || 'fa-exclamation-circle',
+                 type: data.y || 'unknown',
+                 isKnown: data.k || false,
+                 technical: stripAnsi(data.d || '')
+             };
+         } catch (e) {
+             console.error('Failed to parse error JSON:', e);
+         }
+     }
+
+     // Check for legacy error format
+     const errorPrefixes = [
+         'Transcription failed:',
+         'Processing failed:',
+         'ASR processing failed:',
+         'Audio extraction failed:'
+     ];
+
+     for (const prefix of errorPrefixes) {
+         if (text.startsWith(prefix)) {
+             return parseUnformattedError(text);
+         }
+     }
+
+     return null;
+ };
+
+ // Parse unformatted error messages and make them user-friendly
+ const parseUnformattedError = (text) => {
+     const _t = (key, fb) => (window.i18n && window.i18n.t) ? window.i18n.t(key) : fb;
+     text = stripAnsi(String(text));
+     const lowerText = text.toLowerCase();
+
+     // Known error patterns
+     const patterns = [
+         {
+             // Same list as the no-speech entry of ERROR_PATTERNS in src/utils/error_formatting.py.
+             patterns: [/\bno_speech\b/, /no (?:recognized |recognised |usable )?speech (?:was )?detected/, 'asr_response_have_no_words'],
+             title: _t('errors.noSpeechTitle', 'No speech detected'),
+             message: _t('errors.noSpeechMessage', 'No recognizable speech was found in this recording.'),
+             guidance: _t('errors.noSpeechGuidance', 'Check that the microphone is not muted, the correct input device was selected, and the audio volume is adequate, then record or upload the audio again.'),
+             icon: 'fa-microphone-slash',
+             type: 'no_speech'
+         },
+         {
+             patterns: ['maximum content size limit', 'file too large', '413', 'payload too large', 'exceeded'],
+             title: _t('errors.fileTooLargeTitle', 'File too large'),
+             message: _t('errors.fileTooLargeMessage', 'The file is over the transcription service\'s size limit.'),
+             guidance: _t('errors.fileTooLargeGuidance', 'Enable audio chunking in your admin settings, or compress the audio file before uploading. If chunking is already enabled the file may still exceed the per-chunk limit.'),
+             icon: 'fa-file-audio',
+             type: 'size_limit'
+         },
+         {
+             patterns: ['timed out', 'timeout', 'deadline exceeded'],
+             title: _t('errors.processingTimeout', 'Processing timeout'),
+             message: _t('errors.processingTimeoutMessage', 'The transcription took too long to complete.'),
+             guidance: _t('errors.processingTimeoutGuidance', 'This can happen with very long recordings. Try splitting the audio into smaller parts.'),
+             icon: 'fa-clock',
+             type: 'timeout'
+         },
+         {
+             patterns: ['401', 'unauthorized', 'invalid api key', 'authentication failed', 'incorrect api key'],
+             title: _t('errors.authenticationError', 'Authentication error'),
+             message: _t('errors.authenticationErrorMessage', 'The transcription service\'s API key was rejected.'),
+             guidance: _t('errors.authenticationErrorGuidance', 'Check that the API key is correct and has not expired.'),
+             icon: 'fa-key',
+             type: 'auth'
+         },
+         {
+             patterns: ['rate limit', 'too many requests', '429', 'quota exceeded'],
+             title: _t('errors.rateLimitExceeded', 'Rate limit exceeded'),
+             message: _t('errors.rateLimitExceededMessage', 'Too many requests were sent to the transcription service.'),
+             guidance: _t('errors.rateLimitExceededGuidance', 'Wait a few minutes and try reprocessing.'),
+             icon: 'fa-hourglass-half',
+             type: 'rate_limit'
+         },
+         {
+             patterns: ['connection refused', 'connection reset', 'could not connect', 'network unreachable'],
+             title: _t('errors.connectionError', 'Connection error'),
+             message: _t('errors.connectionErrorMessage', 'Couldn\'t connect to the transcription service.'),
+             guidance: _t('errors.connectionErrorGuidance', 'Check your connection and that the transcription service is running.'),
+             icon: 'fa-wifi',
+             type: 'connection'
+         },
+         {
+             patterns: ['503', '502', '500', 'service unavailable', 'server error', 'internal server error'],
+             title: _t('errors.serviceUnavailable', 'Service unavailable'),
+             message: _t('errors.serviceUnavailableMessage', 'The transcription service is temporarily unavailable.'),
+             guidance: _t('errors.serviceUnavailableGuidance', 'Usually temporary. Try again in a few minutes.'),
+             icon: 'fa-server',
+             type: 'service_error'
+         },
+         {
+             patterns: ['invalid file format', 'unsupported format', 'could not decode', 'corrupt', 'not valid audio', 'invalid data found when processing input'],
+             title: _t('errors.invalidAudioFormat', 'Invalid audio format'),
+             message: _t('errors.invalidAudioFormatMessage', 'The audio file format is not supported or the file may be corrupted.'),
+             guidance: _t('errors.invalidAudioFormatGuidance', 'Try converting the audio to MP3 or WAV format before uploading.'),
+             icon: 'fa-file-audio',
+             type: 'format'
+         },
+         {
+             patterns: ['audio extraction failed', 'ffmpeg failed', 'no audio stream'],
+             title: _t('errors.audioExtractionFailed', 'Audio extraction failed'),
+             message: _t('errors.audioExtractionFailedMessage', 'Couldn\'t extract audio from the uploaded file.'),
+             guidance: _t('errors.audioExtractionFailedGuidance', 'Try converting the file to a standard audio format (MP3, WAV) before uploading.'),
+             icon: 'fa-file-video',
+             type: 'extraction'
+         }
+     ];
+
+     // Check patterns
+     for (const pattern of patterns) {
+         for (const p of pattern.patterns) {
+             if (errorTextMatches(lowerText, p)) {
+                 return {
+                     title: pattern.title,
+                     message: pattern.message,
+                     guidance: pattern.guidance,
+                     icon: pattern.icon,
+                     type: pattern.type,
+                     isKnown: true,
+                     technical: text
+                 };
+             }
+         }
+     }
+
+     // Unknown error - clean it up
+     let cleanMessage = text;
+     for (const prefix of ['Transcription failed:', 'Processing failed:', 'Error:', 'ASR processing failed:']) {
+         if (cleanMessage.startsWith(prefix)) {
+             cleanMessage = cleanMessage.substring(prefix.length).trim();
+         }
+     }
+
+     // Truncate if too long
+     if (cleanMessage.length > 200) {
+         cleanMessage = cleanMessage.substring(0, 200) + '...';
+     }
+
+     return {
+         title: _t('errors.processingError', 'Processing error'),
+         message: cleanMessage,
+         guidance: _t('errors.processingErrorGuidance', 'Try reprocessing the recording.'),
+         icon: 'fa-exclamation-circle',
+         type: 'unknown',
+         isKnown: false,
+         technical: text
+     };
+ };
+
+ // Wait for the DOM to be fully loaded before mounting the Vue app
+ document.addEventListener('DOMContentLoaded', async () => {
+     installCloseOutside();
+     installTabsBarFit();
+     // Initialize i18n before creating Vue app (if not already initialized)
+     try {
+         if (window.i18n && !window.i18n.currentLocale) {
+             const appElement = document.getElementById('app');
+             const userLang = appElement?.dataset.userLanguage || localStorage.getItem('preferredLanguage') || 'en';
+
+             // Add timeout to prevent indefinite waiting
+             await Promise.race([
+                 window.i18n.init(userLang),
+                 new Promise((resolve) => setTimeout(resolve, 3000))
+             ]);
+
+             console.log('i18n initialized with language:', userLang);
+         } else if (window.i18n && window.i18n.currentLocale) {
+             console.log('i18n already initialized with language:', window.i18n.currentLocale);
+         }
+     } catch (error) {
+         console.error('Error initializing i18n:', error);
+         // Continue anyway with fallback translations
+     }
+
+     // Clinic worklist (CLINIC_MODE only). The flag is the data-clinic-mode
+     // attribute on #app; with it off nothing from static/js/clinic/ is loaded.
+     // One api-client is shared by every clinic view on this page.
+     let clinicWorklist = null;
+     const appRootElement = document.getElementById('app');
+     const clinicMode = appRootElement?.dataset?.clinicMode === 'True';
+     if (clinicMode) {
+         await window.SpeakrServiceWorker?.ready;
+         try {
+             const [{ createClinicApiClient }, { registerWorklistView }, { registerResourcesView }, { registerCorrectionView, resolveClinicOpenTarget }, { registerRecordingsView, createRecordingsMemory }, { readStartSelection }, recorderOnlyModule] = await Promise.all([
+                 import('./clinic/api-client.js'),
+                 import('./clinic/compose-worklist.js'),
+                 import('./clinic/compose-resources.js'),
+                 import('./clinic/compose-correction.js'),
+                 import('./clinic/compose-recordings.js'),
+                 import('./clinic/selection-ui.js'),
+                 import('./clinic/recorder-only.js'),
+             ]);
+             const client = createClinicApiClient();
+             clinicWorklist = {
+                 registerWorklistView,
+                 registerResourcesView,
+                 registerCorrectionView,
+                 resolveClinicOpenTarget,
+                 registerRecordingsView,
+                 createRecordingsMemory,
+                 recorderOnlyModule,
+                 client,
+                 openRecordingsClient: createClinicApiClient(),
+                 startSelection: readStartSelection(client, !appRootElement.dataset.clinicCaseView
+                     && ['', '#/aufnahmen'].includes(window.location.hash)),
+                 user: { id: appRootElement.dataset.currentUserId, name: appRootElement.dataset.currentUserName, role: appRootElement.dataset.clinicRole || 'author' },
+             };
+             // V8 dictation views (v8-70)
+             const [{ registerDetailView }, { registerReviewView }, { registerOutputView }, { registerJobsView }, { registerActivityView }] = await Promise.all([
+                 import('./clinic/compose-detail.js'),
+                 import('./clinic/compose-review.js'),
+                 import('./clinic/compose-output.js'),
+                 import('./clinic/compose-jobs.js'),
+                 import('./clinic/compose-activity.js'),
+             ]);
+             clinicWorklist.registerDictationViews = (vueApp) => {
+                 registerDetailView(vueApp);
+                 registerReviewView(vueApp);
+                 registerOutputView(vueApp);
+                 registerJobsView(vueApp);
+                 registerActivityView(vueApp);
+             };
+             // end V8 dictation views (v8-70)
+         } catch (error) {
+             console.error('[Clinic] Worklist view could not be loaded:', error);
+         }
+     }
+
+     // V8 menu views (v8-71): the menu-level views and their helpers (CLINIC_MODE only).
+     let clinicMenu = null;
+     if (clinicWorklist) {
+         try {
+             const [{ registerRecordingView }, { registerLiveView }, { registerArchiveView }, { registerImportView },
+                 { registerSettingsView }, { registerOfflineView }, { createTooltip }, { getUploadCsrfToken },
+                 { registerAdminPoolsView }, { registerAuthorsView }, { registerUsersView }, { registerVocabularyView },
+                 { registerCommandsTemplatesView }, { registerAsrProfilesView }, { createClinicRecorder, postClinicUpload },
+                 { createManagedRecorderDrafts }, { registerLiveDraftPicker }] = await Promise.all([
+                 import('./clinic/compose-recording.js'),
+                 import('./clinic/compose-live.js'),
+                 import('./clinic/compose-archive.js'),
+                 import('./clinic/compose-import.js'),
+                 import('./clinic/compose-settings.js'),
+                 import('./clinic/compose-offline.js'),
+                 import('./clinic/tooltip.js'),
+                 import('./modules/csrf.js'),
+                 // V8 Verwaltung views (v8-114)
+                 import('./clinic/compose-admin-pools.js'),
+                 import('./clinic/compose-authors.js'),
+                 import('./clinic/compose-users.js'),
+                 import('./clinic/compose-vocabulary.js'),
+                 import('./clinic/compose-commands-templates.js'),
+                 import('./clinic/compose-asr-profiles.js'),
+                 import('./clinic/recorder-phases-ui.js'),
+                 import('./clinic/managed-recorder-drafts.js'),
+                 import('./clinic/live-drafts-ui.js'),
+             ]);
+             clinicMenu = {
+                 register: [registerRecordingView, registerLiveView, registerLiveDraftPicker, registerArchiveView, registerImportView, registerSettingsView, registerOfflineView,
+                     registerAdminPoolsView, registerAuthorsView, registerUsersView, registerVocabularyView, registerCommandsTemplatesView, registerAsrProfilesView],
+                 createTooltip,
+                 getUploadCsrfToken,
+                 createClinicRecorder,
+                 postClinicUpload,
+                 createManagedRecorderDrafts,
+             };
+         } catch (error) {
+             console.error('[Clinic] Menu views could not be loaded:', error);
+         }
+     }
+     // end V8 menu views (v8-71)
+
+     // V8 Verwaltung views (v8-114): the same-origin client for the admin routes outside /api/clinic/v1 (/admin/users and
+     // /api/admin/clinic/training/*), same call shape as the clinic client; it is the client templates/admin.html builds for the
+     // Klinik tab. Only the Verwaltung views use it (CLINIC_MODE only).
+     function createClinicAdminClient(getCsrfToken) {
+         let controllers = new Set();
+         const OUTCOME = { 400: 'validation', 422: 'validation', 401: 'permission', 403: 'permission', 409: 'conflict', 412: 'conflict' };
+         const MESSAGE = { permission: 'Keine Berechtigung für diese Aktion.', validation: 'Die Eingabe ist ungültig.', conflict: 'Der Stand ist veraltet.', network: 'Die Verbindung ist fehlgeschlagen.', cancelled: 'Die Anfrage wurde abgebrochen.', UNKNOWN: 'Das Ergebnis ist unbekannt.' };
+         const row = (outcome, status, code, data) => Object.assign({ outcome, status, code: code || null, correlationId: null, message: MESSAGE[outcome] || '' }, outcome === 'ok' ? { data } : {});
+         async function request(path, options) {
+             const opts = options || {};
+             if (typeof path !== 'string' || !path.startsWith('/admin/') || /:\/\/|\/\/|\.\.|\\/.test(path)) return row('validation', null, 'INVALID_PAYLOAD');
+             const url = path.startsWith('/admin/clinic/') ? '/api' + path : path;
+             const method = String(opts.method || 'GET').toUpperCase();
+             const unsafe = method !== 'GET' && method !== 'HEAD';
+             const controller = new AbortController();
+             controllers.add(controller);
+             try {
+                 const headers = { Accept: 'application/json' };
+                 if (unsafe) { const token = await getCsrfToken(); headers['X-CSRFToken'] = token; headers['X-CSRF-Token'] = token; }
+                 const init = { method, credentials: 'same-origin', cache: 'no-store', headers, signal: controller.signal };
+                 if (unsafe && opts.body !== undefined) { headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(opts.body); }
+                 const response = await (window.originalFetch || window.fetch)(url, init);
+                 const text = await response.text();
+                 let data = null;
+                 try { data = text ? JSON.parse(text) : null; } catch (e) { if (response.ok) return row('UNKNOWN', response.status, 'UNKNOWN'); }
+                 if (response.ok) return row('ok', response.status, null, data);
+                 const code = data && typeof data.code === 'string' && /^[A-Za-z0-9_]{1,80}$/.test(data.code) ? data.code : null;
+                 return row(OUTCOME[response.status] || (response.status >= 500 || response.status === 408 || response.status === 429 ? 'network' : 'UNKNOWN'), response.status, code);
+             } catch (error) {
+                 return error && error.name === 'AbortError' ? row('cancelled', null, 'CANCELLED') : row('network', null, 'NETWORK');
+             } finally {
+                 controllers.delete(controller);
+             }
+         }
+         function switchContext() { controllers.forEach((c) => c.abort()); controllers = new Set(); }
+         return { request, switchContext };
+     }
+     // The authors page reads the account list (/admin/users) and the pools (/pools) through one client: a call to /admin/... goes to the
+     // admin client, every other call to the clinic client.
+     function createClinicRoutingClient(clinicClient, adminClient) {
+         const target = (path) => (typeof path === 'string' && path.startsWith('/admin/') ? adminClient : clinicClient);
+         return {
+             request: (path, options) => target(path).request(path, options),
+             command: (...args) => clinicClient.command(...args),
+             switchContext: (...args) => { clinicClient.switchContext(...args); adminClient.switchContext(...args); },
+         };
+     }
+     // end V8 Verwaltung views (v8-114)
+
+     // CSRF Token Integration with Vue.js
+     const csrfToken = ref(document.querySelector('meta[name="csrf-token"]')?.getAttribute('content'));
+
+     // The service worker is registered by js/service-worker-client.js, which
+     // every signed-in page loads.
+
+     // Escapes text placed into the help markup returned by helpCode/helpLink.
+     const escapeHelpHtml = (text) => String(text)
+         .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
+
+     // Create a safe t function that's always available
+     const safeT = (key, params = {}) => {
+         if (!window.i18n || !window.i18n.t) {
+             return key;
+         }
+         return window.i18n.t(key, params);
+     };
+
+     let registerSwitchDraft;
+     const app = createApp({
+         setup() {
+             // =========================================================================
+             // STATE DECLARATIONS - All reactive state stays here for proper reactivity
+             // =========================================================================
+
+             // --- Core State ---
+             // Initial view is null (the recordings list / empty state).
+             // Was 'upload' which made the old full-screen upload view the
+             // landing surface; now that upload is a modal, defaulting to
+             // null lets the user land on their recordings list and open
+             // the modal explicitly via the New Recording button.
+             // In clinic mode the worklist ('clinic-worklist') is the landing view.
+             // The clinic shell has two primary tabs and keeps its view in the URL hash:
+             // 'clinic-recordings' (Aufnahmen, landing view), 'clinic-worklist' (Arbeitsliste),
+             // 'clinic-resources' (header menu) and 'clinic-correction' (#/diktat/<ID>).
+             const CLINIC_VIEW_HASH = {
+                 'clinic-recordings': '#/aufnahmen',
+                 'clinic-worklist': '#/arbeitsliste',
+                 'clinic-resources': '#/ressourcen',
+             };
+             // V8 dictation views (v8-70): views of one opened dictation; the id is state, never part of the URL.
+             const CLINIC_DICTATION_HASH = {
+                 'clinic-detail': '#/diktat/details',
+                 'clinic-review': '#/diktat/pruefen',
+                 'clinic-output': '#/diktat/ausgabe',
+                 'clinic-jobs': '#/diktat/verarbeitung',
+                 'clinic-activity': '#/diktat/verlauf',
+             };
+             const CLINIC_DICTATION_LINKS = [
+                 { view: 'clinic-detail', label: 'Details' },
+                 { view: 'clinic-review', label: 'Prüfen und Freigeben' },
+                 { view: 'clinic-output', label: 'Ausgabe' },
+                 { view: 'clinic-jobs', label: 'Verarbeitung' },
+                 { view: 'clinic-activity', label: 'Verlauf' },
+             ];
+             // end V8 dictation views (v8-70)
+             // V8 menu views (v8-71): hash routes of the menu-level views (CLINIC_MODE only).
+             const CLINIC_MENU_VIEWS = ['clinic-recording', 'clinic-live', 'clinic-archive', 'clinic-import', 'clinic-settings', 'clinic-offline'];
+             if (clinicWorklist) {
+                 Object.assign(CLINIC_VIEW_HASH, {
+                     'clinic-recording': '#/neu',
+                     'clinic-live': '#/live',
+                     'clinic-archive': '#/archiv',
+                     'clinic-import': '#/import',
+                     'clinic-settings': '#/einstellungen',
+                     'clinic-offline': '#/offline',
+                 });
+             }
+             // end V8 menu views (v8-71)
+             // V8 Verwaltung views (v8-114): the administration pages as views of the clinic shell. The probe is the rule of
+             // templates/admin.html: a GET the API authorises; a page is withheld when it answers 403. 'admin' marks the
+             // probes that reach the routes outside /api/clinic/v1.
+             const CLINIC_ADMIN_VIEWS = [
+                 { view: 'clinic-admin-pools', hash: '#/verwaltung/schreibkraefte-pools', label: 'Schreibkräfte-Pools', tag: 'clinic-admin-pools-view', probe: '/pool-admin/pools' },
+                 { view: 'clinic-admin-authors', hash: '#/verwaltung/diktierende', label: 'Diktierende und Autorenpools', tag: 'clinic-authors-view', probe: '/admin/users', admin: true },
+                 { view: 'clinic-admin-users', hash: '#/verwaltung/benutzer', label: 'Benutzer und Rollen', tag: 'clinic-users-view', probe: '/admin/users', admin: true },
+                 { view: 'clinic-admin-vocabulary', hash: '#/verwaltung/wortschatz', label: 'Wortschatz', tag: 'clinic-vocabulary-view', probe: '/vocabulary/search?scope=user&q=&mode=contains&status=all' },
+                 { view: 'clinic-admin-commands', hash: '#/verwaltung/befehle-vorlagen', label: 'Sprachbefehle und Vorlagen', tag: 'clinic-commands-templates-view', probe: '/resources/commands' },
+                 { view: 'clinic-admin-asr', hash: '#/verwaltung/sprachprofile', label: 'ASR und Sprachprofile', tag: 'clinic-asr-profiles-view', probe: '/admin/clinic/training/schedule', admin: true },
+                 { view: 'clinic-admin-import', hash: '#/verwaltung/import', label: 'Dateien und Geräteimport', tag: 'clinic-import-view', probe: '/imports/intents' },
+                 { view: 'clinic-admin-jobs', hash: '#/verwaltung/verarbeitung', label: 'Verarbeitung', tag: 'clinic-jobs-view', probe: '/jobs/health' },
+                 { view: 'clinic-admin-activity', hash: '#/verwaltung/aktivitaet', label: 'Aktivität und Audit', tag: 'clinic-activity-view', probe: '/statistics/aggregates' },
+             ];
+             if (clinicWorklist && clinicMenu) {
+                 CLINIC_ADMIN_VIEWS.forEach((entry) => { CLINIC_VIEW_HASH[entry.view] = entry.hash; });
+             }
+             // Unified administration: for a site admin the Verwaltung hashes are served by /admin
+             // (deep link /admin#/<page>); the shell keeps its denied view for everyone else.
+             const recorderOnly = useRecorderOnly(clinicWorklist?.recorderOnlyModule.watchRecorderOnly);
+             const mobileView = (hash = window.location.hash) => clinicWorklist?.recorderOnlyModule.recorderOnlyView(
+                 recorderOnly.value, hash, Boolean(appRootElement?.dataset?.clinicCaseView));
+             const editorHash = '#/diktat';
+             const dictationUuid = /^[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}$/i;
+             const defaultClinicView = appRootElement?.dataset?.clinicCaseView ? 'clinic-worklist' : 'clinic-recordings';
+             const clinicOriginFor = (view) => ['clinic-worklist', 'clinic-live'].includes(view) ? view : 'clinic-recordings';
+             const isClinicDictationView = (view) => Object.hasOwn(CLINIC_DICTATION_HASH, view);
+             const clinicRouteFor = (hash, state = {}) => {
+                 const origin = clinicOriginFor(state.origin);
+                 const detail = Object.keys(CLINIC_DICTATION_HASH).find(view => CLINIC_DICTATION_HASH[view] === hash);
+                 if (detail && state.dictationId != null) return { view: detail, id: String(state.dictationId), origin,
+                      editorDetails: state.editorDetails === true };
+                 if (!detail && (hash === editorHash || hash.startsWith(editorHash + '/'))) {
+                     const id = hash.slice(editorHash.length + 1).toLowerCase();
+                     if (!dictationUuid.test(id)) return { view: 'clinic-editor-route-error', hash };
+                     const mode = state.dictationId === id && state.openMode === 'player' ? 'player' : 'correction';
+                     return { view: 'clinic-correction', id, origin, mode };
+                 }
+                 const view = hash === '#/aufnahme' ? 'clinic-recording'
+                     : Object.keys(CLINIC_VIEW_HASH).find(key => CLINIC_VIEW_HASH[key] === hash) || defaultClinicView;
+                 return { view };
+             };
+             const initialClinicRoute = clinicRouteFor(window.location.hash, window.history.state || {});
+             const initialMobileView = mobileView();
+             const initialEditorId = !initialMobileView && initialClinicRoute.view === 'clinic-correction' ? initialClinicRoute.id : null;
+             const currentView = ref(clinicWorklist ? initialMobileView || initialClinicRoute.view : null);
+             const clinicCorrectionId = ref(initialEditorId);
+             const clinicCorrectionVisible = computed(() => !recorderOnly.value && currentView.value === 'clinic-correction');
+             const clinicRecorderSurfaceOnly = computed(() => recorderOnly.value ||
+                 Boolean(clinicCorrectionId.value && currentView.value === 'clinic-recording'));
+             const clinicOpenMode = ref(initialClinicRoute.mode || 'correction');
+             const clinicDetailsOverEditor = computed(() => currentView.value === 'clinic-detail'
+                 && clinicCorrectionId.value !== null && clinicCorrectionId.value === clinicDictationId.value);
+             const clinicDictationId = ref(!initialMobileView && isClinicDictationView(initialClinicRoute.view) ? initialClinicRoute.id : null);
+             const clinicListMount = ref(null);
+             const clinicListReturn = shallowRef(null);
+             const clinicRecordingsMemory = clinicWorklist?.createRecordingsMemory();
+             const clinicOpenerByEntry = new Map();
+             const clinicExactByEntry = new Map();
+             const clinicExactTarget = shallowRef(null);
+             let clinicWorklistReturn = null;
+             let clinicInputVersion = 0;
+             const noteClinicInput = () => { clinicInputVersion += 1; };
+             // Names come from the row opened on this page and stay in memory.
+             const clinicOpenedRows = reactive(new Map());
+             const clinicCorrectionRow = computed(() => clinicOpenedRows.get(clinicCorrectionId.value) || {
+                 dictator: 'Nicht angegeben',
+                 pool: 'Nicht angegeben',
+             });
+             const clinicViewMount = ref(null);
+             const clinicLiveMount = ref(null);
+             const clinicOrigin = ref(initialClinicRoute.origin || defaultClinicView);
+             const clinicActiveTab = computed(() => (currentView.value === 'clinic-correction' || isClinicDictationView(currentView.value)
+                 ? clinicOrigin.value : currentView.value));
+             const clinicDictationViewActive = computed(() => isClinicDictationView(currentView.value));
+             const clinicDepartureDialog = ref(null);
+             let clinicCorrectionAdapter = null;
+             const registerClinicDeparture = (adapter) => {
+                 clinicCorrectionAdapter = adapter;
+                 return () => { if (clinicCorrectionAdapter === adapter) clinicCorrectionAdapter = null; };
+             };
+             // The correction view gets the user's permissions from the server.
+             let clinicOpenAttempt = 0;
+             watch([currentView, recorderOnly], () => { clinicOpenAttempt += 1; }, { flush: 'sync' });
+             const openClinicDictation = async (payload, source) => {
+                 if (recorderOnly.value || !clinicWorklist || typeof clinicWorklist.resolveClinicOpenTarget !== 'function') return;
+                 // Lists are mounted only on their own view, so currentView is the source.
+                 // The template stays @open="openClinicDictation"; the mount test matches that text.
+                 const view = typeof source === 'string' ? source : currentView.value;
+                 const target = clinicWorklist.resolveClinicOpenTarget(payload, { view, user: clinicWorklist.user });
+                 if (!target) return;
+                 const id = target.dictationId;
+                 const from = currentView.value;
+                 const attempt = ++clinicOpenAttempt;
+                 const list = clinicListMount.value;
+                 const sourceEntry = clinicEntry;
+                 const opener = from === view && list?.captureReturn?.(payload);
+                 const isCurrent = () => attempt === clinicOpenAttempt && !recorderOnly.value
+                     && clinicListMount.value === list && sameEntry(sourceEntry, clinicEntry);
+                 const path = '/dictations/' + encodeURIComponent(id);
+                 const protection = await clinicWorklist.client.request(path + '/protection');
+                 if (!isCurrent()) return;
+                 const locked = protection.outcome === 'ok' && protection.data?.protected && !protection.data.access;
+                 let openMode = target.openMode === 'player' ? 'player' : 'correction';
+                 if (view === 'clinic-worklist' && !locked) {
+                     const lease = await clinicWorklist.client.request(path + '/leases');
+                     if (!isCurrent()) return;
+                     if (lease.outcome !== 'ok' || !lease.data) return list?.showOpenDenied?.(id);
+                     if (lease.data.held === true && String(lease.data.holder_user_id) !== String(clinicWorklist.user.id)) {
+                         if (lease.data.may_listen !== true) return list?.showOpenDenied?.(id, true);
+                         openMode = 'player';
+                     }
+                     // The protection endpoint requires play access. A view-only row can still have readable text.
+                     if (protection.outcome !== 'ok' && !(protection.status === 404 && lease.data.may_listen === false)) {
+                         return list?.showOpenDenied?.(id);
+                     }
+                 }
+                 const onDictation = currentView.value === 'clinic-correction' || isClinicDictationView(currentView.value);
+                 const origin = onDictation ? clinicOrigin.value : clinicOriginFor(view === 'clinic-worklist' ? view : from);
+                 const context = clinicListMount.value?.rowContext?.(id);
+                 const viewOnly = locked || target.surface === 'details';
+                 const listOpener = opener && { ...opener, id: String(id), view: from, entry: sourceEntry };
+                 navigateClinic(viewOnly ? { view: 'clinic-detail', id, origin, context, listOpener }
+                     : { view: 'clinic-correction', id, origin, mode: openMode, context, listOpener });
+             };
+
+             const { history, navigation } = window;
+             const sameEntry = (a, b) => Boolean(a && b && (a.key && b.key ? a.key === b.key : a.id === b.id));
+             const adminLocation = (route) => !recorderOnly.value && appRootElement?.dataset?.clinicAdmin === 'True'
+                 && CLINIC_ADMIN_VIEWS.find(entry => entry.view === route.view)?.hash.replace('#/verwaltung/', '/admin#/');
+             const routeHash = (route) => route.view === 'clinic-correction' ? editorHash + '/' + route.id
+                 : route.view === 'clinic-recorder-home' ? '#/aufnahme'
+                     : route.hash ?? CLINIC_DICTATION_HASH[route.view] ?? CLINIC_VIEW_HASH[route.view];
+             const markerFor = (index, hash) => ({
+                 id: crypto.randomUUID?.() || `${Date.now()}-${Math.random().toString(36).slice(2)}`,
+                 index, hash,
+             });
+             const validMarker = (marker) => typeof marker?.id === 'string' && Number.isSafeInteger(marker.index)
+                 && marker.hash === window.location.hash;
+             const observeClinicEntry = (previous) => {
+                 const native = navigation?.currentEntry;
+                 let marker = history.state?.clinicEntry;
+                 if (!validMarker(marker)) {
+                     const index = native && previous?.nativeIndex != null ? previous.index + native.index - previous.nativeIndex
+                         : previous && history.length === previous.length + 1 ? previous.index + 1 : null;
+                     if (previous && index === null) return null;
+                     marker = markerFor(index ?? 0, window.location.hash);
+                     history.replaceState({ ...history.state, clinicEntry: marker }, '');
+                 }
+                 return { ...marker, key: native?.key, nativeIndex: native?.index, length: history.length };
+             };
+             let clinicEntry;
+             let clinicEditorEntry;
+             let pendingClinicNavigation;
+             const shouldReviewOnClose = () => clinicCorrectionVisible.value && clinicOrigin.value === 'clinic-live'
+                 && (!pendingClinicNavigation || pendingClinicNavigation.route?.reviewOnClose === true);
+             let documentDepartureApproved = false;
+             const showClinicDeviceView = (view) => {
+                 clinicListReturn.value = null;
+                 currentView.value = view;
+             };
+             const isDictationSurface = (view) => view === 'clinic-correction' || isClinicDictationView(view);
+             const isEditorDetails = (route) => route.view === 'clinic-detail' && route.editorDetails
+                 && route.id === clinicCorrectionId.value;
+             const applyClinicRoute = (route, previousEntry, traversing = false) => {
+                 const mobile = mobileView();
+                 if (mobile) return showClinicDeviceView(mobile);
+                 const admin = adminLocation(route);
+                 if (admin) {
+                     documentDepartureApproved = Boolean(clinicCorrectionId.value);
+                     return window.location.replace(admin);
+                 }
+                 const previousView = currentView.value;
+                 const previousExact = clinicExactTarget.value;
+                 if (route.exactWorklist) clinicExactByEntry.set(clinicEntry.id, route.exactWorklist);
+                 const exact = route.view === 'clinic-worklist' ? clinicExactByEntry.get(clinicEntry.id) : null;
+                 if (previousView === 'clinic-worklist' && !previousExact && (exact || route.view !== previousView)) {
+                     clinicWorklistReturn = clinicListMount.value?.captureList?.() ?? null;
+                 }
+                 const opener = previousExact?.opener
+                     || (isDictationSurface(previousView) && clinicOpenerByEntry.get(previousEntry?.id));
+                 const inputVersion = clinicInputVersion;
+                 clinicExactTarget.value = exact ? { id: exact.id, opener: exact.opener,
+                     canFocus: () => clinicInputVersion === inputVersion } : null;
+                 clinicListReturn.value = null;
+                 if (isDictationSurface(route.view) && !traversing) {
+                     const carried = (clinicCorrectionId.value || clinicDictationId.value) === route.id ? opener : null;
+                     const target = route.listOpener || carried;
+                     if (target) clinicOpenerByEntry.set(clinicEntry.id, target);
+                 } else {
+                     const returnTarget = opener?.view === route.view && (!traversing || sameEntry(opener.entry, clinicEntry))
+                         ? opener : route.view === 'clinic-worklist' && !exact && (previousExact || previousView !== route.view)
+                             ? clinicWorklistReturn : null;
+                     if (returnTarget) {
+                         const restored = { ...returnTarget, canRestore: () => !recorderOnly.value
+                             && clinicListReturn.value === restored && clinicInputVersion === inputVersion };
+                         if (restored.snapshot) clinicRecordingsMemory.snapshot = { ...restored.snapshot };
+                         clinicListReturn.value = restored;
+                     }
+                 }
+                 if (Object.hasOwn(route, 'context')) {
+                     if (route.context) clinicOpenedRows.set(route.id, route.context);
+                     else clinicOpenedRows.delete(route.id);
+                 }
+                 if (route.view === 'clinic-correction') clinicEditorEntry = clinicEntry;
+                 clinicOrigin.value = route.origin || clinicOriginFor(route.view);
+                 if (!isEditorDetails(route)) {
+                     clinicOpenMode.value = route.mode || 'correction';
+                     clinicCorrectionId.value = route.view === 'clinic-correction' ? route.id : null;
+                 }
+                 clinicDictationId.value = isClinicDictationView(route.view) ? route.id : null;
+                 currentView.value = route.view;
+             };
+             const pushClinicRoute = (route) => {
+                 const admin = adminLocation(route);
+                 if (route.url || admin) {
+                     documentDepartureApproved = Boolean(clinicCorrectionId.value);
+                     return window.location.assign(route.url || admin);
+                 }
+                 const hash = routeHash(route);
+                 if (!hash) return;
+                 const state = { clinicView: route.view, dictationId: route.id ?? null, origin: route.origin ?? null, openMode: route.mode ?? null,
+                     editorDetails: Boolean(route.editorDetails) };
+                 const same = hash === window.location.hash && route.id === (history.state?.dictationId ?? undefined)
+                     && (route.mode ?? null) === (history.state?.openMode ?? null)
+                     && route.exactWorklist === clinicExactByEntry.get(clinicEntry.id);
+                 const previousEntry = clinicEntry;
+                 if (!same) {
+                     const marker = markerFor(clinicEntry.index + 1, hash);
+                     const url = route.view === 'clinic-correction' ? window.location.pathname + hash : hash;
+                     history.pushState({ ...state, clinicEntry: marker }, '', url);
+                     clinicEntry = observeClinicEntry();
+                 }
+                 applyClinicRoute(route, previousEntry);
+             };
+             const needsClinicDeparture = (route) => !recorderOnly.value && clinicCorrectionId.value
+                 && !isEditorDetails(route) && (route.view !== 'clinic-correction' || route.id !== clinicCorrectionId.value
+                     || (route.mode || 'correction') !== clinicOpenMode.value);
+             const chooseClinicDeparture = () => new Promise((resolve) => {
+                 const dialog = clinicDepartureDialog.value;
+                 dialog.returnValue = 'cancel';
+                 dialog.addEventListener('close', () => resolve(dialog.returnValue), { once: true });
+                 dialog.showModal();
+             });
+             const traverseClinicEntry = (from, to) => {
+                 if (to.key && navigation) {
+                     if (!navigation.entries().some(entry => entry.key === to.key && entry.sameDocument)) return false;
+                     const traversal = navigation.traverseTo(to.key);
+                     traversal.finished.catch(() => {});
+                 } else if (from && to.index !== from.index) {
+                     history.go(to.index - from.index);
+                 } else return false;
+                 return true;
+             };
+             const resolveClinicNavigation = (attempt) => {
+                 if (pendingClinicNavigation !== attempt || recorderOnly.value) return;
+                 const observed = observeClinicEntry(clinicEntry);
+                 if (!sameEntry(observed, clinicEntry)) return;
+                 if (attempt.result == null) return;
+                 if (attempt.result && attempt.entry) {
+                     if (attempt.replaying) return;
+                     attempt.replaying = traverseClinicEntry(clinicEntry, attempt.entry);
+                     if (attempt.replaying) return;
+                     attempt.result = false;
+                     attempt.resume?.();
+                 }
+                 pendingClinicNavigation = null;
+                 if (attempt.result) pushClinicRoute(attempt.route);
+                 else if (attempt.focus?.isConnected) attempt.focus.focus({ preventScroll: true });
+             };
+             const checkClinicDeparture = async (attempt) => {
+                 if (attempt.checking) return;
+                 attempt.checking = true;
+                 const editor = clinicCorrectionAdapter;
+                 attempt.resume = editor?.pauseAutosave();
+                 try {
+                     const action = editor?.hasDraft() ? await chooseClinicDeparture() : 'save';
+                     attempt.result = !recorderOnly.value && action !== 'cancel'
+                         && Boolean(await editor?.depart(action, {
+                             allowSuspended: clinicDetailsOverEditor.value,
+                             review: action === 'save' && attempt.route?.reviewOnClose === true,
+                         }));
+                 } catch {
+                     attempt.result = false;
+                 } finally {
+                     if (!attempt.result) attempt.resume?.();
+                     if (recorderOnly.value) pendingClinicNavigation = null;
+                     else resolveClinicNavigation(attempt);
+                 }
+             };
+             const beginClinicDeparture = (route, entry = null) => {
+                 const attempt = { route, entry, focus: document.activeElement, result: null, restoringFrom: entry };
+                 pendingClinicNavigation = attempt;
+                 return attempt;
+             };
+             // P-215: an open live draft asks first; Cancel keeps the draft and never calls back.
+             const needsClinicLiveDeparture = (route) => currentView.value === 'clinic-live' && route.view !== 'clinic-live'
+                 && Boolean(clinicLiveMount.value?.needsLeave());
+             let clinicLiveLeave = null;
+             const navigateClinic = (route, alreadyClosed = false) => {
+                 if (pendingClinicNavigation) return;
+                 if (!alreadyClosed && needsClinicLiveDeparture(route)) {
+                     clinicLiveMount.value.leave(() => navigateClinic(route, alreadyClosed));
+                 } else if (!alreadyClosed && needsClinicDeparture(route)) {
+                     void checkClinicDeparture(beginClinicDeparture(route));
+                 } else pushClinicRoute(route);
+             };
+             const clinicOriginRoute = () => {
+                 const source = clinicOpenerByEntry.get(clinicEntry.id)?.entry;
+                 return { view: clinicOrigin.value, exactWorklist: clinicExactByEntry.get(source?.id) };
+             };
+             const requestClinicCorrectionClose = () => navigateClinic({ ...clinicOriginRoute(), reviewOnClose: true });
+             const closeClinicCorrection = () => navigateClinic(clinicOriginRoute(), true);
+             const goClinicView = (view) => navigateClinic({ view });
+             const locateClinicWorklist = (payload) => {
+                 const id = payload?.dictationId;
+                 if (recorderOnly.value || currentView.value !== 'clinic-recordings' || !dictationUuid.test(id)) return;
+                 const snapshot = clinicListMount.value?.captureReturn?.(payload);
+                 const opener = snapshot && { ...snapshot, id, view: 'clinic-recordings', entry: clinicEntry };
+                 navigateClinic({ view: 'clinic-worklist', exactWorklist: { id, opener } });
+             };
+             const guardClinicHeaderLink = (event) => {
+                 if ((!clinicCorrectionVisible.value && !clinicDetailsOverEditor.value && !needsClinicLiveDeparture({}))
+                     || event.defaultPrevented || event.button !== 0
+                     || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
+                 const link = event.target.closest('a[href]');
+                 if (!link || (link.target && link.target !== '_self') || link.hasAttribute('download')) return;
+                 const url = new URL(link.href);
+                 if (url.origin !== window.location.origin || url.href === window.location.href) return;
+                 event.preventDefault();
+                 const samePage = url.pathname === window.location.pathname && url.search === window.location.search;
+                 navigateClinic(samePage ? clinicRouteFor(url.hash) : { url: url.href });
+             };
+             const openClinicDictationView = (view) => {
+                 if (!isClinicDictationView(view)) return;
+                 const id = clinicCorrectionId.value || clinicDictationId.value;
+                 if (id) navigateClinic({ view, id, origin: clinicOrigin.value,
+                     editorDetails: view === 'clinic-detail' && (clinicCorrectionVisible.value || clinicDetailsOverEditor.value) });
+             };
+             const closeClinicDictationView = () => {
+                 if (pendingClinicNavigation) return;
+                 if (clinicDetailsOverEditor.value) {
+                     if (!traverseClinicEntry(clinicEntry, clinicEditorEntry)) navigateClinic({
+                         view: 'clinic-correction', id: clinicCorrectionId.value, origin: clinicOrigin.value, mode: clinicOpenMode.value,
+                     });
+                 } else navigateClinic(clinicOriginRoute());
+             };
+             const onClinicDetailsEscape = (event) => {
+                 if (!clinicDetailsOverEditor.value || event.defaultPrevented
+                     || event.target.closest?.('dialog[open], [role="dialog"], [role="alertdialog"]')
+                     || document.querySelector('dialog[open]')) return;
+                 event.preventDefault();
+                 closeClinicDictationView();
+             };
+             const leaveEditorForDetailsAction = async () => {
+                 if (!clinicDetailsOverEditor.value || pendingClinicNavigation) return false;
+                 const editor = clinicCorrectionAdapter;
+                 const attempt = beginClinicDeparture(null);
+                 attempt.checking = true;
+                 const resume = editor?.pauseAutosave();
+                 try {
+                     if (!await editor?.depart('save', { allowSuspended: true })) return false;
+                     if (!clinicDetailsOverEditor.value) return false;
+                     clinicCorrectionId.value = null;
+                     history.replaceState({ ...history.state, editorDetails: false }, '');
+                     return true;
+                 } finally {
+                     if (pendingClinicNavigation === attempt) pendingClinicNavigation = null;
+                     resume?.(false);
+                 }
+             };
+             const openClinicEditorFromView = () => {
+                 if (clinicDetailsOverEditor.value) return closeClinicDictationView();
+                 if (clinicDictationId.value) navigateClinic({
+                     view: 'clinic-correction', id: clinicDictationId.value, origin: clinicOrigin.value, mode: 'correction',
+                 });
+             };
+             const restoreClinicView = () => {
+                 const entry = observeClinicEntry(clinicEntry);
+                 if (!entry) return; // No safe offset for an unmarked traversal in older browsers.
+                 const route = clinicRouteFor(window.location.hash, history.state || {});
+                 const attempt = pendingClinicNavigation;
+                 if (attempt) {
+                     if (attempt.replaying && sameEntry(entry, attempt.entry)) {
+                         pendingClinicNavigation = null;
+                     } else {
+                         if (!sameEntry(entry, clinicEntry)) {
+                             if (!sameEntry(entry, attempt.restoringFrom)) traverseClinicEntry(entry, clinicEntry);
+                             attempt.restoringFrom = entry;
+                         } else {
+                             attempt.restoringFrom = null;
+                             void checkClinicDeparture(attempt);
+                             resolveClinicNavigation(attempt);
+                         }
+                         return;
+                     }
+                 } else {
+                     if (sameEntry(entry, clinicEntry)) {
+                         // Back on the live entry: ask the picker, then repeat the requested traversal.
+                         const leave = clinicLiveLeave;
+                         clinicLiveLeave = null;
+                         if (leave && currentView.value === 'clinic-live') {
+                             if (leave.focus?.isConnected) leave.focus.focus({ preventScroll: true });
+                             clinicLiveMount.value?.leave(() => traverseClinicEntry(clinicEntry, leave.entry));
+                         }
+                         return;
+                     }
+                     if (needsClinicDeparture(route)) {
+                         // Restore the editor entry before asking. Keep the requested entry for the retry.
+                         if (traverseClinicEntry(entry, clinicEntry)) beginClinicDeparture(route, entry);
+                         return;
+                     }
+                     if (needsClinicLiveDeparture(route)) {
+                         // Restore the live entry before asking. Cancel keeps both URL and browser history.
+                         if (!sameEntry(entry, clinicLiveLeave?.entry) && traverseClinicEntry(entry, clinicEntry)) {
+                             clinicLiveLeave = { entry, focus: document.activeElement };
+                         }
+                         return;
+                     }
+                 }
+                 const previousEntry = clinicEntry;
+                 clinicEntry = entry;
+                 applyClinicRoute(route, previousEntry, true);
+             };
+             if (clinicWorklist) {
+                 if (initialEditorId && window.location.search) {
+                     history.replaceState(history.state, '', window.location.pathname + window.location.hash);
+                 } else if (!window.location.hash && !initialMobileView) {
+                     history.replaceState(history.state, '', CLINIC_VIEW_HASH[initialClinicRoute.view]);
+                 }
+                 clinicEntry = observeClinicEntry();
+                 if (initialEditorId) clinicEditorEntry = clinicEntry;
+                 const admin = adminLocation(initialClinicRoute);
+                 if (admin) window.location.replace(admin);
+                 window.addEventListener('popstate', restoreClinicView);
+                 window.addEventListener('hashchange', restoreClinicView);
+                 const onDetailsKeydown = (event) => { if (event.key === 'Escape') onClinicDetailsEscape(event); };
+                 window.addEventListener('keydown', onDetailsKeydown);
+                 const inputEvents = ['keydown', 'pointerdown', 'wheel', 'input'];
+                 inputEvents.forEach(event => window.addEventListener(event, noteClinicInput, { capture: true, passive: true }));
+                 onUnmounted(() => {
+                     inputEvents.forEach(event => window.removeEventListener(event, noteClinicInput, true));
+                     window.removeEventListener('popstate', restoreClinicView);
+                     window.removeEventListener('hashchange', restoreClinicView);
+                     window.removeEventListener('keydown', onDetailsKeydown);
+                 });
+                 // Focus the destination as Vue finishes rendering it, before the next user interaction.
+                 watch([currentView, clinicCorrectionId, clinicExactTarget], async ([view], [previous]) => {
+                     const inputVersion = clinicInputVersion;
+                     await nextTick();
+                     if (clinicListReturn.value || clinicInputVersion !== inputVersion
+                         || document.activeElement?.closest('dialog[open]')) return;
+                     const root = document.querySelector('[data-clinic-shell-view]:not([style*="display: none"])');
+                     const returning = view === 'clinic-correction' && previous === 'clinic-detail';
+                     const target = (returning && root?.querySelector('[data-testid="clinic-dictation-link-detail"]'))
+                         || (clinicDetailsOverEditor.value && root?.querySelector('[data-testid="clinic-dictation-back"]'))
+                         || root?.querySelector('h1, h2, [role="heading"]') || root;
+                     if (!target) return;
+                     if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
+                     target.focus();
+                 }, { flush: 'post' });
+             }
+             const createClinicAudioContext = () => new (window.AudioContext || window.webkitAudioContext)();
+             const clinicAudioContextFactory = (window.AudioContext || window.webkitAudioContext) ? createClinicAudioContext : undefined;
+             // Upload visibility is a modal flag, not a currentView value,
+             // so the underlying list / detail stays mounted behind the
+             // overlay. Set true on switchToUploadView / opened paths;
+             // cleared by closeUploadView and the upload-success transition
+             // to the detail view. Defaults to false so the user lands on
+             // the recordings list / empty state, not on an auto-open modal.
+             const showUploadModal = ref(false);
+             // Set true on mount when arriving via the ?upload=1 deep-link
+             // (inquire mode's "+ New Recording"). The auto-select of the last
+             // recording during loadRecordings calls selectRecording(), which
+             // resets showUploadModal=false AFTER an awaited fetch — beating any
+             // setTimeout race. This flag tells that first selectRecording to
+             // leave the modal alone (and consumes itself) so the deep-linked
+             // upload modal stays open behind the freshly-loaded detail view.
+             const uploadDeepLinkPending = ref(false);
+             // Set true on mount when arriving via the /label/<name> deep link.
+             // The first loadRecordings would otherwise auto-select the last
+             // viewed recording, opening the detail view and rewriting the
+             // address bar to /recordings/<id>. The flag suppresses that one
+             // auto-selection so the label list is what the user lands on.
+             const labelDeepLinkPending = ref(false);
+             const dragover = ref(false);
+             const recordings = ref([]);
+             const selectedRecording = ref(null);
+             const selectedTab = ref('summary');
+             const searchQuery = ref('');
+             const isLoadingRecordings = ref(true);
+             const globalError = ref(null);
+
+             // Advanced filter state
+             const showAdvancedFilters = ref(false);
+             const filterTags = ref([]);
+             const filterSpeakers = ref([]);
+             const filterTagSearch = ref('');
+             const filterSpeakerSearch = ref('');
+             const filterDateRange = ref({ start: '', end: '' });
+             const filterDatePreset = ref('');
+             const filterTextQuery = ref('');
+             const filterStarred = ref(false);
+             const filterInbox = ref(false);
+             const filterNeedsTranscription = ref(false);
+             const filterNeedsSummary = ref(false);
+             const filterNeedsSpeakers = ref(false);
+             const filterAudioRemoved = ref(false);  // recordings whose media file was removed
+             const showArchivedRecordings = ref(false);  // the user's archive view (#394)
+
+             // --- Pagination State ---
+             const currentPage = ref(1);
+             const perPage = ref(25);
+             const totalRecordings = ref(0);
+             const totalPages = ref(0);
+             const hasNextPage = ref(false);
+             const hasPrevPage = ref(false);
+             const isLoadingMore = ref(false);
+             const searchDebounceTimer = ref(null);
+
+             // --- Enhanced Search & Organization State ---
+             // Restore the sort choice from a previous session so users do not
+             // have to switch to Meeting date every time they open the app
+             // (discussion #263). A browser that has not chosen yet starts from the
+             // account's default sort (Account > Preferences), then 'created_at'.
+             // Unknown values are ignored, so a stale or tampered localStorage
+             // value cannot put us in an unknown state.
+             const sortBy = ref(resolveInitialSort(
+                 localStorage.getItem('recordingsSortBy'),
+                 document.getElementById('app')?.dataset.defaultRecordingSort));
+             const selectedTagFilter = ref(null);
+
+             // --- UI State ---
+             const browser = ref('unknown');
+             // Clinic shell: there is no sidebar to open.
+             const isSidebarCollapsed = ref(!!clinicWorklist);
+             const searchTipsExpanded = ref(false);
+             const isUserMenuOpen = ref(false);
+             // Detail-header "assign folder" dropdown (replaces a raw <select>
+             // whose OS-rendered option list ignored the app theme).
+             const showHeaderFolderMenu = ref(false);
+             const showHeaderReprocessMenu = ref(false);
+             const showHeaderMoreMenu = ref(false);
+             const tokenBudget = ref({
+                 has_budget: false,
+                 budget: null,
+                 usage: 0,
+                 percentage: 0
+             });
+             const isDarkMode = ref(false);
+             const currentColorScheme = ref('blue');
+             const showColorSchemeModal = ref(false);
+             const windowWidth = ref(window.innerWidth);
+             const mobileTab = ref('summary');  // default landing tab post-transcription
+             const isMetadataExpanded = ref(false);
+             const expandedSection = ref('settings');  // 'notes' or 'settings' for recording view accordion
+             const showSortOptions = ref(false);
+
+             // --- i18n State ---
+             const currentLanguage = ref('en');
+             const currentLanguageName = ref('English');
+             const availableLanguages = ref([]);
+             const showLanguageMenu = ref(false);
+
+             // --- Upload State ---
+             const uploadQueue = ref([]);
+             const allJobs = ref([]); // Backend job queue (queued, processing, completed, failed)
+             const currentlyProcessingFile = ref(null);
+             const processingProgress = ref(0);
+             const processingMessage = ref('');
+             const isProcessingActive = ref(false);
+             const pollInterval = ref(null);
+             // The panel of the processing queue starts minimized: the page shows
+             // its one-line indicator. An upload or a recording that starts
+             // opens the panel (composables/upload.js, audio.js).
+             const progressPopupMinimized = ref(true);
+             const maxFileSizeMB = ref(250);
+             const chunkingEnabled = ref(true);
+             const chunkingMode = ref('size');
+             const chunkingLimit = ref(20);
+             const chunkingLimitDisplay = ref('20MB');
+             const maxConcurrentUploads = ref(3);
+             const recordingDisclaimer = ref('');
+             const showRecordingDisclaimerModal = ref(false);
+             const pendingRecordingMode = ref(null);
+             const uploadDisclaimer = ref('');
+             const showUploadDisclaimerModal = ref(false);
+             const customBanner = ref('');
+             const showBanner = ref(true);
+
+             // --- Audio Recording State ---
+             const isRecording = ref(false);
+             const isPaused = ref(false);
+             const mediaRecorder = ref(null);
+             const audioChunks = ref([]);
+             const audioBlobURL = ref(null);
+             const recordingTime = ref(0);
+             const recordingInterval = ref(null);
+             const canRecordAudio = ref(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
+             const canRecordSystemAudio = computed(() => navigator.mediaDevices && navigator.mediaDevices.getDisplayMedia);
+             const systemAudioSupported = ref(false);
+             const systemAudioError = ref('');
+             const recordingNotes = ref('');
+             const showSystemAudioHelp = ref(false);
+             const showSystemAudioHelpModal = ref(false);
+             // When true the microphone getUserMedia call is made WITHOUT
+             // echoCancellation / noiseSuppression / autoGainControl —
+             // appropriate when the user is routing system audio in via a
+             // PulseAudio monitor source or a virtual audio device (BlackHole,
+             // VB-Cable). The default-on suppression kills sustained speech
+             // audio from monitor sources because the algorithm classifies it
+             // as "noise". Persisted across sessions in localStorage.
+             const disableAudioProcessing = ref(
+                 (typeof localStorage !== 'undefined' && localStorage.getItem('disableAudioProcessing') === 'true')
+             );
+             watch(disableAudioProcessing, (v) => {
+                 try { localStorage.setItem('disableAudioProcessing', v ? 'true' : 'false'); } catch (_) {}
+             });
+
+             // Opt-in: also record the shared tab/window/screen VIDEO during
+             // system-audio and mic+system recordings (#303). Only offered when
+             // the server has VIDEO_RETENTION enabled, since the resulting
+             // video/webm recording relies on the existing video-retention
+             // pipeline to keep its video stream. Persisted in localStorage.
+             const recordSystemVideo = ref(
+                 (typeof localStorage !== 'undefined' && localStorage.getItem('recordSystemVideo') === 'true')
+             );
+             watch(recordSystemVideo, (v) => {
+                 try { localStorage.setItem('recordSystemVideo', v ? 'true' : 'false'); } catch (_) {}
+             });
+             // True while a video-capturing recording is live — drives the
+             // preview panel in the recording view (audio.js attaches the
+             // display stream to the <video id="recordingVideoPreview">).
+             const recordingVideoActive = ref(false);
+
+             // Per-input-device state for the multi-source recording flow.
+             // The user can pick a PRIMARY input (their mic) and an OPTIONAL
+             // SECONDARY input (e.g. a Pulse monitor source / BlackHole / VB-
+             // Cable) — both are captured via getUserMedia and mixed in Web
+             // Audio so the recording captures the user AND whatever's
+             // playing through their speakers in one stream. Device IDs are
+             // persisted in localStorage so the user only configures once.
+             // Labels populate only AFTER mic permission is granted; the
+             // first grant triggers refreshInputAudioDevices to repopulate
+             // the dropdowns with real names.
+             const inputAudioDevices = ref([]);
+             const selectedMicDeviceId = ref(
+                 (typeof localStorage !== 'undefined' && localStorage.getItem('selectedMicDeviceId')) || ''
+             );
+             const clinicRecordingMime = ref('');
+             const selectedSecondaryDeviceId = ref(
+                 (typeof localStorage !== 'undefined' && localStorage.getItem('selectedSecondaryDeviceId')) || ''
+             );
+             watch(selectedMicDeviceId, (v) => {
+                 try { localStorage.setItem('selectedMicDeviceId', v || ''); } catch (_) {}
+             });
+             watch(selectedSecondaryDeviceId, (v) => {
+                 try { localStorage.setItem('selectedSecondaryDeviceId', v || ''); } catch (_) {}
+             });
+             const refreshInputAudioDevices = async () => {
+                 if (typeof navigator === 'undefined'
+                     || !navigator.mediaDevices
+                     || typeof navigator.mediaDevices.enumerateDevices !== 'function') {
+                     return [];
+                 }
+                 try {
+                     const devs = await navigator.mediaDevices.enumerateDevices();
+                     const inputs = normalizeAudioInputDevices(devs);
+                     inputAudioDevices.value = inputs;
+                     // Deliberately no reconciliation of the persisted device
+                     // IDs here: a device can be momentarily absent from an
+                     // enumeration (undock/redock, USB re-plug, devicechange
+                     // races), and clearing the saved selection on that signal
+                     // silently switches later recordings to the default mic.
+                     // A genuinely stale selection is handled loudly at
+                     // acquisition time instead: acquireMicrophoneStream falls
+                     // back to the default, clears the saved ID, and shows the
+                     // "selected microphone unavailable" toast.
+                     return inputs;
+                 } catch (_) {
+                     inputAudioDevices.value = [];
+                     return [];
+                 }
+             };
+             refreshInputAudioDevices();
+             // Platform + capability state for the system-audio flow.
+             // Detected once on init; the help modal uses these to
+             // pre-select the right OS tab and to gate which paragraphs
+             // it shows. Virtual audio devices are scanned after the
+             // user grants a microphone permission since labels are
+             // empty before then.
+             const platformInfo = ref(detectPlatform());
+             const audioCaps = ref(getAudioCapabilities());
+             const helpModalOsTab = ref(platformInfo.value.os === 'iOS' || platformInfo.value.os === 'Android'
+                 ? 'macOS' // mobile users get the desktop guide as a default; the modal still shows a mobile note
+                 : (platformInfo.value.os === 'ChromeOS' ? 'Windows' : (platformInfo.value.os || 'Windows')));
+             const virtualAudioDevices = ref([]);
+             const refreshVirtualAudioDevices = async () => {
+                 try {
+                     virtualAudioDevices.value = await enumerateVirtualAudioDevices();
+                 } catch (_) {
+                     virtualAudioDevices.value = [];
+                 }
+             };
+             // Initial probe — labels are usually empty pre-permission
+             // so the result is often []; refreshed again after the
+             // first getUserMedia / getDisplayMedia grant.
+             refreshVirtualAudioDevices();
+
+             const handleAudioDeviceChange = () => {
+                 refreshInputAudioDevices();
+                 refreshVirtualAudioDevices();
+             };
+             onMounted(() => {
+                 if (typeof navigator !== 'undefined'
+                     && navigator.mediaDevices
+                     && typeof navigator.mediaDevices.addEventListener === 'function') {
+                     navigator.mediaDevices.addEventListener('devicechange', handleAudioDeviceChange);
+                 }
+             });
+             onUnmounted(() => {
+                 if (typeof navigator !== 'undefined'
+                     && navigator.mediaDevices
+                     && typeof navigator.mediaDevices.removeEventListener === 'function') {
+                     navigator.mediaDevices.removeEventListener('devicechange', handleAudioDeviceChange);
+                 }
+             });
+
+             const showRecoveryModal = ref(false);
+             const recoverableRecording = ref(null);
+             const asrLanguage = ref('');
+             const asrMinSpeakers = ref('');
+             const asrMaxSpeakers = ref('');
+             // Recorder-side transcription hints (#375): the in-app recorder
+             // has its own asr* option refs (separate from the upload modal's
+             // upload* refs) so a recording in progress keeps its options when
+             // the upload UI state changes.
+             const asrInitialPrompt = ref('');
+             const asrHotwords = ref('');
+             const asrTranscriptionModel = ref('');  // Per-recording model override (#266 parity with upload)
+             const audioContext = ref(null);
+             const analyser = ref(null);
+             const micAnalyser = ref(null);
+             const systemAnalyser = ref(null);
+             const visualizer = ref(null);
+             const micVisualizer = ref(null);
+             const systemVisualizer = ref(null);
+             const animationFrameId = ref(null);
+             const recordingMode = ref('microphone');
+             const activeStreams = ref([]);
+
+             // --- Wake Lock and Background Recording ---
+             const wakeLock = ref(null);
+             const recordingNotification = ref(null);
+             const isPageVisible = ref(true);
+
+             // --- PWA Features ---
+             const deferredInstallPrompt = ref(null);
+             const showInstallButton = ref(false);
+             const isPWAInstalled = ref(false);
+             const appBadgeCount = ref(0);
+             const currentMediaMetadata = ref(null);
+             const isMediaSessionActive = ref(false);
+
+             // --- Video / Audio-Only Upload State ---
+             // Server config: whether VIDEO_RETENTION is enabled. Controls
+             // toggle visibility (when on, the toggle is shown for video
+             // files; when off, the system always extracts audio and the
+             // toggle stays hidden — the larger size limit applies
+             // implicitly to video files).
+             const videoRetentionEnabled = ref(false);
+             // Per-upload override (toggle in the upload form). Sent as
+             // form field `keep_audio_only=true` when on, recorded on the
+             // Recording row, consumed by the processing pipeline.
+             const keepAudioOnly = ref(false);
+             // Server config: cap for audio-only-mode video uploads, in MB.
+             const maxAudioOnlyVideoSizeMB = ref(1000);
+
+             // --- Bulk Selection State ---
+             const selectionMode = ref(false);
+             const selectedRecordingIds = ref(new Set());
+             const bulkActionInProgress = ref(false);
+
+             // --- Recording Size Monitoring ---
+             const estimatedFileSize = ref(0);
+             const fileSizeWarningShown = ref(false);
+             const recordingQuality = ref('optimized');
+             const actualBitrate = ref(0);
+             const maxRecordingMB = ref(200);
+             const sizeCheckInterval = ref(null);
+             // True while the CURRENT recording streams its chunks to the
+             // server (#287 Phase B/C). Set by the audio composable when the
+             // upload session actually opens — not from the feature flag —
+             // because session creation can fail and fall back to local-only
+             // RAM recording, where the size limit still applies. Gates the
+             // size-limit warning UI, which is meaningless when streaming
+             // (#332: there is no size cap in that mode, only an hours cap).
+             const isServerStreamedRecording = ref(false);
+             // True from the moment the user clicks Upload on a finished
+             // recording until the finalize (or legacy queue hand-off)
+             // resolves. Drives the button's disabled/spinner state and the
+             // re-entrancy guard in uploadRecordedAudio: draining the chunk
+             // backlog can take many seconds, and without immediate feedback
+             // users double-click — which used to create duplicate recordings.
+             const isFinalizingRecording = ref(false);
+
+             // Advanced Options for ASR
+             const showAdvancedOptions = ref(false);
+             const userTranscriptionLanguage = ref('');  // User's default from account settings
+             // Personal and site-default summary prompts. Used by the upload
+             // form to surface `{{variable}}` placeholders that would otherwise
+             // substitute to empty strings.
+             const userSummaryPrompt = ref('');
+             const adminDefaultSummaryPrompt = ref('');
+             const uploadLanguage = ref('');
+             const uploadMinSpeakers = ref('');
+             const uploadMaxSpeakers = ref('');
+             const uploadHotwords = ref('');
+             const uploadInitialPrompt = ref('');
+             // Saved transcription initial-prompt templates (#309), shown as a
+             // picker above the initial-prompt field in the upload modal.
+             const initialPromptTemplates = ref([]);
+             const applyInitialPromptTemplate = (id) => {
+                 const tpl = initialPromptTemplates.value.find(t => String(t.id) === String(id));
+                 if (!tpl) return;
+                 // A transcription template applies BOTH its prompt and hotwords.
+                 uploadInitialPrompt.value = tpl.template || '';
+                 uploadHotwords.value = tpl.hotwords || '';
+             };
+             // Same picker for the in-app recorder's Advanced ASR Options,
+             // which use the recorder-side asr* refs (#375).
+             const applyInitialPromptTemplateToRecording = (id) => {
+                 const tpl = initialPromptTemplates.value.find(t => String(t.id) === String(id));
+                 if (!tpl) return;
+                 asrInitialPrompt.value = tpl.template || '';
+                 asrHotwords.value = tpl.hotwords || '';
+             };
+             // Detail-view popover showing which hotwords/initial-prompt a
+             // recording actually used (#309).
+             const showHintsPopover = ref(false);
+             // Inline position overrides for the hints popover. The popover is
+             // anchored `absolute left-0 top-full` to its chip, so when the chip
+             // sits near the right viewport edge (or the prompt text is long)
+             // the panel would clip off-screen. On open we measure and clamp:
+             // shift left to stay inside the right edge, flip above the chip
+             // when there is clearly more room there, and cap height with
+             // internal scrolling otherwise.
+             const hintsPopoverStyle = ref({});
+             const toggleHintsPopover = (event) => {
+                 if (showHintsPopover.value) {
+                     showHintsPopover.value = false;
+                     return;
+                 }
+                 const btn = event.currentTarget;
+                 hintsPopoverStyle.value = {};
+                 showHintsPopover.value = true;
+                 nextTick(() => {
+                     const pop = btn.closest('.relative')?.querySelector('.hints-popover');
+                     if (!pop) return;
+                     const margin = 8;
+                     const rect = pop.getBoundingClientRect();
+                     const btnRect = btn.getBoundingClientRect();
+                     const style = {};
+
+                     const overflowRight = rect.right - (window.innerWidth - margin);
+                     if (overflowRight > 0) {
+                         // Never shift so far that the left edge leaves the viewport.
+                         const shift = Math.min(overflowRight, Math.max(rect.left - margin, 0));
+                         style.transform = `translateX(-${Math.round(shift)}px)`;
+                     }
+
+                     const spaceBelow = window.innerHeight - margin - rect.top;
+                     const spaceAbove = btnRect.top - margin;
+                     if (rect.height > spaceBelow) {
+                         if (spaceBelow < 120 && spaceAbove > spaceBelow) {
+                             style.top = 'auto';
+                             style.bottom = '100%';
+                             style.marginTop = '0';
+                             style.marginBottom = '0.25rem';
+                             style.maxHeight = `${Math.floor(spaceAbove)}px`;
+                         } else {
+                             style.maxHeight = `${Math.floor(spaceBelow)}px`;
+                         }
+                         style.overflowY = 'auto';
+                     }
+
+                     hintsPopoverStyle.value = style;
+                 });
+             };
+             const uploadTranscriptionModel = ref('');
+             const uploadPromptVariables = reactive({});  // {variableName: value}
+             const showPromptVariablesPanel = ref(true);  // expander state
+             const transcriptionModelOptions = ref([]);
+
+             // Tag Selection
+             const availableTags = ref([]);
+             const selectedTagIds = ref([]);
+             const uploadTagSearchFilter = ref('');
+
+             // Folder Selection
+             const availableFolders = ref([]);
+             const selectedFolderId = ref(null);
+             const foldersEnabled = ref(false);
+             const filterFolder = ref('');
+             // Folder filter also lists recordings in subfolders (#585); off by default.
+             const includeChildFolders = ref(false);
+
+             // --- Modal State ---
+             const showEditModal = ref(false);
+             const showDeleteModal = ref(false);
+             const showEditTagsModal = ref(false);
+             const selectedNewTagId = ref('');
+             const tagSearchFilter = ref('');
+             const showReprocessModal = ref(false);
+             const showResetModal = ref(false);
+             const showSpeakerModal = ref(false);
+             const speakerModalTab = ref('speakers');  // 'speakers' or 'transcript' for mobile view
+             // Whether the video player in the speaker modal is collapsed.
+             // For video recordings the full <video> element by default eats
+             // half the available vertical height in the right pane, leaving
+             // very little room for the transcript-with-context that the
+             // navigation buttons rely on. When collapsed the <video> hides
+             // and only the audio-style transport controls remain, so the
+             // transcript gets back ~250 px of room. Preference is persisted
+             // to localStorage so the user only has to set it once.
+             const speakerModalVideoCollapsed = ref(
+                 localStorage.getItem('speakerModalVideoCollapsed') === 'true'
+             );
+             const toggleSpeakerModalVideo = () => {
+                 speakerModalVideoCollapsed.value = !speakerModalVideoCollapsed.value;
+                 localStorage.setItem('speakerModalVideoCollapsed', String(speakerModalVideoCollapsed.value));
+             };
+             const showTextEditorModal = ref(false);
+             const showAsrEditorModal = ref(false);
+             // Segment editor: the open editing session (model and pane API,
+             // not reactive: see modules/composables/asr-editor.js), whether
+             // it has unsaved changes, a counter of its changes for find and
+             // replace, and whether a save is under way.
+             const asrEditorSession = Vue.shallowRef(null);
+             const asrEditorDirty = ref(false);
+             const asrEditorRev = ref(0);
+             const asrEditorSaving = ref(false);
+             // The footer's checkbox: regenerate the summary after the save (off when the editor opens)
+             const asrEditorRegenerateSummary = ref(false);
+             // Regenerate summary dialog (#584). prompt is the textarea; base is
+             // the start-from entry it began as; resolvedPrompt is the viewer's
+             // resolved prompt, which an unchanged owner run leaves to the server.
+             const showRegenerateSummaryModal = ref(false);
+             const regenSummary = reactive({
+                 recording: null, generate: false, loading: false, loadError: '', saving: false,
+                 prompt: '', resolvedPrompt: '', instructions: '', isOwner: false,
+                 base: null, startFrom: [], startFromOpen: false, variablesOpen: false,
+             });
+             const editingRecording = ref(null);
+             const editingTranscriptionContent = ref('');
+             // Find and replace bar of the transcript editors (#440)
+             const findReplace = reactive({ open: false, find: '', replace: '', matchCase: false, wholeWord: false, current: -1 });
+             const availableSpeakers = ref([]);
+             const showEditParticipantsModal = ref(false);
+             const editingParticipantsList = ref([]);
+             const editingParticipantSuggestions = ref({});
+             const allParticipants = ref([]);
+             const recordingToDelete = ref(null);
+             const recordingToReset = ref(null);
+             const reprocessType = ref(null);
+             const reprocessRecording = ref(null);
+             // Working copy of prompt-template variable values for the reprocess
+             // summary modal. Hydrated from `selectedRecording.prompt_variables`
+             // when the modal opens; the user can edit them and the values are
+             // persisted on the recording when reprocess is submitted.
+             const reprocessPromptVariables = reactive({});
+             const isAutoIdentifying = ref(false);
+             const asrReprocessOptions = reactive({
+                 language: '',
+                 min_speakers: null,
+                 max_speakers: null
+             });
+             const speakerMap = ref({});
+             const speakerColorMap = ref({}); // Stable mapping of speaker ID → color class
+             const modalSpeakers = ref([]);
+             const regenerateSummaryAfterSpeakerUpdate = ref(true);
+             const voiceSuggestions = ref({});
+             const loadingVoiceSuggestions = ref(false);
+
+             // --- DateTime Picker State ---
+             const showDateTimePicker = ref(false);
+             const pickerMonth = ref(new Date().getMonth());
+             const pickerYear = ref(new Date().getFullYear());
+             const pickerHour = ref(12);
+             const pickerMinute = ref(0);
+             const pickerAmPm = ref('PM');
+             const pickerSelectedDate = ref(null);
+             const dateTimePickerTarget = ref(null);
+             const dateTimePickerCallback = ref(null);
+
+             // --- Transcript Editing State ---
+             const editingSegmentIndex = ref(null);
+             const editingSpeakerIndex = ref(null);
+             const showEditTextModal = ref(false);
+             const editedText = ref('');
+             const showAddSpeakerModal = ref(false);
+             const newSpeakerName = ref('');
+             const newSpeakerIsMe = ref(false);
+             const newSpeakerSuggestions = ref([]);
+             const loadingNewSpeakerSuggestions = ref(false);
+             const showNewSpeakerSuggestions = ref(false);
+             const editedTranscriptData = ref(null);
+
+             // --- Inline Editing State ---
+             const editingTitle = ref(false);
+             const originalTitle = ref('');
+             const regeneratingTitle = ref(false);
+             const editingParticipants = ref(false);
+             const editingMeetingDate = ref(false);
+             const editingSummary = ref(false);
+             const editingNotes = ref(false);
+             const tempNotesContent = ref('');
+             const tempSummaryContent = ref('');
+             const autoSaveTimer = ref(null);
+             const autoSaveDelay = 2000;
+
+             // --- Markdown Editor State ---
+             const notesMarkdownEditor = ref(null);
+             const markdownEditorInstance = ref(null);
+             const summaryMarkdownEditor = ref(null);
+             const summaryMarkdownEditorInstance = ref(null);
+             const recordingNotesEditor = ref(null);
+             const recordingMarkdownEditorInstance = ref(null);
+
+             // --- Transcription State ---
+             const transcriptionViewMode = ref('simple');
+             const legendExpanded = ref(false);
+             const highlightedSpeaker = ref(null);
+             const showDownloadMenu = ref(false);
+             // Format menu on the summary download button (Word / Markdown, #584).
+             const showSummaryDownloadMenu = ref(false);
+             // Split-button menu on the recording-view "Upload Recording & Notes"
+             // action (offers "merge with an existing recording").
+             const showUploadSplitMenu = ref(false);
+             // Preferred transcript download format ('txt' | 'md'), persisted.
+             const transcriptDownloadFormat = ref(localStorage.getItem('transcriptDownloadFormat') === 'md' ? 'md' : 'txt');
+             watch(transcriptDownloadFormat, (val) => {
+                 localStorage.setItem('transcriptDownloadFormat', val === 'md' ? 'md' : 'txt');
+             });
+             const currentPlayingSegmentIndex = ref(null);
+             const followPlayerMode = ref(false);
+             const processingIndicatorMinimized = ref(false);
+
+             // --- Translation view state ---
+             const viewingTranslation = ref(false);
+             const showTranslationModal = ref(false);
+             // Default target language resolved server-side: preferred output
+             // language, then interface language. Used when the recording has
+             // no translation yet.
+             const defaultTranslationLanguage = ref('');
+             const translationTargetLanguage = ref('');
+             // (full_name, iso_code) list shared with the account page and the
+             // target-language select, read from #app's data-output-languages.
+             // Parsed up front so the tab label is localized on first render.
+             const outputLanguages = ref((() => {
+                 try {
+                     return JSON.parse(document.getElementById('app')?.dataset.outputLanguages || '[]');
+                 } catch (_) {
+                     return [];
+                 }
+             })());
+             // Label a stored output-language name ("Spanish") in the interface
+             // language, keeping the stored value when the list does not know it.
+             // Accepts an ISO code too, for rows written before the name was
+             // canonicalized.
+             const translationLanguageLabel = (stored) => {
+                 if (!stored) return '';
+                 const needle = String(stored).trim().toLowerCase();
+                 const entry = outputLanguages.value.find(([name, iso]) =>
+                     String(name).toLowerCase() === needle || String(iso).toLowerCase() === needle);
+                 if (!entry) return stored;
+                 return outputLanguageLabel(entry[0], entry[1]);
+             };
+             // Locale key, then the browser's name of the language, then the
+             // English name (asr-languages.js), so the entries without a
+             // `languages.*` key are still shown in the interface language.
+             const outputLanguageLabel = (name, iso) => {
+                 const locale = (window.i18n && window.i18n.currentLocale) || 'en';
+                 if (window.SpeakrASRLanguages?.outputLabel) {
+                     return window.SpeakrASRLanguages.outputLabel(name, iso, locale);
+                 }
+                 const key = `languages.${iso}`;
+                 const label = t(key);
+                 return label && label !== key ? label : name;
+             };
+             // Options of the target-language select, sorted by label. A
+             // language already used for the recording that the list does not
+             // hold stays selectable.
+             const translationLanguageOptions = computed(() => {
+                 const locale = (window.i18n && window.i18n.currentLocale) || 'en';
+                 const options = outputLanguages.value.map(([name, iso]) => (
+                     { value: name, label: outputLanguageLabel(name, iso) }));
+                 options.sort((a, b) => a.label.localeCompare(b.label, locale));
+                 const current = translationTargetLanguage.value;
+                 if (current && !options.some(o => o.value === current)) {
+                     options.push({ value: current, label: current });
+                 }
+                 return options;
+             });
+             // Keep a re-run on the language already used for this recording;
+             // otherwise offer the account's preferred language.
+             const openTranslationModal = () => {
+                 translationTargetLanguage.value =
+                     selectedRecording.value?.transcription_translation_language
+                     || defaultTranslationLanguage.value
+                     || '';
+                 showTranslationModal.value = true;
+             };
+             watch(() => selectedRecording.value?.id, () => {
+                 viewingTranslation.value = false;
+                 showTranslationModal.value = false;
+             });
+
+             // --- Chat State ---
+             const showChat = ref(false);
+             const isChatMaximized = ref(false);
+             // One Ambrose thread per recording, kept in this tab
+             // (composables/chat-threads.js). These three are the open
+             // recording's thread.
+             const chatThreads = createChatThreads({
+                 reactive,
+                 userId: document.getElementById('app')?.dataset.currentUserId || '',
+             });
+             chatThreads.restore();
+             clearThreadsOnSignOut(() => chatThreads.clearAll());
+             window.addEventListener('pagehide', () => chatThreads.save());
+             const threadField = (name) => computed({
+                 get: () => chatThreads.current()[name],
+                 set: (value) => { chatThreads.current()[name] = value; },
+             });
+             const chatMessages = threadField('messages');
+             const chatInput = threadField('input');
+             const isChatLoading = threadField('loading');
+             const chatMessagesRef = ref(null);
+             const chatInputRef = ref(null);
+
+             // --- Floating Chat Panel State ---
+             // 'collapsed'    – FAB only (bottom-right of viewport)
+             // 'floating'     – free-positioned panel (user x,y; persisted)
+             // 'dock-left'    – overlays the transcript column
+             // 'dock-right'   – overlays the right rail
+             // 'dock-full'    – overlays both columns (never under the sidebar
+             //                  or bottom audio player)
+             const chatPanelState = ref('collapsed');
+             const chatPanelX = ref(null);
+             const chatPanelY = ref(null);
+             const chatPanelW = ref(480);  // user-resizable default
+             const chatPanelH = ref(640);
+             const chatLayoutTick = ref(0);  // bumped on resize/sidebar-toggle
+             const chatDragActive = ref(false);
+             const chatResizeActive = ref(false);
+             // Last user-chosen dock target — remembered across sessions
+             // so the single dock button can re-dock to wherever the
+             // user prefers without re-picking from the dropdown.
+             const chatLastDock = ref(
+                 (typeof localStorage !== 'undefined' && localStorage.getItem('chat_last_dock')) || 'right'
+             );
+             const chatDockMenuOpen = ref(false);
+             const setChatLastDock = (target) => {
+                 chatLastDock.value = target;
+                 try { localStorage.setItem('chat_last_dock', target); } catch (e) { /* ignore */ }
+             };
+             let chatDragStartX = 0;
+             let chatDragStartY = 0;
+             let chatDragInitialX = 0;
+             let chatDragInitialY = 0;
+
+             // Pull the bounding rect of a target element. Returns null
+             // if the element isn't in the DOM (panel hasn't mounted yet).
+             const _rect = (sel) => {
+                 const el = document.querySelector(sel);
+                 return el ? el.getBoundingClientRect() : null;
+             };
+
+             // Compute the panel's inline style for the active state.
+             // Position of the collapsed FAB derives from the same
+             // #mainContentColumns rect as the floating/docked panel —
+             // single source of truth — so the FAB sits just inside the
+             // bottom-right corner of the content area regardless of
+             // whether the audio player is docked at the top or bottom.
+             // Falls back to viewport-bottom-right with a small inset
+             // when the rect isn't available yet (initial render).
+             const floatingChatFabStyle = computed(() => {
+                 void chatLayoutTick.value;
+                 const r = _rect('#mainContentColumns');
+                 if (r && r.width > 0) {
+                     return {
+                         position: 'fixed',
+                         top: 'auto',
+                         bottom: (window.innerHeight - r.bottom + 24) + 'px',
+                         left: 'auto',
+                         right: (window.innerWidth - r.right + 24) + 'px',
+                     };
+                 }
+                 return {};  // falls back to CSS bottom: 84px right: 24px
+             });
+
+             // Height of the strip under the recording view's content columns
+             // (bottom audio player, theme status bars), published on the root
+             // element as --detail-bottom-inset so the processing queue
+             // (progress-popup.html, primitives.css) can sit above it. Removed
+             // outside the recording view. Re-measured on the layout changes the
+             // watcher sees, and by a ResizeObserver for a theme switch, a
+             // breakpoint or the player growing for video.
+             let _detailInsetObserver = null;
+             let _detailInsetObserved = null;
+             const publishDetailBottomInset = () => {
+                 const root = document.documentElement;
+                 const cols = document.querySelector('#mainContentColumns');
+                 if (typeof ResizeObserver !== 'undefined' && cols !== _detailInsetObserved) {
+                     if (!_detailInsetObserver) _detailInsetObserver = new ResizeObserver(() => publishDetailBottomInset());
+                     _detailInsetObserver.disconnect();
+                     if (cols) _detailInsetObserver.observe(cols);
+                     _detailInsetObserved = cols;
+                 }
+                 const colsRect = cols && cols.getClientRects().length > 0 ? cols.getBoundingClientRect() : null;
+                 if (colsRect && colsRect.height > 0) {
+                     root.style.setProperty('--detail-bottom-inset', Math.max(0, Math.round(window.innerHeight - colsRect.bottom)) + 'px');
+                 } else {
+                     root.style.removeProperty('--detail-bottom-inset');
+                 }
+             };
+             watch(
+                 () => [chatLayoutTick.value, currentView.value, selectedRecording.value?.id],
+                 publishDetailBottomInset,
+                 { flush: 'post' }
+             );
+
+             // Reactive on chatLayoutTick so resize / sidebar toggle
+             // trigger recompute.
+             const floatingChatPanelStyle = computed(() => {
+                 // Touch the tick to register reactivity for resize updates.
+                 void chatLayoutTick.value;
+
+                 if (chatPanelState.value === 'floating' && chatPanelX.value == null) {
+                     const r = _rect('#mainContentColumns');
+                     if (r && r.width > 0) {
+                         return {
+                             top: (r.bottom - chatPanelH.value - 24) + 'px',
+                             left: (r.right - chatPanelW.value - 24) + 'px',
+                             width: chatPanelW.value + 'px',
+                             height: chatPanelH.value + 'px',
+                             right: 'auto',
+                             bottom: 'auto'
+                         };
+                     }
+                 }
+                 if (chatPanelState.value === 'floating' && chatPanelX.value != null) {
+                     return {
+                         top: chatPanelY.value + 'px',
+                         left: chatPanelX.value + 'px',
+                         width: chatPanelW.value + 'px',
+                         height: chatPanelH.value + 'px',
+                         right: 'auto',
+                         bottom: 'auto'
+                     };
+                 }
+                 if (chatPanelState.value === 'dock-left') {
+                     const r = _rect('#leftMainColumn');
+                     if (r && r.width > 0) {
+                         return {
+                             left: r.left + 'px',
+                             top: r.top + 'px',
+                             width: r.width + 'px',
+                             height: r.height + 'px',
+                             right: 'auto',
+                             bottom: 'auto',
+                             borderRadius: '0',
+                         };
+                     }
+                 }
+                 if (chatPanelState.value === 'dock-right') {
+                     const r = _rect('#rightMainColumn');
+                     if (r && r.width > 0) {
+                         return {
+                             left: r.left + 'px',
+                             top: r.top + 'px',
+                             width: r.width + 'px',
+                             height: r.height + 'px',
+                             right: 'auto',
+                             bottom: 'auto',
+                             borderRadius: '0',
+                         };
+                     }
+                 }
+                 if (chatPanelState.value === 'dock-full') {
+                     // Span both content columns. Use the parent
+                     // #mainContentColumns rect so the panel naturally
+                     // stays within the content area (right of sidebar,
+                     // above bottom audio player).
+                     const r = _rect('#mainContentColumns');
+                     if (r && r.width > 0) {
+                         return {
+                             left: r.left + 'px',
+                             top: r.top + 'px',
+                             width: r.width + 'px',
+                             height: r.height + 'px',
+                             right: 'auto',
+                             bottom: 'auto',
+                             borderRadius: '0',
+                         };
+                     }
+                 }
+                 return {};
+             });
+
+             // One chat layout for every recording (best-effort; ignores
+             // errors). It used to be stored per recording with absolute
+             // viewport coordinates, so the panel opened on some recordings
+             // only and landed mid-page after the window or sidebar changed.
+             // The floating position is now kept as the gap to the
+             // bottom-right corner of #mainContentColumns, the corner the
+             // panel opens from, and every layout change re-applies that gap.
+             const CHAT_PANEL_KEY = 'chat_panel_layout';
+             let _chatAnchor = null;  // {dx, dy} of the floating panel
+             const saveChatPanelPosition = () => {
+                 const data = { state: chatPanelState.value, w: chatPanelW.value, h: chatPanelH.value };
+                 const r = _rect('#mainContentColumns');
+                 if (chatPanelState.value === 'floating' && chatPanelX.value != null && r && r.width > 0) {
+                     data.dx = Math.round(r.right - (chatPanelX.value + chatPanelW.value));
+                     data.dy = Math.round(r.bottom - (chatPanelY.value + chatPanelH.value));
+                     _chatAnchor = { dx: data.dx, dy: data.dy };
+                 } else if (_chatAnchor) {
+                     data.dx = _chatAnchor.dx;
+                     data.dy = _chatAnchor.dy;
+                 }
+                 try { localStorage.setItem(CHAT_PANEL_KEY, JSON.stringify(data)); } catch (e) { /* ignore */ }
+             };
+             const _applyChatAnchor = () => {
+                 if (!_chatAnchor || chatPanelState.value !== 'floating') return;
+                 if (chatDragActive.value || chatResizeActive.value) return;
+                 const r = _rect('#mainContentColumns');
+                 if (!r || r.width <= 0) return;
+                 chatPanelX.value = r.right - chatPanelW.value - _chatAnchor.dx;
+                 chatPanelY.value = r.bottom - chatPanelH.value - _chatAnchor.dy;
+             };
+             const restoreChatPanelPosition = () => {
+                 const validStates = ['collapsed', 'floating', 'dock-left', 'dock-right', 'dock-full'];
+                 let data = null;
+                 try {
+                     data = JSON.parse(localStorage.getItem(CHAT_PANEL_KEY) || 'null');
+                     // Drop the old per-recording entries.
+                     for (let i = localStorage.length - 1; i >= 0; i--) {
+                         const k = localStorage.key(i);
+                         if (k && k.startsWith('chat_panel_pos_')) localStorage.removeItem(k);
+                     }
+                 } catch (e) { data = null; }
+                 if (!data || !validStates.includes(data.state)) {
+                     chatPanelState.value = 'collapsed';
+                     return;
+                 }
+                 if (data.w) chatPanelW.value = data.w;
+                 if (data.h) chatPanelH.value = data.h;
+                 chatPanelState.value = data.state;
+                 _chatAnchor = Number.isFinite(data.dx) && Number.isFinite(data.dy)
+                     ? { dx: data.dx, dy: data.dy } : null;
+                 if (data.state === 'floating') {
+                     if (!_chatAnchor) _chatAnchor = { dx: 24, dy: 24 };
+                     // Placed by the next layout pass, once the detail view
+                     // of this recording has its final size.
+                     chatPanelX.value = null;
+                     chatPanelY.value = null;
+                 }
+             };
+
+             const openChatPanel = () => {
+                 if (chatPanelState.value === 'collapsed') {
+                     // Use #mainContentColumns as the single bounds
+                     // reference — same as the docked/floating panel
+                     // clamp logic — so the FAB→panel transition lands
+                     // inside the actual content area regardless of
+                     // whether the audio player is docked at the top
+                     // or bottom of the layout.
+                     const r = _rect('#mainContentColumns');
+                     chatPanelState.value = 'floating';
+                     chatPanelX.value = r ? (r.right - chatPanelW.value - 24) : (window.innerWidth - chatPanelW.value - 24);
+                     chatPanelY.value = r ? (r.bottom - chatPanelH.value - 24) : (window.innerHeight - chatPanelH.value - 80);
+                 }
+                 saveChatPanelPosition();
+                 // Focus the input so the user can type immediately, instead of
+                 // having to click into it first. nextTick waits for the panel
+                 // (v-else of the FAB) to mount. A disabled input (recording not
+                 // yet transcribed) just ignores focus, which is fine.
+                 nextTick(() => {
+                     try { chatInputRef.value?.focus(); } catch (_) { /* element not mounted */ }
+                 });
+             };
+
+             // South-east corner resize handle drag — only active in
+             // floating mode. Touch-friendly.
+             const startChatPanelResize = (event) => {
+                 if (chatPanelState.value !== 'floating') return;
+                 const isTouch = event.touches != null;
+                 const point = isTouch ? event.touches[0] : event;
+                 chatResizeActive.value = true;
+                 const startW = chatPanelW.value;
+                 const startH = chatPanelH.value;
+                 const startPX = point.clientX;
+                 const startPY = point.clientY;
+
+                 const MIN_W = 320, MIN_H = 360;
+                 const MAX_W = Math.min(window.innerWidth - chatPanelX.value - 16, 1200);
+                 const MAX_H = Math.min(window.innerHeight - chatPanelY.value - 16, 900);
+
+                 const moveHandler = (e) => {
+                     const p = e.touches ? e.touches[0] : e;
+                     chatPanelW.value = Math.max(MIN_W, Math.min(MAX_W, startW + (p.clientX - startPX)));
+                     chatPanelH.value = Math.max(MIN_H, Math.min(MAX_H, startH + (p.clientY - startPY)));
+                 };
+                 const endHandler = () => {
+                     chatResizeActive.value = false;
+                     document.removeEventListener('mousemove', moveHandler);
+                     document.removeEventListener('mouseup', endHandler);
+                     document.removeEventListener('touchmove', moveHandler);
+                     document.removeEventListener('touchend', endHandler);
+                     saveChatPanelPosition();
+                 };
+                 document.addEventListener('mousemove', moveHandler);
+                 document.addEventListener('mouseup', endHandler);
+                 document.addEventListener('touchmove', moveHandler, { passive: true });
+                 document.addEventListener('touchend', endHandler);
+                 event.preventDefault();
+                 event.stopPropagation();
+             };
+             const collapseChatPanel = () => {
+                 chatPanelState.value = 'collapsed';
+                 saveChatPanelPosition();
+             };
+             const dockChatPanel = (target) => {
+                 // target: 'left' | 'right' | 'full' | 'floating'
+                 if (target === 'floating' && chatPanelX.value == null) {
+                     const panelEl = document.querySelector('.floating-chat-panel');
+                     if (panelEl) {
+                         const rect = panelEl.getBoundingClientRect();
+                         chatPanelX.value = rect.left;
+                         chatPanelY.value = rect.top;
+                     }
+                 }
+                 chatPanelState.value = target === 'floating' ? 'floating' : ('dock-' + target);
+                 // Remember non-floating dock choices for the split button.
+                 if (target !== 'floating') setChatLastDock(target);
+                 chatDockMenuOpen.value = false;
+                 saveChatPanelPosition();
+             };
+             const toggleChatDockToLast = () => {
+                 // Primary action of the split button: if currently
+                 // docked to chatLastDock, undock back to floating;
+                 // otherwise dock to the last-used target.
+                 const currentDock = chatPanelState.value.startsWith('dock-')
+                     ? chatPanelState.value.slice(5) : null;
+                 if (currentDock === chatLastDock.value) {
+                     dockChatPanel('floating');
+                 } else {
+                     dockChatPanel(chatLastDock.value);
+                 }
+             };
+             const toggleChatPanelMax = () => {
+                 // Backward-compatible alias used by old template; toggle full vs floating
+                 if (chatPanelState.value === 'dock-full') {
+                     dockChatPanel('floating');
+                 } else {
+                     dockChatPanel('full');
+                 }
+             };
+
+             const startChatPanelDrag = (event) => {
+                 // Click vs drag: don't enter drag until pointer moves
+                 // beyond DRAG_THRESHOLD. A pure click on the header is
+                 // a no-op (no accidental docking / floating switch).
+                 const DRAG_THRESHOLD = 6;
+                 const isTouch = event.touches != null;
+                 const point = isTouch ? event.touches[0] : event;
+                 const startX = point.clientX;
+                 const startY = point.clientY;
+                 let dragStarted = false;
+                 let startedFromState = chatPanelState.value;
+
+                 const ensureDragStarted = (p) => {
+                     if (dragStarted) return;
+                     if (Math.abs(p.clientX - startX) < DRAG_THRESHOLD &&
+                         Math.abs(p.clientY - startY) < DRAG_THRESHOLD) {
+                         return;
+                     }
+                     dragStarted = true;
+                     chatDragActive.value = true;
+
+                     // If panel was docked, pop out into floating mode
+                     // at the cursor position with the user's preferred
+                     // floating size.
+                     if (startedFromState !== 'floating') {
+                         chatPanelX.value = Math.max(0, p.clientX - 100);
+                         chatPanelY.value = Math.max(0, p.clientY - 18);
+                     } else {
+                         // Use current panel rect so it doesn't jump.
+                         const panelEl = document.querySelector('.floating-chat-panel');
+                         if (panelEl) {
+                             const r = panelEl.getBoundingClientRect();
+                             chatPanelX.value = r.left;
+                             chatPanelY.value = r.top;
+                         }
+                     }
+                     chatPanelState.value = 'floating';
+                     chatDragStartX = p.clientX;
+                     chatDragStartY = p.clientY;
+                     chatDragInitialX = chatPanelX.value || 0;
+                     chatDragInitialY = chatPanelY.value || 0;
+                 };
+
+                 const moveHandler = (e) => {
+                     const p = e.touches ? e.touches[0] : e;
+                     ensureDragStarted(p);
+                     if (!dragStarted) return;
+                     chatPanelX.value = chatDragInitialX + (p.clientX - chatDragStartX);
+                     chatPanelY.value = chatDragInitialY + (p.clientY - chatDragStartY);
+                 };
+                 const endHandler = () => {
+                     chatDragActive.value = false;
+                     document.removeEventListener('mousemove', moveHandler);
+                     document.removeEventListener('mouseup', endHandler);
+                     document.removeEventListener('touchmove', moveHandler);
+                     document.removeEventListener('touchend', endHandler);
+                     if (!dragStarted) return; // Pure click — no-op.
+
+                     // On release: snap to a corner of the main content
+                     // area if released near one. Otherwise stay floating
+                     // clamped inside the main content rect. We never
+                     // auto-dock to a column on drop — that's an
+                     // explicit user action via the dock buttons.
+                     const main = document.querySelector('main.main-content');
+                     const mainRect = main ? main.getBoundingClientRect() : null;
+                     const w = chatPanelW.value;
+                     const h = chatPanelH.value;
+
+                     // Use the actual #mainContentColumns rect for
+                     // clamping, NOT main.main-content. The <main>
+                     // element has padding-left: 320px when the sidebar
+                     // is open, but getBoundingClientRect includes the
+                     // padding region, so clamping to main.rect.left
+                     // would happily let the panel slip behind the
+                     // sidebar. #mainContentColumns is the column-split
+                     // area only — its left edge is the actual start of
+                     // content, its right is the viewport right edge,
+                     // its top/bottom are below the meta strip and
+                     // above the bottom audio bar.
+                     const cols = _rect('#mainContentColumns');
+                     if (cols) {
+                         const CORNER_SNAP = 80;
+                         const distL = Math.abs(chatPanelX.value - cols.left);
+                         const distR = Math.abs(chatPanelX.value + w - cols.right);
+                         const distT = Math.abs(chatPanelY.value - cols.top);
+                         const distB = Math.abs(chatPanelY.value + h - cols.bottom);
+                         if (distL < CORNER_SNAP) chatPanelX.value = cols.left + 12;
+                         else if (distR < CORNER_SNAP) chatPanelX.value = cols.right - w - 12;
+                         if (distT < CORNER_SNAP) chatPanelY.value = cols.top + 12;
+                         else if (distB < CORNER_SNAP) chatPanelY.value = cols.bottom - h - 12;
+
+                         // Final hard clamp inside the columns area.
+                         chatPanelX.value = Math.max(
+                             cols.left + 8,
+                             Math.min(chatPanelX.value, cols.right - w - 8)
+                         );
+                         chatPanelY.value = Math.max(
+                             cols.top + 8,
+                             Math.min(chatPanelY.value, cols.bottom - h - 8)
+                         );
+                     }
+                     saveChatPanelPosition();
+                 };
+                 document.addEventListener('mousemove', moveHandler);
+                 document.addEventListener('mouseup', endHandler);
+                 document.addEventListener('touchmove', moveHandler, { passive: true });
+                 document.addEventListener('touchend', endHandler);
+                 // Don't preventDefault — we need to allow click on
+                 // children (close button etc) to work if the user
+                 // didn't actually drag.
+             };
+
+             // Pull a floating panel back inside the content area (#383).
+             // Position and size are persisted per recording and restored
+             // verbatim, and the drag handler only clamps on release, so a
+             // panel saved on a large window came back off-screen on a
+             // smaller one — with its header, and therefore its close and
+             // dock buttons, above the visible area and unreachable. The
+             // only way out was clearing localStorage by hand. Clamping
+             // here covers both the restore (the selectedRecording watch
+             // bumps the layout on the next tick) and a live resize.
+             const clampChatPanelIntoView = () => {
+                 if (chatPanelState.value !== 'floating') return;
+                 if (chatPanelX.value == null || chatPanelY.value == null) return;
+                 // Don't fight the user mid-gesture; the drag and resize
+                 // handlers clamp on release.
+                 if (chatDragActive.value || chatResizeActive.value) return;
+                 const cols = _rect('#mainContentColumns');
+                 if (!cols || cols.width <= 0) return;
+
+                 // Shrink first: clamping a panel that no longer fits would
+                 // otherwise push its left/top edge off the other side.
+                 const MIN_W = 320, MIN_H = 360;
+                 chatPanelW.value = Math.max(MIN_W, Math.min(chatPanelW.value, cols.width - 16));
+                 chatPanelH.value = Math.max(MIN_H, Math.min(chatPanelH.value, cols.height - 16));
+
+                 // Math.max last so the top-left corner always wins when the
+                 // panel is larger than the area it has to fit into: a
+                 // reachable header matters more than a fully visible panel.
+                 chatPanelX.value = Math.max(
+                     cols.left + 8,
+                     Math.min(chatPanelX.value, cols.right - chatPanelW.value - 8)
+                 );
+                 chatPanelY.value = Math.max(
+                     cols.top + 8,
+                     Math.min(chatPanelY.value, cols.bottom - chatPanelH.value - 8)
+                 );
+             };
+
+             // Bump the layout tick on window resize / sidebar toggle so
+             // the docked positioning style recomputes.
+             const _bumpChatLayout = () => {
+                 _applyChatAnchor();
+                 clampChatPanelIntoView();
+                 chatLayoutTick.value += 1;
+             };
+             if (typeof window !== 'undefined') {
+                 window.addEventListener('resize', _bumpChatLayout);
+                 // Close the floating-chat dock dropdown on any outside click.
+                 document.addEventListener('click', (e) => {
+                     if (!chatDockMenuOpen.value) return;
+                     if (!e.target.closest('.floating-chat-dock-split')) {
+                         chatDockMenuOpen.value = false;
+                     }
+                 });
+             }
+
+             // Single source of truth for chat bounds is the
+             // #mainContentColumns rect (right of sidebar, between
+             // meta strip / top player and bottom audio bar). A
+             // ResizeObserver watching that one element catches every
+             // future layout change automatically — player moved
+             // top↔bottom, sidebar collapsed/expanded, columns resized,
+             // viewport resized, mobile-bottom-nav appearing or not —
+             // so we don't have to add a new bump for every layout
+             // input. Re-attach if/when the detail view re-mounts.
+             let _chatBoundsObserver = null;
+             const _attachChatBoundsObserver = () => {
+                 if (typeof ResizeObserver === 'undefined') return;
+                 const target = document.getElementById('mainContentColumns');
+                 if (!target) return;
+                 if (_chatBoundsObserver) _chatBoundsObserver.disconnect();
+                 _chatBoundsObserver = new ResizeObserver(_bumpChatLayout);
+                 _chatBoundsObserver.observe(target);
+             };
+
+             // Restore chat panel position whenever the selected recording changes.
+             watch(selectedRecording, (newRec) => {
+                 if (newRec) {
+                     restoreChatPanelPosition();
+                     nextTick(() => {
+                         _bumpChatLayout();
+                         // The detail view (and #mainContentColumns) just
+                         // mounted/re-mounted; (re-)attach the observer.
+                         _attachChatBoundsObserver();
+                     });
+                 }
+             }, { immediate: false });
+
+             // Note: a top↔bottom player swap also changes the height of
+             // #mainContentColumns (because the player occupies space on
+             // a different side of the flex column), so the
+             // ResizeObserver above is the only handler needed for that
+             // case. No explicit watch on audioPlayerPosition required.
+
+             // --- Audio Player State (Main Player) ---
+             const playerVolume = ref(1.0);
+             const audioIsPlaying = ref(false);
+             const audioCurrentTime = ref(0);
+             const audioDuration = ref(0);
+             const audioIsMuted = ref(false);
+             const audioIsLoading = ref(false);
+             const asrEditorAudio = ref(null);
+             const playbackRate = ref(1.0);
+             const showSpeedMenu = ref(false);
+             const playbackSpeeds = [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0];
+             const speedMenuPosition = ref({});
+             const showVolumeSlider = ref(false);
+             const showDuplicatesModal = ref(false);
+             const videoCollapsed = ref(false);
+             // Desktop docked-video panel: shows the video in a strip across
+             // the bottom of the transcript column via a SEPARATE muted
+             // <video id="dockVideoElement"> that follows the main player
+             // (no teleport — that crashed Vue's patcher previously).
+             // In-memory ref: off on fresh load, sticky across video
+             // recordings during the session.
+             const videoDockEnabled = ref(false);
+             const isVideoRecording = computed(() =>
+                 !!(selectedRecording.value
+                    && selectedRecording.value.mime_type
+                    && selectedRecording.value.mime_type.startsWith('video/'))
+             );
+             const toggleVideoDock = () => { videoDockEnabled.value = !videoDockEnabled.value; };
+             // Which of the four column tiles the docked video parks in.
+             // Persisted to localStorage (unlike the on/off toggle, which is
+             // session-only). Validated against the known set so a stale/bad
+             // value can't render the dock into nowhere.
+             const _validDockPositions = ['left-top', 'left-bottom', 'right-top', 'right-bottom'];
+             const _storedDockPosition = (() => {
+                 try { return localStorage.getItem('videoDockPosition'); } catch (e) { return null; }
+             })();
+             const videoDockPosition = ref(_validDockPositions.includes(_storedDockPosition) ? _storedDockPosition : 'left-bottom');
+             const _persistVideoDockPosition = () => {
+                 try { localStorage.setItem('videoDockPosition', videoDockPosition.value); } catch (e) { /* ignore */ }
+             };
+             const cycleVideoDockColumn = () => {
+                 const [col, vert] = videoDockPosition.value.split('-');
+                 videoDockPosition.value = (col === 'left' ? 'right' : 'left') + '-' + vert;
+                 _persistVideoDockPosition();
+             };
+             const cycleVideoDockVertical = () => {
+                 const [col, vert] = videoDockPosition.value.split('-');
+                 videoDockPosition.value = col + '-' + (vert === 'bottom' ? 'top' : 'bottom');
+                 _persistVideoDockPosition();
+             };
+             // Adjustable dock height, persisted to localStorage. Clamped to a
+             // sane min and a viewport-relative max at drag time.
+             const VIDEO_DOCK_MIN_H = 120;
+             const _videoDockMaxH = () => Math.round((window.innerHeight || 800) * 0.7);
+             const _storedDockHeight = (() => {
+                 try { return parseInt(localStorage.getItem('videoDockHeight'), 10); } catch (e) { return NaN; }
+             })();
+             const videoDockHeight = ref(Number.isFinite(_storedDockHeight) && _storedDockHeight >= VIDEO_DOCK_MIN_H ? _storedDockHeight : 260);
+             // Drag the dock's content-facing edge to resize. Direction depends
+             // on which tile it's in: a bottom dock grows when its top edge is
+             // dragged up; a top dock grows when its bottom edge is dragged down.
+             const startVideoDockResize = (event) => {
+                 event.preventDefault();
+                 const startY = event.clientY;
+                 const startH = videoDockHeight.value;
+                 const isBottom = videoDockPosition.value.endsWith('bottom');
+                 const maxH = _videoDockMaxH();
+                 document.body.style.userSelect = 'none';
+                 document.body.style.cursor = 'ns-resize';
+                 const onMove = (e) => {
+                     const dy = e.clientY - startY;
+                     let h = startH + (isBottom ? -dy : dy);
+                     h = Math.max(VIDEO_DOCK_MIN_H, Math.min(maxH, h));
+                     videoDockHeight.value = h;
+                 };
+                 const onUp = () => {
+                     document.removeEventListener('mousemove', onMove);
+                     document.removeEventListener('mouseup', onUp);
+                     document.body.style.userSelect = '';
+                     document.body.style.cursor = '';
+                     try { localStorage.setItem('videoDockHeight', String(videoDockHeight.value)); } catch (e) { /* ignore */ }
+                 };
+                 document.addEventListener('mousemove', onMove);
+                 document.addEventListener('mouseup', onUp);
+             };
+             const videoFullscreen = ref(false);
+             const fullscreenControlsVisible = ref(true);
+             const fullscreenControlsTimer = ref(null);
+             const duplicatesModalData = ref(null);
+
+             // --- Modal Audio Player State (Independent from main) ---
+             const modalAudioCurrentTime = ref(0);
+             const modalAudioDuration = ref(0);
+             const modalAudioIsPlaying = ref(false);
+             const modalPlaybackRate = ref(1.0);
+
+             // --- Column Resizing State ---
+             const leftColumnWidth = ref(60);
+             const rightColumnWidth = ref(40);
+             const isResizing = ref(false);
+             // Re-flow the docked chat panel whenever the columns resize
+             // (otherwise the chat keeps the previous column width).
+             watch([leftColumnWidth, rightColumnWidth], () => {
+                 chatLayoutTick.value += 1;
+             });
+             // Also re-flow when the sidebar toggles, since the main
+             // content area shifts.
+             watch(isSidebarCollapsed, () => {
+                 nextTick(() => { chatLayoutTick.value += 1; });
+             });
+
+             // --- App Configuration ---
+             const useAsrEndpoint = ref(false);
+             const connectorSupportsDiarization = ref(false);  // Connector capability for diarization UI
+             const connectorSupportsSpeakerCount = ref(false);  // Connector capability for min/max speakers
+             const connectorSupportsExactSpeakerCount = ref(false); // Connector accepts exactly-N speakers only (#362)
+             const speakerCountMode = ref('range');           // User pref: 'range' (min/max) or 'single' (one count)
+             const connectorSupportsHotwords = ref(false);     // Connector accepts hotword/keyword biasing
+             const connectorSupportsInitialPrompt = ref(false); // Connector accepts initial prompt / context hint
+             const showTimestampsSimpleView = ref(false);     // User pref: display timestamps in simple view
+             const editorAutosave = ref(false);                // User pref: autosave transcript editor
+             const audioPlayerPosition = ref('bottom');        // User pref: 'bottom' or 'top' for desktop player placement
+             const currentUserName = ref('');
+             const canDeleteRecordings = ref(true);
+             const enableAudioRemovedFilter = ref(false);
+
+             // --- Reprocessing Polls ---
+             const reprocessingPolls = ref(new Map());
+
+             // --- Virtual Scroll Container Refs ---
+             const speakerModalTranscriptRef = ref(null);
+             const mainTranscriptRef = ref(null);
+             const asrEditorSaveFlash = ref(false);  // Brief "Saved" indicator after Save (without close)
+
+             // --- Computed properties needed by composables ---
+             const isMobileScreen = computed(() => windowWidth.value < 1024);
+
+             // Collapse the sidebar when the window becomes narrow enough that
+             // it turns into an overlay. Below the lg breakpoint an expanded
+             // sidebar draws a backdrop over the whole app, so a desktop window
+             // dragged narrow -- or, far more often, an iPad turned to portrait
+             // -- would otherwise grey itself out with no hint as to why.
+             // Only the crossing matters, so someone who opens the sidebar on a
+             // narrow screen keeps it open.
+             watch(isMobileScreen, (narrow) => {
+                 if (narrow) isSidebarCollapsed.value = true;
+             });
+
+             // Word-count meta surfaced in the right-rail tab labels. We
+             // strip HTML and collapse whitespace before counting so
+             // markdown-rendered summary HTML doesn't inflate the count.
+             const _countWords = (raw) => {
+                 if (!raw) return 0;
+                 const text = String(raw).replace(/<[^>]*>/g, ' ').trim();
+                 if (!text) return 0;
+                 return text.split(/\s+/).length;
+             };
+             const _formatCount = (n) => {
+                 if (n < 1000) return String(n);
+                 if (n < 10000) return (n / 1000).toFixed(1).replace(/\.0$/, '') + 'k';
+                 return Math.round(n / 1000) + 'k';
+             };
+             const summaryWordCount = computed(() => {
+                 if (!selectedRecording.value) return '';
+                 const n = _countWords(selectedRecording.value.summary);
+                 return n ? _formatCount(n) : '';
+             });
+             const notesWordCount = computed(() => {
+                 if (!selectedRecording.value) return '';
+                 const n = _countWords(selectedRecording.value.notes);
+                 return n ? _formatCount(n) : '';
+             });
+
+             // ---------------------------------------------------------------
+             // Recording stats — per-speaker speaking time, % of audio, turn
+             // counts, word counts and WPM, plus a silence row aggregating the
+             // gaps between consecutive segments. Surfaces a Stats tab in the
+             // right rail only when diarized transcript segments with
+             // start/end times are available; otherwise empty/null.
+             //
+             // Pure derivation from processedTranscription.simpleSegments +
+             // recording.duration. No backend change.
+             // ---------------------------------------------------------------
+             const _fmtMmSs = (totalSec) => {
+                 if (totalSec == null || !isFinite(totalSec)) return '—';
+                 const s = Math.max(0, Math.round(totalSec));
+                 const m = Math.floor(s / 60);
+                 const r = s % 60;
+                 return `${m}:${String(r).padStart(2, '0')}`;
+             };
+             const recordingStats = computed(() => {
+                 const rec = selectedRecording.value;
+                 const pt = processedTranscription.value;
+                 if (!rec || !pt) return null;
+                 const segs = pt.simpleSegments || [];
+                 if (segs.length === 0) return null;
+                 // Require time info on at least the first segment.
+                 const hasTimes = segs.every(s =>
+                     typeof s.startTime === 'number' &&
+                     typeof s.endTime === 'number' &&
+                     isFinite(s.startTime) && isFinite(s.endTime)
+                 );
+                 if (!hasTimes) return null;
+
+                 // Per-speaker aggregation.
+                 const bySpeaker = new Map();  // speakerId → { name, color, seconds, turns, words, firstStart }
+                 let totalSpeakingSeconds = 0;
+                 segs.forEach((seg, idx) => {
+                     const dur = Math.max(0, (seg.endTime || 0) - (seg.startTime || 0));
+                     const wordCount = (seg.sentence || '').trim().split(/\s+/).filter(Boolean).length;
+                     const id = seg.speakerId || 'unknown';
+                     let agg = bySpeaker.get(id);
+                     if (!agg) {
+                         agg = {
+                             speakerId: id,
+                             name: seg.speaker || id,
+                             color: seg.color || 'speaker-color-1',
+                             seconds: 0,
+                             words: 0,
+                             turns: 0,
+                             firstStart: seg.startTime,
+                         };
+                         bySpeaker.set(id, agg);
+                     }
+                     agg.seconds += dur;
+                     agg.words += wordCount;
+                     // A new "turn" = previous segment had a different speaker.
+                     const prev = segs[idx - 1];
+                     if (!prev || prev.speakerId !== seg.speakerId) {
+                         agg.turns += 1;
+                     }
+                     totalSpeakingSeconds += dur;
+                 });
+
+                 // Silence: gaps between consecutive segments + leading/trailing gap.
+                 const totalAudioSeconds = Number(rec.duration) || segs[segs.length - 1].endTime || 0;
+                 let silenceSeconds = 0;
+                 for (let i = 0; i < segs.length - 1; i++) {
+                     const gap = (segs[i + 1].startTime || 0) - (segs[i].endTime || 0);
+                     if (gap > 0) silenceSeconds += gap;
+                 }
+                 // Leading silence before first segment.
+                 if (segs[0].startTime > 0) silenceSeconds += segs[0].startTime;
+                 // Trailing silence after last segment (only if duration known).
+                 if (totalAudioSeconds > 0) {
+                     const trail = totalAudioSeconds - segs[segs.length - 1].endTime;
+                     if (trail > 0) silenceSeconds += trail;
+                 }
+
+                 // Build sorted speaker rows.
+                 const denominator = totalAudioSeconds > 0 ? totalAudioSeconds : (totalSpeakingSeconds + silenceSeconds);
+                 const speakerRows = Array.from(bySpeaker.values())
+                     .sort((a, b) => b.seconds - a.seconds)
+                     .map(agg => ({
+                         speakerId: agg.speakerId,
+                         name: agg.name,
+                         color: agg.color,
+                         seconds: agg.seconds,
+                         durationLabel: _fmtMmSs(agg.seconds),
+                         pct: denominator > 0 ? (agg.seconds / denominator) * 100 : 0,
+                         turns: agg.turns,
+                         words: agg.words,
+                         wpm: agg.seconds > 0 ? Math.round((agg.words / agg.seconds) * 60) : 0,
+                     }));
+
+                 return {
+                     speakerRows,
+                     silence: {
+                         seconds: silenceSeconds,
+                         durationLabel: _fmtMmSs(silenceSeconds),
+                         pct: denominator > 0 ? (silenceSeconds / denominator) * 100 : 0,
+                     },
+                     total: {
+                         seconds: denominator,
+                         durationLabel: _fmtMmSs(denominator),
+                         speakingSeconds: totalSpeakingSeconds,
+                         speakers: speakerRows.length,
+                         turns: segs.length,
+                         words: speakerRows.reduce((s, r) => s + r.words, 0),
+                     },
+                 };
+             });
+             const hasRecordingStats = computed(() =>
+                 !!recordingStats.value && recordingStats.value.speakerRows.length > 0
+             );
+             // Aggregate `{{name}}` variables across the currently selected
+             // tags / folder / user / admin prompt chain. The pure helpers
+             // live in modules/utils/prompt-variables.js so they can be unit
+             // tested with Vitest.
+             const selectedPromptVariables = computed(() => {
+                 const tagsWithPrompts = (Array.isArray(selectedTagIds.value) && Array.isArray(availableTags.value))
+                     ? selectedTagIds.value.map(id => availableTags.value.find(t => t.id === id)).filter(Boolean)
+                     : [];
+                 const folder = (selectedFolderId.value && Array.isArray(availableFolders.value))
+                     ? (availableFolders.value.find(f => f.id === selectedFolderId.value) || null)
+                     : null;
+                 return buildVariableList({
+                     tagsWithPrompts,
+                     folder,
+                     userPrompt: userSummaryPrompt.value,
+                     adminPrompt: adminDefaultSummaryPrompt.value,
+                 });
+             });
+
+             // Variables of the Regenerate summary run: those in the prompt
+             // being run and in the added instructions (#584).
+             const reprocessAvailableVariables = computed(() => {
+                 if (!regenSummary.recording) return [];
+                 const base = regenSummary.base || {};
+                 const typeOf = { tag: 'tag', tags: 'tag', folder: 'folder', user: 'user', admin: 'admin', default: 'admin' };
+                 return runVariables({
+                     prompt: regenSummary.prompt,
+                     instructions: regenSummary.instructions,
+                     sourceType: typeOf[base.kind] || 'instructions',
+                     sourceName: base.name || regenSourceLabel.value,
+                     instructionsName: safeT('regenerateSummary.instructionsSource'),
+                 });
+             });
+             const regenEdited = computed(() => {
+                 const base = regenSummary.base;
+                 return !!base && promptsDiffer(regenSummary.prompt, base.prompt);
+             });
+             const regenSourceLabel = computed(() => (regenSummary.base
+                 ? sourceLabel(safeT, regenSummary.base, regenEdited.value) : ''));
+             const regenSaveLabel = computed(() => {
+                 const base = regenSummary.base;
+                 if (!regenEdited.value || !base || !base.save_target) return '';
+                 if (!normalizePrompt(regenSummary.prompt)) return '';
+                 return saveLabel(safeT, base.save_target);
+             });
+             const regenStartFromGroups = computed(() => groupStartFrom(regenSummary.startFrom));
+             const regenOptionLabel = (option) => optionLabel(safeT, option);
+             const regenVariablesSetCount = computed(() => reprocessAvailableVariables.value
+                 .filter(v => String(reprocessPromptVariables[v.name] || '').trim() !== '').length);
+             const regenCanRun = computed(() => !!regenSummary.recording && !regenSummary.loading
+                 && !regenSummary.loadError && !!normalizePrompt(regenSummary.prompt)
+                 && regenSummary.prompt.length <= REGEN_MAX_PROMPT_LENGTH);
+             const isMobileDevice = computed(() => {
+                 return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent) ||
+                        ('ontouchstart' in window) ||
+                        (navigator.maxTouchPoints > 0);
+             });
+
+             const colorSchemes = {
+                 light: [
+                     { id: 'blue', class: '' },
+                     { id: 'emerald', class: 'theme-light-emerald' },
+                     { id: 'purple', class: 'theme-light-purple' },
+                     { id: 'rose', class: 'theme-light-rose' },
+                     { id: 'amber', class: 'theme-light-amber' },
+                     { id: 'teal', class: 'theme-light-teal' }
+                 ],
+                 dark: [
+                     { id: 'blue', class: '' },
+                     { id: 'emerald', class: 'theme-dark-emerald' },
+                     { id: 'purple', class: 'theme-dark-purple' },
+                     { id: 'rose', class: 'theme-dark-rose' },
+                     { id: 'amber', class: 'theme-dark-amber' },
+                     { id: 'teal', class: 'theme-dark-teal' }
+                 ]
+             };
+
+             // Compact mm:ss / h:mm:ss formatter for transcript timestamps. Returns
+             // "Start" for the recording's first segment (any value below half a
+             // second) so the leading pill reads as a label rather than a bare
+             // 00:00. Returns an empty string when the input is missing so
+             // templates can render "" without a guard. Declared before `state`
+             // because state references it.
+             const formatTimestamp = (seconds) => {
+                 if (seconds == null || isNaN(seconds)) return '';
+                 if (seconds < 0.5) return 'Start';
+                 const total = Math.floor(seconds);
+                 const h = Math.floor(total / 3600);
+                 const m = Math.floor((total % 3600) / 60);
+                 const s = total % 60;
+                 const pad = (n) => n < 10 ? '0' + n : '' + n;
+                 return h > 0 ? `${h}:${pad(m)}:${pad(s)}` : `${pad(m)}:${pad(s)}`;
+             };
+
+             // =========================================================================
+             // COLLECT ALL STATE INTO SINGLE OBJECT FOR COMPOSABLES
+             // =========================================================================
+             // UI theme (templates/includes/ui_theme.html); the theme slots
+             // (templates/themes/slot.html) switch on it without a reload.
+             const { uiTheme, setUiTheme } = useUiTheme(ref);
+
+             const state = {
+                 // Core
+                 currentView, showUploadModal, uploadDeepLinkPending, labelDeepLinkPending, dragover, recordings, selectedRecording, selectedTab, searchQuery,
+                 isLoadingRecordings, globalError, csrfToken,
+
+                 // Filters
+                 showAdvancedFilters, filterTags, filterSpeakers, filterTagSearch, filterSpeakerSearch,
+                 filterDateRange, filterDatePreset, filterTextQuery, filterStarred, filterInbox,
+                 filterNeedsTranscription, filterNeedsSummary, filterNeedsSpeakers,
+                 filterAudioRemoved, showArchivedRecordings, sortBy, selectedTagFilter,
+
+                 // Pagination
+                 currentPage, perPage, totalRecordings, totalPages, hasNextPage, hasPrevPage,
+                 isLoadingMore, searchDebounceTimer,
+
+                 // UI
+                 browser, isSidebarCollapsed, searchTipsExpanded, isUserMenuOpen, showHeaderFolderMenu, showHeaderReprocessMenu, showHeaderMoreMenu, tokenBudget, isDarkMode,
+                 currentColorScheme, showColorSchemeModal, windowWidth, mobileTab, isMetadataExpanded, expandedSection,
+                 showSortOptions, currentLanguage, currentLanguageName, availableLanguages, showLanguageMenu,
+                 colorSchemes, isMobileScreen, isMobileDevice, recorderOnly,
+                 summaryWordCount, notesWordCount, recordingStats, hasRecordingStats,
+
+                 // Upload
+                 uploadQueue, allJobs, currentlyProcessingFile, processingProgress, processingMessage,
+                 isProcessingActive, pollInterval, progressPopupMinimized,
+                 maxFileSizeMB, chunkingEnabled, chunkingMode, chunkingLimit, chunkingLimitDisplay,
+                 maxConcurrentUploads, recordingDisclaimer, showRecordingDisclaimerModal, pendingRecordingMode,
+                 uploadDisclaimer, showUploadDisclaimerModal,
+                 customBanner, showBanner,
+                 showAdvancedOptions, userTranscriptionLanguage, uploadLanguage, uploadMinSpeakers, uploadMaxSpeakers, uploadHotwords, uploadInitialPrompt, initialPromptTemplates, applyInitialPromptTemplate, showHintsPopover, hintsPopoverStyle, toggleHintsPopover, uploadTranscriptionModel, uploadPromptVariables, showPromptVariablesPanel, selectedPromptVariables, reprocessAvailableVariables, transcriptionModelOptions,
+                 availableTags, selectedTagIds, uploadTagSearchFilter,
+                 availableFolders, selectedFolderId, foldersEnabled, filterFolder, includeChildFolders,
+
+                 // Audio Recording
+                 isRecording, isPaused, mediaRecorder, audioChunks, audioBlobURL, recordingTime, recordingInterval,
+                 canRecordAudio, canRecordSystemAudio, systemAudioSupported, systemAudioError,
+                 recordingNotes, showSystemAudioHelp, showSystemAudioHelpModal, disableAudioProcessing,
+                 recordSystemVideo, recordingVideoActive,
+                 inputAudioDevices, selectedMicDeviceId, selectedSecondaryDeviceId, refreshInputAudioDevices, clinicRecordingMime,
+                 platformInfo, audioCaps, helpModalOsTab, virtualAudioDevices, refreshVirtualAudioDevices,
+                 asrLanguage, asrMinSpeakers, asrMaxSpeakers, asrTranscriptionModel,
+                 asrInitialPrompt, asrHotwords, applyInitialPromptTemplateToRecording,
+                 audioContext, analyser, micAnalyser, systemAnalyser, visualizer, micVisualizer,
+                 systemVisualizer, animationFrameId, recordingMode, activeStreams,
+                 wakeLock, recordingNotification, isPageVisible,
+                 estimatedFileSize, fileSizeWarningShown, recordingQuality, actualBitrate,
+                 maxRecordingMB, sizeCheckInterval, isServerStreamedRecording, isFinalizingRecording,
+
+                 // PWA Features
+                 deferredInstallPrompt, showInstallButton, isPWAInstalled,
+                 appBadgeCount,
+                 currentMediaMetadata, isMediaSessionActive,
+
+                 videoRetentionEnabled, keepAudioOnly, maxAudioOnlyVideoSizeMB,
+
+                 // Bulk Selection
+                 selectionMode, selectedRecordingIds, bulkActionInProgress,
+
+                 // Modals
+                 showEditModal, showDeleteModal, showEditTagsModal, selectedNewTagId, tagSearchFilter,
+                 showReprocessModal, showResetModal, showSpeakerModal, speakerModalTab, speakerModalVideoCollapsed, toggleSpeakerModalVideo,
+                 showTextEditorModal, showAsrEditorModal, asrEditorSession, asrEditorDirty, asrEditorRev, asrEditorSaving, asrEditorRegenerateSummary, showRegenerateSummaryModal, regenSummary, userSummaryPrompt, editingRecording, editingTranscriptionContent,
+                 findReplace, availableSpeakers,
+                 showEditParticipantsModal, editingParticipantsList, editingParticipantSuggestions, allParticipants,
+                 recordingToDelete, recordingToReset,
+                 reprocessType, reprocessRecording, reprocessPromptVariables, isAutoIdentifying, asrReprocessOptions,
+                 speakerMap, speakerColorMap, modalSpeakers, regenerateSummaryAfterSpeakerUpdate,
+                 voiceSuggestions, loadingVoiceSuggestions,
+
+                 // DateTime Picker
+                 showDateTimePicker, pickerMonth, pickerYear, pickerHour, pickerMinute,
+                 pickerAmPm, pickerSelectedDate, dateTimePickerTarget, dateTimePickerCallback,
+
+                 // Transcript Editing
+                 editingSegmentIndex, editingSpeakerIndex, showEditTextModal, editedText,
+                 showAddSpeakerModal, newSpeakerName, newSpeakerIsMe, newSpeakerSuggestions,
+                 loadingNewSpeakerSuggestions, showNewSpeakerSuggestions, editedTranscriptData,
+
+                 // Inline Editing
+                 editingTitle, originalTitle, regeneratingTitle,
+                 editingParticipants, editingMeetingDate, editingSummary, editingNotes,
+                 tempNotesContent, tempSummaryContent, autoSaveTimer, autoSaveDelay,
+
+                 // Markdown
+                 notesMarkdownEditor, markdownEditorInstance, summaryMarkdownEditor,
+                 summaryMarkdownEditorInstance, recordingNotesEditor, recordingMarkdownEditorInstance,
+
+                 // Transcription
+                 transcriptionViewMode, legendExpanded, highlightedSpeaker, showDownloadMenu, showSummaryDownloadMenu,
+                 transcriptDownloadFormat, showUploadSplitMenu,
+                 currentPlayingSegmentIndex, followPlayerMode, processingIndicatorMinimized,
+                 viewingTranslation, showTranslationModal, translationTargetLanguage,
+                 openTranslationModal, translationLanguageLabel, translationLanguageOptions,
+
+                 // Chat
+                 showChat, isChatMaximized, chatMessages, chatInput, isChatLoading, chatMessagesRef, chatInputRef, chatThreads,
+                 chatPanelState, chatPanelX, chatPanelY, chatPanelW, chatPanelH,
+                 chatDragActive, chatResizeActive, floatingChatPanelStyle, floatingChatFabStyle,
+                 chatLastDock, chatDockMenuOpen,
+                 openChatPanel, collapseChatPanel, toggleChatPanelMax,
+                 startChatPanelDrag, startChatPanelResize, dockChatPanel,
+                 toggleChatDockToLast,
+
+                 // Audio Player
+                 playerVolume, audioIsPlaying, audioCurrentTime, audioDuration, audioIsMuted, audioIsLoading, asrEditorAudio,
+                 modalAudioCurrentTime, modalAudioDuration, modalAudioIsPlaying, modalPlaybackRate,
+                 playbackRate, showSpeedMenu, playbackSpeeds, speedMenuPosition, showVolumeSlider,
+                 videoFullscreen, fullscreenControlsVisible, fullscreenControlsTimer, videoCollapsed,
+                 videoDockEnabled, isVideoRecording, toggleVideoDock,
+                 videoDockPosition, cycleVideoDockColumn, cycleVideoDockVertical,
+                 videoDockHeight, startVideoDockResize,
+
+                 // Column Resizing
+                 leftColumnWidth, rightColumnWidth, isResizing,
+
+                 // Dropdown Positioning
+
+                 // App Config
+                 useAsrEndpoint, connectorSupportsDiarization, connectorSupportsSpeakerCount, connectorSupportsExactSpeakerCount, speakerCountMode, connectorSupportsHotwords, connectorSupportsInitialPrompt, showTimestampsSimpleView, editorAutosave, audioPlayerPosition, formatTimestamp, currentUserName, canDeleteRecordings, enableAudioRemovedFilter,
+
+                 // Reprocessing
+                 reprocessingPolls,
+
+                 // Virtual Scroll
+                 speakerModalTranscriptRef, mainTranscriptRef, asrEditorSaveFlash
+             };
+
+             // =========================================================================
+             // TRANSLATION FUNCTION
+             // =========================================================================
+             const t = safeT;
+             const tc = (key, count, params = {}) => {
+                 if (!window.i18n || !window.i18n.tc) {
+                     return key;
+                 }
+                 return window.i18n.tc(key, count, params);
+             };
+
+             // =========================================================================
+             // UTILITY FUNCTIONS
+             // =========================================================================
+             // showToast is now imported from modules/utils/toast.js
+
+             const setGlobalError = (message, duration = 5000) => {
+                 // Use toast system for all errors instead of the old global error banner
+                 showToast(message, 'fa-exclamation-circle', duration, 'error');
+             };
+
+             const loadTokenBudget = async () => {
+                 try {
+                     const response = await fetch('/api/user/token-budget');
+                     if (response.ok) {
+                         tokenBudget.value = await response.json();
+                     }
+                 } catch (error) {
+                     console.error('Error loading token budget:', error);
+                 }
+             };
+
+             // Modal audio handlers (independent from main player)
+             const handleModalAudioTimeUpdate = (event) => {
+                 modalAudioCurrentTime.value = event.target.currentTime;
+             };
+             const handleModalAudioLoadedMetadata = (event) => {
+                 const duration = event.target.duration;
+                 if (duration && isFinite(duration) && duration > 0) {
+                     modalAudioDuration.value = duration;
+                 }
+             };
+             const handleModalAudioPlayPause = (event) => {
+                 modalAudioIsPlaying.value = !event.target.paused;
+             };
+             const modalAudioProgressPercent = computed(() => {
+                 if (!modalAudioDuration.value) return 0;
+                 return (modalAudioCurrentTime.value / modalAudioDuration.value) * 100;
+             });
+             const resetModalAudioState = () => {
+                 modalAudioCurrentTime.value = 0;
+                 modalAudioDuration.value = 0;
+                 modalAudioIsPlaying.value = false;
+             };
+
+             // Localized number and units (#481)
+             // Without i18n.js (not loaded yet) the page still shows a size.
+             const formatFileSize = (bytes) => (window.i18n?.formatFileSize ? window.i18n.formatFileSize(bytes) : `${Number(bytes) || 0} bytes`);
+             const formatPercent = (pct, options) => (window.i18n?.formatPercent ? window.i18n.formatPercent(pct, options) : `${Math.round((Number(pct) || 0) * 10) / 10}%`);
+             const formatNumber = (n, options) => (window.i18n?.formatNumber ? window.i18n.formatNumber(n, options) : String(n));
+
+             // Parse a backend INSTANT timestamp. The backend stores/serializes
+             // naive UTC (no zone designator); new Date() would parse a zoneless
+             // string as LOCAL, showing the UTC clock value instead of converting
+             // it. Append 'Z' so it's parsed as UTC; toLocale* then renders it in
+             // the viewer's own timezone. meeting_date is stored as naive UTC too
+             // (src/utils/dates.py, #320), so it uses this as well. Do NOT use it
+             // for wall-clock event times, which are not UTC.
+             const parseServerInstant = (s) => {
+                 if (s == null) return new Date(NaN);
+                 if (typeof s === 'string' && /^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(s) && !/(?:Z|[+-]\d{2}:?\d{2})$/.test(s)) {
+                     s = s.replace(' ', 'T') + 'Z';
+                 }
+                 return new Date(s);
+             };
+
+             const formatDisplayDate = (dateString, isCalendar = false) => {
+                 if (!dateString) return '';
+                 try {
+                     let date = isCalendar ? new Date(dateString) : parseServerInstant(dateString);
+                     if (isNaN(date.getTime())) {
+                         if (/^\d{4}-\d{2}-\d{2}$/.test(dateString)) {
+                             const [year, month, day] = dateString.split('-').map(Number);
+                             date = new Date(year, month - 1, day);
+                         } else {
+                             return dateString;
+                         }
+                     }
+                     if (isNaN(date.getTime())) {
+                         return dateString;
+                     }
+                     return date.toLocaleDateString(window.i18n?.getIntlLocale?.(), {
+                         year: 'numeric', month: 'short', day: 'numeric',
+                         hour: '2-digit', minute: '2-digit'
+                     });
+                 } catch (e) {
+                     return dateString;
+                 }
+             };
+
+             const formatShortDate = (dateString, isCalendar = false) => {
+                 if (!dateString) return '';
+                 try {
+                     let date = isCalendar ? new Date(dateString) : parseServerInstant(dateString);
+                     if (isNaN(date.getTime())) {
+                         if (/^\d{4}-\d{2}-\d{2}$/.test(dateString)) {
+                             const [year, month, day] = dateString.split('-').map(Number);
+                             date = new Date(year, month - 1, day);
+                         }
+                     }
+                     if (isNaN(date.getTime())) {
+                         return dateString;
+                     }
+                     const now = new Date();
+                     const isCurrentYear = date.getFullYear() === now.getFullYear();
+                     if (isCurrentYear) {
+                         return date.toLocaleDateString(window.i18n?.getIntlLocale?.(), { month: 'short', day: 'numeric' });
+                     }
+                     return date.toLocaleDateString(window.i18n?.getIntlLocale?.(), { year: 'numeric', month: 'short', day: 'numeric' });
+                 } catch (e) {
+                     return dateString;
+                 }
+             };
+
+             // Clock time of a list row ("1:13 AM"), for themes with a time column in the sidebar list.
+             const formatShortTime = (dateString) => {
+                 if (!dateString) return '';
+                 const date = parseServerInstant(dateString);
+                 if (isNaN(date.getTime())) return '';
+                 return date.toLocaleTimeString(window.i18n?.getIntlLocale?.(), { hour: 'numeric', minute: '2-digit' });
+             };
+
+             const formatStatus = (status) => {
+                 const statusMap = {
+                     'PENDING': t('status.pending'),
+                     'PROCESSING': t('status.processing'),
+                     'SUMMARIZING': t('status.summarizing'),
+                     'COMPLETED': t('status.completed'),
+                     'FAILED': t('status.failed')
+                 };
+                 return statusMap[status] || status;
+             };
+
+             const getStatusClass = (status) => {
+                 switch(status) {
+                     case 'COMPLETED': return 'status-completed';
+                     case 'PROCESSING': return 'status-processing';
+                     case 'SUMMARIZING': return 'status-summarizing';
+                     case 'PENDING': return 'status-pending';
+                     case 'FAILED': return 'status-failed';
+                     default: return '';
+                 }
+             };
+
+             const formatTime = (seconds) => {
+                 const mins = Math.floor(seconds / 60);
+                 const secs = Math.floor(seconds % 60);
+                 return `${mins}:${secs.toString().padStart(2, '0')}`;
+             };
+
+             const formatDuration = (totalSeconds) => {
+                 if (!totalSeconds && totalSeconds !== 0) return '';
+                 totalSeconds = Math.round(totalSeconds);
+                 if (totalSeconds < 1) {
+                     return '< 1s';
+                 }
+                 const hours = Math.floor(totalSeconds / 3600);
+                 const minutes = Math.floor((totalSeconds % 3600) / 60);
+                 const seconds = totalSeconds % 60;
+                 if (totalSeconds < 60) {
+                     return `${seconds}s`;
+                 }
+                 let parts = [];
+                 if (hours > 0) {
+                     parts.push(`${hours}h`);
+                 }
+                 if (minutes > 0) {
+                     parts.push(`${minutes}m`);
+                 }
+                 if (hours === 0 && seconds > 0) {
+                     parts.push(`${seconds}s`);
+                 }
+                 return parts.join(' ');
+             };
+
+             // Date helper functions. meeting_date and created_at are both naive
+             // UTC instants, so the sidebar groups by the same local day the
+             // label shows (#412: meeting_date was parsed as local, so a
+             // recording near midnight was labelled one day and filed under another).
+             const getDateForSorting = (recording) => {
+                 if (sortBy.value === 'meeting_date' && recording.meeting_date) {
+                     return parseServerInstant(recording.meeting_date);
+                 }
+                 return recording.created_at ? parseServerInstant(recording.created_at) : null;
+             };
+
+             const isToday = (date) => {
+                 const today = new Date();
+                 return date.getDate() === today.getDate() &&
+                        date.getMonth() === today.getMonth() &&
+                        date.getFullYear() === today.getFullYear();
+             };
+
+             const isYesterday = (date) => {
+                 const yesterday = new Date();
+                 yesterday.setDate(yesterday.getDate() - 1);
+                 return date.getDate() === yesterday.getDate() &&
+                        date.getMonth() === yesterday.getMonth() &&
+                        date.getFullYear() === yesterday.getFullYear();
+             };
+
+             const isThisWeek = (date) => {
+                 const now = new Date();
+                 const startOfWeek = new Date(now);
+                 startOfWeek.setDate(now.getDate() - now.getDay());
+                 startOfWeek.setHours(0, 0, 0, 0);
+                 const endOfWeek = new Date(startOfWeek);
+                 endOfWeek.setDate(startOfWeek.getDate() + 7);
+                 return date >= startOfWeek && date < endOfWeek && !isToday(date) && !isYesterday(date);
+             };
+
+             const isLastWeek = (date) => {
+                 const now = new Date();
+                 const startOfLastWeek = new Date(now);
+                 startOfLastWeek.setDate(now.getDate() - now.getDay() - 7);
+                 startOfLastWeek.setHours(0, 0, 0, 0);
+                 const endOfLastWeek = new Date(startOfLastWeek);
+                 endOfLastWeek.setDate(startOfLastWeek.getDate() + 7);
+                 return date >= startOfLastWeek && date < endOfLastWeek;
+             };
+
+             const isThisMonth = (date) => {
+                 const now = new Date();
+                 return date.getMonth() === now.getMonth() &&
+                        date.getFullYear() === now.getFullYear() &&
+                        !isToday(date) && !isYesterday(date) && !isThisWeek(date) && !isLastWeek(date);
+             };
+
+             const isLastMonth = (date) => {
+                 const now = new Date();
+                 const lastMonth = new Date(now.getFullYear(), now.getMonth() - 1, 1);
+                 return date.getMonth() === lastMonth.getMonth() &&
+                        date.getFullYear() === lastMonth.getFullYear();
+             };
+
+             const isSameDay = (date1, date2) => {
+                 return date1.getDate() === date2.getDate() &&
+                        date1.getMonth() === date2.getMonth() &&
+                        date1.getFullYear() === date2.getFullYear();
+             };
+
+             // Bundle utilities for composables
+             const utils = {
+                 t, tc, setGlobalError, showToast, formatFileSize, formatDisplayDate, formatShortDate,
+                 parseServerInstant,
+                 formatStatus, getStatusClass, formatTime, formatDuration,
+                 getDateForSorting, isToday, isYesterday, isThisWeek, isLastWeek, isThisMonth, isLastMonth, isSameDay,
+                 nextTick,
+                 onChatComplete: loadTokenBudget,  // Refresh token budget after chat
+                 refreshVirtualAudioDevices,        // Re-scan installed BlackHole / VB-Cable / monitor sources
+                 refreshInputAudioDevices           // Re-scan all audio inputs for the device picker
+             };
+
+             // =========================================================================
+             // COMPUTED PROPERTIES (define before composables that need them)
+             // =========================================================================
+
+             const displayTranscription = computed(() => {
+                 if (!selectedRecording.value) return '';
+                 if (viewingTranslation.value) {
+                     return selectedRecording.value.transcription_translation || '';
+                 }
+                 return selectedRecording.value.transcription || '';
+             });
+
+             const translationJob = computed(() => {
+                 const rec = selectedRecording.value;
+                 if (!rec) return null;
+                 return (allJobs.value || []).find(j =>
+                     j.recording_id === rec.id &&
+                     j.job_type === 'translate_transcription' &&
+                     (j.job_status === 'queued' || j.job_status === 'processing')
+                 ) || null;
+             });
+             const translationJobActive = computed(() => !!translationJob.value);
+             // "Translating · 12 of 18" once the running job has reported its
+             // chunk count; the plain in-progress title before that.
+             const translationProgressPercent = (job) => {
+                 if (!job || job.job_status !== 'processing' || !(job.progress_total > 0)) return null;
+                 return Math.min(100, Math.round(100 * (job.progress_done || 0) / job.progress_total));
+             };
+             const translationProgressTitle = computed(() => {
+                 const job = translationJob.value;
+                 if (translationProgressPercent(job) === null) return t('translation.inProgress');
+                 return t('translation.progress', { done: job.progress_done || 0, total: job.progress_total });
+             });
+             const translationProgress = computed(() => translationProgressPercent(translationJob.value));
+
+             const processedTranscription = computed(() => {
+                 if (!displayTranscription.value) {
+                     return { hasDialogue: false, content: '', speakers: [], simpleSegments: [], bubbleRows: [], isError: false };
+                 }
+
+                 const transcription = displayTranscription.value;
+
+                 // Check for error message format
+                 const errorInfo = parseTranscriptionError(transcription);
+                 if (errorInfo) {
+                     return {
+                         hasDialogue: false,
+                         isJson: false,
+                         isError: true,
+                         error: errorInfo,
+                         content: '',
+                         speakers: [],
+                         simpleSegments: [],
+                         bubbleRows: []
+                     };
+                 }
+
+                 let transcriptionData;
+
+                 try {
+                     transcriptionData = JSON.parse(transcription);
+                 } catch (e) {
+                     transcriptionData = null;
+                 }
+
+                 // Handle new simplified JSON format (array of segments)
+                 if (transcriptionData && Array.isArray(transcriptionData)) {
+                     const wasDiarized = hasSpeakerLabels(transcriptionData);
+
+                     if (!wasDiarized) {
+                         const segments = transcriptionData.map(segment => ({
+                             sentence: segment.sentence,
+                             startTime: segment.start_time,
+                         }));
+                         return {
+                             hasDialogue: false,
+                             isJson: true,
+                             content: segments.map(s => s.sentence).join('\n'),
+                             simpleSegments: segments,
+                             speakers: [],
+                             bubbleRows: []
+                         };
+                     }
+
+                     // Extract unique speakers in order of first appearance
+                     const speakers = [...new Set(transcriptionData.map(segment => segment.speaker).filter(Boolean))];
+
+                     // Build stable color map: assign colors 1, 2, 3... based on order of first appearance
+                     // This map is stored and reused - colors never change once assigned
+                     const speakerColors = {};
+                     speakers.forEach((speaker, index) => {
+                         // Use existing color if already mapped, otherwise assign next color
+                         if (speakerColorMap.value[speaker]) {
+                             speakerColors[speaker] = speakerColorMap.value[speaker];
+                         } else {
+                             const colorIndex = Object.keys(speakerColorMap.value).length;
+                             speakerColors[speaker] = `speaker-color-${(colorIndex % SPEAKER_COLOR_COUNT) + 1}`;
+                             speakerColorMap.value[speaker] = speakerColors[speaker];
+                         }
+                     });
+
+                     const simpleSegments = transcriptionData.map(segment => ({
+                         speakerId: segment.speaker,
+                         speaker: segment.speaker,
+                         sentence: segment.sentence,
+                         // Use nullish coalescing so a real 0 (recording's first segment)
+                         // is preserved rather than falling through to segment.startTime.
+                         startTime: segment.start_time ?? segment.startTime,
+                         endTime: segment.end_time ?? segment.endTime,
+                         color: speakerColors[segment.speaker] || 'speaker-color-1'
+                     }));
+
+                     const processedSimpleSegments = [];
+                     // Group consecutive same-speaker segments into runs
+                     // so the sticky speaker tablet at the top of each
+                     // run sticks for the entire run, not just the first
+                     // segment. Each run is { speaker, color, startTime,
+                     // speakerId, segments: [original simpleSegments] }.
+                     const simpleSegmentRuns = [];
+                     let lastSpeakerId = null;
+                     let runOffset = 0;  // index of the first segment in the current run
+                     simpleSegments.forEach((segment, idx) => {
+                         const isNewSpeaker = segment.speakerId !== lastSpeakerId;
+                         processedSimpleSegments.push({
+                             ...segment,
+                             // The true index into the raw transcription array.
+                             // The speaker modal MUST use this (not the v-for
+                             // loop index) for change-speaker / edit-text so the
+                             // edit hits the exact segment — matches the public
+                             // release and avoids v-memo/index drift.
+                             _originalIndex: idx,
+                             showSpeaker: isNewSpeaker
+                         });
+                         if (isNewSpeaker) {
+                             simpleSegmentRuns.push({
+                                 speaker: segment.speaker,
+                                 color: segment.color,
+                                 speakerId: segment.speakerId,
+                                 startTime: segment.startTime ?? segment.start_time,
+                                 runOffset: idx,
+                                 segments: []
+                             });
+                             runOffset = idx;
+                         }
+                         simpleSegmentRuns[simpleSegmentRuns.length - 1].segments.push({
+                             ...segment,
+                             originalIndex: idx
+                         });
+                         lastSpeakerId = segment.speakerId;
+                     });
+
+                     const bubbleRows = [];
+                     let lastBubbleSpeakerId = null;
+                     simpleSegments.forEach(segment => {
+                         if (bubbleRows.length === 0 || segment.speakerId !== lastBubbleSpeakerId) {
+                             bubbleRows.push({
+                                 speaker: segment.speaker,
+                                 color: segment.color,
+                                 isMe: segment.speaker && (typeof segment.speaker === 'string') && segment.speaker.toLowerCase().includes('me'),
+                                 bubbles: []
+                             });
+                             lastBubbleSpeakerId = segment.speakerId;
+                         }
+                         bubbleRows[bubbleRows.length - 1].bubbles.push({
+                             sentence: segment.sentence,
+                             startTime: segment.startTime ?? segment.start_time,
+                             color: segment.color
+                         });
+                     });
+
+                     return {
+                         hasDialogue: true,
+                         isJson: true,
+                         segments: simpleSegments,
+                         simpleSegments: processedSimpleSegments,
+                         simpleSegmentRuns: simpleSegmentRuns,
+                         bubbleRows: bubbleRows,
+                         speakers: speakers.map(speaker => ({
+                             name: speaker,
+                             color: speakerColors[speaker]
+                         }))
+                     };
+
+                 } else {
+                     // Fallback for plain text transcription
+                     const speakerRegex = /\[([^\]]+)\]:\s*/g;
+                     const hasDialogue = speakerRegex.test(transcription);
+
+                     if (!hasDialogue) {
+                         return {
+                             hasDialogue: false,
+                             isJson: false,
+                             content: transcription,
+                             speakers: [],
+                             simpleSegments: [],
+                             bubbleRows: []
+                         };
+                     }
+
+                     speakerRegex.lastIndex = 0;
+                     const speakers = new Set();
+                     let match;
+                     while ((match = speakerRegex.exec(transcription)) !== null) {
+                         speakers.add(match[1]);
+                     }
+
+                     const speakerList = Array.from(speakers);
+                     const speakerColors = {};
+                     speakerList.forEach((speaker) => {
+                         // Use existing color if already mapped, otherwise assign next color
+                         if (speakerColorMap.value[speaker]) {
+                             speakerColors[speaker] = speakerColorMap.value[speaker];
+                         } else {
+                             const colorIndex = Object.keys(speakerColorMap.value).length;
+                             speakerColors[speaker] = `speaker-color-${(colorIndex % SPEAKER_COLOR_COUNT) + 1}`;
+                             speakerColorMap.value[speaker] = speakerColors[speaker];
+                         }
+                     });
+
+                     const segments = [];
+                     const lines = transcription.split('\n');
+                     let currentSpeakerId = null;
+                     let currentText = '';
+
+                     for (const line of lines) {
+                         const speakerMatch = line.match(/^\[([^\]]+)\]:\s*(.*)$/);
+                         if (speakerMatch) {
+                             if (currentSpeakerId && currentText.trim()) {
+                                 segments.push({
+                                     speakerId: currentSpeakerId,
+                                     speaker: currentSpeakerId,
+                                     sentence: currentText.trim(),
+                                     color: speakerColors[currentSpeakerId] || 'speaker-color-1'
+                                 });
+                             }
+                             currentSpeakerId = speakerMatch[1];
+                             currentText = speakerMatch[2];
+                         } else if (currentSpeakerId && line.trim()) {
+                             currentText += ' ' + line.trim();
+                         } else if (!currentSpeakerId && line.trim()) {
+                             segments.push({
+                                 speakerId: null,
+                                 speaker: null,
+                                 sentence: line.trim(),
+                                 color: 'speaker-color-1'
+                             });
+                         }
+                     }
+
+                     if (currentSpeakerId && currentText.trim()) {
+                         segments.push({
+                             speakerId: currentSpeakerId,
+                             speaker: currentSpeakerId,
+                             sentence: currentText.trim(),
+                             color: speakerColors[currentSpeakerId] || 'speaker-color-1'
+                         });
+                     }
+
+                     const simpleSegments = [];
+                     let lastSpeakerId = null;
+                     segments.forEach(segment => {
+                         simpleSegments.push({
+                             ...segment,
+                             showSpeaker: segment.speakerId !== lastSpeakerId,
+                             sentence: segment.sentence || segment.text
+                         });
+                         lastSpeakerId = segment.speakerId;
+                     });
+
+                     const bubbleRows = [];
+                     let currentRow = null;
+                     segments.forEach(segment => {
+                         if (!currentRow || currentRow.speakerId !== segment.speakerId) {
+                             if (currentRow) bubbleRows.push(currentRow);
+                             currentRow = {
+                                 speakerId: segment.speakerId,
+                                 speaker: segment.speaker,
+                                 color: segment.color,
+                                 bubbles: [],
+                                 isMe: segment.speaker && segment.speaker.toLowerCase().includes('me')
+                             };
+                         }
+                         currentRow.bubbles.push({
+                             sentence: segment.sentence,
+                             color: segment.color
+                         });
+                     });
+                     if (currentRow) bubbleRows.push(currentRow);
+
+                     return {
+                         hasDialogue: true,
+                         isJson: false,
+                         segments: segments,
+                         simpleSegments: simpleSegments,
+                         // The simple view renders the turns, also for a
+                         // plain-text transcript with [Speaker]: lines
+                         simpleSegmentRuns: segmentRuns(simpleSegments),
+                         bubbleRows: bubbleRows,
+                         speakers: speakerList.map(speaker => ({
+                             name: speaker,
+                             color: speakerColors[speaker] || 'speaker-color-1'
+                         }))
+                     };
+                 }
+             });
+
+             // Subtitle computed for fullscreen video overlay
+             const currentSubtitle = computed(() => {
+                 const idx = currentPlayingSegmentIndex.value;
+                 if (idx === null) return null;
+                 const t = processedTranscription.value;
+                 if (!t?.simpleSegments?.[idx]) return null;
+                 const seg = t.simpleSegments[idx];
+                 return {
+                     text: seg.sentence,
+                     speaker: t.hasDialogue ? seg.speaker : null,
+                     color: seg.color
+                 };
+             });
+
+             // =========================================================================
+             // INITIALIZE COMPOSABLES (after processedTranscription is defined)
+             // =========================================================================
+             // Create reprocess composable first so it can be passed to recordings
+             const reprocessComposable = useReprocess(state, utils);
+             const recordingsComposable = useRecordings(state, utils, reprocessComposable);
+             // Expose selectRecording so other composables can navigate to a
+             // recording the same way a sidebar click does (which fetches its
+             // full detail). Used by delete-neighbour selection in modals.
+             utils.selectRecording = recordingsComposable.selectRecording;
+             // The recording chat's toasts open the recording that answered.
+             utils.openRecordingById = recordingsComposable.selectRecordingById;
+             utils.assistantName = window.speakrAssistantName || 'Ambrose';
+             utils.onRecordingsDeleted = (ids) => chatThreads.drop(ids);
+
+             // Hydration safety net: if selectedRecording is ever set to a light
+             // sidebar/list object (to_list_dict omits transcription/summary),
+             // fetch the full recording so the detail pane never shows a stale
+             // "No transcription available". The normal selectRecording() path
+             // sets utils._hydratingSelectedRecording while it does its own fetch,
+             // so this only acts on assignments that bypass it. Keyed on the id so
+             // it fires once per navigation, not on in-place field updates.
+             watch(() => (selectedRecording.value && selectedRecording.value.id) || null, async (id) => {
+                 const rec = selectedRecording.value;
+                 if (!id || !rec) return;
+                 if ('transcription' in rec) return;            // already a full detail object
+                 if (utils._hydratingSelectedRecording) return; // selectRecording is fetching it
+                 try {
+                     const resp = await fetch(`/api/recordings/${id}`);
+                     if (!resp.ok) return;
+                     const full = await resp.json();
+                     if (selectedRecording.value && selectedRecording.value.id === id) {
+                         selectedRecording.value = full;
+                         const idx = recordings.value.findIndex(r => r.id === id);
+                         if (idx !== -1) recordings.value[idx] = full;
+                     }
+                 } catch (_) { /* non-fatal; a manual re-click still hydrates */ }
+             });
+
+             const uploadComposable = useUpload(state, utils);
+
+             // --- Inline tag/folder creation from the upload dialog ---
+             // Opens the shared organizer modals (organizer-modals.js standalone
+             // mode) and applies the created entity to the current selection.
+             const createTagFromUploadSearch = () => {
+                 if (!window.SpeakrOrganizer) return;
+                 window.SpeakrOrganizer.openTagCreate({
+                     name: (uploadTagSearchFilter.value || '').trim(),
+                     onSaved: async (tag) => {
+                         await recordingsComposable.loadTags();
+                         uploadComposable.addTagToSelection(tag.id);
+                         uploadTagSearchFilter.value = '';
+                     },
+                 });
+             };
+             const createFolderFromUpload = () => {
+                 if (!window.SpeakrOrganizer) return;
+                 window.SpeakrOrganizer.openFolderCreate({
+                     folders: availableFolders.value,
+                     onSaved: async (folder) => {
+                         await recordingsComposable.loadFolders();
+                         selectedFolderId.value = folder.id;
+                     },
+                 });
+             };
+             // Upload disclaimer handlers
+             const acceptUploadDisclaimer = () => {
+                 showUploadDisclaimerModal.value = false;
+                 // Temporarily clear disclaimer to prevent re-trigger, then call startUpload
+                 const saved = uploadDisclaimer.value;
+                 uploadDisclaimer.value = '';
+                 uploadComposable.startUpload();
+                 uploadDisclaimer.value = saved;
+             };
+
+             const cancelUploadDisclaimer = () => {
+                 showUploadDisclaimerModal.value = false;
+                 uploadComposable.cancelPendingUploadClose();
+             };
+
+             // Add startUpload to utils for audio composable to use
+             utils.startUploadQueue = uploadComposable.startUpload;
+
+             const generateTranslation = async (targetLanguage) => {
+                 if (!selectedRecording.value) return;
+                 if (translationJobActive.value) {
+                     showToast(t('messages.translationInProgress') || 'Translation already in progress', 'fa-exclamation-circle');
+                     return;
+                 }
+                 try {
+                     const body = {};
+                     const lang = (targetLanguage !== undefined && targetLanguage !== null && String(targetLanguage).trim() !== '')
+                         ? targetLanguage
+                         : (translationTargetLanguage.value || '');
+                     if (lang) body.target_language = lang;
+                     const res = await fetch(`/recording/${selectedRecording.value.id}/translate_transcription`, {
+                         method: 'POST',
+                         headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken.value },
+                         body: JSON.stringify(body)
+                     });
+                     let data = {};
+                     try { data = await res.json(); } catch (e) { data = {}; }
+                     if (res.ok && data.same_language) {
+                         // Nothing to translate: no job was queued.
+                         showTranslationModal.value = false;
+                         showToast(t('translation.alreadyInLanguage', { language: translationLanguageLabel(data.language) }));
+                     } else if (res.ok) {
+                         showTranslationModal.value = false;
+                         viewingTranslation.value = true;
+                         showToast(data.already_running
+                             ? (data.message || t('messages.translationInProgress'))
+                             : (data.message || t('server.apiMessage.translationQueued')));
+                         // The translation job leaves recording.status alone, so
+                         // translationJobActive (backed by the job-queue poll) is
+                         // the only signal the UI has. Fetch it right away so the
+                         // in-progress spinner replaces the empty state without
+                         // waiting for the next poll tick, and keep polling so the
+                         // finished job's transcript refetch lands dynamically.
+                         await fetchJobQueueStatus(true);
+                         startJobQueuePolling();
+                     } else {
+                         showToast(data.error || data.message || t('messages.translationFailed') || 'Translation failed', 'fa-exclamation-circle');
+                     }
+                 } catch (e) {
+                     console.error('Translation error:', e);
+                     showToast(t('messages.translationFailed') || 'Translation failed', 'fa-exclamation-circle');
+                 }
+             };
+
+             const audioComposable = useAudio(state, utils);
+             // Expose the full discard (clears the blob, aborts any server
+             // session, clears IndexedDB) so the navigation guard can actually
+             // tear down an unsaved/recovered recording when the user chooses to
+             // leave — otherwise audioBlobURL lingers and the "unsaved recording"
+             // prompt fires on every subsequent navigation.
+             utils.discardActiveRecording = audioComposable.discardRecording;
+             // V8 menu views (v8-71): state and handlers of the menu-level views (CLINIC_MODE only; inert otherwise).
+             const clinicMenuViews = CLINIC_MENU_VIEWS;
+             const clinicMenuActions = [
+                 { view: 'clinic-recording', testid: 'menu-new-recording', label: 'Neue Aufnahme' },
+                 { view: 'clinic-import', testid: 'menu-file', label: 'Datei' },
+                 { view: 'clinic-live', testid: 'menu-live', label: 'Live-Diktat' },
+                 { view: 'clinic-archive', testid: 'menu-archive', label: 'Archiv' },
+             ];
+             const clinicMenuToolbarVisible = computed(() => clinicMenuActions.some((entry) => entry.view === currentView.value));
+             const clinicFormats = clinicMenu ? clinicRecordingFormats() : [];
+             // Recorded takes and selected files share the same upload and server receipt.
+             const clinicUploadFile = async (file, recordingTitle, {
+                 id: takeId, retry, recordingType, recording_type = recordingType, useSpeechRecognition = true, clientUploadId,
+             } = {}) => {
+                 const signal = takeId ? AbortSignal.timeout(120_000) : undefined;
+                 if (takeId && retry) {
+                     const saved = await fetch('/api/clinic/v1/recording-takes/' + encodeURIComponent(takeId), {
+                         cache: 'no-store', signal,
+                     });
+                     if (saved.ok) return saved.json();
+                     if (saved.status !== 404) throw new Error('take_lookup_failed');
+                 }
+                 const body = new FormData();
+                 body.append('use_speech_recognition', String(useSpeechRecognition));
+                 if (clientUploadId) body.append('client_upload_id', clientUploadId);
+                 if (recordingTitle === undefined) {
+                     body.append('file', file);
+                 } else {
+                     const format = file.type === 'audio/wav'
+                         ? { mimeType: 'audio/wav', extension: 'wav' }
+                         : clinicFormats.find(({ mimeType }) => mimeType.split(';')[0] === file.type);
+                     if (!format) throw new Error('unsupported_recording_format');
+                     body.append('file', file, 'aufnahme.' + format.extension);
+                     body.append('audio_mime', format.mimeType);
+                     body.append('title', recordingTitle);
+                     body.append('from_recorder', 'true');
+                 }
+                 if (takeId) body.append('clinic_take_id', takeId);
+                 if (recording_type) body.append('recording_type', recording_type);
+                 // XHR reports the bytes sent, so the view shows progress instead of a spinner.
+                 const receipt = await clinicMenu.postClinicUpload(body, file.size);
+                 if (receipt?.dictation_id) clinicWorklist?.client.markDictationChanged();
+                 return receipt;
+             };
+             let clinicLeaving = false;
+             const clinicOffline = shallowRef(null);
+             if (clinicMode) {
+                 const drafts = new Set();
+                 const activeDraft = () => Array.from(drafts).at(-1);
+                 registerSwitchDraft = (adapter) => {
+                     drafts.add(adapter);
+                     return () => drafts.delete(adapter);
+                 };
+                 const clearClinicContext = () => {
+                     clinicOffline.value?.dispose();
+                     clinicOffline.value = null;
+                     clinicWorklist?.client.switchContext({ accountId: 'signed-out' });
+                     clinicExactByEntry.clear();
+                     clinicOpenerByEntry.clear();
+                     clinicExactTarget.value = null;
+                     clinicListReturn.value = null;
+                     clinicWorklistReturn = null;
+                     clinicAdminClient?.switchContext();
+                     chatThreads.clearAll();
+                     for (const media of appRootElement.querySelectorAll('audio, video')) media.pause();
+                 };
+                 onMounted(() => {
+                     const dialog = document.getElementById('clinic-user-switch');
+                     if (!dialog) return;
+                     const message = dialog.querySelector('[data-switch-message]');
+                     const error = dialog.querySelector('[role="alert"]');
+                     const form = dialog.querySelector('form');
+                     const choices = [...form.querySelectorAll('button[value]')];
+                     const showChoices = (...actions) => {
+                         for (const button of choices) {
+                             button.hidden = !actions.includes(button.value);
+                             button.disabled = false;
+                         }
+                     };
+                     let decide;
+                     form.addEventListener('submit', (event) => {
+                         event.preventDefault();
+                         decide?.(event.submitter?.value);
+                     });
+                     dialog.addEventListener('cancel', (event) => {
+                         event.preventDefault();
+                         decide?.('cancel');
+                     });
+                     dialog.addEventListener('keydown', (event) => {
+                         if (event.key !== 'Escape') return;
+                         event.preventDefault();
+                         event.stopPropagation();
+                         decide?.('cancel');
+                     });
+                     const choose = () => new Promise((resolve) => {
+                         decide = (action) => {
+                             decide = null;
+                             resolve(action);
+                         };
+                         if (!dialog.open) dialog.showModal();
+                         choices[0].focus();
+                     });
+                     window.SpeakrServiceWorker.setClinicSwitch(async (copies) => {
+                         if (isUserMenuOpen.value) {
+                             isUserMenuOpen.value = false;
+                             appRootElement.querySelector('[data-user-menu-toggle]')?.focus();
+                         }
+                         const active = activeDraft();
+                         const looseAudio = !active && !!audioComposable.hasUnsavedRecording();
+                         const unsaved = !!active?.hasDraft();
+                         const uploadsBusy = () => uploadQueue.value.some(({ status }) => ['queued', 'ready', 'uploading'].includes(status));
+                         const loss = unsaved || copies > 0 || looseAudio;
+                         error.hidden = true;
+                         message.textContent = loss
+                             ? unsaved
+                                 ? 'Das geöffnete Diktat hat ungespeicherte Änderungen. Wenn Sie speichern, bleiben die Änderungen beim Diktat. Die nächste Anmeldung öffnet es nicht automatisch.'
+                                 : 'In diesem Browser gibt es Aufnahmen, die noch nicht gespeichert sind.'
+                             : 'Nach dem Abmelden kann sich eine andere Person anmelden.';
+                         showChoices('cancel', loss ? 'discard' : 'leave', unsaved ? 'save' : null);
+                         try {
+                             let action = recorderOnly.value && !loss ? 'leave' : await choose();
+                             if (action === 'discard') {
+                                 message.textContent = 'Nicht gespeicherter Text und nicht gespeicherte Aufnahmen in diesem Browser gehen verloren. Gespeicherte Diktate bleiben erhalten.';
+                                 showChoices('cancel', 'discard');
+                                 action = await choose();
+                             } else if (action === 'save' && (copies > 0 || looseAudio)) {
+                                 message.textContent = 'Das geöffnete Diktat wird gespeichert. Andere nicht gespeicherte Aufnahmen in diesem Browser gehen verloren.';
+                                 showChoices('cancel', 'save');
+                                 action = await choose();
+                             }
+                             if (!['save', 'discard', 'leave'].includes(action)) return false;
+                             message.textContent = action === 'save' ? 'Speichern läuft …' : 'Abmeldung wird vorbereitet …';
+                             for (const button of choices) button.disabled = true;
+                             if (uploadsBusy() || active !== activeDraft() || (active && !(await active.prepare(action)))) {
+                                 throw new Error('switch_not_ready');
+                             }
+                             if (looseAudio) await audioComposable.discardRecording();
+                             clearClinicContext();
+                             clinicLeaving = true;
+                             if (action === 'save') {
+                                 try { sessionStorage.setItem('speakr.clinic-switch-saved', '1'); } catch { /* storage unavailable */ }
+                             }
+                             return true;
+                         } catch {
+                             message.textContent = 'Sie bleiben angemeldet.';
+                             error.textContent = 'Der Wechsel konnte nicht abgeschlossen werden. Prüfen Sie das Diktat oder warten Sie, bis die Übertragung fertig ist.';
+                             error.hidden = false;
+                             showChoices('cancel');
+                             await choose();
+                             return false;
+                         } finally {
+                             dialog.close();
+                         }
+                     });
+                     window.addEventListener('storage', (event) => {
+                         if (event.key !== 'speakr.clinic-sign-out' || clinicLeaving) return;
+                         clinicLeaving = true;
+                         clearClinicContext();
+                         appRootElement.style.display = 'none';
+                         window.location.replace('/');
+                     });
+                     window.addEventListener('pagehide', () => {
+                         if (clinicLeaving) appRootElement.style.display = 'none';
+                     });
+                     window.addEventListener('pageshow', (event) => {
+                         if (!event.persisted) return;
+                         clinicLeaving = true;
+                         appRootElement.style.display = 'none';
+                         window.location.reload();
+                     });
+                 });
+             }
+             if (clinicMenu) {
+                 let disposed = false;
+                 onMounted(async () => {
+                     try {
+                         const drafts = await clinicMenu.createManagedRecorderDrafts({
+                             client: clinicWorklist.client, userId: clinicWorklist.user.id, vue: Vue,
+                             onLoggedOut: () => document.querySelector('form[action="/logout"]')?.requestSubmit(),
+                         });
+                         if (disposed || clinicLeaving) drafts?.dispose();
+                         else clinicOffline.value = drafts;
+                     } catch (e) { /* keep local persistence unavailable if storage cannot be opened */ }
+                 });
+                 onUnmounted(() => {
+                     disposed = true;
+                     clinicOffline.value?.dispose();
+                 });
+             }
+             const clinicRecorder = clinicMenu?.createClinicRecorder(audioComposable, state, clinicUploadFile, () => clinicOffline.value, clinicFormats);
+             const clinicRecorderMount = ref(null);
+             const clinicRecorderTake = ref(false);
+             const clinicRecorderCanSend = ref(false);
+             const clinicRecorderBusy = ref(false);
+             const clinicRecorderKey = ref(0);
+             const clinicRecorderTarget = ref(null);
+             const clinicOpenRecordings = ref([]);
+             const clinicOpenRecordingMessage = ref('');
+             const clinicRecoveryMessage = ref('');
+             const clinicRecoveryBusy = ref(false);
+             const clinicServerRecovery = ref(false);
+             const recorderInUse = computed(() => clinicRecorderTake.value || clinicRecorderBusy.value ||
+                 clinicRecoveryBusy.value || (clinicServerRecovery.value && isRecording.value));
+             if (clinicWorklist) {
+                 watch([recorderOnly, recorderInUse], ([only, busy], [wasOnly]) => {
+                     if (!clinicCorrectionId.value) {
+                         if (only !== wasOnly) applyClinicRoute(clinicRouteFor(window.location.hash, history.state || {}));
+                         return;
+                     }
+                     if (only) {
+                         if (only !== wasOnly) {
+                             if (clinicDepartureDialog.value?.open) clinicDepartureDialog.value.close('cancel');
+                             showClinicDeviceView(busy && currentView.value === 'clinic-recording' ? 'clinic-recording' : mobileView());
+                         }
+                     } else if (!clinicCorrectionVisible.value && !clinicDetailsOverEditor.value) {
+                         if (busy) {
+                             showClinicDeviceView('clinic-recording');
+                         } else {
+                             if (!sameEntry(clinicEntry, clinicEditorEntry)) traverseClinicEntry(clinicEntry, clinicEditorEntry);
+                             else showClinicDeviceView('clinic-correction');
+                         }
+                     }
+                 });
+             }
+             // Older unbound browser sessions cannot be attributed to this account.
+             const clinicInterrupted = computed(() => recoverableRecording.value?.source === 'server');
+             const showServerRecovery = computed(() => clinicServerRecovery.value && currentView.value === 'clinic-recording');
+             watch(showServerRecovery, (visible) => {
+                 if (!visible && isRecording.value && !isPaused.value) audioComposable.pauseRecording();
+             });
+             let openRecordingsRequest = 0;
+             watch([() => recorderOnly.value && currentView.value === 'clinic-recorder-home', clinicRecorderBusy], async ([visible, busy]) => {
+                 const request = ++openRecordingsRequest;
+                 if (!visible || busy) return;
+                 const isCurrent = () => request === openRecordingsRequest;
+                 clinicOpenRecordingMessage.value = 'Offene Aufnahmen werden geladen …';
+                 try {
+                     const rows = await clinicWorklist.recorderOnlyModule.loadOpenRecordings(
+                         clinicWorklist.openRecordingsClient, clinicWorklist.user.id, isCurrent);
+                     if (!rows) return;
+                     clinicOpenRecordings.value = rows;
+                     clinicOpenRecordingMessage.value = rows.length ? '' : 'Keine offenen Aufnahmen.';
+                 } catch {
+                     if (isCurrent()) clinicOpenRecordingMessage.value = 'Offene Aufnahmen konnten nicht geladen werden.';
+                 }
+             }, { immediate: true, flush: 'post' });
+             const openRecorderOnly = (target = null) => {
+                 if (clinicRecorderTake.value || clinicRecorderBusy.value) return;
+                 clinicRecorderTarget.value = target;
+                 clinicRecorderKey.value++;
+                 goClinicView('clinic-recording');
+             };
+             const resumeRecorderOnly = async (send = false) => {
+                 goClinicView('clinic-recording');
+                 await nextTick();
+                 if (clinicServerRecovery.value && isPaused.value) {
+                     if (!send) audioComposable.resumeRecording();
+                 } else {
+                     clinicRecorderMount.value?.resumeTake(send);
+                 }
+             };
+             const recorderOnlyHome = () => {
+                 if (appRootElement?.dataset?.clinicCaseView || (clinicCorrectionId.value && !recorderOnly.value)) return;
+                 goClinicView('clinic-recorder-home');
+             };
+             const unlockClinicRecovery = () => {
+                 const offline = clinicOffline.value;
+                 return offline?.controller.unlock(offline.getWrapped);
+             };
+             const updateClinicTake = ({ open, busy, privateTake }) => {
+                 const recorderOnlyTake = recorderOnly.value || (clinicCorrectionId.value && !clinicCorrectionVisible.value);
+                 if (open && recorderOnlyTake) clinicRecorderTake.value = true;
+                 if (!open) clinicRecorderTake.value = false;
+                 clinicRecorderCanSend.value = open && !privateTake;
+                 clinicRecorderBusy.value = busy && Boolean(recorderOnlyTake);
+             };
+             const clinicMicrophone = clinicRecorder ? {
+                 get inputs() { return inputAudioDevices.value; },
+                 get deviceId() { return selectedMicDeviceId.value; },
+                 select: (deviceId) => { selectedMicDeviceId.value = deviceId; },
+                 requestAccess: audioComposable.requestMicrophonePermission,
+                 switchInput: audioComposable.switchClinicMicrophone,
+                 formats: clinicFormats,
+                 get mimeType() { return clinicRecordingMime.value; },
+                 selectFormat(mimeType) {
+                     if (!mimeType || clinicFormats.some(format => format.mimeType === mimeType)) clinicRecordingMime.value = mimeType;
+                 },
+             } : null;
+             // The live draft picker hands a stopped draft's dictation to the existing correction editor.
+             const openClinicLiveCorrection = (id) => {
+                 if (currentView.value !== 'clinic-live' || !id || pendingClinicNavigation) return;
+                 // The picker stays in charge of its draft; the hand-over itself needs no second leave prompt.
+                 pushClinicRoute({ view: 'clinic-correction', id, origin: 'clinic-live', context: null });
+             };
+             // A view that creates or lists dictations hands over to the existing correction view; the archive is read only.
+             const openClinicMenuDictation = (payload) => openClinicDictation({
+                 dictationId: payload && payload.dictationId,
+                 authorUserId: payload?.authorUserId,
+                 mode: { view: 'player', author_case: 'author_case' }[payload?.mode] || 'correction',
+             });
+             if (clinicWorklist) {
+                 // The stock recorder switches to the upstream 'recording' view (or null, 'detail' after an upload).
+                 // The V8 recording view stays on screen: such a switch away from it is refused.
+                 watch(currentView, (next, previous) => {
+                     if (previous === 'clinic-recording' && (next === 'recording' || next === 'detail' || next === null)) currentView.value = previous;
+                 }, { flush: 'sync' });
+             }
+             // end V8 menu views (v8-71)
+             // V8 Verwaltung views (v8-114): active entry, probe result per view (null while unknown) and the props of each page.
+             const clinicAdminViews = clinicMenu ? CLINIC_ADMIN_VIEWS : [];
+             const clinicAdminView = computed(() => clinicAdminViews.find((entry) => entry.view === currentView.value) || null);
+             const clinicAdminAccess = ref(null);
+             const clinicAdminClient = clinicMenu ? createClinicAdminClient(() => clinicMenu.getUploadCsrfToken()) : null;
+             const clinicAuthorsClient = clinicMenu ? createClinicRoutingClient(clinicWorklist.client, clinicAdminClient) : null;
+             const clinicAdminUser = clinicWorklist ? { id: clinicWorklist.user.id, role: clinicWorklist.user.role, is_admin: appRootElement.dataset.clinicAdmin === "True" } : null;
+             let clinicAdminProbe = null;
+             const probeClinicAdmin = () => {
+                 if (!clinicMenu) return Promise.resolve(null);
+                 if (!clinicAdminProbe) {
+                     clinicAdminProbe = Promise.all(clinicAdminViews.map((entry) => (entry.admin ? clinicAdminClient : clinicWorklist.client).request(entry.probe)))
+                         .then((results) => {
+                             const access = {};
+                             // Withheld only when the API refuses the account (401/403); a missing route or a network error leaves the page to show its own state.
+                             clinicAdminViews.forEach((entry, index) => { access[entry.view] = results[index].outcome !== 'permission'; });
+                             clinicAdminAccess.value = access;
+                             // Menu entries of withheld pages are hidden (header-controls.html).
+                             document.querySelectorAll('[data-clinic-admin-link]').forEach((link) => {
+                                 const entry = clinicAdminViews.find((item) => item.view === link.getAttribute('data-clinic-admin-link'));
+                                 link.hidden = !!entry && !access[entry.view];
+                             });
+                             return access;
+                         });
+                 }
+                 return clinicAdminProbe;
+             };
+             const clinicAdminAllowed = (entry) => !!entry && !!clinicAdminAccess.value && clinicAdminAccess.value[entry.view] === true;
+             const clinicAdminProps = (entry) => {
+                 const base = { client: clinicWorklist.client, currentUser: clinicAdminUser };
+                 if (entry.view === 'clinic-admin-pools') return { ...base, userClient: clinicAuthorsClient };
+                 if (entry.view === 'clinic-admin-authors') return { ...base, client: clinicAuthorsClient };
+                 if (entry.view === 'clinic-admin-users' || entry.view === 'clinic-admin-asr') return { ...base, adminClient: clinicAdminClient };
+                 if (entry.view === 'clinic-admin-jobs') return { client: clinicWorklist.client, canRetry: clinicAdminUser.is_admin };
+                 return base;
+             };
+             if (clinicMenu) {
+                 watch(currentView, (view) => { if (clinicAdminViews.some((entry) => entry.view === view)) probeClinicAdmin(); }, { flush: 'sync', immediate: true });
+                 if (appRootElement.dataset.clinicAdmin === 'True') onMounted(() => { probeClinicAdmin(); });
+             }
+             // end V8 Verwaltung views (v8-114)
+             const uiComposable = useUI(state, utils, processedTranscription);
+             const modalsComposable = useModals(state, utils);
+             const transcriptionComposable = useTranscription(state, utils);
+             const asrEditorComposable = useAsrEditor(state, utils, {
+                 saveTranscriptionContent: transcriptionComposable.saveTranscriptionContent
+             });
+             // The transcript's Edit button opens the segment editor through utils.
+             utils.openAsrEditorModal = asrEditorComposable.openAsrEditorModal;
+             const findReplaceComposable = useFindReplace(state, utils);
+             // The recording chat (shared AssistantChat): it reads the
+             // transcript's error state to disable its composer.
+             const chatComposable = useChat(state, { ...utils, processedTranscription });
+             const pwaComposable = usePWA(state, utils);
+             const notificationsComposable = useNotifications(state, utils);
+             const tagsComposable = useTags({
+                 recordings,
+                 availableTags,
+                 selectedRecording,
+                 showEditTagsModal,
+                 editingRecording,
+                 tagSearchFilter,
+                 showToast,
+                 setGlobalError
+             });
+
+             // Folders composable
+             const foldersComposable = useFolders({
+                 recordings,
+                 availableFolders,
+                 filterFolder,
+                 selectedRecording,
+                 showToast,
+                 setGlobalError
+             });
+
+             // Bulk selection composable
+             const bulkSelectionComposable = useBulkSelection({
+                 selectionMode,
+                 selectedRecordingIds,
+                 recordings,
+                 selectedRecording,
+                 currentView
+             });
+
+             // Bulk operations composable (needs selection composable methods)
+             const bulkOperationsComposable = useBulkOperations({
+                 selectedRecordingIds,
+                 selectedRecordings: bulkSelectionComposable.selectedRecordings,
+                 recordings,
+                 selectedRecording,
+                 bulkActionInProgress,
+                 availableTags,
+                 availableFolders,
+                 showToast,
+                 setGlobalError,
+                 exitSelectionMode: bulkSelectionComposable.exitSelectionMode,
+                 startReprocessingPoll: reprocessComposable.startReprocessingPoll,
+                 t,
+                 finalizeRecordingMerge: audioComposable.finalizeRecordingMerge,
+                 fetchRecordingsPage: recordingsComposable.fetchRecordingsPage,
+                 onRecordingsDeleted: (ids) => chatThreads.drop(ids),
+                 searchQuery,
+                 showArchivedRecordings
+             });
+
+             // Bridge merge-modal openers to the audio composable so the
+             // "merge this recording with an existing one" split-button action in
+             // the recording view can open the merge modal (recording mode) and,
+             // on confirm, finalize the session with the merge intent.
+             utils.openMergeWith = bulkOperationsComposable.openMergeWith;
+             utils.openMergeForRecording = bulkOperationsComposable.openMergeForRecording;
+
+             // =========================================================================
+             // TRANSCRIPT SCROLLING
+             // Must be before speakers composable since it uses scrollToSegmentIndex
+             // =========================================================================
+             // Scroll a transcript segment into view by index.
+             //
+             // The speaker modal no longer uses virtual scrolling — see the
+             // top-of-file comment in speaker-modal.html for the
+             // content-visibility + v-memo design that replaced it. Every
+             // segment is in the DOM, so this is just querySelector +
+             // scrollIntoView using MEASURED positions. Robust against
+             // variable segment heights, smooth animation works because
+             // nothing is fighting it, scrollbar is stable.
+             //
+             // The main transcript panel renders only the units near the
+             // viewport (composables/transcript-view.js); a segment outside
+             // that window is rendered first, by revealTranscriptSegment.
+             // scrollSegmentIntoView (composables/transcript-view.js) converges
+             // on the measured position of a far segment.
+             utils.scrollSegmentIntoView = scrollSegmentIntoView;
+
+             // The transcript views of the recording page, windowed.
+             const transcriptViewComposable = useTranscriptView({
+                 processedTranscription,
+                 transcriptionViewMode,
+                 recordingId: () => (selectedRecording.value ? selectedRecording.value.id : null),
+                 recordingTitle: () => (selectedRecording.value ? selectedRecording.value.title || '' : ''),
+                 relayoutOn: [currentView, mobileTab, windowWidth, uiTheme, showTimestampsSimpleView, viewingTranslation, legendExpanded, leftColumnWidth],
+                 scrollSegmentIntoView,
+                 t,
+             });
+             utils.revealTranscriptSegment = transcriptViewComposable.revealSegment;
+
+             const scrollToSegmentIndex = (index) => {
+                 // Both transcripts render only the rows near their viewport
+                 if (showSpeakerModal.value) {
+                     if (utils.revealSpeakerModalSegment) utils.revealSpeakerModalSegment(index);
+                     return;
+                 }
+                 transcriptViewComposable.revealSegment(index);
+             };
+
+             // Add scrollToSegmentIndex to utils for composables that need it
+             utils.scrollToSegmentIndex = scrollToSegmentIndex;
+             utils.resetModalAudioState = resetModalAudioState;
+             // Speakers composable needs processedTranscription and scrollToSegmentIndex
+             const speakersComposable = useSpeakers(state, utils, processedTranscription);
+             const speakerModalComposable = useSpeakerModal(state, utils);
+
+             // The phone layout: sheets, the list as a screen, the details line,
+             // the player strip and the composer (templates/components/phone/).
+             const phoneLayoutComposable = usePhoneLayout({
+                 isMobile: uiComposable.isMobile, isSidebarCollapsed, currentView, selectedRecording, mobileTab,
+                 processedTranscription, currentPlayingSegmentIndex, audioCurrentTime, audioDuration,
+                 seekAudioTo: uiComposable.seekAudioTo,
+                 editingSummary, editingNotes, editingTitle, toggleEditTitle: uiComposable.toggleEditTitle,
+                 filterByTag: recordingsComposable.filterByTag,
+                 filterTags, filterSpeakers, filterDatePreset, filterDateRange, filterAudioRemoved,
+                 filterNeedsTranscription, filterNeedsSummary, filterNeedsSpeakers,
+                 parseServerInstant,
+                 clinicShell: !!clinicWorklist,
+                 composerText: () => chatComposable.assistant.input,
+                 locale: () => window.i18n?.getIntlLocale?.(),
+             });
+             const { phoneListOpen } = phoneLayoutComposable;
+
+             // Recording ids in the order the sidebar shows them, for
+             // Shift-click span selection.
+             const visibleRecordingIds = computed(() =>
+                 groupedRecordings.value.flatMap(group => group.items.map(r => r.id)));
+
+             const groupedRecordings = computed(() => {
+                 const groups = {};
+                 const groupDates = {}; // Track the most recent date in each group
+
+                 recordings.value.forEach(recording => {
+                     const date = getDateForSorting(recording);
+                     if (!date) return;
+
+                     let group;
+                     const now = new Date();
+
+                     // Check for future dates first
+                     if (date > now && !isToday(date)) {
+                         group = t('sidebar.upcoming');
+                     } else if (isToday(date)) {
+                         group = t('sidebar.today');
+                     } else if (isYesterday(date)) {
+                         group = t('sidebar.yesterday');
+                     } else if (isThisWeek(date)) {
+                         group = t('sidebar.thisWeek');
+                     } else if (isLastWeek(date)) {
+                         group = t('sidebar.lastWeek');
+                     } else if (isThisMonth(date)) {
+                         group = t('sidebar.thisMonth');
+                     } else if (isLastMonth(date)) {
+                         group = t('sidebar.lastMonth');
+                     } else {
+                         group = t('sidebar.older');
+                     }
+
+                     if (!groups[group]) {
+                         groups[group] = [];
+                         groupDates[group] = date;
+                     }
+                     groups[group].push(recording);
+
+                     // Track the most recent (largest) date in each group
+                     if (date > groupDates[group]) {
+                         groupDates[group] = date;
+                     }
+                 });
+
+                 // Sort groups by their most recent date (descending - newest first)
+                 return Object.entries(groups)
+                     .sort(([a], [b]) => groupDates[b] - groupDates[a])
+                     .map(([title, items]) => ({ title, items }));
+             });
+
+             const filteredAvailableTags = computed(() => {
+                 return availableTags.value.filter(tag =>
+                     !selectedTagIds.value.includes(tag.id) &&
+                     (!tagSearchFilter.value || tag.name.toLowerCase().includes(tagSearchFilter.value.toLowerCase()))
+                 );
+             });
+
+             // Filtered tags for sidebar filter (searches by name)
+             const filteredTagsForFilter = computed(() => {
+                 if (!filterTagSearch.value) return availableTags.value;
+                 const search = filterTagSearch.value.toLowerCase();
+                 return availableTags.value.filter(tag =>
+                     tag.name.toLowerCase().includes(search)
+                 );
+             });
+
+             // Filtered speakers for sidebar filter (searches by name)
+             const filteredSpeakersForFilter = computed(() => {
+                 if (!filterSpeakerSearch.value) return availableSpeakers.value;
+                 const search = filterSpeakerSearch.value.toLowerCase();
+                 return availableSpeakers.value.filter(speaker =>
+                     speaker.name.toLowerCase().includes(search)
+                 );
+             });
+
+             const selectedTags = computed(() => {
+                 return selectedTagIds.value.map(id =>
+                     availableTags.value.find(t => t.id === id)
+                 ).filter(Boolean);
+             });
+
+             const toasts = ref([]);
+
+             // Date preset options for filters
+             const datePresetOptions = computed(() => {
+                 return [
+                     { value: 'today', label: t('sidebar.today') },
+                     { value: 'yesterday', label: t('sidebar.yesterday') },
+                     { value: 'thisweek', label: t('sidebar.thisWeek') },
+                     { value: 'lastweek', label: t('sidebar.lastWeek') },
+                     { value: 'thismonth', label: t('sidebar.thisMonth') },
+                     { value: 'lastmonth', label: t('sidebar.lastMonth') }
+                 ];
+             });
+
+             // Language options for ASR: the full Whisper language set with
+             // localized labels, from the shared asr-languages.js module
+             // (also feeds the tag/folder modals' Default Language selects).
+             const languageOptions = computed(() => {
+                 const options = window.SpeakrASRLanguages
+                     ? window.SpeakrASRLanguages.buildOptions((window.i18n && window.i18n.currentLocale) || 'en')
+                     : [];
+                 return [{ value: '', label: t('form.autoDetect') }, ...options];
+             });
+
+             // --- Speaker count entry (#362) ---
+             // Canonical storage is always (min, max); a single count N is
+             // min == max == N. exactSpeakerEntry decides which editor renders:
+             // exact-only connectors force the single field, range connectors
+             // follow the user's persisted toggle.
+             const exactSpeakerEntry = computed(() =>
+                 (connectorSupportsExactSpeakerCount.value && !connectorSupportsSpeakerCount.value)
+                 || speakerCountMode.value === 'single');
+
+             const setSpeakerCountMode = async (mode) => {
+                 speakerCountMode.value = mode;
+                 try {
+                     await fetch('/api/user/preferences', {
+                         method: 'POST',
+                         headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken.value },
+                         body: JSON.stringify({ speaker_count_mode: mode }),
+                     });
+                 } catch (e) { /* non-fatal; the toggle still works this session */ }
+             };
+
+             const makeExactSpeakers = (minRef, maxRef) => computed({
+                 get: () => {
+                     const mn = minRef.value, mx = maxRef.value;
+                     return (mn && mn === mx) ? mn : (mx || mn || '');
+                 },
+                 set: (v) => {
+                     const n = v === '' || v === null ? '' : Number(v);
+                     minRef.value = n;
+                     maxRef.value = n;
+                 },
+             });
+             const uploadSpeakersExact = makeExactSpeakers(uploadMinSpeakers, uploadMaxSpeakers);
+             const asrSpeakersExact = makeExactSpeakers(asrMinSpeakers, asrMaxSpeakers);
+             const reprocessSpeakersExact = computed({
+                 get: () => {
+                     const mn = asrReprocessOptions.min_speakers, mx = asrReprocessOptions.max_speakers;
+                     return (mn && mn === mx) ? mn : (mx || mn || '');
+                 },
+                 set: (v) => {
+                     const n = v === '' || v === null ? null : Number(v);
+                     asrReprocessOptions.min_speakers = n;
+                     asrReprocessOptions.max_speakers = n;
+                 },
+             });
+
+             // Recording metadata for sidebar
+             const activeRecordingMetadata = computed(() => {
+                 if (!selectedRecording.value) return [];
+
+                 const recording = selectedRecording.value;
+                 const metadata = [];
+
+                 if (recording.created_at) {
+                     // Format duration in human-readable format (e.g., "2m 30s")
+                     const formatProcessingDuration = (seconds) => {
+                         if (!seconds && seconds !== 0) return null;
+                         if (seconds < 60) return `${seconds}s`;
+                         const mins = Math.floor(seconds / 60);
+                         const secs = seconds % 60;
+                         return secs > 0 ? `${mins}m ${secs}s` : `${mins}m`;
+                     };
+
+                     // Build tooltip with processing breakdown
+                     let tooltipParts = [`Processed: ${formatDisplayDate(recording.completed_at || recording.created_at)}`];
+
+                     if (recording.transcription_duration_seconds) {
+                         tooltipParts.push(`Transcription: ${formatProcessingDuration(recording.transcription_duration_seconds)}`);
+                     }
+                     if (recording.summarization_duration_seconds) {
+                         tooltipParts.push(`Summarization: ${formatProcessingDuration(recording.summarization_duration_seconds)}`);
+                     }
+                     if (recording.translation_duration_seconds) {
+                         tooltipParts.push(`Translation: ${formatProcessingDuration(recording.translation_duration_seconds)}`);
+                     } else if (recording.transcription_translation && recording.translation_duration_seconds === null) {
+                         // NULL duration alongside an existing translation means
+                         // the source already matched the target and the text was
+                         // copied without an LLM call.
+                         tooltipParts.push('Translation: copied');
+                     }
+
+                     const tooltipText = tooltipParts.length > 1 ? tooltipParts.join('\n') : null;
+
+                     metadata.push({
+                         icon: 'fas fa-history',
+                         text: formatDisplayDate(recording.created_at),
+                         fullText: tooltipText
+                     });
+                 }
+
+                 if (recording.file_size) {
+                     metadata.push({
+                         icon: 'fas fa-file-audio',
+                         text: formatFileSize(recording.file_size)
+                     });
+                 }
+
+                 if (recording.duration) {
+                     metadata.push({
+                         icon: 'fas fa-clock',
+                         text: formatDuration(recording.duration)
+                     });
+                 }
+
+                 if (recording.original_filename) {
+                     const maxLength = 30;
+                     const truncated = recording.original_filename.length > maxLength
+                         ? recording.original_filename.substring(0, maxLength) + '...'
+                         : recording.original_filename;
+                     metadata.push({
+                         icon: 'fas fa-file',
+                         text: truncated,
+                         fullText: recording.original_filename
+                     });
+                 }
+
+                 return metadata;
+             });
+
+             // Upload queue computed properties
+             const totalInQueue = computed(() => uploadQueue.value.length);
+             const completedInQueue = computed(() => uploadQueue.value.filter(item => item.status === 'completed' || item.status === 'failed').length);
+             // Filter out upload completions that already have a backend job (to avoid duplicates)
+             const finishedFilesInQueue = computed(() => {
+                 const backendRecordingIds = new Set(allJobs.value.map(j => j.recording_id));
+                 return uploadQueue.value.filter(item =>
+                     ['completed', 'failed'].includes(item.status) &&
+                     !backendRecordingIds.has(item.recordingId)
+                 );
+             });
+             const waitingFilesInQueue = computed(() => uploadQueue.value.filter(item => item.status === 'ready'));
+             const pendingQueueFiles = computed(() => uploadQueue.value.filter(item => item.status === 'queued'));
+
+             // Backend processing queue - recordings being processed on the server
+             const backendProcessingRecordings = computed(() => {
+                 return recordings.value.filter(r => ['PENDING', 'PROCESSING', 'SUMMARIZING', 'QUEUED'].includes(r.status));
+             });
+
+             // Job queue polling state
+             let jobQueuePollInterval = null;
+             let lastJobQueueFetch = 0; // Timestamp of last fetch
+             const JOB_QUEUE_POLL_INTERVAL = 5000;  // Poll every 5 seconds when active
+             const JOB_QUEUE_FETCH_DEBOUNCE = 2000; // Minimum 2 seconds between fetches
+
+             // Computed properties for different job states
+             const activeJobs = computed(() => allJobs.value.filter(j => ['queued', 'processing'].includes(j.job_status)));
+
+             // A queued recording waits for its conversion or its
+             // transcription (#543). Only the viewer's own jobs are known, so
+             // other recordings keep the plain status.
+             const formatRecordingStatus = (recording) => {
+                 const job = activeJobs.value.find(j => j.recording_id === recording.id
+                     && !['translate_transcription', 'index_chunks'].includes(j.job_type));
+                 if (job && job.job_type === 'convert') {
+                     return job.job_status === 'processing' ? t('status.converting') : t('status.queuedConversion');
+                 }
+                 if (job && job.queue_type === 'transcription' && job.job_status === 'queued') {
+                     return t('status.queuedTranscription');
+                 }
+                 return formatStatus(recording.status);
+             };
+             const completedJobs = computed(() => allJobs.value.filter(j => j.job_status === 'completed'));
+             const failedJobs = computed(() => allJobs.value.filter(j => j.job_status === 'failed'));
+
+             // Job queue details map (for backward compatibility with progress popup)
+             const jobQueueDetails = computed(() => {
+                 const detailsMap = {};
+                 for (const job of allJobs.value) {
+                     // Use recording_id as key, store the most relevant job (prefer active over completed)
+                     if (!detailsMap[job.recording_id] || ['queued', 'processing'].includes(job.job_status)) {
+                         detailsMap[job.recording_id] = job;
+                     }
+                 }
+                 return detailsMap;
+             });
+
+             // Added to Date.now() before an elapsed time is computed from a
+             // job's started_at (queue-data.js elapsedSeconds).
+             const jobQueueClockOffset = ref(0);
+
+             // Fetch job queue status from backend (with debounce protection)
+             const fetchJobQueueStatus = async (force = false) => {
+                 if (clinicMode) return; // v8-148: clinic processing uses its own job view.
+                 const now = Date.now();
+                 // Debounce: skip if fetched recently (unless forced)
+                 if (!force && (now - lastJobQueueFetch) < JOB_QUEUE_FETCH_DEBOUNCE) {
+                     return;
+                 }
+                 lastJobQueueFetch = now;
+
+                 try {
+                     const response = await fetch('/api/recordings/job-queue-status');
+                     if (response.ok) {
+                         const data = await response.json();
+                         allJobs.value = data.jobs || [];
+                         // Server clock minus this browser's, for elapsed times.
+                         jobQueueClockOffset.value = clockOffsetMs(data.server_time);
+                     } else if (response.status === 429) {
+                         console.warn('Job queue polling rate limited');
+                     }
+                 } catch (error) {
+                     console.error('Error fetching job queue status:', error);
+                 }
+             };
+
+             // Start polling job queue status
+             const startJobQueuePolling = () => {
+                 if (clinicMode || jobQueuePollInterval) return; // v8-148
+                 fetchJobQueueStatus(true); // Fetch immediately (forced)
+                 jobQueuePollInterval = setInterval(() => fetchJobQueueStatus(true), JOB_QUEUE_POLL_INTERVAL);
+             };
+
+             const stopJobQueuePolling = () => {
+                 if (jobQueuePollInterval) {
+                     clearInterval(jobQueuePollInterval);
+                     jobQueuePollInterval = null;
+                 }
+             };
+
+             // Bridge for the in-app recorder (#287): a server-side recording
+             // finalizes entirely on the backend, so nothing enters the client
+             // uploadQueue to trip hasActiveProcessing. Without this nudge the
+             // new recording + its stitch/transcribe jobs only appear after a
+             // manual refresh. The audio composable calls this right after a
+             // successful finalize so the sidebar and processing-queue panel
+             // update live, exactly like a drag-drop upload.
+             utils.onServerRecordingQueued = async () => {
+                 if (clinicMode) return; // v8-148: the upstream sidebar is absent.
+                 try { await recordingsComposable.loadRecordings(); } catch (_) { /* non-fatal */ }
+                 await fetchJobQueueStatus(true);
+                 startJobQueuePolling();
+             };
+
+             // Check if we have active items that need polling
+             const hasActiveProcessing = computed(() => {
+                 const completedStatuses = ['completed', 'failed', 'COMPLETED', 'FAILED'];
+                 const hasActiveUploads = uploadQueue.value.some(item =>
+                     !completedStatuses.includes(item.status)
+                 );
+                 const hasActiveJobs = activeJobs.value.length > 0;
+                 const hasProcessingRecordings = backendProcessingRecordings.value.length > 0;
+                 return hasActiveUploads || hasActiveJobs || hasProcessingRecordings;
+             });
+
+             // Start/stop polling based on whether we have active items
+             watch(hasActiveProcessing, (hasActive) => {
+                 if (hasActive) {
+                     startJobQueuePolling();
+                 } else {
+                     // Stop polling after a delay (to catch final status updates)
+                     setTimeout(() => {
+                         if (!hasActiveProcessing.value) {
+                             stopJobQueuePolling();
+                         }
+                     }, 10000);
+                 }
+             }, { immediate: true });
+
+
+             // Track completed recording IDs to detect new completions
+             const completedRecordingIds = new Set();
+
+             // Watch allJobs for completed/failed transitions - update local recordings state
+             watch(allJobs, async (jobs) => {
+                 let reconcileNeeded = false;
+                 for (const job of jobs) {
+                     // A 'stitch' job is an intermediate step for server-side
+                     // recordings (#287): a 'transcribe' job always follows it.
+                     // Only the terminal job is the recording's completion. If
+                     // we acted on the stitch completion we would capture the
+                     // still-processing state and then dedupe away the real
+                     // transcribe completion — leaving the recording stuck on
+                     // "Processing". A FAILED stitch IS terminal (no transcribe
+                     // follows), so only skip the completed case.
+                     if (job.job_type === 'stitch' && job.job_status === 'completed') continue;
+                     // A 'merge' job's completion means the concat finished: the
+                     // merged recording now exists and (with delete_originals) the
+                     // source recordings are gone, but a transcribe still follows.
+                     // Reconcile the sidebar once so the merged recording appears
+                     // and deleted sources drop — WITHOUT marking the recording
+                     // done, so its transcribe completion still moves it to
+                     // COMPLETED below.
+                     if (job.job_type === 'merge' && job.job_status === 'completed') {
+                         if (!completedRecordingIds.has(`merge_${job.id}`)) {
+                             completedRecordingIds.add(`merge_${job.id}`);
+                             reconcileNeeded = true;
+                         }
+                         continue;
+                     }
+                     if (job.job_status === 'completed' && !completedRecordingIds.has(`${job.job_type}_${job.id}`)) {
+                         completedRecordingIds.add(`${job.job_type}_${job.id}`);
+                         try {
+                             const fullResponse = await fetch(`/api/recordings/${job.recording_id}`);
+                             if (fullResponse.ok) {
+                                 const data = await fullResponse.json();
+                                 const idx = recordings.value.findIndex(r => r.id === job.recording_id);
+                                 if (idx !== -1) {
+                                     recordings.value[idx] = data;
+                                 } else {
+                                     // Completed recording we don't have locally —
+                                     // e.g. a merge result, an auto-processed file,
+                                     // or one created in another tab. Reconcile.
+                                     reconcileNeeded = true;
+                                 }
+                                 if (selectedRecording.value?.id === job.recording_id) {
+                                     selectedRecording.value = data;
+                                 }
+                                 // Update display name on upload queue item
+                                 const queueItem = uploadQueue.value.find(u => u.recordingId === job.recording_id);
+                                 if (queueItem) {
+                                     queueItem.displayName = data.title || data.original_filename || queueItem.file?.name;
+                                     queueItem.status = 'completed';
+                                 }
+                                 // Refresh token budget
+                                 if (typeof loadTokenBudget === 'function') loadTokenBudget();
+                             }
+                         } catch (err) {
+                             console.error(`Error fetching completed recording ${job.recording_id}:`, err);
+                         }
+                     } else if (job.job_status === 'failed' && !completedRecordingIds.has(`fail_${job.id}`)) {
+                         completedRecordingIds.add(`fail_${job.id}`);
+                         try {
+                             const failedResponse = await fetch(`/api/recordings/${job.recording_id}`);
+                             if (failedResponse.ok) {
+                                 const failedData = await failedResponse.json();
+                                 const idx = recordings.value.findIndex(r => r.id === job.recording_id);
+                                 if (idx !== -1) {
+                                     recordings.value[idx] = failedData;
+                                 }
+                                 if (selectedRecording.value?.id === job.recording_id) {
+                                     selectedRecording.value = failedData;
+                                 }
+                                 const queueItem = uploadQueue.value.find(u => u.recordingId === job.recording_id);
+                                 if (queueItem) {
+                                     queueItem.status = 'failed';
+                                     queueItem.error = failedData.error_message || safeT('errors.processingFailedOnServer');
+                                 }
+                             }
+                         } catch (err) {
+                             console.error(`Error fetching failed recording ${job.recording_id}:`, err);
+                         }
+                     }
+                 }
+
+                 // A merge created a new recording and/or deleted its sources that
+                 // our local list doesn't reflect. Reload page 1 (respecting the
+                 // current search) so the merged recording appears and the deleted
+                 // sources — including the recorded clip — drop out, without a
+                 // manual refresh. If the open recording was one of the deleted
+                 // sources, clear the stale detail view.
+                 if (reconcileNeeded) {
+                     try {
+                         await recordingsComposable.loadRecordings(1, false, searchQuery.value || '');
+                         if (selectedRecording.value && !recordings.value.some(r => r.id === selectedRecording.value.id)) {
+                             selectedRecording.value = null;
+                         }
+                     } catch (e) {
+                         console.error('Reconcile after merge failed:', e);
+                     }
+                 }
+             }, { deep: true });
+
+             // Get job details for a recording
+             const getJobDetails = (recordingId) => {
+                 return jobQueueDetails.value[recordingId] || null;
+             };
+
+             // Retry a failed job
+             const retryJob = async (jobId) => {
+                 try {
+                     const response = await fetch(`/api/recordings/jobs/${jobId}/retry`, {
+                         method: 'POST',
+                         headers: { 'Content-Type': 'application/json' }
+                     });
+                     if (response.ok) {
+                         fetchJobQueueStatus(true);
+                         showToast(safeT('messages.jobQueuedForRetry'), 'success');
+                     } else {
+                         const data = await response.json();
+                         showToast(data.error || safeT('messages.failedToRetryJob'), 'error');
+                     }
+                 } catch (error) {
+                     console.error('Error retrying job:', error);
+                     showToast(safeT('messages.failedToRetryJob'), 'error');
+                 }
+             };
+
+             // Delete/clear a job
+             const deleteJob = async (jobId) => {
+                 try {
+                     const response = await fetch(`/api/recordings/jobs/${jobId}`, {
+                         method: 'DELETE'
+                     });
+                     if (response.ok) {
+                         await fetchJobQueueStatus(true);
+                     } else {
+                         const data = await response.json();
+                         showToast(data.error || safeT('messages.failedToDeleteJob'), 'error');
+                     }
+                 } catch (error) {
+                     console.error('Error deleting job:', error);
+                 }
+             };
+
+             // Reload one recording after its job was canceled: the server
+             // settled it (completed, put back as it was, or canceled).
+             const refreshRecordingAfterCancel = async (recordingId) => {
+                 if (!recordingId) return;
+                 try {
+                     const response = await fetch(`/api/recordings/${recordingId}`);
+                     if (!response.ok) return;
+                     const data = await response.json();
+                     const idx = recordings.value.findIndex(r => r.id === recordingId);
+                     if (idx !== -1) recordings.value[idx] = data;
+                     if (selectedRecording.value?.id === recordingId) selectedRecording.value = data;
+                 } catch (error) {
+                     console.error(`Error reloading recording ${recordingId} after a cancel:`, error);
+                 }
+             };
+
+             // Running jobs whose cancel was accepted: job id -> recording id.
+             // The worker stops at its next safe point; the row then leaves
+             // the queue answer and the recording is reloaded.
+             const pendingCancels = new Map();
+             watch(allJobs, (jobs) => {
+                 for (const recordingId of settledCancels(pendingCancels, jobs)) {
+                     refreshRecordingAfterCancel(recordingId);
+                 }
+             });
+
+             // Cancel a waiting or running job. Resolves to
+             // { ok, canceled, cancelRequested }: canceled for a job that was
+             // removed at once, cancelRequested for a running job that stops
+             // at its next safe point (its row stays, marked, until then).
+             const cancelJob = async (jobId, recordingId = null) => {
+                 try {
+                     const response = await fetch(`/api/recordings/jobs/${jobId}`, { method: 'DELETE' });
+                     const data = await response.json().catch(() => ({}));
+                     const result = cancelResult(response.status, data);
+                     if (result.cancelRequested) pendingCancels.set(jobId, recordingId);
+                     if (!result.ok) {
+                         showToast(data.error || safeT('messages.failedToDeleteJob'), 'error');
+                     }
+                     await fetchJobQueueStatus(true);
+                     if (result.canceled) await refreshRecordingAfterCancel(recordingId);
+                     return result;
+                 } catch (error) {
+                     console.error('Error canceling job:', error);
+                     return { ok: false, canceled: false, cancelRequested: false };
+                 }
+             };
+
+             // Cancel the job of a queue item that waits or runs.
+             const cancelProgressItem = async (item) => {
+                 if (!item || !item.jobId || !item.canCancel) return { ok: false, canceled: false, cancelRequested: false };
+                 return cancelJob(item.jobId, item.recordingId);
+             };
+
+             // Clear all completed jobs
+             const clearCompletedJobs = async () => {
+                 try {
+                     const response = await fetch('/api/recordings/jobs/clear-completed', {
+                         method: 'POST',
+                         headers: { 'Content-Type': 'application/json' }
+                     });
+                     if (response.ok) {
+                         // Finished uploads are rows too; failed ones have
+                         // their own button (clearFailedJobs)
+                         uploadQueue.value = uploadQueue.value.filter(item =>
+                             !['completed', 'COMPLETED'].includes(item.status)
+                         );
+                         // Force fetch to update the job list (bypass debounce)
+                         await fetchJobQueueStatus(true);
+                     }
+                 } catch (error) {
+                     console.error('Error clearing completed jobs:', error);
+                 }
+             };
+
+             // Clear all failed jobs in one step. The rows leave the queue;
+             // the recordings stay in the library as failed.
+             const clearFailedJobs = async () => {
+                 try {
+                     const response = await fetch('/api/recordings/jobs/clear-failed', {
+                         method: 'POST',
+                         headers: { 'Content-Type': 'application/json' }
+                     });
+                     if (response.ok) {
+                         // Uploads that failed before a job existed are rows too.
+                         uploadQueue.value = uploadQueue.value.filter(item =>
+                             !['failed', 'FAILED'].includes(item.status)
+                         );
+                         await fetchJobQueueStatus(true);
+                         return true;
+                     }
+                 } catch (error) {
+                     console.error('Error clearing failed jobs:', error);
+                 }
+                 return false;
+             };
+
+             // Combined clear function for backward compatibility
+             const clearAllCompleted = () => {
+                 clearCompletedJobs();
+             };
+
+             // ============================================
+             // UNIFIED PROGRESS TRACKING SYSTEM
+             // Merges upload queue, backend recordings, and job queue into single list
+             // Each recording appears ONCE with its current status
+             // ============================================
+             const unifiedProgressItems = computed(() => {
+                 const items = new Map(); // Key by recordingId or clientId
+
+                 // 1. First, add all backend jobs (these have the most accurate status)
+                 for (const job of allJobs.value) {
+                     // A translation job shares the summary workers and runs
+                     // beside the recording's other jobs, so it gets its own
+                     // item, labelled with its chunk progress.
+                     if (job.job_type === 'translate_transcription') {
+                         const key = `tr_${job.recording_id}`;
+                         const status = job.job_status === 'processing' ? 'translating' : job.job_status;
+                         if (items.has(key) && !['queued', 'translating'].includes(status)) continue;
+                         const percent = translationProgressPercent(job);
+                         items.set(key, {
+                             // Stage code, real progress, times and actions
+                             // (queue-data.js)
+                             ...queueFieldsFromJob(job),
+                             id: key,
+                             recordingId: job.recording_id,
+                             jobId: job.id,
+                             jobType: job.job_type,
+                             isNewUpload: !!job.is_new_upload,
+                             clientId: null,
+                             title: job.recording_title || t('common.untitled'),
+                             status,
+                             stage: null,
+                             progress: percent,
+                             errorMessage: job.error_message,
+                             friendlyError: job.error_message ? parseUnformattedError(job.error_message) : null,
+                             completedAt: job.completed_at,
+                             source: 'job'
+                         });
+                         continue;
+                     }
+                     const key = `rec_${job.recording_id}`;
+                     const existing = items.get(key);
+
+                     // Determine unified status from job
+                     let unifiedStatus = 'queued';
+                     if (job.job_status === 'processing') {
+                         unifiedStatus = job.queue_type === 'summary' ? 'summarizing' : 'transcribing';
+                     } else if (job.job_status === 'completed') {
+                         unifiedStatus = 'completed';
+                     } else if (job.job_status === 'failed') {
+                         unifiedStatus = 'failed';
+                     }
+
+                     // Prefer active jobs over completed/failed
+                     // A merge job (joining uploaded files, or merging recordings)
+                     // runs in the transcription queue but is not transcribing yet.
+                     const isJoining = job.job_type === 'merge' && unifiedStatus === 'transcribing';
+                     // A convert job prepares an upload's audio before it is
+                     // queued for transcription (#543).
+                     const isConverting = job.job_type === 'convert' && unifiedStatus === 'transcribing';
+                     const stage = isJoining ? 'joining' : (isConverting ? 'converting' : null);
+                     if (!existing || ['queued', 'transcribing', 'summarizing'].includes(unifiedStatus)) {
+                         const queueFields = queueFieldsFromJob(job);
+                         items.set(key, {
+                             ...queueFields,
+                             id: key,
+                             recordingId: job.recording_id,
+                             jobId: job.id,
+                             jobType: job.job_type,
+                             isNewUpload: !!job.is_new_upload,
+                             clientId: null,
+                             title: job.recording_title || t('common.untitled'),
+                             status: unifiedStatus,
+                             stage,
+                             // A percent only where the server holds a real
+                             // number (chunks, a measured fraction); null
+                             // means a moving bar with the elapsed time.
+                             progress: queueFields.progress,
+                             errorMessage: job.error_message,
+                             friendlyError: job.error_message ? parseUnformattedError(job.error_message) : null,
+                             completedAt: job.completed_at,
+                             source: 'job'
+                         });
+                     }
+                 }
+
+                 // 2. Add upload queue items (client-side tracking)
+                 for (const upload of uploadQueue.value) {
+                     // If we have a recordingId and it's already tracked from jobs, merge upload info
+                     if (upload.recordingId) {
+                         const key = `rec_${upload.recordingId}`;
+                         const existing = items.get(key);
+
+                         if (existing) {
+                             existing.clientId = upload.clientId;
+                             existing.file = upload.file;
+                             existing.duplicateWarning = upload.duplicateWarning || null;
+                             // If still uploading, override job status with upload status
+                             if (upload.status === 'uploading') {
+                                 existing.status = 'uploading';
+                                 existing.progress = upload.progress || 0;
+                                 existing.progressInfo = null;
+                                 existing.serverProcessing = !!upload.serverProcessing;
+                                 existing.serverProcessingAt = upload.serverProcessingAt || null;
+                                 existing.canCancel = false;
+                                 existing.title = upload.displayName || upload.file?.name || existing.title;
+                             }
+                             continue;
+                         }
+                     }
+
+                     // Determine unified status from upload status (per-item progress)
+                     let unifiedStatus = 'ready';
+                     let progressVal = upload.progress || 0;
+                     let progressMsg = t('progressQueue.waitingToUpload');
+
+                     if (upload.status === 'uploading') {
+                         // With serverProcessing the bytes are sent and the
+                         // server is checking and converting the file before
+                         // it answers (the row says so, queueRowView).
+                         unifiedStatus = 'uploading';
+                         progressMsg = '';
+                     } else if (upload.status === 'pending' && upload.joinWaiting) {
+                         unifiedStatus = 'queued';
+                         progressVal = 100;
+                         const waitingFor = upload.joinWaiting.total - upload.joinWaiting.received;
+                         progressMsg = waitingFor > 0
+                             ? t(waitingFor === 1 ? 'progressQueue.waitingForJoin' : 'progressQueue.waitingForJoinPlural', { count: waitingFor })
+                             : t('progressQueue.joiningMessage');
+                     } else if (upload.status === 'pending') {
+                         unifiedStatus = 'queued';
+                         progressVal = 100;
+                         progressMsg = t('progressQueue.waitingForProcessing');
+                     } else if (upload.status === 'completed' || upload.status === 'COMPLETED') {
+                         unifiedStatus = 'completed';
+                         progressMsg = t('progressQueue.done');
+                     } else if (upload.status === 'failed' || upload.status === 'FAILED') {
+                         unifiedStatus = 'upload_failed';
+                         progressMsg = upload.error || t('progressQueue.uploadFailed');
+                     } else if (upload.status === 'ready') {
+                         unifiedStatus = 'ready';
+                         progressMsg = t('progressQueue.waitingToUpload');
+                     } else if (upload.status === 'queued') {
+                         unifiedStatus = 'ready';
+                         progressMsg = t('progressQueue.waitingToUpload');
+                     }
+
+                     const key = upload.recordingId ? `rec_${upload.recordingId}` : `client_${upload.clientId}`;
+
+                     // Skip if we already have an entry with the same recordingId (from jobs)
+                     if (upload.recordingId && items.has(key)) {
+                         continue;
+                     }
+
+                     items.set(key, {
+                         id: key,
+                         recordingId: upload.recordingId,
+                         jobId: null,
+                         clientId: upload.clientId,
+                         title: upload.displayName || upload.file?.name || t('progressQueue.unknownFile'),
+                         status: unifiedStatus,
+                         progress: progressVal,
+                         progressMessage: progressMsg,
+                         serverProcessing: !!upload.serverProcessing,
+                         serverProcessingAt: upload.serverProcessingAt || null,
+                         // A file that waits is removed, one in flight is
+                         // aborted; the upload of a recording made in the app
+                         // is the only copy and is not canceled.
+                         canCancelUpload: canCancelUpload(upload),
+                         queuePosition: null,
+                         errorMessage: upload.status === 'failed' ? upload.error : null,
+                         duplicateWarning: upload.duplicateWarning || null,
+                         file: upload.file,
+                         source: 'upload'
+                     });
+                 }
+
+                 // Convert to array and sort: active first, then by status priority
+                 const statusOrder = {
+                     'uploading': 1,
+                     'transcribing': 2,
+                     'summarizing': 3,
+                     'translating': 3,
+                     'queued': 4,
+                     'ready': 5,
+                     'completed': 6,
+                     'failed': 7,
+                     'upload_failed': 8
+                 };
+
+                 return Array.from(items.values()).sort((a, b) => {
+                     return (statusOrder[a.status] || 99) - (statusOrder[b.status] || 99);
+                 });
+             });
+
+             // ============================================
+             // THE QUEUE ON THE PAGE
+             // An indicator line and a panel (templates/components/queue/,
+             // static/css/queue.css). The groups, the counts and the wording
+             // of a row come from utils/queue-view.js.
+             // ============================================
+
+             // What one row shows: stage in words, a real number or a moving
+             // bar with the elapsed time, and what can be done with it.
+             const queueRowView = (item, group) => {
+                 const label = stageLabel(item);
+                 const fromUpload = !item.jobId;
+                 const progress = rowProgress(item, parseQueueInstant);
+                 // Times of the server are shown against the clock of this browser
+                 const toLocal = (ms) => (ms === null || ms === undefined ? null
+                     : (item.jobId ? ms - jobQueueClockOffset.value : ms));
+                 let number = '';
+                 if (progress.kind === 'percent') number = formatPercent(progress.percent);
+                 else if (progress.kind === 'count') number = t('progressQueue.partsOf', { done: progress.done, total: progress.total });
+                 let stage = t(label.key, label.params || undefined);
+                 let detail = label.detailKey ? t(label.detailKey) : '';
+                 if (group === 'waiting' && fromUpload) stage = item.progressMessage || stage;
+                 if (item.status === 'uploading' && item.serverProcessing) detail = t('progressQueue.detail.onServer');
+                 const error = group !== 'failed' ? null : item.friendlyError
+                     // A cause that is not recognized is shown in the words of the server (a used-up
+                     // budget, for example); the advice to reprocess says nothing about it
+                     ? { title: item.friendlyError.title,
+                         text: (item.friendlyError.isKnown === false
+                             ? item.friendlyError.message || item.friendlyError.guidance
+                             : item.friendlyError.guidance || item.friendlyError.message) || '' }
+                     : { title: item.status === 'upload_failed' ? t('progressQueue.uploadFailed') : t('progressQueue.failed'),
+                         text: item.errorMessage || '' };
+                 const finished = group === 'done' ? parseQueueInstant(item.finishedAt || item.completedAt) : null;
+                 return {
+                     mark: rowMark(item),
+                     stage,
+                     detail,
+                     progress,
+                     number,
+                     since: progress.kind === 'moving' ? toLocal(progress.since) : null,
+                     finished: toLocal(finished),
+                     error,
+                     canOpen: !!item.recordingId,
+                     canCancel: fromUpload ? !!item.canCancelUpload : !!item.canCancel,
+                     canRetry: group === 'failed' && !!item.jobId,
+                     canRemove: group === 'failed' || group === 'done',
+                 };
+             };
+
+             const QUEUE_GROUP_TITLES = {
+                 active: 'progressQueue.groups.active',
+                 waiting: 'progressQueue.groups.waiting',
+                 failed: 'progressQueue.groups.failed',
+                 done: 'progressQueue.groups.done',
+             };
+             // Active, Waiting, Failed, Recently finished
+             const queueGroupList = computed(() => {
+                 const groups = groupQueueItems(unifiedProgressItems.value);
+                 return Object.keys(QUEUE_GROUP_TITLES).map(name => ({
+                     name,
+                     title: t(QUEUE_GROUP_TITLES[name]),
+                     items: groups[name].map(item => ({ ...item, view: queueRowView(item, name) })),
+                 }));
+             });
+             const queueSummary = computed(() => {
+                 const groups = {};
+                 for (const group of queueGroupList.value) groups[group.name] = group.items;
+                 return summarizeQueue(groups);
+             });
+             // "2 processing · 1 queued · 1 failed"
+             const queueParts = computed(() => summaryParts(queueSummary.value).map(part => ({
+                 ...part,
+                 text: t(`progressQueue.count.${part.key}`, { count: part.count }),
+             })));
+             // The pill in the top bar has less room: "5 in queue · 1 failed"
+             const queuePillParts = computed(() => {
+                 const { processing, queued } = queueSummary.value;
+                 if (!(processing + queued)) return queueParts.value;
+                 return [
+                     { key: 'inQueue', count: processing + queued, tone: 'plain', text: t('progressQueue.count.inQueue', { count: processing + queued }) },
+                     ...queueParts.value.filter(part => part.key === 'failed'),
+                 ];
+             });
+             const queueSummaryText = computed(() => queueParts.value.map(part => part.text).join(' · ')
+                 || t('progressQueue.empty'));
+
+             // Filtered views of unified items
+             const activeProgressItems = computed(() =>
+                 unifiedProgressItems.value.filter(item =>
+                     ['uploading', 'transcribing', 'summarizing', 'translating', 'queued', 'ready'].includes(item.status)
+                 )
+             );
+
+             const completedProgressItems = computed(() =>
+                 unifiedProgressItems.value.filter(item => item.status === 'completed')
+             );
+
+             const failedProgressItems = computed(() =>
+                 unifiedProgressItems.value.filter(item =>
+                     ['failed', 'upload_failed'].includes(item.status)
+                 )
+             );
+
+             // Cancel/remove an item from the queue
+             const removeProgressItem = async (item) => {
+                 if (item.jobId && ['failed', 'completed'].includes(item.status)) {
+                     // Delete backend job
+                     await deleteJob(item.jobId);
+                 } else if (item.clientId && !item.jobId) {
+                     // Remove from upload queue
+                     uploadQueue.value = uploadQueue.value.filter(u => u.clientId !== item.clientId);
+                 }
+             };
+
+             // Retry a failed item
+             const retryProgressItem = async (item) => {
+                 if (item.jobId) {
+                     await retryJob(item.jobId);
+                 }
+             };
+
+             // Track recently completed for backward compat (now using allJobs)
+             const recentlyCompletedBackend = computed(() => {
+                 return completedJobs.value.map(j => ({
+                     id: j.recording_id,
+                     title: j.recording_title || t('common.untitled'),
+                     status: 'completed',
+                     completedAt: j.completed_at
+                 }));
+             });
+
+             // Combined processing queue count
+             const totalProcessingCount = computed(() => {
+                 return activeProgressItems.value.length;
+             });
+
+             // The queue has rows
+             const showProcessingPopup = computed(() => {
+                 return unifiedProgressItems.value.length > 0;
+             });
+
+             // Where the queue is on the page (the indicator cannot be closed;
+             // it is shown while the queue has rows):
+             //   phone   a strip above the player strip and at the foot of the
+             //           list; the panel is the sheet named 'queue'
+             //   dock    at the foot of the recording list; the open panel
+             //           takes its room from the list
+             //   float   the list is collapsed: a pill in the top bar and the
+             //           panel under it
+             // In the Desk theme the button in the status bar is the indicator
+             // while that bar is shown.
+             const { phoneSheet, openPhoneSheet, closePhoneSheet } = phoneLayoutComposable;
+             const isPhoneLayout = uiComposable.isMobile;
+             const queuePlace = computed(() => (isPhoneLayout.value ? 'phone' : (isSidebarCollapsed.value ? 'float' : 'dock')));
+             const queuePanelOpen = computed(() => (isPhoneLayout.value
+                 ? phoneSheet.value === 'queue' : !progressPopupMinimized.value));
+             // An open panel stays when its last row is cleared (the empty state)
+             const queuePopupShown = computed(() => showProcessingPopup.value || (!isPhoneLayout.value && queuePanelOpen.value));
+             const queueStatusBar = computed(() => uiTheme.value === 'desk' && !isMobileScreen.value);
+             const queueIndicatorLabel = computed(() => `${t('progressQueue.title')}: ${queueParts.value.map(part => part.text).join(', ')}`);
+
+             const toggleQueuePanel = () => {
+                 if (isPhoneLayout.value) {
+                     if (phoneSheet.value === 'queue') closePhoneSheet();
+                     else openPhoneSheet('queue');
+                     return;
+                 }
+                 progressPopupMinimized.value = !progressPopupMinimized.value;
+                 if (!progressPopupMinimized.value) fetchJobQueueStatus();
+             };
+             watch(phoneSheet, (name) => { if (name === 'queue') fetchJobQueueStatus(); });
+
+             const openQueueRecording = async (item) => {
+                 if (!item || !item.recordingId) return;
+                 if (isPhoneLayout.value && phoneSheet.value === 'queue') closePhoneSheet();
+                 await recordingsComposable.selectRecordingById(item.recordingId);
+             };
+
+             // Cancel of a row that waits or runs. Only a running first
+             // transcription is asked about first: it leaves a recording
+             // without a transcript.
+             const cancelQueueItem = async (item) => {
+                 if (!item || !item.view || !item.view.canCancel) return;
+                 if (!item.jobId) {
+                     await uploadComposable.cancelUpload(item.clientId);
+                     return;
+                 }
+                 if (cancelNeedsConfirm(item)) {
+                     const agreed = await window.confirmDialog({
+                         title: t('progressQueue.cancelConfirm.title'),
+                         message: t('progressQueue.cancelConfirm.message', { title: item.title }),
+                         confirmLabel: t('progressQueue.cancelConfirm.confirm'),
+                         cancelLabel: t('progressQueue.cancelConfirm.keep'),
+                         danger: true,
+                     });
+                     if (!agreed) return;
+                 }
+                 await cancelProgressItem(item);
+             };
+
+             // The state of the queue and of the sidebar as classes on
+             // <body>, for the stylesheets (queue.css, phone.css and the
+             // themes). A :has() on <body> would make the browser look at the
+             // whole page again whenever an element is added or removed
+             // anywhere.
+             watch([queuePopupShown, queuePanelOpen, isSidebarCollapsed, isMobileScreen, isPhoneLayout], () => {
+                 const classes = document.body.classList;
+                 const sidebarOpen = !isSidebarCollapsed.value && !isMobileScreen.value;
+                 const open = queuePopupShown.value && queuePanelOpen.value && !isPhoneLayout.value;
+                 classes.toggle('queue-open', open);
+                 classes.toggle('queue-minimized', queuePopupShown.value && !open);
+                 classes.toggle('app-sidebar-open', sidebarOpen);
+                 classes.toggle('app-sidebar-closed', !sidebarOpen);
+                 classes.toggle('app-rail-open', !isSidebarCollapsed.value);
+             }, { immediate: true });
+             // The panel over the page starts under the top bar, whose height
+             // differs between the themes
+             watch([queuePlace, queuePanelOpen, uiTheme], () => {
+                 if (queuePlace.value !== 'float' || !queuePanelOpen.value) return;
+                 const header = document.querySelector('#app > header');
+                 if (header) document.documentElement.style.setProperty('--queue-float-top', `${Math.round(header.getBoundingClientRect().bottom)}px`);
+             }, { flush: 'post', immediate: true });
+             // A sheet covers the bottom of a phone screen: the toasts go
+             // under the top bar meanwhile (styles.css). The menu of the list
+             // is a drawer of the full height, with its close button at the
+             // top: the toasts stay at the bottom over it.
+             watch(phoneSheet, (name) => {
+                 document.body.classList.toggle('phone-sheet-open', !!name && name !== 'menu');
+                 nextTick(placeToasts);
+             }, { immediate: true });
+
+             // One clock for every elapsed time and "finished ... ago" in the
+             // panel. It writes the text into the rows itself, so a second
+             // that passes re-renders nothing, and it runs only while the
+             // panel is open and the tab is in front.
+             let queueClock = null;
+             const tickQueueClock = () => {
+                 const now = Date.now();
+                 for (const el of document.querySelectorAll('[data-queue-panel] [data-queue-since]')) {
+                     const since = Number(el.dataset.queueSince);
+                     const text = since > 0 ? formatElapsed((now - since) / 1000) : '';
+                     if (el.textContent !== text) el.textContent = text;
+                 }
+                 for (const el of document.querySelectorAll('[data-queue-panel] [data-queue-finished]')) {
+                     const ago = finishedAgo(Number(el.dataset.queueFinished) || NaN, now);
+                     const text = ago ? t(ago.key, { count: ago.count }) : '';
+                     if (el.textContent !== text) el.textContent = text;
+                 }
+             };
+             const syncQueueClock = () => {
+                 const run = queuePanelOpen.value && queuePopupShown.value && document.visibilityState === 'visible';
+                 if (run) tickQueueClock();
+                 if (run && !queueClock) queueClock = setInterval(tickQueueClock, 1000);
+                 if (!run && queueClock) { clearInterval(queueClock); queueClock = null; }
+             };
+             watch([queuePanelOpen, queuePopupShown, queueGroupList], syncQueueClock, { flush: 'post' });
+             document.addEventListener('visibilitychange', syncQueueClock);
+
+             // Speaker computed properties
+             const hasSpeakerNames = computed(() => {
+                 // Check if any speaker has a non-empty name
+                 return Object.values(speakerMap.value).some(speakerData =>
+                     speakerData && speakerData.name && speakerData.name.trim() !== ''
+                 );
+             });
+
+             // Save is also valid with no names when per-segment edits are
+             // staged (speaker reassignments / text edits set
+             // editedTranscriptData and are persisted by the same button).
+             const canSaveSpeakerEdits = computed(() => {
+                 return hasSpeakerNames.value || editedTranscriptData.value !== null;
+             });
+
+             // Recording disclaimer parsed as markdown
+             const recordingDisclaimerHtml = computed(() => {
+                 if (!recordingDisclaimer.value || recordingDisclaimer.value.trim() === '') {
+                     return '';
+                 }
+                 return window.renderMarkdownSafe(recordingDisclaimer.value);
+             });
+
+             // Upload disclaimer parsed as markdown
+             const uploadDisclaimerHtml = computed(() => {
+                 if (!uploadDisclaimer.value || uploadDisclaimer.value.trim() === '') {
+                     return '';
+                 }
+                 return window.renderMarkdownSafe(uploadDisclaimer.value);
+             });
+
+             // Custom banner parsed as markdown
+             const customBannerHtml = computed(() => {
+                 if (!customBanner.value || customBanner.value.trim() === '') {
+                     return '';
+                 }
+                 return window.renderMarkdownSafe(customBanner.value);
+             });
+
+             // Summary and notes of the open recording. The server's sanitized
+             // HTML is used when present; without it (a summary saved in this
+             // tab) the markdown is rendered here and
+             // sanitized. The raw text is never used as HTML (#439).
+             const renderedField = (field) => {
+                 const rec = selectedRecording.value;
+                 if (!rec) return '';
+                 if (rec[field + '_html']) return rec[field + '_html'];
+                 return rec[field] ? window.renderMarkdownSafe(rec[field]) : '';
+             };
+             const summaryHtml = computed(() => renderedField('summary'));
+             const notesHtml = computed(() => renderedField('notes'));
+
+             // Duplicates modal
+             const openDuplicatesModal = (duplicateInfo) => {
+                 duplicatesModalData.value = duplicateInfo;
+                 showDuplicatesModal.value = true;
+             };
+
+             const navigateToDuplicate = (id) => {
+                 showDuplicatesModal.value = false;
+                 const rec = recordings.value.find(r => r.id === id);
+                 // selectRecording always re-fetches full data from the API
+                 recordingsComposable.selectRecording(rec || { id });
+             };
+
+             // =========================================================================
+             // WATCHERS
+             // =========================================================================
+             // Watch for search query changes
+             watch(searchQuery, (newQuery) => {
+                 recordingsComposable.debouncedSearch(newQuery);
+             });
+
+             // Auto-apply filters when they change
+             watch(filterTags, () => {
+                 recordingsComposable.applyAdvancedFilters();
+             }, { deep: true });
+
+             watch(filterSpeakers, () => {
+                 recordingsComposable.applyAdvancedFilters();
+             }, { deep: true });
+
+             watch(filterDatePreset, () => {
+                 recordingsComposable.applyAdvancedFilters();
+             });
+
+             watch(filterDateRange, () => {
+                 recordingsComposable.applyAdvancedFilters();
+             }, { deep: true });
+
+             watch(filterTextQuery, (newValue) => {
+                 clearTimeout(searchDebounceTimer.value);
+                 searchDebounceTimer.value = setTimeout(() => {
+                     recordingsComposable.applyAdvancedFilters();
+                 }, 300);
+             });
+
+             watch(filterStarred, () => {
+                 recordingsComposable.loadRecordings(1, false, searchQuery.value);
+             });
+
+             watch(filterInbox, () => {
+                 recordingsComposable.loadRecordings(1, false, searchQuery.value);
+             });
+
+             watch(filterNeedsTranscription, () => {
+                 recordingsComposable.loadRecordings(1, false, searchQuery.value);
+             });
+
+             watch(filterNeedsSummary, () => {
+                 recordingsComposable.loadRecordings(1, false, searchQuery.value);
+             });
+
+             watch(filterNeedsSpeakers, () => {
+                 recordingsComposable.loadRecordings(1, false, searchQuery.value);
+             });
+
+             watch(filterFolder, (newValue) => {
+                 // Persist folder selection to localStorage
+                 if (newValue) {
+                     localStorage.setItem('selectedFolder', newValue);
+                 } else {
+                     localStorage.removeItem('selectedFolder');
+                 }
+                 recordingsComposable.loadRecordings(1, false, searchQuery.value);
+             });
+
+             watch(includeChildFolders, () => {
+                 if (filterFolder.value && filterFolder.value !== 'none') {
+                     recordingsComposable.loadRecordings(1, false, searchQuery.value);
+                 }
+             });
+
+             // Guard against being stuck filtering by a folder the user can't
+             // access — e.g. a foreign folder ID persisted from a shared recording
+             // (#314). Once folders load, drop any filter that isn't a real,
+             // owned/accessible folder so "All Recordings" is always reachable.
+             watch(availableFolders, (folders) => {
+                 const f = filterFolder.value;
+                 if (f && f !== 'none' && Array.isArray(folders) &&
+                     !folders.some(folder => String(folder.id) === String(f))) {
+                     filterFolder.value = '';
+                 }
+             });
+
+             // Keep the address bar in sync with what's on screen so links are
+             // shareable/bookmarkable (#301). An open recording wins
+             // (/recordings/<id>); otherwise a lone active label filter is
+             // reflected as /label/<name>, so clicking a tag hands the user a
+             // link to that group of recordings without them having to know the
+             // URL shape. Everything else maps back to '/'. replaceState avoids
+             // history spam; the path is only changed (query + hash preserved).
+             const syncAddressBar = () => {
+                 try {
+                     const rec = selectedRecording.value;
+                     const path = (rec && typeof rec.id === 'number')
+                         ? `/recordings/${rec.id}`
+                         : (labelPathForFilter(filterTags.value, availableTags.value) || '/');
+                     if (window.location.pathname !== path) {
+                         window.history.replaceState({}, '', path + window.location.search + window.location.hash);
+                     }
+                 } catch (_) { /* best-effort */ }
+             };
+
+             watch(selectedRecording, syncAddressBar);
+             watch(filterTags, syncAddressBar, { deep: true });
+
+             watch(sortBy, (newValue) => {
+                 localStorage.setItem('recordingsSortBy', newValue);
+                 recordingsComposable.loadRecordings(1, false, searchQuery.value);
+             });
+
+             watch(showArchivedRecordings, (newValue, oldValue) => {
+                 if (newValue === oldValue) return;
+                 recordingsComposable.loadRecordings(1, false, searchQuery.value);
+             });
+
+             watch(filterAudioRemoved, (newValue, oldValue) => {
+                 if (newValue === oldValue) return;
+                 recordingsComposable.loadRecordings(1, false, searchQuery.value);
+             });
+
+             // Watch for view changes to initialize recording notes editor
+             watch(currentView, async (newView, oldView) => {
+                 if (newView === 'recording') {
+                     // Initialize recording notes editor when entering recording view
+                     await nextTick();
+                     uiComposable.initializeRecordingNotesEditor();
+                 } else if (oldView === 'recording') {
+                     // Destroy editor when leaving recording view
+                     uiComposable.destroyRecordingNotesEditor();
+                 }
+             });
+
+             // Re-initialize recording notes editor when recording stops (DOM switches from recording template to accordion template)
+             watch(isRecording, async (newVal, oldVal) => {
+                 if (oldVal === true && newVal === false && currentView.value === 'recording') {
+                     uiComposable.destroyRecordingNotesEditor();
+                     // Default to the notes section expanded so the smart
+                     // editor mounts on a VISIBLE textarea. EasyMDE renders
+                     // blank if initialised while its textarea is display:none
+                     // (the collapsed-accordion case), which is why the editor
+                     // sometimes showed as a plain box.
+                     expandedSection.value = 'notes';
+                     await nextTick();
+                     uiComposable.initializeRecordingNotesEditor();
+                 }
+             });
+
+             // When the notes section becomes visible in the accordion:
+             // refresh CodeMirror if the editor already exists (so it
+             // remeasures now that it's visible), or initialise it if it
+             // doesn't yet — covers the case where the editor was never
+             // mounted because the section was collapsed at view entry.
+             watch(expandedSection, async (newSection) => {
+                 if (newSection === 'notes') {
+                     await nextTick();
+                     if (recordingMarkdownEditorInstance.value) {
+                         recordingMarkdownEditorInstance.value.codemirror.refresh();
+                     } else {
+                         uiComposable.initializeRecordingNotesEditor();
+                     }
+                 }
+             });
+
+             // Watch for mobile tab changes to reinitialize editors if still in edit mode
+             watch(mobileTab, async (newTab) => {
+                 // Wait for DOM to update
+                 await nextTick();
+
+                 // If switching to summary tab and still in edit mode, reinitialize editor
+                 if (newTab === 'summary' && editingSummary.value) {
+                     uiComposable.initializeSummaryMarkdownEditor();
+                 }
+
+                 // If switching to notes tab and still in edit mode, reinitialize editor
+                 if (newTab === 'notes' && editingNotes.value) {
+                     uiComposable.initializeMarkdownEditor();
+                 }
+             });
+
+             // Watch for desktop tab changes to reinitialize editors if still in edit mode
+             watch(selectedTab, async (newTab) => {
+                 // Wait for DOM to update
+                 await nextTick();
+
+                 // If switching to summary tab and still in edit mode, reinitialize editor
+                 if (newTab === 'summary' && editingSummary.value) {
+                     uiComposable.initializeSummaryMarkdownEditor();
+                 }
+
+                 // If switching to notes tab and still in edit mode, reinitialize editor
+                 if (newTab === 'notes' && editingNotes.value) {
+                     uiComposable.initializeMarkdownEditor();
+                 }
+             });
+
+             // Show the open recording's Ambrose thread. An answer still
+             // arriving elsewhere keeps writing to its own thread.
+             watch(() => threadKey(selectedRecording.value), () => {
+                 chatThreads.select(selectedRecording.value);
+                 nextTick(() => chatComposable.assistant.jumpToLatest());
+             }, { immediate: true, flush: 'sync' });
+
+             // Measure the mobile bottom UI (persistent audio player + bottom
+             // nav) and publish it as the --mobile-bottom-inset CSS variable,
+             // so the processing-queue bar can anchor just above it regardless
+             // of whether the player is shown or how tall it is (audio vs
+             // video). This replaces the old magic 60+56px offset that
+             // overlapped the player once it grew taller.
+             let _mobileInsetObserver = null;
+             // The player strip, the tab bar and, on the assistant's tab, the composer
+             const mobileBottomParts = () => ['[data-mobile-player]', '[data-mobile-bottom-nav]', '[data-phone-composer]']
+                 .map((selector) => document.querySelector(selector)).filter(Boolean);
+             // Over the recording list of a phone (a screen of its own) the bar
+             // sits at the bottom edge: the player and the tabs are behind the list.
+             const mobileBottomHeight = (parts) =>
+                 (phoneListOpen.value ? 0 : parts.reduce((sum, el) => sum + el.offsetHeight, 0));
+             const updateMobileBottomInset = () => {
+                 const parts = mobileBottomParts();
+                 document.documentElement.style.setProperty('--mobile-bottom-inset', mobileBottomHeight(parts) + 'px');
+                 // Re-observe the current elements so live height changes
+                 // (e.g. toggling video in the player, the composer growing
+                 // with its text) keep the inset in sync.
+                 if (typeof ResizeObserver !== 'undefined') {
+                     if (!_mobileInsetObserver) {
+                         _mobileInsetObserver = new ResizeObserver(() => {
+                             document.documentElement.style.setProperty('--mobile-bottom-inset', mobileBottomHeight(mobileBottomParts()) + 'px');
+                         });
+                     }
+                     _mobileInsetObserver.disconnect();
+                     parts.forEach((el) => _mobileInsetObserver.observe(el));
+                 }
+             };
+             // Re-measure whenever the bottom layout can change (view switch,
+             // recording change, player position, video toggle, or the bar
+             // first appearing) — this also catches the player mounting /
+             // unmounting, which the ResizeObserver alone can't.
+             watch([currentView, () => selectedRecording.value?.id, mobileTab,
+                    videoCollapsed, audioPlayerPosition, showProcessingPopup, phoneListOpen],
+                   () => nextTick(updateMobileBottomInset));
+
+             // =========================================================================
+             // LIFECYCLE
+             // =========================================================================
+             onMounted(async () => {
+                 // Get config from data attributes
+                 const appElement = document.getElementById('app');
+                 if (appElement) {
+                     useAsrEndpoint.value = appElement.dataset.useAsrEndpoint === 'True';
+                     connectorSupportsDiarization.value = appElement.dataset.connectorSupportsDiarization === 'True';
+                     connectorSupportsSpeakerCount.value = appElement.dataset.connectorSupportsSpeakerCount === 'True';
+                     connectorSupportsExactSpeakerCount.value = appElement.dataset.connectorSupportsExactSpeakerCount === 'True';
+                     speakerCountMode.value = appElement.dataset.speakerCountMode === 'single' ? 'single' : 'range';
+                     connectorSupportsHotwords.value = appElement.dataset.connectorSupportsHotwords === 'True';
+                     connectorSupportsInitialPrompt.value = appElement.dataset.connectorSupportsInitialPrompt === 'True';
+                     showTimestampsSimpleView.value = appElement.dataset.showTimestampsSimpleView === 'True';
+                     editorAutosave.value = appElement.dataset.editorAutosave === 'True';
+                     const pos = appElement.dataset.audioPlayerPosition;
+                     audioPlayerPosition.value = (pos === 'top') ? 'top' : 'bottom';
+                     currentUserName.value = appElement.dataset.currentUserName || '';
+                     defaultTranslationLanguage.value = appElement.dataset.defaultTranslationLanguage || '';
+                     if (!translationTargetLanguage.value) {
+                         translationTargetLanguage.value = defaultTranslationLanguage.value;
+                     }
+                 }
+
+                 // Load saved transcription initial-prompt templates (#309) for
+                 // the upload-modal picker. Non-fatal if it fails.
+                 try {
+                     const r = await fetch('/api/initial-prompt-templates');
+                     if (r.ok) initialPromptTemplates.value = await r.json();
+                 } catch (e) { /* picker simply stays empty */ }
+
+                 // Initialize UI
+                 uiComposable.initializeDarkMode();
+                 uiComposable.initializeColorScheme();
+                 uiComposable.initializeSidebar();
+                 // Start the notification badge poll. Cheap and slow; see the
+                 // composable for why this is polled rather than pushed.
+                 notificationsComposable.startNotificationPolling();
+
+                 // Unified recording recovery (#287 task #4): ONE decision so
+                 // the user never sees two prompts for the same recording.
+                 // Preference order:
+                 //   1. A durable in-progress SERVER session (survives device
+                 //      loss) → themed recovery modal (finish / discard).
+                 //   2. Otherwise a local IndexedDB copy → themed modal
+                 //      (restore / discard). This is the fallback path used
+                 //      when server chunking is off or the server was
+                 //      unreachable.
+                 // If a remembered server session exists but is no longer
+                 // recoverable (already finalized / aborted / expired), we
+                 // forget it AND clear the now-redundant local copy so the old
+                 // double-prompt + duplicate-restore bug can't recur.
+                 try {
+                     const ServerSessions = await import('./modules/db/server-recording-sessions.js');
+                     const remembered = ServerSessions.getRememberedSession();
+                     let serverSession = null;
+                     if (remembered && remembered.session_id) {
+                         try { serverSession = await ServerSessions.getSessionStatus(remembered.session_id); }
+                         catch (_) { serverSession = null; }
+                     }
+
+                     if (serverSession && serverSession.status === 'recording' && serverSession.chunk_count > 0) {
+                         // Pull any local metadata (mode/notes) just for display.
+                         let localMeta = null;
+                         try { localMeta = await audioComposable.checkForRecoverableRecording(); } catch (_) { /* ignore */ }
+                         recoverableRecording.value = {
+                             source: 'server',
+                             sessionId: remembered.session_id,
+                             mimeType: remembered.mime_type || (localMeta && localMeta.mimeType) || 'audio/webm',
+                             chunkCount: serverSession.chunk_count,
+                             totalSize: serverSession.bytes_received,
+                             duration: (localMeta && localMeta.duration) || null,
+                             startTime: serverSession.created_at,
+                             mode: (localMeta && localMeta.mode) || null,
+                             notes: (localMeta && localMeta.notes) || null,
+                         };
+                         showRecoveryModal.value = !recorderOnly.value;
+                         console.log('[App] In-progress server recording detected, offering recovery');
+                     } else if (remembered && remembered.session_id) {
+                         // Remembered session is no longer recoverable → forget
+                         // the pointer and clear the redundant local copy.
+                         ServerSessions.forgetActiveSession();
+                         try { await audioComposable.clearRecordingSession(); } catch (_) { /* ignore */ }
+                     } else {
+                         // No server session involved → legacy local recovery.
+                         const recoverable = await audioComposable.checkForRecoverableRecording();
+                         if (recoverable && recoverable.chunks && recoverable.chunks.length > 0) {
+                             recoverableRecording.value = { source: 'local', ...recoverable };
+                             showRecoveryModal.value = !recorderOnly.value;
+                             console.log('[App] Found local recoverable recording, showing recovery dialog');
+                         }
+                     }
+                 } catch (error) {
+                     console.warn('[App] Recording recovery check failed:', error);
+                 }
+
+                 // Detect the ?upload=1 deep-link (inquire mode's "+ New
+                 // Recording") BEFORE loading recordings. loadRecordings
+                 // auto-selects the last viewed recording via an unawaited
+                 // selectRecording(), which sets showUploadModal=false AFTER an
+                 // awaited fetch — so a post-load setTimeout race always loses.
+                 // Instead we set uploadDeepLinkPending now so that first
+                 // selectRecording leaves the modal alone, then open the modal
+                 // once data has loaded. Strip the query param so a refresh
+                 // doesn't re-trigger.
+                 let wantUploadDeepLink = false;
+                 try {
+                     const params = new URLSearchParams(window.location.search);
+                     if (params.get('upload') === '1') {
+                         wantUploadDeepLink = true;
+                         uploadDeepLinkPending.value = true;
+                         params.delete('upload');
+                         const qs = params.toString();
+                         const newUrl = window.location.pathname + (qs ? '?' + qs : '') + window.location.hash;
+                         window.history.replaceState({}, '', newUrl);
+                     }
+                 } catch (_) { /* no-op: param parsing/replaceState are best-effort */ }
+
+                 // The queue as it stands: rows that failed or finished in
+                 // the last hour are in the indicator after a reload too
+                 // (polling starts only with something in progress).
+                 fetchJobQueueStatus(true);
+
+                 // ?open=appearance and clinic notification handoffs from the
+                 // shared header on other pages open inside the main app.
+                 let openDialogDeepLink = null;
+                 let clinicNotificationId = null;
+                 try {
+                     const params = new URLSearchParams(window.location.search);
+                     const wanted = params.get('open');
+                     const clinicNotice = clinicWorklist && wanted === 'clinic-dictation';
+                     if (wanted === 'appearance' || clinicNotice) {
+                         if (wanted === 'appearance') openDialogDeepLink = wanted;
+                         if (clinicNotice) {
+                             const candidate = params.get('dictation') || '';
+                             if (initialClinicRoute.view !== 'clinic-correction'
+                                 && initialClinicRoute.view !== 'clinic-editor-route-error'
+                                 && /^[A-Za-z0-9_-]{1,64}$/.test(candidate)) clinicNotificationId = candidate;
+                             params.delete('dictation');
+                         }
+                         params.delete('open');
+                         const qs = params.toString();
+                         window.history.replaceState(window.history.state, '', window.location.pathname + (qs ? '?' + qs : '') + window.location.hash);
+                     }
+                 } catch (_) { /* best-effort */ }
+
+                 // Deep link to a specific recording: /recordings/<id> (#301).
+                 // Captured before load; selected once recordings are in.
+                 let deepLinkRecordingId = null;
+                 // Optional ?t=<seconds> seek (Inquire citations link to the
+                 // cited moment): after the recording opens, seek the main
+                 // player there and start playback.
+                 let deepLinkSeekSeconds = null;
+                 try {
+                     const m = window.location.pathname.match(/^\/recordings\/(\d+)\/?$/);
+                     if (m) deepLinkRecordingId = m[1];
+                     const t = new URLSearchParams(window.location.search).get('t');
+                     if (m && t !== null && /^\d+(\.\d+)?$/.test(t)) deepLinkSeekSeconds = parseFloat(t);
+                 } catch (_) { /* best-effort */ }
+
+                 const applyDeepLinkSeek = (seconds) => {
+                     const startedAt = Date.now();
+                     const attempt = () => {
+                         // The detail view's player is the media element whose
+                         // source is the recording's /audio/ stream.
+                         const media = [...document.querySelectorAll('audio, video')]
+                             .find(el => ((el.currentSrc || el.src || '').includes('/audio/')));
+                         if (media && media.readyState >= 1) {
+                             const target = isFinite(media.duration)
+                                 ? Math.min(seconds, Math.max(0, media.duration - 1))
+                                 : seconds;
+                             media.currentTime = target;
+                             // Best-effort autoplay; stays paused at the right
+                             // spot if the browser blocks it.
+                             media.play().catch(() => {});
+                             return;
+                         }
+                         if (Date.now() - startedAt < 15000) setTimeout(attempt, 400);
+                     };
+                     setTimeout(attempt, 400);
+                 };
+
+                 // Deep link to a label: /label/<name>. Unlike the recording
+                 // deep link this has to be resolved BEFORE the list loads —
+                 // the name only becomes tag ids once the tags are in, and the
+                 // filter has to be in place for the very first page fetch so
+                 // the user never sees the unfiltered list flash past.
+                 const deepLinkLabelName = clinicMode ? null : parseLabelPath(window.location.pathname); // v8-148
+
+                 let labelDeepLinkResolved = false;
+                 if (deepLinkLabelName) {
+                     labelDeepLinkPending.value = true;
+                     await recordingsComposable.loadTags();
+                     labelDeepLinkResolved = recordingsComposable.filterByLabelName(deepLinkLabelName);
+                     if (labelDeepLinkResolved) {
+                         // Applying the filter also wakes the filterTags ->
+                         // searchQuery watchers, which queue a debounced
+                         // re-search. Let them run, then drop the timer: the
+                         // load below already carries the filter, so a second
+                         // identical fetch 300ms later is pure waste.
+                         await nextTick();
+                         clearTimeout(searchDebounceTimer.value);
+                     } else {
+                         labelDeepLinkPending.value = false;
+                     }
+                 }
+
+                 // v8-148: clinic boot keeps tags and token budget.
+                 await Promise.all([
+                     ...(!clinicMode ? [recordingsComposable.loadRecordings(1, false, searchQuery.value)] : []),
+                     ...(deepLinkLabelName ? [] : [recordingsComposable.loadTags()]),
+                     ...(!clinicMode ? [recordingsComposable.loadFolders(), recordingsComposable.loadSpeakers()] : []),
+                     loadTokenBudget()
+                 ]);
+
+                 // The viewer has no label by that name (wrong case is fine,
+                 // a typo or someone else's private tag is not). Say so rather
+                 // than let an unfiltered list masquerade as the label's
+                 // contents, and drop the dead path from the address bar.
+                 if (deepLinkLabelName && !labelDeepLinkResolved) {
+                     showToast(t('tags.noLabelNamed', { name: deepLinkLabelName }), 'fa-tag', 4000, 'error');
+                     syncAddressBar();
+                 }
+
+                 // Now open the upload modal. The pending flag (set above)
+                 // prevents the auto-selected recording's selectRecording() from
+                 // closing it once its fetch resolves.
+                 if (openDialogDeepLink === 'appearance') {
+                     uiComposable.openColorSchemeModal();
+                 }
+                 if (clinicNotificationId && !recorderOnly.value && currentView.value !== 'clinic-correction'
+                     && currentView.value !== 'clinic-editor-route-error') {
+                     // DetailView always fetches the named dictation and clears
+                     // its data when the current object policy refuses it.
+                     navigateClinic({ view: 'clinic-detail', id: clinicNotificationId, origin: clinicOrigin.value });
+                 }
+                 if (wantUploadDeepLink) {
+                     await nextTick();
+                     uiComposable.switchToUploadView();
+                 } else if (!clinicMode && deepLinkRecordingId) { // v8-148: upstream detail is absent.
+                     // Honour the /recordings/<id> deep link now that data is loaded.
+                     await recordingsComposable.selectRecordingById(deepLinkRecordingId);
+                     if (deepLinkSeekSeconds !== null) {
+                         applyDeepLinkSeek(deepLinkSeekSeconds);
+                     }
+                 }
+
+                 // Auto-retry any uploads that previously failed and were saved to
+                 // IndexedDB (#313): once on load, and again whenever the browser
+                 // reports it's back online. Works in every browser (no Background
+                 // Sync) and resubmits through the normal CSRF-correct upload path.
+                 uploadComposable.resurfaceFailedUploads();
+                 window.addEventListener('online', () => uploadComposable.resurfaceFailedUploads());
+
+                 // Load config
+                 try {
+                     const response = await fetch('/api/config');
+                     if (response.ok) {
+                         const config = await response.json();
+                         maxFileSizeMB.value = config.max_file_size_mb || 250;
+                         chunkingEnabled.value = config.chunking_enabled !== false;
+                         chunkingMode.value = config.chunking_mode || 'size';
+                         chunkingLimit.value = config.chunking_limit || 20;
+                         recordingDisclaimer.value = config.recording_disclaimer || '';
+                         uploadDisclaimer.value = config.upload_disclaimer || '';
+                         customBanner.value = config.custom_banner || '';
+                         canDeleteRecordings.value = config.can_delete_recordings !== false;
+                         enableAudioRemovedFilter.value = config.enable_audio_removed_filter === true;
+                         foldersEnabled.value = !clinicMode && config.enable_folders === true; // v8-148
+                         maxConcurrentUploads.value = config.max_concurrent_uploads || 3;
+                         // Video / audio-only upload config. videoRetention from
+                         // the server controls whether the "Keep audio only"
+                         // toggle is shown; max_audio_only_video_size_mb sets
+                         // the larger limit applied to video uploads in
+                         // audio-only mode.
+                         videoRetentionEnabled.value = config.video_retention === true;
+                         if (typeof config.max_audio_only_video_size_mb === 'number') {
+                             maxAudioOnlyVideoSizeMB.value = config.max_audio_only_video_size_mb;
+                         } else if (config.max_audio_only_video_size_mb) {
+                             maxAudioOnlyVideoSizeMB.value = parseInt(config.max_audio_only_video_size_mb, 10) || 1000;
+                         }
+
+                         // Per-upload transcription model dropdown options
+                         // (issue #266). Only set when admin configured at least
+                         // one model in TRANSCRIPTION_MODELS_AVAILABLE.
+                         transcriptionModelOptions.value = Array.isArray(config.transcription_model_options)
+                             ? config.transcription_model_options
+                             : [];
+
+                         // Set user's default transcription language for upload and reprocess forms
+                         if (config.user_transcription_language) {
+                             userTranscriptionLanguage.value = config.user_transcription_language;
+                             uploadLanguage.value = config.user_transcription_language;
+                         }
+
+                         // Capture the user's personal summary prompt and the
+                         // site-wide admin default so the upload form can scan
+                         // them for `{{variable}}` placeholders when no tag /
+                         // folder prompt is active.
+                         userSummaryPrompt.value = config.user_summary_prompt || '';
+                         adminDefaultSummaryPrompt.value = config.admin_default_summary_prompt || '';
+
+                         // Restore saved folder selection from localStorage
+                         if (foldersEnabled.value) {
+                             const savedFolder = localStorage.getItem('selectedFolder');
+                             if (savedFolder) {
+                                 filterFolder.value = savedFolder;
+                             }
+                         }
+                     }
+                 } catch (error) {
+                     console.error('Failed to load config:', error);
+                 }
+
+                 // Initialize UI settings from localStorage
+                 uiComposable.initializeUI();
+
+                 // Initialize audio capabilities
+                 await audioComposable.initializeAudio();
+
+                 // Initialize PWA features
+                 pwaComposable.initPWA();
+
+                 // Show app - hide loader and show main content
+                 const loader = document.getElementById('loader');
+                 const appEl = document.getElementById('app');
+                 if (loader) {
+                     loader.style.opacity = '0';
+                     setTimeout(() => {
+                         loader.style.display = 'none';
+                     }, 500);
+                 }
+                 if (appEl) {
+                     appEl.style.opacity = '1';
+                     appEl.classList.remove('opacity-0');
+                 }
+
+                 // Also hide AppLoader overlay if it exists
+                 if (window.AppLoader) {
+                     window.AppLoader.hide();
+                 }
+
+                 // Window resize handler
+                 window.addEventListener('resize', () => {
+                     windowWidth.value = window.innerWidth;
+                     updateMobileBottomInset();
+                 });
+                 // Initial measurement once the layout has painted.
+                 nextTick(updateMobileBottomInset);
+
+                 // Visibility change handler for wake lock
+                 document.addEventListener('visibilitychange', audioComposable.handleVisibilityChange);
+
+                 // Prevent data loss on tab close/refresh during recording
+                 window.addEventListener('beforeunload', (e) => {
+                     if (clinicLeaving) return;
+                     const approved = documentDepartureApproved;
+                     documentDepartureApproved = false;
+                     if (!approved && clinicCorrectionAdapter?.hasDraft()) {
+                         e.preventDefault();
+                         e.returnValue = '';
+                         return;
+                     }
+                     // Check for unsaved recording
+                     if (audioComposable.hasUnsavedRecording() || clinicLiveMount.value?.isDirty()) {
+                         e.preventDefault();
+                         e.returnValue = ''; // Chrome requires this
+                         return 'You have an unsaved recording. Are you sure you want to leave?';
+                     }
+                     // Check for uploads still in flight. A freshly-recorded file
+                     // may still be mid-transfer with no copy on the server yet;
+                     // leaving now risks losing it. (Items that already reached
+                     // 'pending'/'failed' are on the server or saved for retry.)
+                     const uploadsInFlight = uploadQueue.value.some(item =>
+                         item.status === 'queued' || item.status === 'ready' || item.status === 'uploading');
+                     if (uploadsInFlight) {
+                         e.preventDefault();
+                         e.returnValue = ''; // Chrome requires this
+                         return 'Uploads are still in progress. Leaving now may lose recordings that have not finished uploading.';
+                     }
+                 });
+
+                 // Initialize bulk selection keyboard listeners
+                 bulkSelectionComposable.initSelectionKeyboardListeners();
+             });
+
+             // =========================================================================
+             // RECORDING RECOVERY FUNCTIONS
+             // =========================================================================
+
+             const recoverRecording = async () => {
+                 try {
+                     showRecoveryModal.value = false;
+
+                     const recovered = await audioComposable.recoverRecordingFromDB();
+                     if (recovered) {
+                         currentView.value = 'recording';
+                         showUploadModal.value = false;
+                         showToast(safeT('messages.recordingRecovered'), 'success');
+                     } else {
+                         showToast(safeT('messages.failedToRecoverRecording'), 'error');
+                     }
+
+                     recoverableRecording.value = null;
+                 } catch (error) {
+                     console.error('[App] Failed to recover recording:', error);
+                     showToast(safeT('messages.errorRecoveringRecording'), 'error');
+                 }
+             };
+
+             const cancelRecovery = async () => {
+                 try {
+                     showRecoveryModal.value = false;
+
+                     // Clear the recording from IndexedDB
+                     await audioComposable.clearRecordingSession();
+
+                     showToast(safeT('messages.recordingDiscarded'), 'info');
+                     recoverableRecording.value = null;
+                 } catch (error) {
+                     console.error('[App] Failed to discard recording:', error);
+                 }
+             };
+
+             // Non-destructive close (X button / click-outside): just dismiss
+             // the modal without finalizing or discarding. The recording stays
+             // recoverable and is offered again next load.
+             const dismissRecovery = () => {
+                 showRecoveryModal.value = false;
+                 recoverableRecording.value = null;
+             };
+
+             // Server-session recovery: finish processing what was uploaded.
+             // Routes through the same finalize → stitch → transcribe pipeline
+             // as a normal Stop+Upload, and clears the redundant local copy so
+             // it isn't offered again.
+             const finalizeRecoveredSession = async (source) => {
+                 const fromRecorderOnly = source === true;
+                 const rec = recoverableRecording.value;
+                 showRecoveryModal.value = false;
+                 if (!fromRecorderOnly) recoverableRecording.value = null;
+                 if (!rec || !rec.sessionId) return;
+                 if (fromRecorderOnly) clinicRecoveryBusy.value = true;
+                 try {
+                     const ServerSessions = await import('./modules/db/server-recording-sessions.js');
+                     await ServerSessions.finalizeSession(rec.sessionId, {});
+                     if (fromRecorderOnly) {
+                         recoverableRecording.value = null;
+                         clinicRecoveryMessage.value = 'Aufnahme gespeichert.';
+                     }
+                     try { await audioComposable.clearRecordingSession(); } catch (_) { /* ignore */ }
+                     showToast(safeT('messages.recordingRecovered') || safeT('toasts.recordingFinalized') || 'Recording uploaded', 'success');
+                     // Surface it live in the sidebar + processing-queue panel.
+                     try { await utils.onServerRecordingQueued?.(); } catch (_) { /* non-fatal */ }
+                 } catch (e) {
+                     console.warn('[App] Could not finalize recovered server session:', e);
+                     if (fromRecorderOnly) clinicRecoveryMessage.value = 'Die Aufnahme konnte nicht gespeichert werden. Bitte erneut versuchen.';
+                     else setGlobalError(safeT('errors.recoverSessionFailed', { error: e.message }));
+                 } finally {
+                     if (fromRecorderOnly) clinicRecoveryBusy.value = false;
+                 }
+             };
+
+             // Server-session recovery: RESUME. Continue recording into the
+             // same server session — a fresh MediaRecorder appends a new segment
+             // after the audio already on the server (the segment-aware stitch
+             // concatenates them at finalize). We re-read the live chunk count so
+             // the new segment starts at the correct index.
+             const resumeRecoveredSession = async (source) => {
+                 const fromRecorderOnly = source === true;
+                 const rec = recoverableRecording.value;
+                 showRecoveryModal.value = false;
+                 if (!fromRecorderOnly) recoverableRecording.value = null;
+                 if (!rec || !rec.sessionId) return;
+                 try {
+                     const ServerSessions = await import('./modules/db/server-recording-sessions.js');
+                     let chunkCount = rec.chunkCount || 0;
+                     let priorBytes = rec.totalSize || 0;
+                     try {
+                         const status = await ServerSessions.getSessionStatus(rec.sessionId);
+                         if (!status || status.status !== 'recording') {
+                             if (fromRecorderOnly) recoverableRecording.value = null;
+                             else setGlobalError(safeT('errors.recordingNotResumable') || 'That recording can no longer be resumed.');
+                             ServerSessions.forgetActiveSession();
+                             return;
+                         }
+                         if (typeof status.chunk_count === 'number') chunkCount = status.chunk_count;
+                         if (typeof status.bytes_received === 'number') priorBytes = status.bytes_received;
+                     } catch (_) { /* fall back to the modal's count */ }
+                     const mode = rec.mode || 'microphone';
+                     const priorSeconds = rec.duration || (chunkCount * 5);
+                     await audioComposable.startRecording(mode, {
+                         sessionId: rec.sessionId,
+                         mimeType: rec.mimeType,
+                         startIndex: chunkCount + 1,
+                         priorSeconds,
+                         priorBytes,
+                     });
+                     if (fromRecorderOnly && isRecording.value) recoverableRecording.value = null;
+                 } catch (e) {
+                     console.warn('[App] Could not resume server session:', e);
+                     if (!fromRecorderOnly) setGlobalError(safeT('errors.resumeRecordingFailed', { error: e.message }));
+                 }
+             };
+
+             const openRecoveryRecorder = async (draft = null) => {
+                 if (clinicRecoveryBusy.value) return;
+                 const recovery = recoverableRecording.value;
+                 const managed = clinicOffline.value;
+                 clinicRecoveryBusy.value = true;
+                 clinicRecoveryMessage.value = '';
+                 try {
+                     if (!draft && recovery?.source === 'server') {
+                         clinicServerRecovery.value = true;
+                         goClinicView('clinic-recording');
+                         await resumeRecoveredSession(true);
+                         if (!isRecording.value) throw new Error('recovery_failed');
+                         clinicRecorderTake.value = true;
+                         return;
+                     }
+                     let take;
+                     if (draft) {
+                         take = await managed?.recoverTake(draft);
+                         if (take) take.onSaved = async () => {
+                             await managed.removeTake(draft);
+                             await managed.controller.refresh();
+                         };
+                     }
+                     if (!take) throw new Error('recovery_failed');
+                     if (currentView.value !== 'clinic-recorder-home') return;
+                     openRecorderOnly();
+                     await nextTick();
+                     if (!clinicRecorderMount.value?.restoreTake(take).ok) throw new Error('recovery_failed');
+                 } catch {
+                     clinicServerRecovery.value = false;
+                     clinicRecoveryMessage.value = 'Die Aufnahme konnte nicht geöffnet werden. Bitte erneut versuchen.';
+                     if (currentView.value === 'clinic-recording') recorderOnlyHome();
+                 } finally {
+                     clinicRecoveryBusy.value = false;
+                 }
+             };
+
+             const sendServerRecovery = async () => {
+                 clinicRecoveryBusy.value = true;
+                 try {
+                     await audioComposable.stopRecording();
+                     const receipt = await audioComposable.uploadRecordedAudio();
+                     if (!receipt) throw new Error('send_unconfirmed');
+                     clinicServerRecovery.value = false;
+                     clinicRecorderTake.value = false;
+                     clinicRecoveryMessage.value = 'Aufnahme gespeichert.';
+                     recorderOnlyHome();
+                 } catch {
+                     clinicRecoveryMessage.value = 'Die Aufnahme konnte nicht gespeichert werden. Bitte erneut versuchen.';
+                 } finally {
+                     clinicRecoveryBusy.value = false;
+                 }
+             };
+
+             // Server-session recovery: discard. Abort on the server (reaps the
+             // chunks now) and clear the local copy.
+             const discardRecoveredSession = async () => {
+                 const rec = recoverableRecording.value;
+                 showRecoveryModal.value = false;
+                 recoverableRecording.value = null;
+                 if (!rec || !rec.sessionId) return;
+                 try {
+                     const ServerSessions = await import('./modules/db/server-recording-sessions.js');
+                     await ServerSessions.abortSession(rec.sessionId);
+                 } catch (_) { /* ignore */ }
+                 try { await audioComposable.clearRecordingSession(); } catch (_) { /* ignore */ }
+                 showToast(safeT('messages.recordingDiscarded'), 'info');
+             };
+
+             const formatRecordingMode = (mode) => {
+                 const modes = {
+                     'microphone': t('recording.modeMicrophone'),
+                     'system': t('recording.modeSystem'),
+                     'both': t('recording.modeBoth')
+                 };
+                 return modes[mode] || mode;
+             };
+
+             // =========================================================================
+             // WATCHERS
+             // =========================================================================
+
+             // Update badge count when recordings change
+             watch(recordings, (newRecordings) => {
+                 if (newRecordings && Array.isArray(newRecordings)) {
+                     pwaComposable.updateBadgeCount(newRecordings);
+                 }
+             });
+
+             // =========================================================================
+             // KEYBOARD SHORTCUTS (composables/shortcuts.js)
+             // =========================================================================
+             const shortcutsComposable = useAppShortcuts({
+                 t, currentView, selectedRecording, recordings, visibleRecordingIds, selectedTab, isSidebarCollapsed,
+                 showAdvancedFilters, selectionMode, chatPanelState,
+                 queuePopupShown, queuePanelOpen, videoFullscreen, hasRecordingStats, processedTranscription,
+                 viewingTranslation, editingSummary, editingNotes, playbackRate, playbackSpeeds, canDeleteRecordings,
+                 transcriptFind: transcriptViewComposable.transcriptFind,
+                 menus: [isUserMenuOpen, showHeaderFolderMenu, showHeaderReprocessMenu, showHeaderMoreMenu, showSortOptions,
+                     showDownloadMenu, showSummaryDownloadMenu, showSpeedMenu],
+                 selectRecording: recordingsComposable.selectRecording,
+                 toggleHighlight: recordingsComposable.toggleHighlight,
+                 toggleInbox: recordingsComposable.toggleInbox,
+                 toggleArchive: recordingsComposable.toggleArchive,
+                 confirmDelete: modalsComposable.confirmDelete,
+                 switchToUploadView: uiComposable.switchToUploadView,
+                 toggleSidebar: uiComposable.toggleSidebar,
+                 toggleAudioPlayback: uiComposable.toggleAudioPlayback,
+                 skipAudio: phoneLayoutComposable.skipAudio,
+                 setPlaybackRate: uiComposable.setPlaybackRate,
+                 copyTranscription: uiComposable.copyTranscription,
+                 copySummary: uiComposable.copySummary,
+                 copyNotes: uiComposable.copyNotes,
+                 toggleEditSummary: uiComposable.toggleEditSummary,
+                 toggleEditNotes: uiComposable.toggleEditNotes,
+                 openTranscriptionEditor: transcriptionComposable.openTranscriptionEditor,
+                 toggleTranscriptionViewMode: uiComposable.toggleTranscriptionViewMode,
+                 openChatPanel, collapseChatPanel, toggleQueuePanel,
+                 closeTranscriptFind: transcriptViewComposable.closeTranscriptFind,
+             });
+
+             // =========================================================================
+             // RETURN ALL STATE AND METHODS
+             // =========================================================================
+             return {
+                 // Translation
+                 t, tc,
+                 // The assistant's name for {{name}} in its strings
+                 // (window.speakrAssistantName, includes/i18n_bootstrap.html)
+                 assistantName: window.speakrAssistantName || 'Ambrose',
+
+                 // State
+                 ...state,
+
+                 // Computed
+                 summaryHtml,
+                 notesHtml,
+                 isMobileScreen,
+                 isMobileDevice,
+                 processedTranscription,
+                 displayTranscription,
+                 translationJobActive,
+                 translationProgress,
+                 translationProgressTitle,
+                 groupedRecordings,
+                 visibleRecordingIds,
+                 filteredAvailableTags,
+                 filteredTagsForFilter,
+                 filteredSpeakersForFilter,
+                 selectedTags,
+                 colorSchemes,
+                 toasts,
+                 datePresetOptions,
+                 languageOptions,
+                 activeRecordingMetadata,
+                 totalInQueue,
+                 completedInQueue,
+                 finishedFilesInQueue,
+                 waitingFilesInQueue,
+                 pendingQueueFiles,
+                 backendProcessingRecordings,
+                 totalProcessingCount,
+                 showProcessingPopup,
+                 queuePopupShown,
+                 jobQueueDetails,
+                 getJobDetails,
+                 allJobs,
+                 activeJobs,
+                 completedJobs,
+                 failedJobs,
+                 retryJob,
+                 deleteJob,
+                 clearCompletedJobs,
+                 jobQueueClockOffset,
+                 cancelJob,
+                 cancelProgressItem,
+                 clearFailedJobs,
+                 recentlyCompletedBackend,
+                 clearAllCompleted,
+                 // Unified progress tracking
+                 unifiedProgressItems,
+                 activeProgressItems,
+                 completedProgressItems,
+                 failedProgressItems,
+                 removeProgressItem,
+                 retryProgressItem,
+                 queueGroupList,
+                 queueSummary,
+                 queueParts,
+                 queuePillParts,
+                 queueSummaryText,
+                 queuePlace,
+                 queuePanelOpen,
+                 queueStatusBar,
+                 queueIndicatorLabel,
+                 toggleQueuePanel,
+                 openQueueRecording,
+                 cancelQueueItem,
+                 hasSpeakerNames,
+                 canSaveSpeakerEdits,
+                 showDuplicatesModal,
+                 videoCollapsed,
+                 videoFullscreen,
+                 fullscreenControlsVisible,
+                 currentSubtitle,
+                 duplicatesModalData,
+                 openDuplicatesModal,
+                 navigateToDuplicate,
+                 regenEdited, regenSourceLabel, regenSaveLabel, regenStartFromGroups, regenOptionLabel,
+                 regenVariablesSetCount, regenCanRun, REGEN_MAX_PROMPT_LENGTH,
+                 recordingDisclaimerHtml,
+                 uploadDisclaimerHtml,
+                 customBannerHtml,
+                 acceptUploadDisclaimer,
+                 cancelUploadDisclaimer,
+
+                 // Utilities
+                 formatFileSize,
+                 formatPercent,
+                 formatNumber,
+                 // The interface locale for toLocale*String calls in templates (#480)
+                 uiLocale: () => window.i18n?.getIntlLocale?.(),
+                 // Markup for translated help text shown with v-html (the
+                 // system-audio guide): a command or path, an external link.
+                 helpCode: (text) => `<code style="background: var(--bg-tertiary); padding: 0 4px; border-radius: 3px;">${escapeHelpHtml(text)}</code>`,
+                 helpLink: (href, label) => `<a href="${escapeHelpHtml(href)}" target="_blank" rel="noopener" style="color: var(--text-accent); text-decoration: underline;">${escapeHelpHtml(label)}</a>`,
+                 parseServerInstant,
+                 formatDisplayDate,
+                 formatShortDate,
+                 formatShortTime,
+                 uiTheme,
+                 setUiTheme,
+                 formatStatus,
+                 formatRecordingStatus,
+                 getStatusClass,
+                 formatTime,
+                 formatDuration,
+                 globalError,
+                 setGlobalError,
+                 showToast,
+                 loadTokenBudget,
+                 getContrastTextColor,
+                 formatRecordingMode,
+
+                 // Modal audio (independent from main player)
+                 modalAudioCurrentTime,
+                 modalAudioDuration,
+                 modalAudioIsPlaying,
+                 modalAudioProgressPercent,
+                 handleModalAudioTimeUpdate,
+                 handleModalAudioLoadedMetadata,
+                 handleModalAudioPlayPause,
+                 resetModalAudioState,
+
+                 // Virtual scroll
+                 speakerModalTranscriptRef,
+                 mainTranscriptRef,
+                 asrEditorSaveFlash,
+                 asrEditorSession,
+                 asrEditorDirty,
+                 asrEditorSaving,
+                 asrEditorRegenerateSummary,
+                 transcriptView: transcriptViewComposable.transcriptView,
+                 transcriptFind: transcriptViewComposable.transcriptFind,
+                 transcriptFindLabel: transcriptViewComposable.transcriptFindLabel,
+                 toggleTranscriptFind: transcriptViewComposable.toggleTranscriptFind,
+                 closeTranscriptFind: transcriptViewComposable.closeTranscriptFind,
+                 goToTranscriptMatch: transcriptViewComposable.goToTranscriptMatch,
+                 scrollToSegmentIndex,
+
+                 // Recording recovery
+                 showRecoveryModal,
+                 recoverableRecording,
+                 recoverRecording,
+                 cancelRecovery,
+                 dismissRecovery,
+                 finalizeRecoveredSession,
+                 discardRecoveredSession,
+                 resumeRecoveredSession,
+
+                 // Composable methods
+                 ...recordingsComposable,
+                 ...uploadComposable,
+                 ...audioComposable,
+                 ...uiComposable,
+                 ...notificationsComposable,
+                 ...modalsComposable,
+                 ...reprocessComposable,
+                 ...transcriptionComposable,
+                 ...asrEditorComposable,
+                 ...findReplaceComposable,
+                 ...speakersComposable,
+                 ...speakerModalComposable,
+                 ...chatComposable,
+                 ...tagsComposable,
+                 ...foldersComposable,
+                 ...pwaComposable,
+                 ...bulkSelectionComposable,
+                 ...bulkOperationsComposable,
+                 ...phoneLayoutComposable,
+                 ...shortcutsComposable,
+
+                 // Inline tag/folder creation (upload dialog)
+                 createTagFromUploadSearch,
+                 createFolderFromUpload,
+
+                 // Translation
+                 generateTranslation,
+
+                 // Speaker count entry (#362)
+                 exactSpeakerEntry, setSpeakerCountMode,
+                 uploadSpeakersExact, asrSpeakersExact, reprocessSpeakersExact,
+
+                 // Clinic worklist (null client and user with CLINIC_MODE off)
+                 clinicWorklistEnabled: !!clinicWorklist,
+                 clinicClient: clinicWorklist ? clinicWorklist.client : null,
+                 clinicExactTarget, locateClinicWorklist,
+                 clinicUser: clinicWorklist ? clinicWorklist.user : null,
+                 clinicStartSelection: clinicWorklist?.startSelection || null,
+                 clinicCorrectionId, clinicCorrectionVisible, clinicRecorderSurfaceOnly, clinicOpenMode, clinicCorrectionRow,
+                 clinicListMount, clinicListReturn, clinicRecordingsMemory, clinicViewMount, clinicOrigin, clinicActiveTab, goClinicView, guardClinicHeaderLink,
+                 clinicDepartureDialog, registerClinicDeparture,
+                 openClinicDictation, closeClinicCorrection, shouldReviewOnClose,
+                 requestClinicCorrectionClose, clinicAudioContextFactory,
+                 // V8 dictation views (v8-70)
+                 clinicDictationId, clinicDictationViewActive, clinicDictationLinks: CLINIC_DICTATION_LINKS,
+                 openClinicDictationView, closeClinicDictationView, openClinicEditorFromView,
+                 clinicDetailsOverEditor, leaveEditorForDetailsAction,
+                 // end V8 dictation views (v8-70)
+                 // V8 menu views (v8-71)
+                 clinicMenuViews, clinicMenuActions, clinicMenuToolbarVisible, clinicRecorder, clinicUploadFile, clinicMicrophone, clinicOffline,
+                 clinicRecorderMount, clinicRecorderTake, clinicRecorderCanSend, clinicRecorderBusy, clinicRecorderKey, clinicRecorderTarget,
+                 clinicOpenRecordings, clinicOpenRecordingMessage, openRecorderOnly, resumeRecorderOnly, recorderOnlyHome, updateClinicTake,
+                 openRecoveryRecorder, unlockClinicRecovery, clinicRecoveryBusy, clinicRecoveryMessage, clinicServerRecovery, clinicInterrupted, sendServerRecovery,
+                 clinicLiveMount, openClinicLiveCorrection, openClinicMenuDictation,
+                 // end V8 menu views (v8-71)
+                 // V8 Verwaltung views (v8-114)
+                 clinicAdminView, clinicAdminAllowed, clinicAdminAccess, clinicAdminProps
+                 // end V8 Verwaltung views (v8-114)
+             };
+         },
+         delimiters: ['${', '}']
+     });
+
+     app.config.globalProperties.t = safeT;
+     app.config.globalProperties.tc = (key, count, params = {}) => {
+         if (!window.i18n || !window.i18n.tc) {
+             return key;
+         }
+         return window.i18n.tc(key, count, params);
+     };
+
+     if (clinicMode) app.provide('clinicUserSwitch', (adapter) => registerSwitchDraft(adapter));
+     app.provide('t', safeT);
+     app.provide('tc', (key, count, params = {}) => {
+         if (!window.i18n || !window.i18n.tc) {
+             return key;
+         }
+         return window.i18n.tc(key, count, params);
+     });
+
+     // The transcript pane of the segment editor (templates/components/asr-editor-pane.html).
+     app.component('asr-editor-pane', createAsrEditorPane());
+     // Its timeline (templates/components/asr-editor-timeline.html).
+     app.component('asr-editor-timeline', createAsrEditorTimeline());
+
+     if (clinicWorklist) {
+         clinicWorklist.registerWorklistView(app);
+         clinicWorklist.registerResourcesView(app);
+         clinicWorklist.registerCorrectionView(app);
+         clinicWorklist.registerRecordingsView(app);
+         clinicWorklist.registerDictationViews(app); // V8 dictation views (v8-70)
+     }
+     // V8 menu views (v8-71)
+     if (clinicMenu) {
+         clinicMenu.register.forEach((register) => register(app));
+     }
+     // end V8 menu views (v8-71)
+
+     app.mount('#app');
+
+     // V8 menu views (v8-71): tooltips of the icon-only header entries (tooltip.js).
+     if (clinicMenu) {
+         document.querySelectorAll('[data-clinic-tooltip]').forEach((el) => {
+             clinicMenu.createTooltip(el, el.getAttribute('aria-label') || '');
+         });
+     }
+     // end V8 menu views (v8-71)
+ });
+
 ❯ tests/clinic/ui/par-open-dispatch.test.js:66:21
     64|         expect(app).toContain('resolveClinicOpenTarget');
     65|         expect(app).toContain("target.surface === 'details'");
     66|         expect(app).toContain("currentView.value = 'clinic-detail'");
       |                     ^
     67|         expect(html).toContain('@open="openClinicDictation"');
     68|         expect(app).toContain("typeof source === 'string' ? source : c…
⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[5/7]⎯
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
AssertionError: expected 1 to be null
- Expected: 
null
+ Received: 
1
 ❯ Object.onClose tests/clinic/ui/par-open-lease.test.js:121:82
    119|     it('acquires on writable open, excludes another writer, and saves …
    120|         const server = sharedCase();
    121|         const a = correction(server, 1, { onClose: () => expect(server…
       |                                                                                  ^
    122|         const b = correction(server, 2);
    123|         try {
 ❯ endSession static/js/clinic/compose-correction.js:1183:58
 ❯ tests/clinic/ui/par-open-lease.test.js:131:20
⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[6/7]⎯
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
AssertionError: expected [ [ { title: 'Test', …(1) } ], …(1) ] to deeply equal [ [ { title: 'Test', …(1) } ], …(1) ]
- Expected
+ Received
  Array [
    Array [
      Object {
-       "recording_type": "sitzung",
+       "recordingType": "sitzung",
        "title": "Test",
      },
    ],
    Array [
      Object {
-       "recording_type": "sitzung",
+       "recordingType": "sitzung",
        "title": "Test",
      },
    ],
  ]
 ❯ tests/clinic/ui/recorder-phases-ui.test.js:82:52
     80|         expect((await m.send()).ok).toBe(false);
     81|         expect((await m.send()).ok).toBe(true);
     82|         expect(rec.uploadRecordedAudio.mock.calls).toEqual([
       |                                                    ^
     83|             [{ title: 'Test', recording_type: 'sitzung' }],
     84|             [{ title: 'Test', recording_type: 'sitzung' }],
⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[7/7]⎯
~~~~~~~~

</details>

~~~text
 Test Files  7 failed | 206 passed (213)
      Tests  5 failed | 3063 passed (3068)
~~~

[Ungekürztes Protokoll des Wiederholungslaufs](/tmp/ploudrli-ad-s1-npm.z07zoN.log)

`fork/dev` lief während der Arbeit weiter. Der Commit basiert auf der vorgegebenen Ausgangsbasis.

WP-REPORT: BLOCKED — npm test scheitert ausserhalb von AD-S1.
