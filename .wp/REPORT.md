# WAVE-SA

Worktree `/nvmetank1/projects/speakr/.claude/worktrees/wave-sa` · Branch `clinic/wave-sa`
Basis `8bf70d487d046d067a2ecce973395b028c8109ba` (`fork/dev` mit SA-53 und P-075)

## Paketstatus

| Paket | Landed | Dropped | Blockiert |
|---|---|---|---|
| SA-26 | `bf1bf2e74` Queue und Aufbewahrung, `ff97abd2f` KIS-Ausführung, `593c054ac` Löschanfrage mit Erhalt der Aufnahme, `e5f7ced90` Archivgruppen und berechtigungsgeprüftes Wiederöffnen. Der ASR-Worker prüft die Identität der Aufnahme nach der Antwort des Connectors und vor dem Sperren der Projektion. | `42ab5ed59`: P-056 ist seit `81ba2d435` mit erzwungener neuer Arbeitsrevision auf der Basis vorhanden. | — |
| J-44054c | SA-16/SA-53 sind auf der Basis vorhanden. `clinic-spec/PROGRESS.md` und die betroffenen Konfigurationsdateien sind im Build-Manifest mit den Prüfsummen dieses Worktrees erfasst. | `4c63cfafd`: Prüfsumme galt für einen älteren Fortschrittsstand. Der Verifier prüft das aktuelle Manifest. | — |
| SA-43 | `7d820322d` Ressourcen-Routen, `a3e940e9e` Einrichtung und Reports, `f67d4b421` weisser Verwaltungsheader samt Test, `392c904b2` Deutsch als Standard und append-only Audit, `bbd75e325` standalone Verwaltung. `fbdf9385d` und `f07677ce4` über SA-20. | `7cf869362`: Auswahl und Breite des alten Aufnahmefilters widersprechen LS-152 und der Recorder-only-Regel. Aus `f67d4b421` entfiel der alte mobile Aufnahmen-Menüeintrag. Die strengeren Ressourcen-/Audit-Assertions der Basis bleiben erhalten. | — |
| SA-56 | `2c68c58a9` Inquire, Chat und semantischen Index entfernt, `669ebca44` Testbeschreibungen, `7ca128bfa` ausgediente Theme-Slots und Recorder-Komponenten, `4af459647` obsolete Organisationsrouten und Klinik-Policies. Die Stichwortsuche und historische Audit-Einträge bleiben lesbar. Die Routenliste stammt aus der gestarteten Flask-App. SA-21 und SA-20 über die gemeinsamen Commits. | `063eac018`: Quittung wird auf der Basis vor dem Wechsel zum Login bereits gelesen. `7cf869362`: alter Narrow-Filter, siehe SA-43. Aus SA-45/46 entfielen ältere Recorder-Verträge und Theme-Kürzungen, da die Basis den aktuellen SB-Ablauf und sechs Themes vorgibt. | — |
| SA-10 | Fehlender Teil von `ea7fa4fb0`: Beim Kontowechsel auch Aufnahmetyp, Retry-Status und Upload-Auswahl zurücksetzen. Die Abschaltung des Webhook-Plugins ist mit `3fdf149be` bereits vorhanden. | `e3c5e198c`: veralteter Hash und ältere Recorder-/Empfänger-Locators. `93d2cae92`: Quittung vor Login-Navigation bereits auf der Basis. `ea7fa4fb0`: aktueller Speicherschutz und strengere Empfänger-Tests gehen vor. | — |
| SA-20 | `f07677ce4`, `fbdf9385d` und der relevante Teil von `a21295738`: Account-Shell ohne Modusflag und mit dem weissen Header. Die Basis enthält die aktuelle responsive Aufnahme-Navigation. | `063eac018`: Quittungslogik bereits vorhanden. `7cf869362` und überholte Narrow-Selektoren aus `a21295738`: siehe SA-43. | — |

Die Integrationsauflösung verwendet die SB-01–04-Aufnahmewerte und -Events, den weissen HD-01-Header, die Recorder-only-Geräteregel und die Ploudrli-Ansicht der Basis. Historische Daten bleiben lesbar. Die Archiv- und Löschanfrage-Änderungen verwenden die vorhandene Workflow-Disposition.

## Quellcommits gegenüber der Basis

Je Paket wurde vor der Übernahme `rtk git log --no-merges --cherry-pick --right-only --format='%h %s' HEAD...fork/<branch>` ausgeführt. Zu diesem Zeitpunkt war `HEAD` die obige Basis.

### SA-26 · `fork/clinic/par-sa-26-clinic-queue-and-retention`

```text
bf1bf2e74 clinic(SA-26): make queue and retention policies unconditional
ff97abd2f clinic(SA-06): retire KIS delivery execution
593c054ac clinic(P-125): implement non-destructive deletion-request disposition
e5f7ced90 clinic(P-110): group archived dictations and allow guarded reopen
42ab5ed59 clinic(P-056): append a working revision on reopen
```

### J-44054c · `fork/clinic/par-j-44054c-train-fx-911d8b-sa-16-sa-53`

```text
4c63cfafd clinic(J-44054c): refresh the PROGRESS.md checksum after the dev merge
```

### SA-43 · `fork/clinic/par-sa-43-clinic-route-resources`

```text
7d820322d clinic(SA-43): remove clinic mode checks from resource routes
f67d4b421 clinic(SA-30): apply shared header to standalone administration
a3e940e9e clinic(SA-30): make identity and reporting helpers unconditional
392c904b2 clinic(SA-27): apply German text and append-only audit defaults
bbd75e325 clinic(SA-21): make clinic administration unconditional
7cf869362 clinic(SA-20): preserve narrow desktop filter regression coverage
fbdf9385d clinic(SA-20): clear whitespace in the account script
f07677ce4 clinic(SA-20): make the clinic account layout unconditional
```

### SA-56 · `fork/clinic/par-sa-56-remove-inquire-assistant`

```text
669ebca44 clinic(SA-56): update test descriptions for retained behavior
2c68c58a9 clinic(SA-56): retire recording assistant and semantic index
7ca128bfa clinic(SA-46): retire unused theme slots and recorder leaves
4af459647 clinic(SA-45): retire unused organizer verbs and enforce clinic pol...
bbd75e325 clinic(SA-21): make clinic administration unconditional
063eac018 clinic(SA-20): capture the recording receipt before logout navigation
7cf869362 clinic(SA-20): preserve narrow desktop filter regression coverage
fbdf9385d clinic(SA-20): clear whitespace in the account script
f07677ce4 clinic(SA-20): make the clinic account layout unconditional
```

### SA-10 · `fork/clinic/par-sa-10-retire-webhook-plugin`

```text
ea7fa4fb0 clinic(SA-10): reconcile account switching and recipient browser fi...
e3c5e198c clinic(SA-10): reconcile recorder tests with current dev
93d2cae92 clinic(SA-10): capture the upload receipt before sign-in navigation
```

### SA-20 · `fork/clinic/par-sa-20-collapse-account-and-login`

```text
a21295738 clinic(SA-20): verify unconditional account and narrow menus
063eac018 clinic(SA-20): capture the recording receipt before logout navigation
7cf869362 clinic(SA-20): preserve narrow desktop filter regression coverage
fbdf9385d clinic(SA-20): clear whitespace in the account script
f07677ce4 clinic(SA-20): make the clinic account layout unconditional
```

Alle sechs Paketstände sind integriert oder bereits auf der Basis erfüllt. Prüfstand `e4f13d594092c8e94adb9c718e890f64b5acfcce`. Der finale Python-Lauf umfasst 152 geänderte oder konfliktbetroffene Dateien. Im Vorlauf hatte der Retry-Test einen fremden Job gegriffen. Die isolierte Fixture behält das atomare Claiming und die Retry-/Fehler-Assertions bei.

## Integrationscommits

```text
e4f13d594092c8e94adb9c718e890f64b5acfcce clinic(SA-26): isolate the empty-sum...
503f0ea5107924b825b650b36886b93beb720949 clinic(SA-21): match the selected po...
8abc56b77c9ce4c9adb5723aa4dffed73ea8a603 clinic(SA-30): keep system audit and...
a38a4c67def482f4924ee0ba54dfdc1800b781b9 clinic(SA-21): verify removal in the...
6ca01e7f221b5c7dea4d92abde648e463451a024 clinic(SA-21): render the retained t...
82efb8809823a0884ea2e86a75cfbb5323716764 clinic(SA-26): watch queue ownership...
7f6bb19d7e1ed5360232f238829fb116907c82b9 clinic(SA-26): verify standalone ele...
2557c7da03380dd1362a14fdf9c501f0d5221dcf clinic(P-125): open deletion control...
4361e8c28484e192c7d0c6abe5e1bfb383fcc4d2 clinic(P-110): use view rights for a...
087dbcf18313a361c03b90edd93f21563924c139 clinic(SA-30): mount the standalone ...
7236f6937e7a7afdd1630438c538de14830efb77 clinic(SA-10): retain recipient look...
98a554764cc969d85df92655fae15e3b70804620 clinic(SA-56): cover the retained ch...
de62f857264b22ffc30dbfc858f18c5304b2d647 clinic(SA-26): exercise stale cancel...
4fc36dd5ea9d5bfa037abc5aa64dc016aed1b20e clinic(P-110): preserve paging and m...
585f063eeb9cac60cfe5d1c6f6bba1faf2795e33 clinic(SA-56): verify session API an...
8cfa2be287ce58e9383d84a7dde0020f2c828ab8 clinic(SA-53): verify the retired sp...
234ed0783934488cb22dbc47274fd4dd61481d6f clinic(SA-20): verify account header...
349103f47ad9266328de04397859a8aa8915967f clinic(SA-30): verify the standalone...
568a41a51b6d68160d2a9f7ae57dff5ab94ae87b clinic(SA-27): verify the German def...
f018768459ed9900cfb9374eab7ef9539d686239 clinic(SA-26): preserve ASR cancella...
86cac5c2d41912eaf68054e2c1731f983a63470d clinic(P-110): keep the complete rec...
19a2afea3f2c8b9c4b665926213a317f8e11051a clinic(SA-56): refresh the runtime r...
f473a0d15c6e02b030a5bbc4c7592809e6f79311 clinic(P-110): verify archive action...
f6b89ba35af611a534c87faee26dd18e4c6dae2e clinic(SA-10): clear recorder state ...
e36fe65bd1d7567e4cf0761752f725286443ed22 clinic(SA-56): describe retained pro...
e317affaabe1aa044e265be89aa112f901ff5e61 clinic(SA-56): retire the recording ...
40de2c420472030916c471adc5b6ba47160d2b13 clinic(SA-46): retire unused theme s...
60d5727d076b4f757fc4616410222e81a36ebd46 clinic(SA-45): retire unused organiz...
43f6d08331c9c6106148592ed3807c600ac18c8a clinic(SA-43): remove mode checks fr...
62d61d18f2ccc37304233e7f51b22b0a99e40df8 clinic(SA-30): make identity, report...
ac68c7dd5da76d4bed6d268bd404a7f96168c1d2 clinic(SA-27): apply German text and...
8ca85221e3d497a3e5880b3fab746934d2586344 clinic(SA-21): integrate standalone ...
5264b6be04229d300a7bf2423761110db3ece3f6 clinic(SA-26): make queue and retent...
337ea15ca685f57b3f4af6b0179d7f53194351eb clinic(SA-06): retire KIS delivery e...
085b6c3a9ab1b2018603cb821f5b03072e5e4016 clinic(P-125): integrate non-destruc...
75f9c5e0a7ac231759ba278ed8c3c81941b0f15f clinic(P-110): integrate archive gro...
04e0beb76e3bc693aaa22e7f823d10b6759296a2 clinic(SA-20): verify the standalone...
c9303ef1dd98be1368d6e19119fcefda23e109dc clinic(SA-20): make the clinic accou...
```

## Gelöschte und umgeschriebene Upstream-Tests

Die Liste erfasst auch Anpassungen von Fixtures, damit die erhaltenen Assertions weiter über den tatsächlichen Klinikpfad laufen.

### `static/js/modules/assistant/chat.test.js`

Chat-Komponenten und Quellenansicht entfernt.

**Entfallen**

- `joins lines split across chunks and stops at the end of the stream`
- `passes a stream ending in [DONE]`
- `updates a step by id`
- `keeps one segment source per marker`
- `sends the history with the activity line and the numbering shown, without failed turns`
- `summarizes the active filters`
- `sends the keys the Ask chat route reads`

### `static/js/modules/assistant/citations.test.js`

Chat-Komponenten und Quellenansicht entfernt.

**Entfallen**

- `numbers segment markers and library links in the order they appear`
- `reuses a number for the same quote or the same recording`
- `continues the numbering of earlier answers`
- `leaves a marker without its source, and ordinary links, as text`
- `writes citations as [n] with the sources under the label`
- `sends back only what the server reads`

### `static/js/modules/utils/keyboard-shortcuts.test.js`

Tastatur-, Queue- oder Offline-Tests an die verbleibenden Klinikansichten und Funktionen angepasst.

**Angepasst**

- `leaves out a binding marked so, an empty group and a group not asked for`

### `static/js/modules/utils/queue-view.test.js`

Tastatur-, Queue- oder Offline-Tests an die verbleibenden Klinikansichten und Funktionen angepasst.

**Angepasst**

- `names each stage the server reports`

### `static/js/modules/utils/shortcut-help.test.js`

Tastatur-, Queue- oder Offline-Tests an die verbleibenden Klinikansichten und Funktionen angepasst.

**Angepasst**

- `is on unless the account turned shortcuts off`
- `offer only the pages the account can open`
- `open the page of a navigation key`
- `belong to a group of the help`

### `static/js/sw.test.js`

Tastatur-, Queue- oder Offline-Tests an die verbleibenden Klinikansichten und Funktionen angepasst.

**Angepasst**

- `leaves user data, sign-in and uploads to the browser`
- `sends a page to the network, with the offline page as the fallback`

### `tests/e2e/smoke_env.py`

Browser-Fixture an eigenständiges Ploudrli angepasst.

Fixtures, Imports oder Beschreibung angepasst.

### `tests/e2e/test_app_dialog_ui.py`

Entfernte Sprecherverwaltung auf dem Konto.

**Entfallen**

- `test_deleting_a_speaker_on_the_account_page_asks_in_the_apps_dialog`

**Ergänzt**

- `test_deleting_a_tag_on_the_account_page_asks_in_the_apps_dialog`

### `tests/e2e/test_audit_log_ui.py`

Audit bleibt. Selektoren folgen der Klinik-Verwaltung.

**Angepasst**

- `test_the_tab_lists_events_newest_first`
- `test_view_activity_opens_the_tab_for_one_user`

### `tests/e2e/test_browser_smoke.py`

Alte Verwaltungstabelle durch die Klinik-Verwaltung ersetzt. Chat und Inquire entfernt.

**Entfallen**

