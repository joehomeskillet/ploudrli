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

# AD-S3 – Richtlinien und Betrieb

Branch `clinic/ad-s3-admin-cleanup` im Worktree `/nvmetank1/projects/speakr/.claude/worktrees/ad-s3`. Getestete Ausgangsbasis `51f7aa3a5099f2a57ea8a83316c31885279509db` von `fork/dev`.

Die neun zugewiesenen Module verwenden kürzere Texte, flache Abschnitte und aufklappbare Zusatzoptionen. Funktionsaufrufe, Eingabefelder, Wiederholaktionen und Berechtigungsprüfungen bleiben verfügbar. Die Auftrags- und Versionsreferenzen bleiben für Zuordnung und Support auffindbar. Die Darstellung nutzt die vorhandenen Designfarben und Klassen.

Die Seite `/admin` bezieht ihren Rahmen samt Brotkrumennavigation und Seitennavigation aus `templates/admin.html`. Diese Datei und das aus `compose-resources.js` eingebundene Sprachprofilformular gehören anderen Arbeitspaketen. `fork/dev` ist während der Arbeit weitergelaufen und enthält ebenfalls einen Bericht unter `.wp/REPORT.md`. Die nachstehenden Ergebnisse gelten für den zugewiesenen Branch.

## Vorher und nachher

### `compose-review.js`

Der Titel steht einmal. Die Kopfzeile enthält die Aktionen «Zur Korrektur» und «Schliessen». Referenz, Fassungen und vergangene Entscheidungen stehen in aufklappbaren Details. Die Warnung bei fehlendem Kontext bleibt sichtbar.

**Vorher**

- Für dieses Diktat liegt kein Prüfauftrag vor. Es wird nichts freigegeben.
- Korrigiert durch
- Abnahmestand
- Abgenommene Revision
- Seit der Abnahme hat sich Text, Audio oder Kontext geändert. Der Stand ist wieder abzunehmen.
- Kein vertrauenswürdiger Kontext. Eine Finalausgabe ist nicht möglich.
- Geprüfte Revision
- Revisionsdetails
- Kein Transkript vorhanden.
- Es liegt eine neuere Fassung vor als die geprüfte. Die Entscheidung ist gesperrt, bis der aktuelle Stand geladen und erneut geprüft wurde.
- Der Stand hat sich geändert. Die Entscheidung ist gesperrt, bis der aktuelle Stand geladen wurde.
- Keine Verbindung: Es kann keine Entscheidung ausgeführt werden.
- Nur Lesezugriff: Es stehen keine Entscheidungen zur Verfügung.
- Freigeben, Fertigstellen und Archivieren sind getrennte Schritte. Ausgabe und Export erfolgen separat.
- Änderungen nachvollziehen und die korrigierte Textrevision bewusst bestätigen.
- Revisionsnachweis
- Prüfentscheidung
- Textrevision
- Tastatur: Der Player und der Prüftext sind nacheinander erreichbar. Entscheidungen werden nur über benannte Schaltflächen mit Bestätigung ausgelöst.
- Diese Revision wird freigegeben. Es wird nichts exportiert.
- Die geprüften Versionen und der Kontext werden endgültig fertiggestellt.
- Speakr
- Doppelte Anzeige «Prüfen und Freigeben» im Pfad

**Nachher**

- Für dieses Diktat liegt kein Prüfauftrag vor.
- Korrigiert von
- Abnahme
- Abgenommene Fassung
- Prüfen Sie die Fassung erneut, da sich seit der Abnahme etwas geändert hat.
- Ohne bestätigten Kontext ist keine endgültige Ausgabe möglich.
- Geprüfte Fassung
- Kein Text vorhanden.
- Laden und prüfen Sie die neuere Fassung, bevor Sie entscheiden.
- Laden Sie die aktuelle Fassung, bevor Sie entscheiden.
- Ohne Verbindung ist keine Entscheidung möglich.
- Sie können diese Fassung nur lesen.
- Fassungen und bisherige Entscheidungen
- Entscheidung
- Die Wiedergabe und der Prüftext sind per Tastatur erreichbar.
- Sie geben diese Fassung frei. Der Export erfolgt separat.
- Sie stellen die geprüfte Fassung mit ihrem Kontext endgültig fertig.
- Ploudrli

