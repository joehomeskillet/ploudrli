"""Data-only clinic route catalog: worklist, workflow, templates, context, acceptance and output."""

PUBLIC: tuple[str, ...] = ('clinic_keycloak.login_start', 'clinic_keycloak.login_callback')

# Registered by register_clinic_worklist and register_clinic_audio only in clinic mode.
# Handlers authenticate the session, check CSRF on writes and enforce object access
# through the central policy (pool_policy.decide).
AUTH: tuple[str, ...] = (
    # These clinic-only endpoints authenticate the session and check CSRF on writes.
    # Handlers enforce object access. W13 assignment checks site admin or routed pool
    # lead status and pool grants directly, including explicit reassign denies.
    'clinic_worklist.rows',
    'clinic_worklist.open_count',
    'clinic_worklist.own_filters',
    'clinic_worklist.own_filter',
    'clinic_worklist.create_filter',
    'clinic_worklist.update_filter',
    'clinic_worklist.delete_filter',
    'clinic_worklist.own_layout',
    'clinic_columns.own_layout',
    'clinic_workflow.metadata',
    'clinic_workflow.release',
    'clinic_workflow.archive',
    'clinic_workflow.send_preview',
    'clinic_workflow.send',
    'clinic_workflow.recording_take',
    'clinic_workflow.recording_take_preflight',
    'clinic_history.get_history',
    'clinic_history.review_lease',
    'clinic_dictation_detail.get_detail',
    'clinic_dictation_detail.get_review',
    'clinic_dictation_detail.summary',
    # Dictation document (TPL-04): pool policy plus owner-only private types in the handler.
    'clinic_dictation_documents.read_document',
    'clinic_dictation_documents.save_document',
    'clinic_dictation_documents.generate_document',
    'clinic_dictation_documents.download_docx',
    'clinic_dictation_documents.download_mht',
    'clinic_keycloak.connection_status',
    'clinic_keycloak.connection_start',
    'clinic_keycloak.connection_callback',
    'clinic_keycloak.connection_disconnect',
    'clinic_opencloud_export.save',
    'clinic_opencloud_export.status',
    'clinic_opencloud_targets.targets',
    'clinic_opencloud_targets.folders',
    'clinic_context.get_context',
    'clinic_context.post_context',
    'clinic_case.view',
    'clinic_templates.list_templates',
    'clinic_templates.get_template',
    'clinic_templates.get_template_content',
    'clinic_templates.save_template',
    'clinic_templates.assign_template_route',
    'clinic_templates.delete_template',
    'clinic_categories.list_categories',
    'clinic_categories.check_categories',
    'clinic_regex.preview',
    'clinic_regex.apply',
    'clinic_assignment.assign',
    'clinic_assignment.candidates',
    # C8-B1 (Q-WORKLIST-POOL): a Sekretariat member reads and takes an untaken dictation. AUTH: the handlers
    # authenticate the session, check CSRF on the write and decide view, membership and edit themselves.
    'clinic_assignment.take_state',
    'clinic_assignment.take',
    # v8-74: acceptance policy read/publish and the acceptance-state read (P07), mounted by
    # register_clinic_worklist in clinic mode only. All three are AUTH: the handlers authenticate the session,
    # check CSRF on writes and decide the object themselves (policy action 'view'; publishing needs an active
    # site admin and a refusal is audited), so the table does not stand in for them.
    'clinic_acceptance_policy.read',
    'clinic_acceptance_policy.save',
    'clinic_workflow.read_acceptance_state',
    'clinic_clipboard.prepare',
    'clinic_clipboard.outcome',
    'clinic_output.targets',
    'clinic_output.destinations',
    'clinic_output.request_export',
    'clinic_output.download_export',
    'clinic_output.export_status',
    # P-081: the signed-in user's output formats. The handler reads current_user and checks If-Match.
    'clinic_preferences.output',
    'clinic_audio.download_original',
)

ADMIN: tuple[str, ...] = (
    'clinic_keycloak_admin.read_mappings',
    'clinic_keycloak_admin.write_mappings',
    'clinic_opencloud_admin.read_settings',
    'clinic_opencloud_admin.update_settings',
)