- `test_admin_users_table_shows_last_active`
- `test_admin_users_table_sorting`
- `test_inquire_page`
- `test_the_chat_panel_layout_is_shared_and_anchored`

**Ergänzt**

- `test_admin_account_editor_shows_last_active`
- `test_admin_account_sorting`

### `tests/e2e/test_group_permission_ui.py`

Selbstverwaltete Standardgruppen und ihre Oberfläche entfernt.

**Entfallen**

- `test_default_mode_hides_group_management_from_a_plain_user`
- `test_admin_sets_mode_selected_with_the_radio_buttons`
- `test_admin_grants_user_a_in_the_edit_user_dialog`
- `test_user_a_creates_a_group_and_a_duplicate_name_is_refused`
- `test_user_a_adds_user_b_by_exact_username_and_makes_b_a_group_admin`
- `test_group_admin_b_has_no_delete_button`
- `test_members_of_a_granted_group_can_create_groups`
- `test_mode_everyone_lets_a_user_without_a_grant_create`
- `test_user_a_deletes_their_own_group`

**Ergänzt**

- `test_administration_links_match_clinic_role`
- `test_team_page_matches_clinic_role`

### `tests/e2e/test_image_smoke.py`

Screenshot-Fixture für die erhaltenen Klinikseiten.

Fixtures, Imports oder Beschreibung angepasst.

### `tests/e2e/test_keyboard_shortcuts_ui.py`

Beibehaltene Tastaturfunktionen an Konto und Seiten der Klinik angepasst.

**Angepasst**

- `test_the_help_lists_the_keys_of_the_page_and_closes_with_escape`
- `test_no_key_fires_while_text_is_typed`
- `test_escape_closes_the_dialog_before_the_panel`
- `test_g_then_a_letter_opens_a_page_and_its_help`
- `test_the_account_setting_turns_every_key_off`

### `tests/e2e/test_service_worker_ui.py`

Abmeldung und Cache-Löschung über den Klinik-Header geprüft.

**Angepasst**

- `test_sign_out_empties_cache_storage`

### `tests/test_admin_and_bulk_tag_authz.py`

Gruppenverwaltung entfernt. Rollen- und Tag-Prüfungen bleiben.

**Entfallen**

- `test_group_admin_only_sees_own_group_members`

**Ergänzt**

- `test_group_admin_cannot_read_account_inventory`

### `tests/test_admin_hotwords_and_bugfixes.py`

Alter Chat und Inquire-Streaming entfernt.

**Entfallen**

- `test_chat_api_fix`
- `test_azure_empty_choices`

### `tests/test_admin_last_active.py`

Entfall der Standard-Gruppenadminsicht.

**Entfallen**

- `test_a_group_admin_is_not_given_the_time`

**Ergänzt**

- `test_a_group_admin_cannot_read_last_activity`

### `tests/test_admin_stats.py`

Assistenten-Embeddings entfernt. Statistik bleibt.

**Entfallen**

- `test_embeddings_are_local`

### `tests/test_admin_username_length.py`

Benutzeranlage und -änderung folgen der unterstützten Klinik-Admin-API.

**Entfallen**

- `test_twenty_characters_are_accepted`

**Angepasst**

- `test_create_refuses_a_long_username`
- `test_update_refuses_a_long_username`

**Ergänzt**

- `test_valid_username_length_is_accepted`

### `tests/test_admin_users_sort.py`

Gruppenadmin-Tabelle entfällt. Website-Admin bleibt.

**Entfallen**

- `test_a_group_admin_is_given_the_members_only_in_each_order`
- `test_the_pages_of_a_group_admin_follow_the_order`
- `test_last_active_is_not_a_key_for_a_group_admin`
- `test_a_search_of_a_group_admin_stays_in_the_scope`

**Ergänzt**

- `test_a_group_admin_cannot_read_account_inventory`

### `tests/test_ambrose_search.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_recording_prompt_names_the_recording`
- `test_recording_prompt_leaves_out_empty_lines`
- `test_recording_prompt_shows_only_what_the_viewer_sees`
- `test_list_filters_by_tag_any_case`
- `test_list_filters_by_folder_name_or_path`
- `test_folder_filter_includes_subfolders_and_full_paths`
- `test_search_transcripts_narrows_by_tag_and_folder`
- `test_metadata_has_visible_tags_and_folder`
- `test_other_users_tags_and_folders_never_appear`
- `test_names_line_is_capped_and_most_used_first`
- `test_prompt_carries_names_and_search_guidance`
- `test_agent_loop_sends_the_names_line`
- `test_find_similar_ranks_with_reasons`
- `test_find_similar_uses_embeddings_when_stored`
- `test_find_similar_with_nothing_else_in_scope`
- `test_search_text_phrase_and_all_words`
- `test_search_text_fields`
- `test_search_text_notes_only_own`
- `test_search_text_summary_and_notes_gating`
- `test_search_text_escapes_like_wildcards`
- `test_search_text_reads_transcripts_that_have_no_chunks`
- `test_step_labels_for_the_new_tools`

### `tests/test_api_v1_chat_inquire.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_with_sources_marks_segments_and_checks_quotes`
- `test_without_sources_nothing_changes`
- `test_inquire_refusals`
- `test_inquire_parses_agent_links_into_citations`

### `tests/test_api_v1_chat_settings.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_v1_chat_uses_admin_temperature_and_output_language`
- `test_users_me_reports_unset_auto_summarization_as_enabled`

### `tests/test_api_v1_scope_coverage.py`

Persönliche Scoped Tokens entfernt. Jede registrierte API-v1-Route wird anonym auf Sitzungsanforderung geprüft.

**Entfallen**

- `test_every_v1_route_declares_a_scope`
- `test_scopes_match_the_design_table`

**Ergänzt**

- `test_every_v1_route_requires_a_session`
- `test_v1_routes_match_the_supported_surface`

### `tests/test_api_v1_search.py`

Semantischen Suchmodus entfernt. Stichworte bleiben.

**Entfallen**

- `test_semantic_mode`

**Ergänzt**

- `test_retired_semantic_mode_falls_back_only_in_auto`

### `tests/test_api_v1_speaker_contacts.py`

Umbenennungen bleiben. Nachgelagerte Indexierung entfällt.

**Angepasst**

- `test_a_rename_through_the_web_api_reaches_the_recordings`

### `tests/test_api_v1_users_me.py`

OpenAPI und Profil bleiben. OpenAPI verlangt eine Sitzung und wird angemeldet geprüft.

**Angepasst**

- `test_openapi_documents_users_me`

**Ergänzt**

- `test_users_me_reports_unset_auto_summarization_as_enabled`

### `tests/test_asr_async_jobs.py`

ASR-Fixtures auf den eigenständigen Jobpfad abgestimmt.

Fixtures, Imports oder Beschreibung angepasst.

### `tests/test_assistant_events.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_a_marker_split_across_chunks_arrives_whole_after_its_source`
- `test_numbering_and_quote_checks_follow_parse_sources`
- `test_text_without_segment_markers_passes_unchanged`
- `test_without_segments_the_stream_is_untouched`
- `test_held_text_is_flushed_before_an_error`
- `test_retrieval_stages_become_translated_steps`
- `test_agent_events_pass_through_unchanged`
- `test_tools_follow_the_surface`
- `test_the_toolbox_and_prompt_offer_only_the_surface_tools`
- `test_step_labels_name_the_recording_not_its_id`
- `test_step_results_and_the_steps_line_are_translated`
- `test_the_web_panel_sends_the_builders_prompt`
- `test_the_web_panel_streams_sources_before_their_markers`
- `test_timestamp_citations_still_reach_the_panel`
- `test_a_plain_text_transcript_has_no_markers`

### `tests/test_assistant_identity.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_the_assistant_is_software_inside_speakr_with_the_chosen_name`
- `test_missing_or_placeholder_profile_fields_are_left_out`
- `test_only_the_fields_present_are_listed`

### `tests/test_assistant_name.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_names_are_trimmed_and_the_default_is_not_stored`
- `test_names_outside_the_rule_are_refused`
- `test_the_name_shown_falls_back_to_the_default`
- `test_preferences_api_saves_and_clears_the_name`
- `test_other_preferences_leave_the_name_alone`
- `test_preferences_api_refuses_a_bad_name`
- `test_account_preferences_form_saves_the_name`
- `test_pages_carry_the_default_name`
- `test_pages_carry_the_saved_name`
- `test_the_ask_page_is_titled_with_the_name`
- `test_recording_chat_shows_the_assistant`
- `test_chat_button_keeps_the_chat_icon`
- `test_ask_page_shows_the_assistant`
- `test_no_object_literal_inside_delimiters`
- `test_recording_panel_has_no_filters`
- `test_header_button_uses_the_name`
- `test_assistant_strings_carry_the_name`

### `tests/test_assistant_tools.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_the_open_recording_offers_the_library_tools_and_keeps_its_prompt`
- `test_with_the_agent_off_the_panel_has_no_tools`
- `test_the_ask_page_offers_every_tool`
- `test_a_tool_outside_access_gets_nothing`
- `test_a_tool_reads_any_recording_the_user_can_access`
- `test_filter_fields_sent_to_the_panel_are_ignored`
- `test_the_ask_page_refuses_a_bad_filter_date`
- `test_a_rejected_tool_call_is_retried_once_without_tools`
- `test_any_agent_failure_before_an_answer_falls_back_once`
- `test_a_long_transcript_is_paged_with_markers`
- `test_without_the_agent_a_long_transcript_is_still_truncated`
- `test_the_displayed_numbering_reaches_the_model_as_a_note`
- `test_the_ask_page_note_keeps_its_wording`
- `test_an_ask_download_keeps_the_numbers_the_page_showed`

### `tests/test_audit_log_admin.py`

Klinik-Kontrollwege statt Gruppen-, Inquire-, Kennwort- und Kontolöschrouten.

**Entfallen**

- `test_an_admin_who_sets_the_own_password_is_marked`
- `test_inquire_processing_answers_ids_without_titles_and_is_recorded`
- `test_the_older_inquire_route_is_recorded_with_counts`
- `test_group_lifecycle_never_records_the_group_name`

**Angepasst**

- `test_user_lifecycle`
- `test_a_non_admin_changes_nothing_and_records_nothing`

**Ergänzt**

- `test_direct_self_password_set_is_refused_without_audit_or_mutation`
- `test_retired_admin_routes_disclose_no_content_or_audit_success`
- `test_account_note_changes_record_fields_but_not_values`

### `tests/test_audit_log_core.py`

Audit-Zeilen sind append-only. Der destruktive Aufräumpfad entfällt.

**Entfallen**

- `test_pruning_respects_the_cutoff_and_records_the_run`
- `test_no_other_code_updates_or_deletes_the_table`

**Angepasst**

- `test_retention_zero_keeps_everything`

**Ergänzt**

- `test_pruning_reports_the_cutoff_without_removing_rows`
- `test_no_app_code_updates_or_deletes_the_table`

### `tests/test_audit_log_coverage.py`

Aktive Audit-Emitter, historische Namen und Datenschutz bleiben geprüft. Die Gruppen-CRUD-Route ist entfernt.

**Entfallen**

- `test_every_event_of_the_registry_is_recorded_somewhere`

**Angepasst**

- `test_no_view_under_admin_reads_a_title_a_file_name_or_content`
- `test_no_marker_reaches_a_row_or_a_fallback_line`

**Ergänzt**

- `test_every_current_event_of_the_registry_is_recorded_somewhere`

### `tests/test_audit_log_recordings.py`

Administratives Löschen des Kontos entfällt.

**Entfallen**

- `test_rows_survive_the_deletion_of_the_account`

**Ergänzt**

- `test_account_deletion_refusal_preserves_content_and_audit_rows`

### `tests/test_chat_timestamp_settings.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_account_page_has_no_chat_timestamp_controls`
- `test_saving_prompt_options_keeps_the_stored_chat_setting`

### `tests/test_chunks_without_embeddings.py`

Der geprüfte Embedding-/Indexpfad wurde durch SA-56 entfernt.

**Entfallen**

- `test_chunks_are_stored_without_embeddings_when_no_backend_exists`
- `test_keyword_search_finds_the_chunks_without_embeddings`
- `test_the_index_job_completes_without_retries_when_no_backend_exists`
- `test_a_backend_returning_too_few_vectors_still_fails_and_keeps_old_chunks`

### `tests/test_citations.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_shared_parse_sources_matches_streaming_numbering`
- `test_stream_and_batch_agree_on_the_whole_reply`
- `test_respaced_and_recased_quotes_share_a_number`
- `test_a_missing_segment_keeps_its_number_without_segment_fields`
- `test_without_segments_every_citation_is_unverified`
- `test_norm_collapses_whitespace_and_case`
- `test_both_paths_use_the_shared_module`

### `tests/test_cov_admin.py`

Klinikrollen und Admin-Shell gelten direkt. Gruppen-CRUD, Inquire, Kontolöschung und alte Modellmutationen entfallen.

**Entfallen**

- `test_admin_html_page_non_admin_redirects`
- `test_create_user_persists`
- `test_create_user_duplicate_username_400`
- `test_update_user_duplicate_email_400`
- `test_toggle_admin_not_found_404`
- `test_delete_user_self_blocked`
- `test_delete_user_not_found_404`
- `test_delete_user_removes_from_db`
- `test_migrate_recordings_dispatch`
- `test_inquire_process_recordings_dispatch`
- `test_inquire_status_ok`
- `test_discover_models_no_connector`
- `test_visible_models_save_roundtrip`
- `test_visible_models_save_bad_options_400`
- `test_delete_user_calls_storage_delete_with_missing_ok_true`
- `test_update_user_storage_used_excludes_deleted_audio`
- `test_delete_user_no_chunks_skips_chunk_log`
- `test_delete_user_with_chunks_logs_chunk_count`
- `test_team_admin_redirected_from_admin_to_group_management`
- `test_group_management_requires_team_admin`
- `test_group_management_team_admin_gets_page`

**Angepasst**

- `test_non_admin_forbidden`
- `test_create_user_missing_field_400`
- `test_update_user_budget_and_clear`
- `test_update_user_not_found_404`
- `test_toggle_admin_flips_flag`
- `test_toggle_admin_self_blocked`
- `test_update_user_promote_to_admin`
- `test_update_user_cannot_demote_last_admin`
- `test_update_user_can_demote_when_other_admin_exists`
- `test_toggle_admin_demote_other_admin_ok`
- `test_global_admin_who_is_also_team_admin_sees_dashboard`

**Ergänzt**

- `test_admin_html_page_non_admin_is_refused`
- `test_create_user_persists_pending_account`
- `test_create_user_duplicate_username_409`
- `test_update_user_duplicate_email_409`
- `test_toggle_admin_unknown_target_is_rejected`
- `test_delete_user_is_refused`
- `test_discover_models_is_refused`
- `test_visible_models_catalog_is_read_only`
- `test_update_user_preserves_storage_used`
- `test_delete_user_preserves_storage_and_chunks`
- `test_stock_team_admin_cannot_enter_admin_or_group_management`
- `test_group_management_refuses_plain_user`
- `test_group_management_clinic_pool_lead_gets_page`