### `preferences-ui.js`

Zentrale Vorgaben und persönliche Vorgaben sind als zwei Abschnitte lesbar. Die Arbeitsplatzfelder stehen unter «Weitere Einstellungen».

**Vorher**

- Persönlich (Arbeitsplatz)
- Empfänger und Arbeitsplatz
- Arbeitsplatz-Einstellungen
- Hier sehen Sie, wer Ihre Diktate normalerweise erhält.
- Keine eigenen Arbeitsplatzwerte. Es gelten Ihre Kontoeinstellungen.
- Zentral festgelegte Arbeitsplatzwerte gelten für alle und lassen sich persönlich nicht ändern. Vorgaben für Diktate können Sie auch ohne Sperre speichern.
- Nicht gesperrt · Persönliche Einstellungen gelten.
- Standardwert (keine zentrale Vorgabe): ${value}
- Zentral gesperrt: ${value}
- Zentrale Vorgabe (änderbar): ${value}
- Zentrale Vorgabe für „${field.value.label}“ entfernen? Andere Vorgaben bleiben bestehen. Ohne andere Vorgabe gilt der Standardwert.
- Zentrale Sperre für „${field.value.label}“ aufheben? Persönliche Einstellungen gelten wieder, sofern keine andere Einschränkung greift.
- Änderungen durch Benutzende sperren

**Nachher**

- Persönlich
- Persönliche Vorgaben
- Arbeitsplatz
- Weitere Einstellungen
- Es gelten Ihre Kontoeinstellungen.
- Vorgaben
- Persönliche Einstellungen gelten.
- Standardwert: ${value}
- Gesperrter Wert: ${value}
- Änderbare Vorgabe: ${value}
- Vorgabe für «${field.value.label}» entfernen?
- Sperre für «${field.value.label}» aufheben?
- Persönliche Änderungen sperren

### `compose-asr-profiles.js`

Die Kopfzeile zeigt «Sprachprofile». Einwilligungstext und Widerruf bleiben direkt erreichbar. «Optimierung» lässt sich bei Bedarf öffnen.

**Vorher**

- Wählen Sie das Sprachprofil für Diktate mit Headset oder Aufnahmegerät.
- Das Stimmprofil wird nur mit Ihrer Einwilligung erstellt und kann jederzeit widerrufen werden.
- Fähigkeiten und Nachweise
- Keine Rechte für die Optimierung. Nur Administratoren dürfen Läufe vorbereiten und starten.
- Zeitplan
- Nachweis / Grenze
- Eine Wortliste ist ein Hinweis, keine Anpassung.
- Mindestdaten fehlen: Es gibt keine freigegebenen Korrekturen für diese Art.
- In Warteschlange
- Lauf eingeplant.
- Für dieses Material läuft bereits ein Lauf.
- Der Lauf konnte nicht eingeplant werden.
- Es ist kein Serverprofil vorhanden.
- Für dieses Sprachprofil fehlen Nachweise zur Spracherkennung.
- Ihr Gerät sendet Aufnahmen an Speakr. Die Erkennung ist lokal vorgesehen.

**Nachher**

- Spracherkennung im Detail
- Die Optimierung ist der Verwaltung vorbehalten.
- Material auswählen
- Status
- Wortlisten allein verändern das Sprachprofil nicht.
- Für diese Optimierung fehlen freigegebene Korrekturen.
- Wartet
- Optimierung eingeplant.
- Für dieses Material ist bereits eine Optimierung eingeplant.
- Die Optimierung konnte nicht eingeplant werden.
- Es ist kein Sprachprofil gespeichert.
- Keine weiteren Angaben zum Sprachprofil.

### `asr-profiles-ui.js`

Geräte, Profile, Fähigkeiten und beobachtete Erkennungsart verwenden deutsche Bezeichnungen.

**Vorher**

- Batchtranskription
- Live-Transkription
- Negativlexikon
- GPU-Erkennung
- CPU-Ausweichlösung
- Serverprofil
- Recorder
- Live-Profil
- Batch-Profil
- Quelle für Hintergrund-Erkennung
- Synthetischer Test
- GPU
- CPU
- Ausweichlösung aktiv: CPU statt GPU.
- Eingabehinweise (Prompts)
- Die gewählte Auswahl ist nicht mehr verfügbar.
- Profil beim Diktieren (live)

**Nachher**

- Text nach der Aufnahme
- Text während der Aufnahme
- Ausgeschlossene Wörter
- Beschleunigte Erkennung
- Erkennung ohne Grafikbeschleunigung
- Sprachprofil
- Aufnahmegerät
- Profil beim Diktieren
- Profil nach der Aufnahme
- Gerät für nachträgliche Erkennung
- Testbetrieb
- Mit Grafikbeschleunigung
- Ohne Grafikbeschleunigung
- Die Spracherkennung läuft ohne Grafikbeschleunigung.
- Eingabehinweise
- Das gewählte Profil ist nicht mehr verfügbar.

### `compose-import.js`

Der Titel lautet «Import». Die Auftragszahl steht bei den Importaufträgen. Titel, Priorität, Empfänger und Texterstellung für ausgewählte Dateien stehen unter «Weitere Einstellungen».

**Vorher**

- Dateien und Geräteimport
- Importaufträge, Gerätedateien und Klärliste. Nicht zugeordnete Dateien bleiben sichtbar, bis Sie die verantwortliche Person und den passenden Pool auswählen.
- Geräteinventar
- Es liegt keine Meldung eines Importagenten vor. Es wird keine Geräteerkennung angezeigt.
- Das Geräteinventar konnte nicht geladen werden.
- Markieren Sie die Dateien, die Sie senden möchten.
- Firmware am Gerät
- Firmware-Flash gesperrt (WG-IMP-010)
- Der Firmwarekatalog und der Versionsvergleich konnten nicht geladen werden.
- Firmwarekatalog
- Im Katalog sind keine Firmwareversionen hinterlegt.
- Es liegen keine Meldungen für den Firmwarevergleich vor.
- Im Katalog
- Ordnen Sie die Datei einer Person und einem Team zu.
- Der Versuch ist fehlgeschlagen. Ein erneuter Versuch verwendet denselben Schlüssel.
- Die Kopie in Speakr bleibt erhalten. Die Bestätigung wird vermerkt, löst aber hier keine Löschung aus.
- Bestätigung gespeichert. Die Datei wurde hier nicht gelöscht.
- Kein Stimmhinweis verfügbar. Sie können die Person selbst auswählen.
- EOL
- EOL nicht belegt
- EOL unbekannt
- Stand
- Angaben für ausgewählte Dateien
- Benutzen
- Nicht benutzen
- Für ein neues Diktat wählen Sie am Recorder unter „KEYWORD“ das Feld „Author“. Die verfügbaren Namen richten Sie mit Philips SpeechExec ein. Der Importautor bestimmt die Zuordnung in Speakr.

**Nachher**

- Import
- Dateien auf Geräten
- Es wurden keine Gerätedateien gemeldet.
- Die Gerätedateien konnten nicht geladen werden.
- Gerätesoftware
- Die Gerätesoftware kann hier nicht aktualisiert werden.
- Die Angaben zur Gerätesoftware konnten nicht geladen werden.
- Vorgesehene Versionen
- Keine Versionen hinterlegt.
- Keine Versionen gemeldet.
- Vorgesehen
- Der Import konnte nicht wiederholt werden. Bitte versuchen Sie es erneut.
- Sie geben das Löschen auf dem Gerät frei. Die Kopie in Ploudrli bleibt erhalten.
- Freigabe gespeichert. Auf dem Gerät wurde noch nichts gelöscht.
- Kein Stimmhinweis verfügbar.
- Unbekannt
- Bestätigt
- Nicht bestätigt
- Aufnahmeende
- Dateistand
- Ausgewählte Dateien senden
- Weitere Einstellungen
- Ein
- Aus
- Wählen Sie am Aufnahmegerät unter «KEYWORD» den Namen im Feld «Author», damit Ploudrli das Diktat zuordnen kann.
- Die Namen richten Sie in Philips SpeechExec ein.