### `tests/test_cov_embeddings.py`

Der geprüfte Embedding-/Indexpfad wurde durch SA-56 entfernt.

**Entfallen**

- `test_chunk_empty_returns_empty`
- `test_chunk_short_returns_single`
- `test_chunk_exactly_at_limit_returns_single`
- `test_chunk_long_text_splits_multiple`
- `test_chunk_respects_sentence_boundary`
- `test_chunk_sentence_boundary_requires_following_space`
- `test_chunk_no_overlap_infinite_loop_guard`
- `test_serialize_roundtrip_when_available`
- `test_serialize_none_returns_none`
- `test_serialize_gated_off_when_unavailable`
- `test_transient_errors_detected`
- `test_non_transient_errors_detected`
- `test_get_api_client_none_in_local_mode`
- `test_get_embedding_model_none_without_local_lib`
- `test_get_embedding_model_none_in_api_mode_even_with_local_lib`
- `test_get_api_client_initialises_and_caches`
- `test_get_api_client_handles_init_failure`
- `test_api_embed_empty_texts_returns_empty`
- `test_api_embed_empty_texts_does_not_call_client`
- `test_api_embed_no_client_returns_empty`
- `test_api_embed_success`
- `test_api_embed_forwards_dimensions`
- `test_api_embed_sends_float_encoding_format`
- `test_api_embed_drops_dimensions_on_provider_rejection`
- `test_api_embed_dimensions_kept_when_supported`
- `test_api_embed_retries_then_succeeds`
- `test_api_embed_non_transient_fails_fast`
- `test_api_embed_exhausts_retries_returns_empty`
- `test_api_embed_records_token_usage`
- `test_api_embed_usage_tracking_failure_is_swallowed`
- `test_generate_embeddings_empty_input`
- `test_generate_embeddings_local_unavailable`
- `test_generate_embeddings_local_model_path`
- `test_generate_embeddings_local_model_none`
- `test_generate_embeddings_local_encode_raises`
- `test_process_missing_recording`
- `test_process_recording_no_transcription`
- `test_process_empty_string_transcription_noop`
- `test_process_whitespace_only_chunks_to_empty`
- `test_process_happy_path_creates_chunks`
- `test_process_multi_chunk`
- `test_process_idempotent_replaces_old_chunks`
- `test_process_embedding_failure_rolls_back`
- `test_process_partial_embedding_count_rolls_back`
- `test_process_embeds_before_deleting_old_chunks`
- `test_process_exception_path_returns_false`
- `test_accessible_ids_own_recordings`
- `test_accessible_ids_none_for_unknown_user`
- `test_basic_search_no_accessible_recordings`
- `test_basic_search_ranks_by_match_count`
- `test_basic_search_all_stop_words_fallback`
- `test_basic_search_only_single_char_query_returns_empty`
- `test_basic_search_recording_id_filter`
- `test_basic_search_speaker_filter`
- `test_basic_search_percent_and_underscore_are_literal`
- `test_basic_search_date_filter`
- `test_basic_search_tag_filter`
- `test_basic_search_exception_returns_empty`
- `test_semantic_falls_back_when_embeddings_unavailable`
- `test_semantic_api_mode_ranks_by_similarity`
- `test_semantic_api_embed_failure_falls_back`
- `test_semantic_no_accessible_recordings_returns_empty`
- `test_semantic_skips_dim_mismatch_chunks`
- `test_semantic_no_chunks_with_embeddings_returns_empty`
- `test_semantic_top_k_partition_path`
- `test_semantic_api_mode_recording_id_filter`
- `test_semantic_api_mode_tag_filter`
- `test_semantic_api_mode_speaker_filter`
- `test_semantic_api_mode_date_filter`
- `test_semantic_exception_returns_empty`
- `test_semantic_combined_filters_no_duplicate_join`
- `test_basic_combined_filters_no_duplicate_join`

### `tests/test_cov_inquire.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_inquire_page_requires_login`
- `test_search_requires_login`
- `test_chat_requires_login`
- `test_sessions_get_requires_login`
- `test_available_filters_requires_login`
- `test_inquire_page_enabled_renders`
- `test_inquire_page_disabled_redirects`
- `test_sessions_get_disabled_403`
- `test_sessions_post_disabled_403`
- `test_search_disabled_403`
- `test_chat_disabled_403`
- `test_available_filters_disabled_403`
- `test_create_session_no_data_400`
- `test_create_session_success`
- `test_get_sessions_owner_scoped`
- `test_create_session_bad_date_500`
- `test_search_no_data_400`
- `test_search_no_query_400`
- `test_search_returns_ranked_results`
- `test_search_empty_results`
- `test_search_passes_filters`
- `test_search_with_meeting_date_in_result`
- `test_search_bad_date_500`
- `test_search_internal_error_500`
- `test_chat_no_data_400`
- `test_chat_no_message_400`
- `test_chat_client_unavailable_503`
- `test_chat_direct_path`
- `test_chat_rag_path_with_results`
- `test_chat_rag_no_results`
- `test_chat_router_failure_falls_back_to_rag`
- `test_chat_enrichment_failure_uses_original_query`
- `test_chat_thinking_tags_split_out`
- `test_chat_full_transcript_request`
- `test_chat_full_transcript_request_wrong_owner`
- `test_chat_generation_error_emits_error_event`
- `test_chat_token_budget_exceeded`
- `test_chat_rag_dedups_repeated_chunks`
- `test_chat_rag_sorts_by_similarity_desc`
- `test_chat_rag_speaker_postfilter`
- `test_chat_rag_uses_enriched_terms`
- `test_chat_direct_path_passes_stream_true`
- `test_chat_empty_router_falls_back_to_rag`
- `test_available_filters_returns_owner_data`
- `test_available_filters_error_500`
- `test_chat_rag_present_speaker_not_auto_filtered`

### `tests/test_cov_job_queue.py`

Klinik-Jobtypen und terminale Zustände. Historische Indexjobs erhalten keinen Runner.

**Angepasst**

- `test_failed_summary_job_can_be_retried`
- `test_transient_summary_error_requeues_job`
- `test_jobs_for_queue_lists_the_job_types_of_a_queue`
- `test_jobs_for_queue_returns_a_copy`
- `test_the_queue_method_delegates`
- `test_job_runners_covers_every_queued_job_type`
- `test_an_empty_transcript_completes_the_job_as_failed`
- `test_an_exhausted_budget_completes_the_job_as_failed`

### `tests/test_cov_llm.py`

Chat-Clients und Inquire-Streaming entfallen. Mock versteht das Timeout-API des erhaltenen Textclients.

**Entfallen**

- `test_get_chat_config_falls_back_to_text`
- `test_get_chat_config_uses_dedicated_chat`
- `test_get_chat_config_base_url_falls_back_to_text`
- `test_call_chat_completion_no_client`
- `test_call_chat_completion_without_api_key`
- `test_call_chat_completion_success`
- `test_call_chat_completion_gpt5_branch`
- `test_call_chat_completion_falls_back_to_main_client`
- `test_call_chat_completion_records_usage`
- `test_call_chat_completion_budget_exceeded`
- `test_call_chat_completion_timeout_reraised`
- `test_call_chat_completion_generic_error_reraised`
- `test_call_chat_completion_response_format_and_stream`
- `test_call_chat_completion_empty_content_logs`
- `test_streaming_plain_content`
- `test_streaming_with_thinking_tags`
- `test_streaming_unclosed_thinking_tag`
- `test_streaming_finish_reason_length_marks_truncated`
- `test_streaming_finish_reason_stop_not_truncated`
- `test_streaming_chunks_without_finish_reason_attr`
- `test_streaming_records_usage`
- `test_streaming_records_usage_with_app_context`
- `test_streaming_usage_record_error_non_blocking`
- `test_call_chat_no_stream_options_when_not_streaming`
- `test_call_chat_no_stream_options_when_flag_disabled`
- `test_call_chat_budget_skipped_with_only_user_id`
- `test_call_chat_budget_warning_logged_at_80`
- `test_call_chat_budget_no_warning_below_80`
- `test_get_chat_config_falls_back_when_chat_name_missing`
- `test_chat_client_separate_when_keys_differ`
- `test_chat_client_shared_when_keys_match`

### `tests/test_cov_processing.py`

Titel, Zusammenfassung und ASR bleiben. Inquire-Indexierung und alter ungeprüfter Standardprompt entfallen. Fixtures verwenden lokalen Modellpfad.

**Entfallen**

- `test_summary_inquire_mode_calls_process_chunks`
- `test_summary_inquire_chunk_error_is_swallowed`
- `test_title_inquire_mode_calls_process_chunks`
- `test_transcribe_with_connector_applies_admin_default_initial_prompt`

**Angepasst**

- `test_summary_success_sets_summary_and_completed`
- `test_summary_empty_response_is_a_summary_failure`
- `test_summary_custom_prompt_override_replaces`
- `test_summary_custom_prompt_append`
- `test_summary_user_id_viewer_filtering`
- `test_title_sets_title_and_completes`
- `test_title_will_auto_summarize_leaves_status_unchanged`
- `test_title_user_provided_title_is_kept`
- `test_title_short_transcription_falls_back_to_filename`
- `test_title_client_not_configured_falls_back_to_filename`
- `test_title_budget_exceeded_skips_gracefully`
- `test_transcribe_with_connector_audio_success`
- `test_transcribe_with_connector_keeps_transcript_when_auto_summary_fails`
- `test_transcribe_with_connector_persists_resolved_hints`
- `test_transcribe_with_connector_resolved_hints_default_none`
- `test_title_uses_user_default_naming_template`
- `test_title_tag_template_takes_precedence_over_owner_default`

**Ergänzt**

- `test_transcribe_with_connector_does_not_apply_admin_default_without_asr_binding`

### `tests/test_cov_recordings_download_authz.py`

Chat-Export entfällt. Zugriffskontrolle für bestehende Downloads bleibt.

**Angepasst**

- `test_download_endpoints_reject_non_owner`

### `tests/test_cov_recordings_read.py`

Chat-Export und Reindex entfallen. Fehlercodes der verbleibenden Downloads werden geprüft.

**Entfallen**

- `test_download_chat_empty_messages_400`
- `test_download_chat_missing_key_400`
- `test_download_chat_with_messages_returns_docx`
- `test_reindex_chunks_noop_when_inquire_disabled`

**Angepasst**

- `test_download_transcript_empty_transcription_400`
- `test_download_summary_empty_400`

### `tests/test_cov_retention.py`

Aufbewahrung archiviert und bewahrt Medium und Datensatz. Weiterhin Abdeckung von Auswahl, Grenzfällen und Rollback.

**Angepasst**

- `test_disabled_returns_error`
- `test_legacy_full_mode_archives_and_preserves_audio`
- `test_recording_within_retention_kept`
- `test_legacy_audio_only_mode_archives_and_preserves_audio`
- `test_legacy_audio_only_archives_rows_with_previously_deleted_audio`
- `test_missing_file_archives_without_fabricating_audio_removal`
- `test_legacy_full_mode_preserves_previously_audio_deleted_rows`
- `test_no_eligible_recordings_is_noop`
- `test_tag_retention_drives_archival_over_global`
- `test_failed_recording_archived_past_retention_in_full_mode`
- `test_failed_recording_archived_in_audio_only_mode`
- `test_error_during_auditing_increments_errors_and_rolls_back`
- `test_global_days_positive_makes_old_recording_eligible_and_no_global_log`

### `tests/test_date_fixes.py`

Inquire-Datumsfilter und persönlicher Token-Formatter entfallen.

**Entfallen**

- `test_inquire_filter_dates_are_plain_iso`
- `test_token_expiry_is_read_as_utc`

**Ergänzt**

- `test_account_has_no_personal_token_expiry_formatter`

### `tests/test_diarization_label_normalization.py`

Labels werden weiter normalisiert. Die Klinik speichert keine neuen Sprecher-Embeddings.

**Entfallen**

- `test_upload_stores_normalized_labels_and_embedding_keys`

**Angepasst**

- `test_reprocessing_stores_normalized_labels`

**Ergänzt**

- `test_upload_stores_normalized_labels_without_voice_embeddings`

### `tests/test_embedding_api_mode.py`

Der geprüfte Embedding-/Indexpfad wurde durch SA-56 entfernt.

**Entfallen**

- `test_default_is_local_mode`
- `test_base_url_switches_to_api_mode`
- `test_dimensions_parsed`
- `test_dimensions_invalid_falls_back_to_none`
- `test_generate_embeddings_uses_api_when_active`
- `test_generate_embeddings_passes_dimensions_when_set`
- `test_get_embedding_model_returns_none_in_api_mode`

### `tests/test_embedding_identifier_compat.py`

Der geprüfte Embedding-/Indexpfad wurde durch SA-56 entfernt.

**Entfallen**

- `test_fresh_install_first_run`
- `test_legacy_default_silent_upgrade`
- `test_legacy_then_real_change_warns`
- `test_legacy_then_switch_to_api_warns`
- `test_already_migrated_no_change`

### `tests/test_empty_summary_reply.py`

Fehlerzustand, Modellmetadaten und Retry bleiben geprüft. Standardtext ist Deutsch.

**Angepasst**

- `test_a_length_cut_reply_fails_the_summary_with_the_token_advice`
- `test_an_empty_reply_fails_the_summary`
- `test_a_summary_job_with_an_empty_reply_is_retried_then_fails`
- `test_a_reply_cut_off_at_the_limit_fails_and_is_not_stored`

### `tests/test_find_people.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_spelling_variants_share_a_key_and_short_names_do_not`
- `test_a_surname_finds_the_profile_by_alias_and_email`
- `test_another_users_profiles_and_recordings_are_never_used`
- `test_mohammad_mohammed_muhammad_are_one_name`
- `test_a_full_name_ranks_the_full_match_first`
- `test_accents_case_and_email_local_part`
- `test_participant_only_and_alias`
- `test_generic_speaker_labels_never_match`
- `test_nothing_found_suggests_the_closest_names`
- `test_results_are_capped`
- `test_list_recordings_takes_one_name_or_a_list`
- `test_search_text_and_search_transcripts_take_one_name_or_a_list`
- `test_filter_descriptions_ask_for_every_name`
- `test_the_library_prompt_has_the_person_and_citation_rules`
- `test_the_recording_chat_prompt_has_the_rules_and_profile_aliases`
- `test_the_recording_chat_tools_note_asks_for_find_people`
- `test_find_people_steps_are_labelled`

### `tests/test_finish_processing.py`

Verarbeitung bleibt. Inquire-Indexierung wird nicht mehr eingeplant.

**Entfallen**

- `test_user_title_without_summary_is_indexed_for_inquire`
- `test_a_failing_index_queue_leaves_the_recording_completed`

**Angepasst**