### `compose-jobs.js`

«Verarbeitung» und «Aufträge dieses Diktats» stehen jeweils einmal. Zeit- und Auftragsreferenzen ohne Fortschritt sind aufklappbar. Die Warnhinweise zum Wiederholen bleiben erreichbar.

**Vorher**

- Verwaltung
- Aufträge, Fehler und unklare Ausgabestände nachvollziehen. Nur bereinigte Auftragsdaten werden angezeigt.
- Aufträge dieses Diktats und ihr aktueller Zustand.
- Aufträge insgesamt
- Manueller Versuch möglich
- Nur Anzeige
- Längste Wartezeit in der Warteschlange
- Angezeigt
- Nach Filter
- Wiederholungsregeln
- Bereits korrigierte Textrevisionen dürfen durch eine erneute Spracherkennung nicht still ersetzt werden.
- Ein unklarer Zustand ist kein gewöhnlicher Fehler und erlaubt keinen blinden Neuversand. Zuerst abgleichen.
- Zustand der Verarbeitung
- Zustand
- Hängende Aufträge
- Verarbeitung dieses Diktats
- Auftrag
- Erkennungsengine nicht verfügbar

**Nachher**

- Längste Wartezeit
- Vor dem Wiederholen
- Eine erneute Spracherkennung darf korrigierten Text nicht ohne Bestätigung ersetzen.
- Gleichen Sie unklare Ausgaben ab, bevor Sie sie erneut senden.
- Übersicht
- Status
- Aufträge dieses Diktats
- Referenz
- Spracherkennung nicht verfügbar
- Details zur Verarbeitung

### `compose-activity.js`

Diktatverlauf und Statistik stehen direkt auf der Seite. Personenfilter und Gruppierung stehen unter «Weitere Einstellungen». Das Formular zur Statistikerfassung ist aufklappbar.

**Vorher**

- Verlauf eines Diktats und Statistik des eigenen Berechtigungsbereichs. Es werden nur Kennungen, Aktionen und Revisionsbezüge gezeigt, kein Diktattext.
- Wer hat was an diesem Diktat geändert? Ereignisse mit Akteur, Aktion und betroffener Version.
- Diktat / Verlauf
- Bitte eine gültige Diktat-ID eingeben.
- Zeitbasis
- Von (einschliesslich)
- Bis (ausschliesslich)
- Zeitraster
- Diktat nach Name, Fall-ID oder Datum auswählen. Eine bekannte Diktat-ID ist optional möglich.
- Suche in geladenen Diktaten.
- Erheben
- Download gestartet: statistics.csv
- CSV ist nur für «Diktate: Anzahl und Dauer» ohne Benutzer-ID-Filter verfügbar. Wählen Sie diesen Bericht und lassen Sie beide Benutzer-ID-Felder leer.
- Der Server hat keine gültige CSV-Datei geliefert.
- Ende der Transkription
- App-Nutzung
- Statistik erfassen
- Änderungen gelten für neue Einträge. Diktate und das Sicherheitsprotokoll bleiben unverändert.
- Diktiert von (Benutzer-ID)
- Schreibkraft (Benutzer-ID)
- Leer lassen für alle freigegebenen Personen. Über «Gruppieren nach» finden Sie ihre Benutzer-IDs.
- Gezählt wird, wie oft der Prüfstatus für die ausgewählten Diktate abgerufen wurde.
- Auf kleinen Bildschirmen seitlich scrollen, um weitere Spalten zu sehen.
- Standortweite Erfassung, unabhängig von der Diktatauswahl oben.

**Nachher**

- Diktatverlauf
- Wählen Sie ein Diktat aus der Liste oder geben Sie seine Nummer ein.
- Massgebendes Ereignis
- Ab
- Bis vor
- Einteilung
- Datei wird heruntergeladen.
- Wählen Sie «Diktate: Anzahl und Dauer» und lassen Sie die Personenfilter leer.
- Die Datei konnte nicht erstellt werden.
- Ende der Spracherkennung
- Abrufe des Prüfstatus
- Name, Fallnummer oder Datum
- Weitere Einstellungen
- Diktierende Person (Nummer)
- Schreibkraft (Nummer)
- Die Nummern finden Sie im Bericht, wenn Sie nach Personen gruppieren.
- Statistikerfassung einstellen
- Erfassen
- Änderungen gelten für neue Einträge.

### `history-ui.js`

Einträge stehen in einer Liste mit Trennlinien. Die Beschriftung bevorzugt die sichtbare Person und die ausgeführte Handlung.

**Vorher**

- Keine Ereignisse vorhanden.
- Akteur
- Automatische Transkription

**Nachher**

- Noch keine Einträge.
- Person
- Text automatisch erstellt

### `compose-offline.js`

«Zu den Aufnahmen» bleibt als Link im Kopf. Abmelden und Löschen lokaler Entwürfe stehen zusammen mit dem Warnhinweis unter «Weitere Einstellungen».

**Vorher**

- Verwaltetes Web, nur online
- Verwaltetes Web, Offline freigegeben
- Betrieb
- Lokale Entwürfe, Sperrzustand und Verbindung sichtbar behandeln. Es gelten nur freigegebene Profile.
- Entwürfe und Wiederanlauf
- Verbindung und Prüfung
- Offline. Serverpflichtige Aktionen sind nicht möglich.
- Letzter bestätigter Serverkontakt
- noch keiner in dieser Sitzung
- Offline-Speicherung ist nicht freigegeben. Es wird nichts lokal gespeichert und es gibt keine lokale Wiederherstellung. Bereits auf dem Server bestätigte Daten bleiben über die Arbeitsliste erreichbar.
- Kein lokaler Speicher bereitgestellt. Es wird nichts gespeichert.
- Keine lokalen Entwürfe gefunden. Das sagt nichts über Daten auf dem Server.
- Sequenz
- Lokale Entwürfe werden endgültig gelöscht. Auf dem Server gespeicherte Daten bleiben erhalten.
- Server nicht erreichbar oder Sitzung abgelaufen. Lokale Entwürfe bleiben erhalten. Später neu prüfen oder neu anmelden.
- Tastatur: Eingabetaste im Passphrase-Feld entsperrt.
- Brotkrumennavigation
- Speakr

**Nachher**

- Verwaltetes Gerät, nur online
- Verwaltetes Gerät, offline nutzbar
- Lokale Entwürfe
- Verbindung
- Ohne Verbindung können Sie Entwürfe nicht wiederherstellen.
- Zuletzt verbunden
- Noch nicht verbunden
- Für dieses Gerät sind lokale Entwürfe gesperrt. Gespeicherte Diktate finden Sie in der Arbeitsliste.
- Dieser Browser kann keine lokalen Entwürfe speichern.
- Keine lokalen Entwürfe gefunden.
- Fassung
- Beim Abmelden werden lokale Entwürfe endgültig gelöscht. Gespeicherte Diktate bleiben erhalten.
- Lokale Entwürfe bleiben erhalten. Prüfen Sie die Verbindung oder melden Sie sich erneut an.
- Zu den Aufnahmen
- Weitere Einstellungen

## Angepasste Texterwartungen

Die folgenden Stellen enthalten die neuen Textwerte oder prüfen, dass gestrichene Zusatztexte fehlen. Testdaten, Rollen, Berechtigungen und API-Erwartungen gelten weiter.