- `test_short_transcription_still_runs_the_finishing_steps`
- `test_normal_summary_runs_each_finishing_step_once`
- `test_without_an_llm_client_the_recording_is_completed_not_stuck`

**Ergänzt**

- `test_user_title_without_summary_completes_the_recording`

### `tests/test_folder_writes.py`

Veraltete Gruppenordner-Routen entfallen.

**Entfallen**

- `test_group_folder_route_checks_name_and_color`

**Ergänzt**

- `test_group_folder_creation_checks_name_and_color`

### `tests/test_folders_groups_authz.py`

Alte Gruppen- und Gruppenordner-Routen entfallen. Persönliche Ordner behalten Zugriffsschutz und stabile Fehlercodes.

**Entfallen**

- `test_get_group_folders_requires_membership`
- `test_create_group_folder_route_requires_admin_membership`
- `test_create_group_requires_site_admin`
- `test_create_group_succeeds_for_site_admin`
- `test_delete_group_requires_site_admin`
- `test_add_member_requires_admin`
- `test_group_admin_can_add_member`
- `test_get_teams_requires_admin_or_group_admin`

**Angepasst**

- `test_user_cannot_update_other_users_folder`
- `test_user_cannot_delete_other_users_folder`
- `test_folder_endpoints_refuse_when_feature_disabled`

**Ergänzt**

- `test_retired_organizer_routes_do_not_change_data`

### `tests/test_generic_speaker_cleanup.py`

Sprecher-Bereinigung bleibt. Retired Index-Hooks entfallen.

**Angepasst**

- `test_the_plan_reports_and_changes_nothing`
- `test_cleanup_removes_labels_and_keeps_people`
- `test_cleanup_is_idempotent`
- `test_two_workers_with_the_same_plan_change_each_row_once`

### `tests/test_generic_speaker_labels.py`

Inquire- und Chunk-Filter entfallen. Labeltests bleiben am unterstützten Pfad.

**Entfallen**

- `test_the_library_helper_follows_the_rule`
- `test_inquire_chunks_carry_names_only`
- `test_chunk_metadata_rule`
- `test_inquire_filters_list_people_only`

### `tests/test_group_creation_permission.py`

Alte Gruppenverwaltung entfallen. Ablehnung der entfernten Oberfläche bleibt geprüft.

**Entfallen**

- `test_unpermitted_user_cannot_create`
- `test_grant_without_selected_mode_does_not_allow_creation`
- `test_permitted_user_creates_and_becomes_group_admin`
- `test_member_of_granted_group_can_create`
- `test_everyone_mode_allows_any_user`
- `test_switching_the_mode_back_stops_creation`
- `test_site_admin_create_records_creator_without_membership`
- `test_creator_who_is_group_admin_can_delete`
- `test_other_group_admin_cannot_delete`
- `test_demoted_creator_cannot_delete`
- `test_site_admin_deletes_a_group_without_creator`
- `test_plain_user_cannot_delete`
- `test_group_list_reports_who_may_delete`
- `test_deleting_the_creator_keeps_the_group`
- `test_group_admin_cannot_add_by_user_id`
- `test_group_admin_adds_by_exact_username_or_email`
- `test_group_admin_gets_no_partial_match`
- `test_site_admin_still_adds_by_user_id`
- `test_group_admin_user_listing_stays_scoped`
- `test_duplicate_names_are_refused_ignoring_case`
- `test_rename_to_a_taken_name_is_refused`
- `test_groups_that_already_differ_only_by_case_can_still_be_edited`
- `test_admin_sets_the_user_grant`
- `test_only_site_admin_sets_the_group_grant`
- `test_permitted_user_reaches_group_management`

**Angepasst**

- `test_unpermitted_user_is_kept_out`

**Ergänzt**

- `test_hard_delete_refusal_preserves_creator_and_group`
- `test_group_admin_cannot_search_account_inventory`
- `test_identity_admin_sets_and_revokes_the_user_grant`
- `test_stock_create_permission_does_not_grant_clinic_admin_pages`

### `tests/test_group_member_lookup.py`

Entfernte Verwaltung von Mitgliedern in Standardgruppen.

**Entfallen**

- `test_a_group_admin_adds_by_full_username_or_email`
- `test_a_group_admin_cannot_add_by_part_of_a_name_or_by_id`
- `test_a_group_member_who_is_not_its_admin_cannot_add`
- `test_a_site_admin_still_adds_by_user_id`
- `test_the_group_route_uses_the_one_lookup`
- `test_the_member_list_of_a_group_has_no_email`

**Ergänzt**

- `test_exact_account_lookup`

### `tests/test_index_chunks_job.py`

Der geprüfte Embedding-/Indexpfad wurde durch SA-56 entfernt.

**Entfallen**

- `test_a_completed_recording_queues_its_chunks_without_building_them`
- `test_only_the_index_workers_claim_a_chunk_job`
- `test_a_chunk_job_builds_the_chunks_and_leaves_the_recording_alone`
- `test_a_failed_chunk_job_keeps_the_recording_completed`
- `test_the_job_list_leaves_out_chunk_jobs`
- `test_an_edit_queues_the_rebuild_as_an_index_job`
- `test_an_edit_during_a_build_is_built_as_well`

### `tests/test_inquire_agent.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_toolbox_gates_notes_and_summaries`
- `test_availability_env_defaults_and_user_override`
- `test_scope_respects_filters`
- `test_tools_refuse_out_of_scope`
- `test_notes_never_on_foreign_recordings`
- `test_get_transcript_pagination`
- `test_get_transcript_plain_text`
- `test_list_recordings_and_metadata`
- `test_search_tool_scopes_and_shapes`
- `test_search_tool_modes_and_keyword_fallback`
- `test_basic_text_search_ranks_before_limiting`
- `test_api_embed_cooldown`
- `test_fmt_time_shows_hours_past_sixty_minutes`
- `test_truncation_marker`
- `test_chunking_quickfire_exchange_stays_together`
- `test_chunking_dominant_speaker_and_times`
- `test_chunking_splits_on_size_with_segment_overlap`
- `test_chunking_oversized_single_turn_is_sentence_split`
- `test_chunking_plain_text_fallback_has_null_metadata`
- `test_process_recording_chunks_populates_metadata`
- `test_sanitize_history_folds_activity_and_drops_junk`
- `test_sanitize_history_carries_displayed_citation_numbering_as_note`
- `test_history_notes_become_system_messages_in_the_loop`
- `test_compact_history_uses_llm_and_keeps_tail`
- `test_compact_history_degrades_to_truncation`
- `test_loop_tool_call_then_answer`
- `test_loop_duplicate_call_served_from_cache`
- `test_loop_unknown_tool_and_bad_args_recover`
- `test_loop_forced_final_at_max_steps`
- `test_loop_budget_exceeded_event`
- `test_loop_fallback_to_legacy`
- `test_loop_auto_switches_to_prompt_mode`
- `test_prompt_mode_fenced_json_and_retry`
- `test_prompt_mode_strips_think_tags`
- `test_loop_compaction_triggers_and_reports`
- `test_thinking_filter_streaming`
- `test_runner_reexports_the_split_modules`

### `tests/test_inquire_conversation_header.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_header_shown_with_the_download_condition`
- `test_header_has_label_summary_then_download_and_clear_in_order`
- `test_clear_conversation_keeps_the_filters`
- `test_clear_all_also_clears_the_conversation`
- `test_header_functions_exposed_to_the_template`
- `test_header_keys_translated`

### `tests/test_inquire_dates.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_list_tool_uses_local_days_and_keeps_the_last_day`
- `test_scope_filter_uses_local_days`
- `test_today_is_the_users_day`

### `tests/test_inquire_download.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_requires_login`
- `test_disabled_403_before_body_checks`
- `test_missing_body_or_messages_400`
- `test_non_json_body_400`
- `test_nothing_to_download_400`
- `test_returns_docx`
- `test_filter_paragraph_lists_names_in_order`
- `test_filter_paragraph_dates_only_set_ends`
- `test_no_filter_paragraph_without_filters`
- `test_keeps_only_role_and_content`
- `test_partial_turns_are_kept_and_blank_turns_skipped`
- `test_missing_or_odd_role_is_unknown`
- `test_keeps_non_ascii`
- `test_build_failure_500`
- `test_no_inquire_session_created`
- `test_route_is_csrf_protected`
- `test_citations_and_sources_are_absolute_hyperlinks`
- `test_invalid_sources_dropped_and_numbers_kept`
- `test_no_sources_label_without_valid_sources`
- `test_sources_on_a_user_turn_are_ignored`
- `test_source_title_is_capped_and_whitespace_collapsed`
- `test_sources_capped_per_turn_and_in_total`
- `test_citations_numbered_as_on_the_page`
- `test_citations_keep_their_text_without_sources`

### `tests/test_inquire_folder_filter.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_agent_scope_by_folder`
- `test_agent_scope_by_folder_and_tag`
- `test_text_search_by_folder_and_tag`
- `test_available_filters_list_folders_when_enabled`
- `test_search_passes_the_folder_filter`

### `tests/test_inquire_mode.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_database_models`
- `test_chunking_functions`
- `test_api_imports`
- `test_speaker_and_transcript_edits_reindex_inquire_chunks`
- `test_reindex_is_noop_when_inquire_disabled`

### `tests/test_job_cancel.py`

Erhaltene Abbruch- und Restart-Tests verwenden einen lokalen Textclient und eine abgelaufene Lease.

**Angepasst**

- `test_a_summary_canceled_before_the_llm_call_puts_the_summary_back`
- `test_a_summary_canceled_during_the_llm_call_drops_the_reply`
- `test_a_restart_finishes_a_cancel_the_worker_never_reached`

### `tests/test_keyless_llm.py`

Dedizierter Chat und Sprecher-Autoidentifikation entfallen. Keyless-Textclient bleibt geprüft.

**Entfallen**

- `test_without_any_key_chat_uses_the_main_client`
- `test_a_keyless_chat_server_gets_its_own_client`
- `test_the_text_key_never_goes_to_another_server`
- `test_a_chat_model_on_the_text_server_shares_the_key_and_client`
- `test_a_chat_model_with_its_own_key`
- `test_a_chat_name_alone_keeps_the_text_model`
- `test_identify_from_conversation_is_disabled_without_a_model`

**Angepasst**

- `test_a_model_is_configured_only_when_set`

**Ergänzt**

- `test_identify_from_conversation_is_absent_with_or_without_a_model`

### `tests/test_lifecycle_webhooks.py`

Erfolg und Fehler beim Zusammenfassen verwenden einen lokalen Textclient. Beide bleiben ohne Webhook-Zustellung.

**Angepasst**

- `test_a_summary_completes_without_a_webhook`
- `test_a_failed_summary_step_raises_without_a_webhook`

### `tests/test_llm_extra_body.py`

Getrennter Chat fällt weg. Erhaltene LLM-Parameter werden mit dem Timeout-API getestet.

**Entfallen**

- `test_chat_on_the_text_model_uses_its_parameters`
- `test_a_separate_chat_model_does_not_inherit_them`

**Angepasst**

- `test_all_requests_use_the_shared_helpers`

### `tests/test_llm_messages_unchanged.py`

Erhaltene Text-Fälle am lokalen Client prüfen.

Fixtures, Imports oder Beschreibung angepasst.

### `tests/test_llm_temperatures.py`

Temperaturvertrag für lokal erzeugten Titel und Zusammenfassung. Chat-Konfiguration entfällt.

**Angepasst**

- `test_defaults_are_unchanged_from_earlier_releases`
- `test_admin_value_overrides_the_default`
- `test_api_reports_values_and_sources`

### `tests/test_local_dates_in_text.py`

Datum der Zusammenfassung bleibt geprüft. Modell-Fixture lokal.

**Angepasst**

- `test_summary_prompt_recording_date_is_local`

### `tests/test_log_content.py`

Titeldaten und Zusammenfassungen bleiben geschützt. Inquire- und alte Gruppen-Logs entfallen.

**Entfallen**

- `test_inquire_query_is_not_logged_at_info`
- `test_group_changes_log_ids_and_no_names_at_info`

**Angepasst**

- `test_title_generation_logs_no_title_at_info`
- `test_user_provided_title_is_not_logged_at_info`
- `test_summary_generation_logs_no_summary_at_info`
- `test_failed_summary_stores_the_provider_message_without_the_transcript`

**Ergänzt**

- `test_pool_changes_log_ids_and_no_names_at_info`

### `tests/test_log_file_names.py`

Dateinamenschutz bleibt im neuen Archivierungsablauf geprüft.

**Angepasst**

- `test_retention_run_logs_no_file_name`

### `tests/test_login_lock.py`

Kontosperre und Entsperren bleiben. Direkte Kennwortsetzung und Kontolöschung entfallen.

**Entfallen**

- `test_admin_password_change_clears_lock`
- `test_deleting_user_removes_rows`

**Angepasst**

- `test_admin_unlock_and_list_flag`
- `test_unlock_requires_site_admin`
- `test_unlock_flag_must_be_true`

**Ergänzt**

- `test_redeeming_admin_recovery_clears_lock`
- `test_hard_delete_refusal_preserves_login_failure_rows`

### `tests/test_nested_folders.py`

Personenordner bleiben. Alte Gruppenlöschung und -verwaltung entfallen.

**Entfallen**

- `test_deleting_a_group_keeps_each_creators_tree`

**Angepasst**

- `test_personal_and_group_parents_do_not_mix`

### `tests/test_new_user_theme.py`

Vorhandene Themen und Vorgaben über den Klinik-Kontoweg geprüft.

**Angepasst**

- `test_an_admin_created_user_gets_the_defaults`
- `test_an_admin_created_user_follows_the_system_setting`
- `test_a_new_account_shows_the_player_at_the_top`

### `tests/test_page_assets.py`

Standalone-Header, Assets und deutsche Standardlokalisierung. Browserpräferenzen und ungültige explizite Locale bleiben abgedeckt.

**Entfallen**

- `test_bootstrap_for_an_unknown_or_invalid_locale_is_english_only`

**Angepasst**

- `test_page_templates_are_found`
- `test_rendered_pages_embed_the_users_language_before_i18n`
- `test_signed_in_pages_register_the_service_worker`
- `test_scripts_follow_the_stylesheets`
- `test_sign_in_pages_follow_the_visitors_browser_language`

**Ergänzt**

- `test_bootstrap_loads_only_the_fallback_locale`

### `tests/test_prefix_cache_prompts.py`

Prompts behalten den Inhalt und unterscheidbare Wrapper. Titel trägt deutsche Standardanweisung.

**Entfallen**

- `test_flag_off_keeps_upstream_prompts`

**Ergänzt**

- `test_flag_off_keeps_distinct_prompts_in_the_default_language`

### `tests/test_prompt_resolution.py`

Erhaltene Zusammenfassungsauflösung mit lokalem Textclient.

**Angepasst**

- `test_an_editors_personal_tag_does_not_shape_the_summary`