### `tests/clinic/browser/par_history_shortcut_visual.py`

```diff
+ expect(history.get_by_text('Noch keine Einträge.', exact=True)).to_be_visible()
```

### `tests/clinic/browser/test_archive_release_flow.py`

```diff
+ expect(review.get_by_text("Fassungen und bisherige Entscheidungen", exact=True)).to_be_visible()
```

### `tests/clinic/browser/test_import_source_routing.py`

```diff
+ labels = {"philips_eol": "Bestätigt", "file_stability": "Nicht bestätigt", "unknown": "Unbekannt"}
```

### `tests/clinic/browser/test_v8_browser_pages.py`

```diff
+ expect(panel.get_by_test_id("firmware-blocked")).to_have_text("Die Gerätesoftware kann hier nicht aktualisiert werden.")
+ expect(comparison.get_by_role("row", name="Recorder 1 LFH9600 Gemeldet: 1.10.0 Vorgesehen: 1.10 Aktuell")).to_be_visible()
+ expect(comparison.get_by_role("row", name="Recorder 2 LFH9620 Gemeldet: 2.0 Vorgesehen: 2.1 Älter")).to_be_visible()
+ expect(comparison.get_by_role("row", name="Recorder 3 LFH9600 Gemeldet: Keine Angabe Vorgesehen: 1.10 Unbekannt")).to_be_visible()
+ expect(view.get_by_text("Ihr Gerät sendet Aufnahmen an Speakr.", exact=False)).to_have_count(0)
+ expect(view.get_by_label("Profil beim Diktieren", exact=True)).to_have_value("p")
+ expect(current.get_by_text("Die Spracherkennung läuft ohne Grafikbeschleunigung.", exact=True)).to_be_visible()
+ expect(evidence.get_by_role("cell", name="Text nach der Aufnahme", exact=True)).to_be_visible()
+ for label in ("Ausgabeformat", "Modellhash", "Checkpoint", "Cloudumleitung", "Eingabehinweise"):
+ expect(details.get_by_text("Eingabehinweise", exact=True)).to_be_visible()
```

### `tests/clinic/browser/v8_page_navigation.py`

```diff
+ expect(history).to_contain_text("Text automatisch erstellt")
```

### `tests/clinic/test_wp_v8_130_visual.py`

```diff
+ page.get_by_text('Fassungen und bisherige Entscheidungen', exact=True).wait_for()
```

### `tests/clinic/test_wp_v8_150b_visual.py`

```diff
+ expect(page.get_by_text('Die Spracherkennung läuft ohne Grafikbeschleunigung.', exact=True)).to_be_visible()
```

### `tests/clinic/test_wp_v8_assign_ui_browser.py`

```diff
+ expect(history.get_by_text('Noch keine Einträge.', exact=True)).to_be_visible()
```

### `tests/clinic/ui/arbeitsseiten-v8.test.js`

```diff
+ if (name === 'review') expect(template).not.toContain('class="subline"');
+ else expect(template).toContain('class="subline"');
```

### `tests/clinic/ui/asr-profiles-ui.test.js`

```diff
+ ['runtime', 'gpu', false, 'Mit Grafikbeschleunigung', false],
+ ['runtime', 'cpu', false, 'Ohne Grafikbeschleunigung', false],
+ ['runtime', 'cpu', true, 'Ohne Grafikbeschleunigung', true],
+ ['synthetic', null, false, 'Testbetrieb', false],
+ expect(controller.view().engine.label).toBe('Ohne Grafikbeschleunigung');
+ expect(v.sources.map((s) => s.label)).toEqual(['Headset', 'Aufnahmegerät']);
+ expect(v.engine).toMatchObject({ configured: 'gpu', actual: 'cpu', label: 'Ohne Grafikbeschleunigung', fallback: true });
+ expect(v.engine.fallbackLabel).toBe('Die Spracherkennung läuft ohne Grafikbeschleunigung.');
+ expect(c.view().notice).toBe('Das gewählte Profil ist nicht mehr verfügbar.');
```