### `tests/test_prompt_variables_integration.py`

Erhaltene Variablensubstitution mit lokalem Textclient.

**Angepasst**

- `test_variables_substitute_in_resolved_prompt`
- `test_variables_substitute_in_appended_custom_prompt`

### `tests/test_provider_task_resume.py`

ASR-Resume-Fixture ohne alte Assistentenabhängigkeit.

**Angepasst**

- `test_processing_hands_the_saved_task_to_the_connector`

### `tests/test_queue_progress.py`

Queue-Stufen der verbleibenden Jobs.

**Angepasst**

- `test_stage_codes`

### `tests/test_recording_changes.py`

Änderungserkennung der verbleibenden API-Pfade.

**Angepasst**

- `test_each_write_path_moves_updated_at`

### `tests/test_regenerate_summary_prompt.py`

Auswahl des Eigentümerprompts mit lokalem Textclient.

**Angepasst**

- `test_an_automatic_summary_still_uses_the_owners_prompt`

### `tests/test_response_download.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_inquire_response_scope_names_the_file`
- `test_inquire_response_holds_the_question_and_answer_with_sources`
- `test_inquire_scope_changes_only_the_filename`
- `test_inquire_answer_without_question`
- `test_inquire_other_scope_values_keep_inquire_docx`
- `test_inquire_response_scope_still_validates_messages`
- `test_chat_response_scope_names_the_file`
- `test_chat_response_holds_the_question_answer_and_thinking`
- `test_chat_scope_changes_only_the_filename`
- `test_chat_other_scope_values_keep_the_chat_name`
- `test_chat_response_non_ascii_title_uses_rfc2231`
- `test_chat_response_rfc2231_failure_falls_back`
- `test_chat_response_title_without_safe_characters`

### `tests/test_response_download_buttons.py`

Die geprüfte Inquire-/Chat-Funktion oder ihr Export wurde durch SA-56 entfernt.

**Entfallen**

- `test_answer_row_sits_below_the_answer_and_its_sources`
- `test_answer_row_has_copy_then_download`
- `test_answer_row_waits_for_the_answer_to_finish`
- `test_each_chat_uses_the_shared_partial`
- `test_inquire_response_download_sends_scope_response`
- `test_copy_gives_the_chat_copy_feedback`
- `test_inquire_functions_exposed_to_the_template`
- `test_chat_composable_exposes_the_response_download`
- `test_response_download_label_translated`

### `tests/test_rtl_text.py`

RTL-Transkripte bleiben. Chat-Anzeige entfällt.

**Angepasst**

- `test_transcript_and_chat_text_follow_their_own_direction`

### `tests/test_server_i18n.py`

Deutsch löst Englisch als Standard ab. Explizite und Browser-Locale bleiben abgedeckt.

**Entfallen**

- `test_translate_unknown_language_falls_back_to_english`
- `test_outside_a_request_the_language_is_english`
- `test_anonymous_request_without_accept_language_is_english`

**Angepasst**

- `test_format_number_groups_and_rounds_in_the_language`
- `test_anonymous_requests_use_accept_language`
- `test_flash_follows_the_users_interface_language`
- `test_token_budget_messages_use_the_users_language`
- `test_api_error_follows_the_users_language_with_a_stable_code`
- `test_lazy_translation_resolves_when_used`

**Ergänzt**

- `test_translate_unknown_language_falls_back_to_german`
- `test_outside_a_request_the_language_is_german`
- `test_anonymous_request_without_accept_language_is_german`

### `tests/test_session_and_token_policy.py`

Startwarnungen für verbleibende Dienste. Chat/Embeddings entfallen.

**Angepasst**

- `test_one_line_per_service_with_the_host_only`
- `test_the_warnings_are_logged_at_startup`

### `tests/test_session_hint_markup.py`

Reihenfolge von Login-Hinweis und Interceptor in den verbleibenden Seiten.

**Angepasst**

- `test_hint_script_loaded_before_interceptor_on_both_pages`

### `tests/test_sign_in_revocation.py`

Direkte fremde Kennwortsetzung entfällt. Unterstützte Sitzungswiderrufe bleiben.

**Entfallen**

- `test_admin_setting_the_password_signs_the_user_out`

**Ergänzt**

- `test_admin_issuing_recovery_signs_the_user_out`

### `tests/test_speaker_assignment.py`

Umbenennung bleibt. Semantischen Index nicht mehr erneuern.

**Entfallen**

- `test_rename_reindexes_the_transcript`

**Angepasst**

- `test_rename_queues_a_new_summary_when_requested`

**Ergänzt**

- `test_rename_updates_the_transcript`

### `tests/test_speaker_merge_renames.py`

Sprecher-Merge und Umbenennung bleiben. Semantische Chunks entfallen.

**Entfallen**

- `test_a_rename_reaches_every_recording_and_rebuilds_their_chunks`

**Angepasst**

- `test_a_merge_renames_the_merged_speaker_in_every_recording`

**Ergänzt**

- `test_a_rename_reaches_every_recording`

### `tests/test_storage_quota.py`

Quoten über verbleibende Konto-Endpunkte prüfen.

**Angepasst**

- `test_admins_set_and_clear_the_quota`
- `test_new_accounts_get_the_default_quota`

### `tests/test_summary_notes.py`

Zusammenfassung und Notizen mit lokalem Modell-Fixture.

Fixtures, Imports oder Beschreibung angepasst.

### `tests/test_system_info_authz.py`

Klinik-Rollenvertrag für Systeminformationen.

**Ergänzt**

- `test_recording_preflight_is_scoped_and_not_cached`

### `tests/test_title_prompt.py`

Titel mit lokalem Modell-Fixture.

Fixtures, Imports oder Beschreibung angepasst.

### `tests/test_transcript_shape_and_links.py`

Sprecherverknüpfung bleibt. Semantische Nebenwirkung entfällt.

**Angepasst**

- `test_saving_names_links_them`
- `test_a_rename_follows_the_link_even_when_the_name_drifted`
- `test_a_merge_moves_the_links`

### `tests/test_transcript_template_header_vtt.py`

Exportvorlage und Fallback für fremde Vorlage über verbleibenden Pfad.

**Angepasst**

- `test_download_with_a_foreign_template_id_uses_the_basic_format`

### `tests/test_transcript_template_rendering.py`

Erhaltener Transkriptexport ohne Chat-Helfer.

Fixtures, Imports oder Beschreibung angepasst.

### `tests/test_transcription_deleted_recording.py`

Wiederverwendete Aufnahme-ID beim Zusammenfassen mit lokalem Textclient prüfen.

**Angepasst**

- `test_a_summary_for_a_reused_id_is_not_stored_on_the_new_upload`

### `tests/test_ui_theme_slots.py`

Ungenutzte Theme-Slots entfernt. Verbleibende Slots und sechs Themes bleiben.

**Angepasst**

- `test_the_default_partials_are_parsed`

### `tests/test_ui_themes.py`

Klinik-Themes und deutsche Beschriftung im Konto.

**Angepasst**

- `test_the_picker_shows_only_available_themes`

### `tests/test_ui_themes_shipped.py`

Erhaltene Themes und gemeinsame Controls auf Klinikseiten. Inquire und alte Gruppenoberfläche entfallen.

**Angepasst**

- `test_the_header_controls_are_styled_on_every_page_header`
- `test_the_picker_offers_all_six`
- `test_a_saved_theme_is_returned_on_every_page`

### `tests/test_unified_header.py`

Weisser Klinik-Header und Controls ersetzen alte Labels und Breakpoints. Die Vue-Regel über v-text bleibt explizit geprüft.

**Entfallen**

- `test_the_inquire_page_uses_the_shared_controls`
- `test_the_page_label_has_no_fallback_text_inside_v_text`
- `test_below_1024px_the_lesser_header_actions_move_into_the_more_menu`
- `test_the_more_menu_is_shown_below_1024px_without_delete_rights`
- `test_the_recording_header_drops_its_button_labels_below_1280px`

**Angepasst**

- `test_each_page_renders_the_shared_header_controls`
- `test_the_page_label_shows_from_768px`

**Ergänzt**

- `test_the_shared_header_has_no_fallback_content_inside_v_text`

### `tests/test_user_cascade_delete.py`

Admin-Hard-Delete entfällt. Verbleibende Zugriffsbeschränkung bleibt.

**Entfallen**

- `test_admin_delete_user_endpoint`
- `test_admin_delete_user_removes_recording_rows`

**Ergänzt**

- `test_admin_delete_user_preserves_jobs`
- `test_admin_delete_user_preserves_recording_content`

### `tests/test_webhooks_v2.py`

Bearbeitung bleibt ohne Plugin-Zustellung.

**Angepasst**

- `test_edits_succeed_without_recording_updated_delivery`

### `tests/test_word_download_helpers.py`

Auf Rollen und Quellen bezogene Chat-DOCX-Helfer entfallen.

**Entfallen**

- `test_conversation_turn_role_labels`
- `test_conversation_turn_reasoning_only_for_assistant`
- `test_role_label_style_spaces_the_turns`
- `test_role_label_style_added_to_a_plain_document`
- `test_sources_follow_an_assistant_turn`
- `test_sources_ignored_for_a_user_turn_and_when_empty`

### `tests/test_word_downloads_unchanged.py`

Chat-DOCX entfällt. Zusammenfassungs- und Transkriptexport bleiben geprüft.

**Entfallen**

- `test_chat_links_are_absolute_hyperlinks`

**Angepasst**

- `test_word_download_unchanged`
- `test_every_text_run_resolves_to_arial`
- `test_styles_carry_no_theme_fonts`
- `test_no_empty_spacer_paragraphs`
- `test_non_ascii_filename_logs_rfc2231_header_at_debug_only`
- `test_rfc2231_failure_falls_back_to_recording_id`

### `tests/test_worker_transactions.py`

Klinik-Worker mit lokalem Textclient. Transaktion bleibt während des Modellaufrufs geschlossen.

**Angepasst**

- `test_no_transaction_is_open_during_the_summary_llm_call`
- `test_a_real_transcript_still_completes_the_pipeline`
- `test_an_empty_transcript_returns_its_message`
- `test_a_completed_transcription_returns_no_failure`


## Prüfungen aus dem BRIEF

### JavaScript-Syntax

Jeder Befehl endete mit Exitcode 0. stdout und stderr waren leer.

```sh
rtk node --check static/js/app-dialog.js
rtk node --check static/js/app.modular.js
rtk node --check static/js/clinic/compose-archive.js
rtk node --check static/js/clinic/compose-authors.js
rtk node --check static/js/clinic/compose-detail.js
rtk node --check static/js/clinic/compose-recording.js
rtk node --check static/js/clinic/compose-worklist.js
rtk node --check static/js/clinic/pools-ui.js
rtk node --check static/js/clinic/recorder-phases-ui.js
rtk node --check static/js/clinic/workflow-actions-ui.js
rtk node --check static/js/csrf-refresh.js
rtk node --check static/js/global-header.js
rtk node --check static/js/markdown-safe.js
rtk node --check static/js/modules/composables/audio.js
rtk node --check static/js/modules/composables/bulk-operations.js
rtk node --check static/js/modules/composables/modals.js
rtk node --check static/js/modules/composables/phone-layout.js
rtk node --check static/js/modules/composables/shortcuts.js
rtk node --check static/js/modules/utils/keyboard-shortcuts.test.js
rtk node --check static/js/modules/utils/queue-data.js
rtk node --check static/js/modules/utils/queue-view.js
rtk node --check static/js/modules/utils/queue-view.test.js
rtk node --check static/js/modules/utils/shortcut-help.js
rtk node --check static/js/modules/utils/shortcut-help.test.js
rtk node --check static/js/service-worker-client.js
rtk node --check static/js/session-hint.js
rtk node --check static/js/shared-components.js
rtk node --check static/js/sw.test.js
rtk node --check static/sw.js
rtk node --check tests/clinic/ui/arbeitsseiten-v8.test.js
rtk node --check tests/clinic/ui/clinic-recorder-clock.test.js
rtk node --check tests/clinic/ui/compose-recording.test.js
rtk node --check tests/clinic/ui/pools-ui.test.js
rtk node --check tests/clinic/ui/recorder-phases-ui.test.js
rtk node --check tests/clinic/ui/workflow-actions-ui.test.js
```

### Clinic-UI

```sh
rtk npx vitest run tests/clinic/ui
```

Exitcode 0