### `tests/clinic/ui/compose-activity.test.js`

```diff
+ expect(ctrl.state).toMatchObject({ exportBusy: false, exportError: '', exportStatus: 'Datei wird heruntergeladen.' });
+ ['400 with report', { outcome: 'validation', status: 400 }, 'Wählen Sie «Diktate: Anzahl und Dauer» und lassen Sie die Personenfilter leer.', 'turnaround'],
+ ['HTML', ok(new Blob(['<html></html>'], { type: 'text/html' })), 'Die Datei konnte nicht erstellt werden.'],
+ expect(ctrl.state.historyMessage).toBe('Wählen Sie ein Diktat aus der Liste oder geben Sie seine Nummer ein.');
```

### `tests/clinic/ui/compose-asr-profiles.test.js`

```diff
+ expect(v.runs.map((r) => r.stateLabel)).toEqual(['Wartet', 'Abgeschlossen']);
+ expect(v.deniedMessage).toBe('Die Optimierung ist der Verwaltung vorbehalten.');
+ expect(c.view().notice).toBe('Optimierung eingeplant.');
+ expect(c.view().notice).toBe('Für dieses Material ist bereits eine Optimierung eingeplant.');
```

### `tests/clinic/ui/compose-import.test.js`

```diff
+ ['Philips EOL', { completion_source: 'philips_eol' }, 'Bestätigt', true],
+ ['file stability', { completion_source: 'file_stability' }, 'Nicht bestätigt', false],
+ ['explicit unknown', { completion_source: 'unknown' }, 'Unbekannt', false],
+ ['absent field', {}, 'Unbekannt', false],
+ ['null field', { completion_source: null }, 'Unbekannt', false],
+ ['unexpected value', { completion_source: 'PHILIPS_EOL' }, 'Unbekannt', false],
+ expect(c.text.inventoryEmpty).toBe('Es wurden keine Gerätedateien gemeldet.');
+ expect(c.text.firmwareBlocked).toBe('Die Gerätesoftware kann hier nicht aktualisiert werden.');
```

### `tests/clinic/ui/compose-jobs.test.js`

```diff
+ ['engine_unavailable', 'Spracherkennung nicht verfügbar'],
```

### `tests/clinic/ui/compose-ops-v8.test.js`

```diff
+ if (name === 'output') expect(template).toContain('class="subline"');
+ else expect(template).not.toContain('class="subline"');
+ expect(JobsView.template).not.toContain('class="eyebrow"');
```

### `tests/clinic/ui/compose-settings.test.js`

```diff
+ { key: 'use_speech_recognition', origin: 'workstation', label: 'Persönlich', locked: false },
+ 'Persönlich', 'Zentral festgelegt', 'Zentral begrenzt',
+ expect(originLabel('workstation')).toBe('Persönlich');
```

### `tests/clinic/ui/history-labels.test.js`

```diff
+ expect(rows[0]).toContain('Text automatisch erstellt Version 1');
+ expect(rows[1]).toContain('Person Mara Muster');
+ expect(rows[2]).toBe('Archiviert Person Alex Muster');
```

### `tests/clinic/ui/par-training-capability.test.js`

```diff
+ expect(TEXT.wordListHint).toContain('Wortlisten');
+ expect(TEXT.subline).toBeUndefined();
```

### `tests/clinic/ui/preferences-panel.test.js`

```diff
+ expect(v.title).toBe('Persönliche Vorgaben');
+ expect(b.currentStatus.value).toBe('Gesperrter Wert: Aus');
+ expect(b.currentStatus.value).toBe('Persönliche Einstellungen gelten.');
+ expect(b.currentStatus.value).toBe('Standardwert: Normal');
+ expect(b.currentStatus.value).toBe('Gesperrter Wert: Dringend');
+ expect(b.currentStatus.value).toBe('Änderbare Vorgabe: Ein');
+ expect(b.currentStatus.value).toBe('Standardwert: Aus');
+ expect(b.currentStatus.value).toBe('Gesperrter Wert: Aus');
```

### `tests/clinic/ui/v8-profile-offline-login.test.js`

```diff
+ expect(tpl).not.toContain('class="subline"');
```

### `tests/clinic/ui/v8-verwaltung-content.test.js`

```diff
+ const head = ['class="pagehead"', 'class="head-actions"'];
+ if (template === ASR_PROFILES_TEMPLATE) expect(template).not.toContain('class="subline"');
+ else expect(template).toContain('class="subline"');
```

## Ausgeführte Checks

### JavaScript-Syntax

Jeder Befehl lief einzeln mit Exit-Code 0. Die Ausgabe war jeweils leer.

```sh
rtk node --check static/js/clinic/compose-review.js
rtk node --check static/js/clinic/preferences-ui.js
rtk node --check static/js/clinic/compose-asr-profiles.js
rtk node --check static/js/clinic/asr-profiles-ui.js
rtk node --check static/js/clinic/compose-import.js
rtk node --check static/js/clinic/compose-jobs.js
rtk node --check static/js/clinic/compose-activity.js
rtk node --check static/js/clinic/history-ui.js
rtk node --check static/js/clinic/compose-offline.js
```

### JavaScript-Tests

`rtk npm test` lief zweimal auf dem korrigierten Stand. Beide Läufe endeten mit Exit-Code 1 und denselben vier Fehlern. Die unveränderte Ausgangsbasis lieferte dieselben vier Fehlschläge. Alle Tests mit angepassten JavaScript-Texterwartungen bestanden.

Die erste Ausführung traf zudem auf veraltete Texterwartungen und eine fehlende lokale Vue-Testdatei. Für die Wiederholung kam die vorhandene, ignorierte `static/vendor/js/vue.global.js` aus der Hauptkopie zum Einsatz. Die SHA-256-Prüfsumme stimmt mit `scripts/download_offline_deps.py` überein. Die unveränderte Ausgangsbasis wurde mit demselben Asset und derselben installierten Test-Toolchain geprüft.

Vollständige, unveränderte Ausgaben liegen in den lokalen Protokollen [finaler Testlauf](/tmp/ploudrli-ad-s3-npm-final.log), [Ausgangsbasis](/tmp/ploudrli-ad-s3-npm-baseline.log) und [erster Wiederholungslauf](/tmp/ploudrli-ad-s3-npm-initial.log). Die folgenden Zeilen sind wörtliche Auszüge.

**Finaler Testlauf**

```text
 Test Files  4 failed | 209 passed (213)
      Tests  4 failed | 3074 passed (3078)
   Start at  10:14:54
   Duration  22.30s (transform 90.09s, setup 0ms, collect 373.28s, tests 25.99s, environment 136ms, prepare 98.81s)
 FAIL  tests/clinic/ui/p04-submit-draft.test.js > P04 draft submission > stops locally, saves a draft, then submits the confirmed dictation once
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
```

**Unveränderte Ausgangsbasis**

```text
 Test Files  4 failed | 209 passed (213)
      Tests  4 failed | 3074 passed (3078)
   Start at  10:13:33
   Duration  34.92s (transform 151.02s, setup 0ms, collect 591.05s, tests 32.87s, environment 104ms, prepare 118.57s)
 FAIL  tests/clinic/ui/p04-submit-draft.test.js > P04 draft submission > stops locally, saves a draft, then submits the confirmed dictation once
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
```

Der Auftrag beschränkt die Ausführung auf Syntaxchecks und den npm-Testlauf. Browser- und Dark-Mode-Abnahme, pytest, Python-Abhängigkeiten, CSS-Build, Paketvalidator, Persona-Panel und OCR wurden nicht ausgeführt.

WP-REPORT: BLOCKED — Vier reproduzierte Fehler der Ausgangsbasis halten `npm test` rot.