```text
 RUN  v2.1.9 /nvmetank1/projects/speakr/.claude/worktrees/wave-sa
 ✓ tests/clinic/ui/correction-toolbar-ui.test.js (27 tests) 25ms
 ✓ tests/clinic/ui/alignment-binding.test.js (49 tests) 59ms
 ✓ tests/clinic/ui/voice-commands-ui.test.js (11 tests) 12ms
 ✓ tests/clinic/ui/worklist-filters-ui.test.js (12 tests) 16ms
 ✓ tests/clinic/ui/regex-ui.test.js (14 tests) 14ms
 ✓ tests/clinic/ui/preferences-panel.test.js (13 tests) 21ms
 ✓ tests/clinic/ui/clipboard-ui.test.js (19 tests) 19ms
 ✓ tests/clinic/ui/vocabulary-review-ui.test.js (19 tests) 22ms
 ✓ tests/clinic/ui/vocabulary-ui.test.js (30 tests) 25ms
 ✓ tests/clinic/ui/ui-api-client.test.js (23 tests) 39ms
 ✓ tests/clinic/ui/v8-alignment-ui.test.js (18 tests) 41ms
 ✓ tests/clinic/ui/worklist-ui.test.js (22 tests) 16ms
 ✓ tests/clinic/ui/columns-ui.test.js (17 tests) 16ms
 ✓ tests/clinic/ui/lease-ui.test.js (17 tests) 36ms
 ✓ tests/clinic/ui/v8-word-highlight.test.js (19 tests) 86ms
 ✓ tests/clinic/ui/grants-ui.test.js (14 tests) 26ms
 ✓ tests/clinic/ui/recordings-v8-look.test.js (15 tests) 26ms
 ✓ tests/clinic/ui/recordings-ui.test.js (53 tests) 33ms
 ✓ tests/clinic/ui/worklist-refresh-ui.test.js (15 tests) 24ms
 ✓ tests/clinic/ui/compose-vocabulary.test.js (18 tests) 24ms
 ✓ tests/clinic/ui/templates-ui.test.js (26 tests) 243ms
 ✓ tests/clinic/ui/correction-waveform-controls.test.js (7 tests) 22ms
 ✓ tests/clinic/ui/clinic-recorder-adapter.test.js (17 tests) 87ms
 ✓ tests/clinic/ui/compose-archive.test.js (16 tests) 32ms
 ✓ tests/clinic/ui/compose-admin-pools.test.js (31 tests) 37ms
 ✓ tests/clinic/ui/compose-asr-profiles.test.js (19 tests) 52ms
 ✓ tests/clinic/ui/compose-authors.test.js (17 tests) 33ms
 ✓ tests/clinic/ui/asr-profiles-ui.test.js (17 tests) 20ms
 ✓ tests/clinic/ui/compose-settings.test.js (12 tests) 21ms
 ✓ tests/clinic/ui/compose-import.test.js (38 tests) 30ms
 ✓ tests/clinic/ui/compose-activity.test.js (53 tests) 37ms
 ✓ tests/clinic/ui/repeat-transcription.test.js (41 tests) 40ms
 ✓ tests/clinic/ui/compose-output.test.js (46 tests) 88ms
 ✓ tests/clinic/ui/compose-users.test.js (18 tests) 21ms
 ✓ tests/clinic/ui/compose-offline.test.js (28 tests) 251ms
 ✓ tests/clinic/ui/live-session-ui.test.js (13 tests) 16ms
 ✓ tests/clinic/ui/audio-markers-ui.test.js (9 tests) 17ms
 ✓ tests/clinic/ui/audio-edit-ui.test.js (12 tests) 20ms
 ✓ tests/clinic/ui/worklist-layout-ui.test.js (10 tests) 16ms
 ✓ tests/clinic/ui/correction-editor-ui.test.js (15 tests) 37ms
 ✓ tests/clinic/ui/correction-modes-ui.test.js (14 tests) 19ms
stdout | tests/clinic/ui/pools-ui.test.js > pools ui > mounts the pool panel with readOnly=true
You are running a development build of Vue.
Make sure to use the production build (*.prod.js) when deploying for production.
 ✓ tests/clinic/ui/compose-resources.test.js (12 tests) 18ms
 ✓ tests/clinic/ui/compose-live.test.js (37 tests) 32ms
stdout | tests/clinic/ui/pools-ui.test.js > pools ui > mounts the pool panel with readOnly=false
You are running a development build of Vue.
Make sure to use the production build (*.prod.js) when deploying for production.
 ✓ tests/clinic/ui/pools-ui.test.js (11 tests) 175ms
 ✓ tests/clinic/ui/preferences-ui.test.js (10 tests) 17ms
 ✓ tests/clinic/ui/workflow-actions-ui.test.js (11 tests) 13ms
 ✓ tests/clinic/ui/correction-waveform-ui.test.js (11 tests) 19ms
 ✓ tests/clinic/ui/correction-alignment-ui.test.js (8 tests) 17ms
 ✓ tests/clinic/ui/compose-worklist.test.js (31 tests) 102ms
 ✓ tests/clinic/ui/compose-settings-pedal-consent.test.js (9 tests) 13ms
 ✓ tests/clinic/ui/directory-ui.test.js (13 tests) 34ms
 ✓ tests/clinic/ui/correction-save-ui.test.js (11 tests) 41ms
 ✓ tests/clinic/ui/correction-document-ui.test.js (7 tests) 67ms
 ✓ tests/clinic/ui/offline-crypto-ui.test.js (12 tests) 73ms
 ✓ tests/clinic/ui/acceptance-policy-ui.test.js (13 tests) 16ms
 ✓ tests/clinic/ui/accounts-ui.test.js (15 tests) 17ms
 ✓ tests/clinic/ui/voice-consent-ui.test.js (8 tests) 14ms
 ✓ tests/clinic/ui/offline-store-ui.test.js (13 tests) 44ms
 ✓ tests/clinic/ui/key-bindings-ui.test.js (6 tests) 10ms
 ✓ tests/clinic/ui/categories-ui.test.js (12 tests) 15ms
 ✓ tests/clinic/ui/compose-review.test.js (48 tests) 57ms
 ✓ tests/clinic/ui/playback-gain-ui.test.js (9 tests) 22ms
 ✓ tests/clinic/ui/jobs-ui.test.js (10 tests) 13ms
 ✓ tests/clinic/ui/compose-worklist-open.test.js (13 tests) 28ms
 ✓ tests/clinic/ui/par-pedal-replay.test.js (8 tests) 13ms
 ✓ tests/clinic/ui/v8-worklist-prototype.test.js (19 tests) 27ms
 ✓ tests/clinic/ui/record-level-ui.test.js (6 tests) 10ms
 ✓ tests/clinic/ui/compose-detail.test.js (28 tests) 38ms
 ✓ tests/clinic/ui/compose-commands-templates.test.js (12 tests) 116ms
 ✓ tests/clinic/ui/richtext-editor-ui.test.js (10 tests) 17ms
 ✓ tests/clinic/ui/persistence-gate.test.js (13 tests) 15ms
 ✓ tests/clinic/ui/dictation-protection-ui.test.js (11 tests) 11ms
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
 ✓ tests/clinic/ui/clinic-recorder-clock.test.js (6 tests) 28ms
 ✓ tests/clinic/ui/vox-gate.test.js (5 tests) 24ms
 ✓ tests/clinic/ui/compose-jobs.test.js (19 tests) 22ms
 ✓ tests/clinic/ui/par-worklist-layout.test.js (8 tests) 22ms
 ✓ tests/clinic/ui/v8-profile-offline-login.test.js (12 tests) 13ms
 ✓ tests/clinic/ui/account-pages.test.js (5 tests) 19ms
 ✓ tests/clinic/ui/pedal-ui.test.js (22 tests) 46ms
 ✓ tests/clinic/ui/dictation-properties-ui.test.js (10 tests) 12ms
 ✓ tests/clinic/ui/recorder-phases-ui.test.js (9 tests) 22ms
 ✓ tests/clinic/ui/list-views-visual.test.js (8 tests) 20ms
 ✓ tests/clinic/ui/par-history-shortcut.test.js (6 tests) 20ms
 ✓ tests/clinic/ui/ui-token-contract.test.js (7 tests) 32ms
 ✓ tests/clinic/ui/v8-save-contract.test.js (23 tests) 205ms
 ✓ tests/clinic/ui/p04-submit-draft.test.js (18 tests) 165ms
 ✓ tests/clinic/ui/history-ui.test.js (9 tests) 10ms
 ✓ tests/clinic/ui/worklist-roles.test.js (8 tests) 16ms
 ✓ tests/clinic/ui/playback-tempo-ui.test.js (8 tests) 12ms
 ✓ tests/clinic/ui/takeover-and-rowfilter.test.js (7 tests) 137ms
 ✓ tests/clinic/ui/compose-correction.test.js (57 tests) 353ms
 ✓ tests/clinic/ui/pedal-webhid.test.js (3 tests) 10ms
 ✓ tests/clinic/ui/par-worklist-filters.test.js (4 tests) 8ms
 ✓ tests/clinic/ui/tooltip.test.js (10 tests) 7ms
 ✓ tests/clinic/ui/context-bind-ui.test.js (24 tests) 18ms
 ✓ tests/clinic/ui/audit-live-capture.test.js (9 tests) 434ms
stdout | tests/clinic/ui/worklist-load-states.test.js
You are running a development build of Vue.
Make sure to use the production build (*.prod.js) when deploying for production.
 ✓ tests/clinic/ui/admin-pool-lead.test.js (10 tests) 16ms
 ✓ tests/clinic/ui/par-open-lease.test.js (6 tests) 26ms
 ✓ tests/clinic/ui/compose-recordings.test.js (6 tests) 14ms
 ✓ tests/clinic/ui/wfb-finish-options.test.js (7 tests) 13ms
 ✓ tests/clinic/ui/par-review-marker-editor.test.js (9 tests) 28ms
 ✓ tests/clinic/ui/v8-schreibplatz.test.js (12 tests) 11ms
 ✓ tests/clinic/ui/par-own-enrollment.test.js (4 tests) 14ms
 ✓ tests/clinic/ui/vocabulary-family-v8.test.js (4 tests) 9ms
 ✓ tests/clinic/ui/workflow-contract-v130.test.js (12 tests) 10ms
 ✓ tests/clinic/ui/correction-recognition-marks.test.js (6 tests) 18ms
 ✓ tests/clinic/ui/compose-resources-presentation.test.js (6 tests) 14ms
 ✓ tests/clinic/ui/par-open-dispatch.test.js (9 tests) 16ms
 ✓ tests/clinic/ui/assign-ui.test.js (11 tests) 10ms
 ✓ tests/clinic/ui/handmic-webhid.test.js (18 tests) 471ms
 ✓ tests/clinic/ui/par-metadata-fields.test.js (4 tests) 8ms
 ✓ tests/clinic/ui/wfb-acceptance-scopes.test.js (6 tests) 9ms
 ✓ tests/clinic/ui/compose-scoped-views.test.js (9 tests) 12ms
 ✓ tests/clinic/ui/par-training-capability.test.js (3 tests) 9ms
 ✓ tests/clinic/ui/worklist-load-states.test.js (1 test) 216ms
 ✓ tests/clinic/ui/v8-verwaltung-content.test.js (11 tests) 8ms
 ✓ tests/clinic/ui/compose-recording.test.js (117 tests) 570ms
 ✓ tests/clinic/ui/compose-ops-v8.test.js (14 tests) 10ms
 ✓ tests/clinic/ui/caution-words.test.js (5 tests) 10ms
 ✓ tests/clinic/ui/ui-api-client-codes.test.js (17 tests) 12ms
 ✓ tests/clinic/ui/workflow-actions-v8-130.test.js (4 tests) 8ms
 ✓ tests/clinic/ui/recorder-only.test.js (10 tests) 85ms
 ✓ tests/clinic/ui/history-labels.test.js (3 tests) 6ms
 ✓ tests/clinic/ui/list-safe-headings.test.js (4 tests) 7ms
 ✓ tests/clinic/ui/dictation-choices.test.js (3 tests) 8ms
 ✓ tests/clinic/ui/asr-consent-v8.test.js (4 tests) 8ms
 ✓ tests/clinic/ui/correction-player-position.test.js (5 tests) 7ms
 ✓ tests/clinic/ui/arbeitsseiten-v8.test.js (21 tests) 15ms
 ✓ tests/clinic/ui/correction-constituents-v8.test.js (2 tests) 8ms
 ✓ tests/clinic/ui/clinic-recording-formats.test.js (1 test) 3ms
 ✓ tests/clinic/ui/compose-command-catalog.test.js (1 test) 5ms
 ✓ tests/clinic/ui/par-worklist-search.test.js (4 tests) 12ms
 ✓ tests/clinic/ui/list-references.test.js (4 tests) 13ms
 ✓ tests/clinic/ui/no-auto-open-last-recording.test.js (3 tests) 26ms
 ✓ tests/clinic/ui/par-worklist-refresh.test.js (3 tests) 26ms
 ✓ tests/clinic/ui/par-source-boundary.test.js (8 tests) 16ms
 ✓ tests/clinic/ui/neu-one-button.test.js (3 tests) 25ms
 ✓ tests/clinic/ui/par-asr-skip.test.js (4 tests) 30ms
 ✓ tests/clinic/ui/v8-peaks-wiring.test.js (4 tests) 17ms
 ✓ tests/clinic/ui/discovery.test.js (2 tests) 3ms
 ✓ tests/clinic/ui/par-recognition-choice.test.js (2 tests) 16ms
 ✓ tests/clinic/ui/processing-state.test.js (6 tests) 7ms
 ✓ tests/clinic/ui/v8-small-fixes.test.js (3 tests) 15ms
 ✓ tests/clinic/ui/recordings-text-pruefen.test.js (1 test) 5ms
 ✓ tests/clinic/ui/session-transport-ui.test.js (8 tests) 19ms
 Test Files  145 passed (145)
      Tests  2038 passed (2038)
   Start at  19:02:30
   Duration  3.94s (transform 22.50s, setup 0ms, collect 92.25s, tests 6.40s, environment 32ms, prepare 16.42s)
```


### Gezielte Python-Prüfung

```sh
rtk venv/bin/python -m pytest tests/clinic/browser/test_adm_active_pool_browser.py tests/clinic/browser/test_mobile_recorder_only.py tests/clinic/browser/test_v8_139_processing.py tests/clinic/browser/test_v8_header_menus.py tests/clinic/browser/test_v8_recorder_adapter.py tests/clinic/browser/test_wfb_archive_projection.py tests/clinic/browser/test_wfb_delete_request_flow.py tests/clinic/test_admin_system_navigation.py tests/clinic/test_archive.py tests/clinic/test_config_profiles.py tests/clinic/test_dictation_summary.py tests/clinic/test_german_defaults.py tests/clinic/test_job_failed_on_recording_failed.py tests/clinic/test_job_lease.py tests/clinic/test_job_queue_owner.py tests/clinic/test_llm_decoupling.py tests/clinic/test_mock_kis.py tests/clinic/test_original_audio_right.py tests/clinic/test_par_kis_addendum_fixtures.py tests/clinic/test_par_kis_delivery_off.py tests/clinic/test_par_local_training_provider.py tests/clinic/test_recording_type_access.py tests/clinic/test_s01_id_channels.py tests/clinic/test_s01_review_findings.py tests/clinic/test_s01_routes.py tests/clinic/test_sa56_retired_index_jobs.py tests/clinic/test_summary_de_prompts.py tests/clinic/test_task_models.py tests/clinic/test_transcript_no_speaker_label.py tests/clinic/test_wfb_delete_request.py tests/clinic/test_wfb_finished_retention.py tests/clinic/test_whisper_segments.py tests/clinic/test_wp_admin_dictations_access.py tests/clinic/test_wp_asr_engine_race.py tests/clinic/test_wp_asr_engine_wire.py tests/clinic/test_wp_asr_profiles_api.py tests/clinic/test_wp_audit_retention_wire.py tests/clinic/test_wp_categories_api.py tests/clinic/test_wp_clinic_manifest.py tests/clinic/test_wp_commands_api.py tests/clinic/test_wp_entra_link_intent.py tests/clinic/test_wp_identity_operator_cli.py tests/clinic/test_wp_ldap_profile.py tests/clinic/test_wp_models_integration.py tests/clinic/test_wp_models_workflow.py tests/clinic/test_wp_mount_admin.py tests/clinic/test_wp_mount_resources.py tests/clinic/test_wp_regex_api.py tests/clinic/test_wp_statistics_access.py tests/clinic/test_wp_statistics_csv.py tests/clinic/test_wp_statistics_csv_route.py tests/clinic/test_wp_tag_read_policy.py tests/clinic/test_wp_tag_write_policy.py tests/clinic/test_wp_templates_api.py tests/clinic/test_wp_training_manifest.py tests/clinic/test_wp_training_runner.py tests/clinic/test_wp_training_schedule.py tests/clinic/test_wp_v8_118_login_layout.py tests/clinic/test_wp_v8_admin_followups.py tests/clinic/test_wp_v8_admin_mount.py tests/clinic/test_wp_v8_admin_unify.py tests/clinic/test_wp_v8_asr_links_ingest.py tests/clinic/test_wp_v8_clinic_job_handlers.py tests/clinic/test_wp_v8_roles_report.py tests/clinic/test_wp_v8_training_routes.py tests/clinic/test_wp_v8_upstream_lockdown.py tests/clinic/test_wp_vocabulary_api.py tests/clinic/test_wp_vocabulary_review_api.py tests/clinic/test_wp_workflow_job_wire.py tests/e2e/test_app_dialog_ui.py tests/e2e/test_audit_log_ui.py tests/e2e/test_browser_smoke.py tests/e2e/test_group_permission_ui.py tests/e2e/test_image_smoke.py tests/e2e/test_keyboard_shortcuts_ui.py tests/e2e/test_service_worker_ui.py tests/test_admin_and_bulk_tag_authz.py tests/test_admin_hotwords_and_bugfixes.py tests/test_admin_last_active.py tests/test_admin_stats.py tests/test_admin_username_length.py tests/test_admin_users_sort.py tests/test_api_v1_scope_coverage.py tests/test_api_v1_search.py tests/test_api_v1_speaker_contacts.py tests/test_api_v1_users_me.py tests/test_asr_async_jobs.py tests/test_audit_log_admin.py tests/test_audit_log_core.py tests/test_audit_log_coverage.py tests/test_audit_log_recordings.py tests/test_cov_admin.py tests/test_cov_job_queue.py tests/test_cov_llm.py tests/test_cov_processing.py tests/test_cov_recordings_download_authz.py tests/test_cov_recordings_read.py tests/test_cov_retention.py tests/test_date_fixes.py tests/test_diarization_label_normalization.py tests/test_empty_summary_reply.py tests/test_finish_processing.py tests/test_folder_writes.py tests/test_folders_groups_authz.py tests/test_generic_speaker_cleanup.py tests/test_generic_speaker_labels.py tests/test_group_creation_permission.py tests/test_group_member_lookup.py tests/test_job_cancel.py tests/test_keyless_llm.py tests/test_lifecycle_webhooks.py tests/test_llm_extra_body.py tests/test_llm_messages_unchanged.py tests/test_llm_temperatures.py tests/test_local_dates_in_text.py tests/test_log_content.py tests/test_log_file_names.py tests/test_login_lock.py tests/test_nested_folders.py tests/test_new_user_theme.py tests/test_page_assets.py tests/test_prefix_cache_prompts.py tests/test_prompt_resolution.py tests/test_prompt_variables_integration.py tests/test_provider_task_resume.py tests/test_queue_progress.py tests/test_recording_changes.py tests/test_regenerate_summary_prompt.py tests/test_rtl_text.py tests/test_server_i18n.py tests/test_session_and_token_policy.py tests/test_session_hint_markup.py tests/test_sign_in_revocation.py tests/test_speaker_assignment.py tests/test_speaker_merge_renames.py tests/test_storage_quota.py tests/test_summary_notes.py tests/test_system_info_authz.py tests/test_title_prompt.py tests/test_transcript_shape_and_links.py tests/test_transcript_template_header_vtt.py tests/test_transcript_template_rendering.py tests/test_transcription_deleted_recording.py tests/test_ui_theme_slots.py tests/test_ui_themes.py tests/test_ui_themes_shipped.py tests/test_unified_header.py tests/test_user_cascade_delete.py tests/test_webhooks_v2.py tests/test_word_download_helpers.py tests/test_word_downloads_unchanged.py tests/test_worker_transactions.py -q -p no:cacheprovider -n 4 --dist loadfile --timeout=180
```

Exitcode 0

```text
bringing up nodes...
bringing up nodes...

........................................................................ [  1%]
........................................................................ [  3%]
........................................................................ [  5%]
........................................................................ [  7%]
........................................................................ [  9%]
........................................................................ [ 11%]
........................................................................ [ 13%]
........................................................................ [ 15%]
........................................................................ [ 16%]
........................................................................ [ 18%]
........................................................................ [ 20%]
........................................................................ [ 22%]
........................................................................ [ 24%]
........................................................................ [ 26%]
........................................................................ [ 28%]
........................................................................ [ 30%]
........................................................................ [ 32%]
........................................................................ [ 33%]
........................................................................ [ 35%]
........................................................................ [ 37%]
........................................................................ [ 39%]
........................................................................ [ 41%]
........................................................................ [ 43%]
........................................................................ [ 45%]
........................................................................ [ 47%]
........................................................................ [ 48%]
........................................................................ [ 50%]
........................................................................ [ 52%]
........................................................................ [ 54%]
........................................................................ [ 56%]
........................................................................ [ 58%]
........................................................................ [ 60%]
........................................................................ [ 62%]
........................................................................ [ 64%]
...................................................................sssss [ 65%]
ssssssssssssssssssssssss................................................ [ 67%]
........................................................................ [ 69%]
........................................................................ [ 71%]
........................................................................ [ 73%]
........................................................................ [ 75%]
........................................................................ [ 77%]
........................................................................ [ 79%]
........................................................................ [ 81%]
................................................................ssssssss [ 82%]
sssssss................................................................. [ 84%]
........................................................................ [ 86%]
...........................................ssssssssss................... [ 88%]
........................................................................ [ 90%]
........................................................................ [ 92%]
........................................................................ [ 94%]
....ssssssssssss........................................................ [ 96%]
........................................................................ [ 97%]
.................sss......................................s............. [ 99%]
.....                                                                    [100%]ℹ️  Auto-deletion: Disabled (set ENABLE_AUTO_DELETION=true to enable)
ℹ️  User deletion: Enabled (all users can delete their recordings)
ℹ️  Video retention: Disabled (video uploads extract audio only)
2026-11-29 19:09:19,146 - src.utils.proxy - WARNING - X-Forwarded-For/-Proto/-Host are trusted from any client (TRUSTED_PROXY_HOPS=1, TRUSTED_PROXIES unset). Behind a reverse proxy, set TRUSTED_PROXIES to its address or network; with no proxy in front of Speakr, set TRUSTED_PROXY_HOPS=0.
2026-11-29 19:09:19,146 - src.app - INFO - Session cookies are NOT marked Secure. Set SESSION_COOKIE_SECURE=true for production HTTPS deployments.
2026-11-29 19:09:19,180 - src.services.llm - INFO - LLM client configured: read_timeout=600s, connect_timeout=30.0s, write_timeout=30.0s, max_retries=2
2026-11-29 19:09:19,474 - src.services.job_queue - INFO - FairJobQueue initialized: 0 transcription workers, 0 summary workers
2026-11-29 19:09:20,535 - src.app - INFO - SQLite WAL mode enabled for better concurrency
2026-11-29 19:09:20,535 - src.app - INFO - Removed world read access from /tmp/speakr_pytest_8xx883rn/test.db
2026-11-29 19:09:20,678 - src.app - INFO - Applied one-shot migration '0002_backfill_recording_updated_at'
2026-11-29 19:09:20,706 - src.app - INFO - Updated order values for 0 existing tag associations
2026-11-29 19:09:20,707 - src.app - INFO - meeting_date already in DATETIME format, skipping migration
2026-11-29 19:09:20,713 - src.app - INFO - Created unique index ix_user_sso_subject on user.sso_subject
2026-11-29 19:09:20,715 - src.app - INFO - Created index ix_recording_user_file_hash on recording (user_id, file_hash)
2026-11-29 19:09:20,724 - src.app - INFO - Applied one-shot migration 'v8_146_notice_handoff'
2026-11-29 19:09:20,726 - src.app - INFO - Initialized default transcript_length_limit setting
2026-11-29 19:09:20,727 - src.app - INFO - Initialized default default_storage_quota_mb setting
2026-11-29 19:09:20,728 - src.app - INFO - Initialized default max_file_size_mb setting
2026-11-29 19:09:20,729 - src.app - INFO - Initialized default login_max_failed_attempts setting
2026-11-29 19:09:20,730 - src.app - INFO - Initialized default login_lockout_minutes setting
2026-11-29 19:09:20,732 - src.app - INFO - Initialized default max_audio_only_video_size_mb setting
2026-11-29 19:09:20,733 - src.app - INFO - Initialized default asr_timeout_seconds setting
2026-11-29 19:09:20,734 - src.app - INFO - Initialized admin_default_summary_prompt setting
2026-11-29 19:09:20,735 - src.app - INFO - Initialized admin_default_title_prompt setting
2026-11-29 19:09:20,736 - src.app - INFO - Initialized admin_default_contextual_speaker_prompt setting
2026-11-29 19:09:20,737 - src.app - INFO - Initialized recording_disclaimer setting
2026-11-29 19:09:20,738 - src.app - INFO - Initialized upload_disclaimer setting
2026-11-29 19:09:20,739 - src.app - INFO - Initialized custom_banner setting
2026-11-29 19:09:20,740 - src.app - INFO - Initialized disable_auto_summarization setting
2026-11-29 19:09:20,740 - src.app - INFO - Initialized disable_auto_translation setting
2026-11-29 19:09:20,741 - src.app - INFO - Initialized admin_default_hotwords setting
2026-11-29 19:09:20,742 - src.app - INFO - Initialized admin_default_initial_prompt setting
2026-11-29 19:09:20,743 - src.app - INFO - Initialized enable_folders setting
2026-11-29 19:09:20,744 - src.app - INFO - Initialized default_timezone setting
2026-11-29 19:09:20,745 - src.app - INFO - Initialized permission_create_groups setting
2026-11-29 19:09:20,745 - src.app - INFO - Initialized audit_log_notice_dismissed setting
2026-11-29 19:09:20,746 - src.app - INFO - Initialized users_can_delete setting
2026-11-29 19:09:20,747 - src.app - INFO - Initialized enable_auto_deletion setting
2026-11-29 19:09:20,748 - src.app - INFO - Initialized global_retention_days setting
2026-11-29 19:09:20,749 - src.app - INFO - Initialized deletion_mode setting
2026-11-29 19:09:20,749 - src.app - INFO - Initialized recording_tombstone_days setting
2026-11-29 19:09:20,750 - src.app - INFO - Initialized video_retention setting
2026-11-29 19:09:20,751 - src.app - INFO - Initialized video_passthrough_asr setting
2026-11-29 19:09:20,752 - src.app - INFO - Initialized asr_async_jobs setting
2026-11-29 19:09:20,752 - src.app - INFO - Initialized help_center_url setting
2026-11-29 19:09:20,753 - src.app - INFO - Initialized help_center_label setting
2026-11-29 19:09:20,754 - src.app - INFO - Initialized default_ui_theme setting
2026-11-29 19:09:20,755 - src.app - INFO - Initialized default_color_scheme setting
2026-11-29 19:09:20,756 - src.app - INFO - Initialized default_audio_player_position setting
2026-11-29 19:09:20,756 - src.app - INFO - Initialized max_concurrent_uploads setting
2026-11-29 19:09:20,757 - src.app - INFO - Initialized session_idle_timeout_minutes setting
2026-11-29 19:09:20,758 - src.app - INFO - Initialized api_query_tokens_enabled setting
2026-11-29 19:09:20,759 - src.app - INFO - Initialized sso_api_tokens_enabled setting
2026-11-29 19:09:20,759 - src.app - INFO - Initialized sso_api_allowed_clients setting
2026-11-29 19:09:20,760 - src.app - INFO - Initialized sso_api_exchange_clients setting
2026-11-29 19:09:20,761 - src.app - INFO - Initialized sso_api_scopes setting
2026-11-29 19:09:20,762 - src.app - INFO - Initialized sso_api_client_scopes setting
2026-11-29 19:09:20,763 - src.app - INFO - Initialized sso_api_client_names setting
2026-11-29 19:09:20,763 - src.app - INFO - Initialized audit_log_enabled setting
2026-11-29 19:09:20,764 - src.app - INFO - Initialized audit_log_retention_days setting
2026-11-29 19:09:20,765 - src.app - INFO - Initialized audit_log_store_ip setting
2026-11-29 19:09:20,766 - src.app - INFO - Initialized audit_log_record_views setting
2026-11-29 19:09:20,772 - src.app - INFO - Applied one-shot migration '0001_normalize_transcription_language'
2026-11-29 19:09:20,776 - src.app - INFO - Linked transcript speakers to saved speakers in 0 recording(s)
2026-11-29 19:09:20,776 - src.app - INFO - Applied one-shot migration '0003_link_transcript_speakers'
2026-11-29 19:09:20,777 - src.app - INFO - Applied one-shot migration '0004_remove_orphaned_speaker_rows'
2026-11-29 19:09:20,777 - src.app - INFO - Applied one-shot migration '0005_clear_stale_session_links'
2026-11-29 19:09:20,778 - src.app - INFO - Applied one-shot migration '0006_folder_group_name_index'
2026-11-29 19:09:20,782 - src.app - INFO - Applied one-shot migration '0008_remove_generic_speaker_labels'
2026-11-29 19:09:20,782 - src.app - INFO - Applied one-shot migration '0010_clear_ended_session_text'
2026-11-29 19:09:20,788 - src.app - INFO - LLM client initialized:  / 
2026-11-29 19:09:20,788 - src.app - INFO - === Speakr v0.11.1 Starting Up ===
2026-11-29 19:09:20,794 - src.services.transcription.registry - INFO - Initialized transcription connector: openai_whisper
2026-11-29 19:09:20,794 - src.services.transcription.registry - INFO - Capabilities: ['INITIAL_PROMPT', 'CHUNKING', 'LANGUAGE_DETECTION', 'HOTWORDS', 'TIMESTAMPS']
2026-11-29 19:09:20,794 - src.app - INFO - Transcription connector initialized: openai_whisper
2026-11-29 19:09:20,794 - src.app - INFO - Connector capabilities: ['INITIAL_PROMPT', 'CHUNKING', 'LANGUAGE_DETECTION', 'HOTWORDS', 'TIMESTAMPS']
2026-11-29 19:09:20,794 - src.app - INFO - Speaker diarization: NOT AVAILABLE (connector does not support it)
2026-11-29 19:09:20,833 - src.app - INFO - Set MAX_CONTENT_LENGTH to 1000MB (max_file_size_mb=250, max_audio_only_video_size_mb=1000)
2026-11-29 19:09:20,833 - src.app - INFO - Singleton 'speakr.job_queue_owner': this process holds it
2026-11-29 19:09:20,838 - src.services.job_queue - INFO - Started 0 transcription workers, 0 summary workers, and 0 convert workers
2026-11-29 19:09:20,845 - src.app - INFO - Job queues started: transcription (0 workers, 0 queued), summary (0 workers, 0 queued), convert (0 workers, 0 queued)
2026-11-29 19:09:20,845 - src.app - INFO - Singleton 'speakr.auto_deletion_owner': this process holds it
2026-11-29 19:09:20,845 - src.app - INFO - Archival scheduler started - will run daily at 2:00 AM
2026-11-29 19:09:20,845 - src.app - INFO - Archival scheduler initialized - running daily at 2:00 AM
2026-11-29 19:09:20,845 - src.app - INFO - Next archival scheduled for: 2026-11-30 02:00:00 (in 6.8 hours)
2026-11-29 19:09:20,845 - src.app - INFO - Singleton 'speakr.session_cleanup_owner': this process holds it
2026-11-29 19:09:20,846 - src.app - INFO - Recording-session cleanup scheduler started (interval=3600s)
2026-11-29 19:09:20,846 - src.app - INFO - ✅ Recording-session cleanup scheduler initialized
2026-11-29 19:09:20,846 - src.app - INFO - Singleton 'speakr.voice_embedding_check_owner': this process holds it
2026-11-29 19:09:20,846 - src.app - INFO - Voice embedding check disabled (DISABLE_VOICE_EMBEDDING_CHECK=true)

=============================== warnings summary ===============================
tests/test_cov_retention.py: 32 warnings
  /nvmetank1/projects/speakr/.claude/worktrees/wave-sa/tests/test_cov_retention.py:52: SAWarning: Cannot correctly sort tables; there are unresolvable cycles between tables "naming_template, transcript_template, user", which is usually caused by mutually dependent foreign key constraints.  Foreign key constraints involving these tables will not be considered; this warning may raise an error in a future release.
    t.name for t in db.metadata.sorted_tables

tests/test_cov_retention.py: 32 warnings
  /nvmetank1/projects/speakr/.claude/worktrees/wave-sa/tests/test_cov_retention.py:59: SAWarning: Cannot correctly sort tables; there are unresolvable cycles between tables "naming_template, transcript_template, user", which is usually caused by mutually dependent foreign key constraints.  Foreign key constraints involving these tables will not be considered; this warning may raise an error in a future release.
    for table in reversed(db.metadata.sorted_tables):

tests/test_api_v1_users_me.py::test_users_me_includes_group_memberships
  /nvmetank1/projects/speakr/.claude/worktrees/wave-sa/tests/test_api_v1_users_me.py:87: SAWarning: DELETE statement on table 'group_membership' expected to delete 1 row(s); 0 were matched.  Please set confirm_deleted_rows=False within the mapper configuration to prevent this warning.
    db.session.commit()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
3751 passed, 70 skipped, 65 warnings in 381.98s (0:06:21)
```


### Spezifikations- und Manifestprüfung

```sh
rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec
```

Exitcode 0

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


### Gezielter Admin-Nachlauf

```sh
rtk venv/bin/python -m pytest tests/clinic/test_wp_v8_admin_unify.py tests/clinic/test_admin_system_navigation.py -q -p no:cacheprovider -n 4 --dist loadfile --timeout=180
```

Exitcode 0

```text
bringing up nodes...
bringing up nodes...

..........                                                               [100%]ℹ️  Auto-deletion: Disabled (set ENABLE_AUTO_DELETION=true to enable)
ℹ️  User deletion: Enabled (all users can delete their recordings)
ℹ️  Video retention: Disabled (video uploads extract audio only)
2026-11-29 19:01:27,269 - src.utils.proxy - WARNING - X-Forwarded-For/-Proto/-Host are trusted from any client (TRUSTED_PROXY_HOPS=1, TRUSTED_PROXIES unset). Behind a reverse proxy, set TRUSTED_PROXIES to its address or network; with no proxy in front of Speakr, set TRUSTED_PROXY_HOPS=0.
2026-11-29 19:01:27,269 - src.app - INFO - Session cookies are NOT marked Secure. Set SESSION_COOKIE_SECURE=true for production HTTPS deployments.
2026-11-29 19:01:27,311 - src.services.llm - INFO - LLM client configured: read_timeout=600s, connect_timeout=30.0s, write_timeout=30.0s, max_retries=2
2026-11-29 19:01:27,651 - src.services.job_queue - INFO - FairJobQueue initialized: 0 transcription workers, 0 summary workers
2026-11-29 19:01:28,589 - src.app - INFO - SQLite WAL mode enabled for better concurrency
2026-11-29 19:01:28,589 - src.app - INFO - Removed world read access from /tmp/speakr_pytest_dcvdf042/test.db
2026-11-29 19:01:28,732 - src.app - INFO - Applied one-shot migration '0002_backfill_recording_updated_at'
2026-11-29 19:01:28,756 - src.app - INFO - Updated order values for 0 existing tag associations
2026-11-29 19:01:28,756 - src.app - INFO - meeting_date already in DATETIME format, skipping migration
2026-11-29 19:01:28,761 - src.app - INFO - Created unique index ix_user_sso_subject on user.sso_subject
2026-11-29 19:01:28,763 - src.app - INFO - Created index ix_recording_user_file_hash on recording (user_id, file_hash)
2026-11-29 19:01:28,770 - src.app - INFO - Applied one-shot migration 'v8_146_notice_handoff'
2026-11-29 19:01:28,772 - src.app - INFO - Initialized default transcript_length_limit setting
2026-11-29 19:01:28,772 - src.app - INFO - Initialized default default_storage_quota_mb setting
2026-11-29 19:01:28,773 - src.app - INFO - Initialized default max_file_size_mb setting
2026-11-29 19:01:28,774 - src.app - INFO - Initialized default login_max_failed_attempts setting
2026-11-29 19:01:28,775 - src.app - INFO - Initialized default login_lockout_minutes setting
2026-11-29 19:01:28,776 - src.app - INFO - Initialized default max_audio_only_video_size_mb setting
2026-11-29 19:01:28,777 - src.app - INFO - Initialized default asr_timeout_seconds setting
2026-11-29 19:01:28,778 - src.app - INFO - Initialized admin_default_summary_prompt setting
2026-11-29 19:01:28,779 - src.app - INFO - Initialized admin_default_title_prompt setting
2026-11-29 19:01:28,780 - src.app - INFO - Initialized admin_default_contextual_speaker_prompt setting
2026-11-29 19:01:28,781 - src.app - INFO - Initialized recording_disclaimer setting
2026-11-29 19:01:28,782 - src.app - INFO - Initialized upload_disclaimer setting
2026-11-29 19:01:28,783 - src.app - INFO - Initialized custom_banner setting
2026-11-29 19:01:28,783 - src.app - INFO - Initialized disable_auto_summarization setting
2026-11-29 19:01:28,784 - src.app - INFO - Initialized disable_auto_translation setting
2026-11-29 19:01:28,785 - src.app - INFO - Initialized admin_default_hotwords setting
2026-11-29 19:01:28,786 - src.app - INFO - Initialized admin_default_initial_prompt setting
2026-11-29 19:01:28,787 - src.app - INFO - Initialized enable_folders setting
2026-11-29 19:01:28,788 - src.app - INFO - Initialized default_timezone setting
2026-11-29 19:01:28,789 - src.app - INFO - Initialized permission_create_groups setting
2026-11-29 19:01:28,790 - src.app - INFO - Initialized audit_log_notice_dismissed setting
2026-11-29 19:01:28,790 - src.app - INFO - Initialized users_can_delete setting
2026-11-29 19:01:28,791 - src.app - INFO - Initialized enable_auto_deletion setting
2026-11-29 19:01:28,792 - src.app - INFO - Initialized global_retention_days setting
2026-11-29 19:01:28,793 - src.app - INFO - Initialized deletion_mode setting
2026-11-29 19:01:28,794 - src.app - INFO - Initialized recording_tombstone_days setting
2026-11-29 19:01:28,794 - src.app - INFO - Initialized video_retention setting
2026-11-29 19:01:28,795 - src.app - INFO - Initialized video_passthrough_asr setting
2026-11-29 19:01:28,796 - src.app - INFO - Initialized asr_async_jobs setting
2026-11-29 19:01:28,797 - src.app - INFO - Initialized help_center_url setting
2026-11-29 19:01:28,798 - src.app - INFO - Initialized help_center_label setting
2026-11-29 19:01:28,799 - src.app - INFO - Initialized default_ui_theme setting
2026-11-29 19:01:28,799 - src.app - INFO - Initialized default_color_scheme setting
2026-11-29 19:01:28,800 - src.app - INFO - Initialized default_audio_player_position setting
2026-11-29 19:01:28,801 - src.app - INFO - Initialized max_concurrent_uploads setting
2026-11-29 19:01:28,802 - src.app - INFO - Initialized session_idle_timeout_minutes setting
2026-11-29 19:01:28,803 - src.app - INFO - Initialized api_query_tokens_enabled setting
2026-11-29 19:01:28,804 - src.app - INFO - Initialized sso_api_tokens_enabled setting
2026-11-29 19:01:28,805 - src.app - INFO - Initialized sso_api_allowed_clients setting
2026-11-29 19:01:28,806 - src.app - INFO - Initialized sso_api_exchange_clients setting
2026-11-29 19:01:28,806 - src.app - INFO - Initialized sso_api_scopes setting
2026-11-29 19:01:28,807 - src.app - INFO - Initialized sso_api_client_scopes setting
2026-11-29 19:01:28,808 - src.app - INFO - Initialized sso_api_client_names setting
2026-11-29 19:01:28,809 - src.app - INFO - Initialized audit_log_enabled setting
2026-11-29 19:01:28,810 - src.app - INFO - Initialized audit_log_retention_days setting
2026-11-29 19:01:28,811 - src.app - INFO - Initialized audit_log_store_ip setting
2026-11-29 19:01:28,812 - src.app - INFO - Initialized audit_log_record_views setting
2026-11-29 19:01:28,819 - src.app - INFO - Applied one-shot migration '0001_normalize_transcription_language'
2026-11-29 19:01:28,825 - src.app - INFO - Linked transcript speakers to saved speakers in 0 recording(s)
2026-11-29 19:01:28,825 - src.app - INFO - Applied one-shot migration '0003_link_transcript_speakers'
2026-11-29 19:01:28,826 - src.app - INFO - Applied one-shot migration '0004_remove_orphaned_speaker_rows'
2026-11-29 19:01:28,826 - src.app - INFO - Applied one-shot migration '0005_clear_stale_session_links'
2026-11-29 19:01:28,827 - src.app - INFO - Applied one-shot migration '0006_folder_group_name_index'
2026-11-29 19:01:28,832 - src.app - INFO - Applied one-shot migration '0008_remove_generic_speaker_labels'
2026-11-29 19:01:28,833 - src.app - INFO - Applied one-shot migration '0010_clear_ended_session_text'
2026-11-29 19:01:28,840 - src.app - INFO - LLM client initialized:  / 
2026-11-29 19:01:28,840 - src.app - INFO - === Speakr v0.11.1 Starting Up ===
2026-11-29 19:01:28,846 - src.services.transcription.registry - INFO - Initialized transcription connector: openai_whisper
2026-11-29 19:01:28,846 - src.services.transcription.registry - INFO - Capabilities: ['HOTWORDS', 'LANGUAGE_DETECTION', 'TIMESTAMPS', 'CHUNKING', 'INITIAL_PROMPT']
2026-11-29 19:01:28,846 - src.app - INFO - Transcription connector initialized: openai_whisper
2026-11-29 19:01:28,847 - src.app - INFO - Connector capabilities: ['HOTWORDS', 'LANGUAGE_DETECTION', 'TIMESTAMPS', 'CHUNKING', 'INITIAL_PROMPT']
2026-11-29 19:01:28,847 - src.app - INFO - Speaker diarization: NOT AVAILABLE (connector does not support it)
2026-11-29 19:01:28,886 - src.app - INFO - Set MAX_CONTENT_LENGTH to 1000MB (max_file_size_mb=250, max_audio_only_video_size_mb=1000)
2026-11-29 19:01:28,886 - src.app - INFO - Singleton 'speakr.job_queue_owner': this process holds it
2026-11-29 19:01:28,891 - src.services.job_queue - INFO - Started 0 transcription workers, 0 summary workers, and 0 convert workers
2026-11-29 19:01:28,899 - src.app - INFO - Job queues started: transcription (0 workers, 0 queued), summary (0 workers, 0 queued), convert (0 workers, 0 queued)
2026-11-29 19:01:28,899 - src.app - INFO - Singleton 'speakr.auto_deletion_owner': this process holds it
2026-11-29 19:01:28,899 - src.app - INFO - Archival scheduler started - will run daily at 2:00 AM
2026-11-29 19:01:28,899 - src.app - INFO - Archival scheduler initialized - running daily at 2:00 AM
2026-11-29 19:01:28,899 - src.app - INFO - Next archival scheduled for: 2026-11-30 02:00:00 (in 7.0 hours)
2026-11-29 19:01:28,900 - src.app - INFO - Singleton 'speakr.session_cleanup_owner': this process holds it
2026-11-29 19:01:28,900 - src.app - INFO - Recording-session cleanup scheduler started (interval=3600s)
2026-11-29 19:01:28,900 - src.app - INFO - ✅ Recording-session cleanup scheduler initialized
2026-11-29 19:01:28,900 - src.app - INFO - Singleton 'speakr.voice_embedding_check_owner': this process holds it
2026-11-29 19:01:28,900 - src.app - INFO - Voice embedding check disabled (DISABLE_VOICE_EMBEDDING_CHECK=true)

10 passed in 26.81s
```


### Gezielter Queue- und Retry-Nachlauf

```sh
rtk venv/bin/python -m pytest tests/test_empty_summary_reply.py tests/test_cov_job_queue.py -q -p no:cacheprovider -n 4 --dist loadfile --timeout=180
```

Exitcode 0

```text
bringing up nodes...
bringing up nodes...

........................................................................ [ 69%]
................................                                         [100%]
104 passed in 5.79s
```


### Vorherige Läufe

Die vorangegangenen Läufe sind durch die dokumentierten Korrekturen und die abschliessenden Prüfungen abgelöst.

- Erster Python-Lauf mit fehlerhaftem Archiv-Routenmodul. Rohlog `/tmp/ploudrli-wave-sa-pytest.log`.

  `75 failed, 3439 passed, 70 skipped, 65 warnings, 237 errors in 169.24s (0:02:49)`

- Zweiter Python-Lauf vor den Korrekturen für Verwaltung und Versand. Rohlog `/tmp/ploudrli-wave-sa-pytest-2.log`.

  `57 failed, 3688 passed, 70 skipped, 65 warnings, 6 errors in 482.02s (0:08:02)`

- Python-Nachlauf der offenen Dateien vor den letzten Admin-Korrekturen. Rohlog `/tmp/ploudrli-wave-sa-pytest-3.log`.

  `18 failed, 229 passed in 352.65s (0:05:52)`

- Gesamter gezielter Python-Lauf vor den beiden letzten Admin-Korrekturen. Rohlog `/tmp/ploudrli-wave-sa-pytest-final.log`.

  `2 failed, 3749 passed, 70 skipped, 65 warnings in 392.78s (0:06:32)`

- Gesamter gezielter Python-Lauf vor der Isolierung des Retry-Tests. Rohlog `/tmp/ploudrli-wave-sa-pytest-verified.log`.

  `1 failed, 3750 passed, 70 skipped, 65 warnings in 390.58s (0:06:30)`


Der Orchestrator führt die vollständige Suite aus. Der Worktree blieb auf dem lokalen Branch.

WP-REPORT: DONE — Sechs Paketstände integriert und gezielte Gates bestanden.
