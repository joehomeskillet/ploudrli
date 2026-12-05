"""Data-only clinic route catalog: import agent, device service, web imports and recordings list."""

# Machine principal endpoints: no browser session exists, so the guard lets them through;
# every agent route verifies proxy secret plus certificate fingerprint itself (401 otherwise).
PUBLIC: tuple[str, ...] = (
    # The import agent is a machine principal: no browser session exists, so the guard must let the
    # request through. Every agent route authenticates itself (proxy secret plus certificate
    # fingerprint, 401 otherwise) and the blueprint is CSRF-exempt in the app.
    'clinic_agent.inventory',
    'clinic_agent.intents',
    'clinic_agent.begin',
    'clinic_agent.chunk',
    'clinic_agent.finalize',
    'clinic_agent.receipt',
    'clinic_agent.abort',
    'clinic_agent.outcomes',
    # The device service is a machine principal. Each route checks the proxy secret and the
    # station certificate itself and answers 401 otherwise. The blueprint is CSRF-exempt.
    'clinic_device_service.states',
    'clinic_device_service.jobs',
    'clinic_device_service.claim',
    'clinic_device_service.write_permit',
    'clinic_device_service.result',
    'clinic_device_service.firmware',
    'clinic_device_service.download_firmware',
)

AUTH: tuple[str, ...] = (
    'clinic_recordings.list_recordings',
    'clinic_recordings.list_trash',
    'clinic_recordings.trash_recording',
    'clinic_recordings.restore_recording',
    'clinic_offline.capability',
    'clinic_batch_import.upload',
    'clinic_imports_web.intents',
    'clinic_imports_web.create_intents',
    'clinic_imports_web.device_send',
    'clinic_imports_web.retry_intent',
    'clinic_imports_web.source_cleanup_preview',
    'clinic_imports_web.request_source_cleanup',
    'clinic_imports_web.inventory',
    'clinic_imports_web.devices',
    'clinic_imports_web.firmware',
    'clinic_imports_web.unassigned',
    'clinic_imports_web.assignment_candidates',
    'clinic_imports_web.author_suggestion_view',
    'clinic_imports_web.assign',
    'clinic_imports_web.list_sources',
    'clinic_imports_web.get_source',
    'clinic_imports_web.update_source',
    'clinic_imports_web.create_source',
    'clinic_imports_web.delete_source',
    # Browser mount is /api/admin/clinic/devices. Kinds stay auth for reads and admin for writes.
    'clinic_device_admin.list_devices',
    'clinic_device_admin.get_device',
    'clinic_device_admin.list_device_states',
)

ADMIN: tuple[str, ...] = (
    'clinic_imports_web.retention_preview',
    'clinic_agent_admin.list_agents',
    'clinic_agent_admin.enroll',
    'clinic_agent_admin.set_enabled',
    'clinic_agent_admin.rotate_key',
    'clinic_imports_web.update_firmware',
    'clinic_device_admin.update_device',
    'clinic_device_admin.set_assignments',
    'clinic_device_admin.set_secret',
    'clinic_device_admin.list_profiles',
    'clinic_device_admin.create_profile',
    'clinic_device_admin.update_profile',
    'clinic_device_admin.create_job',
    'clinic_device_admin.cancel_job',
    'clinic_device_admin.release_import',
    'clinic_device_admin.list_stations',
    'clinic_device_admin.register_station',
    'clinic_device_admin.update_station',
    'clinic_device_admin.rotate_station_key',
    'clinic_device_admin.replace_station_certificate',
    'clinic_device_admin.list_firmware_packages',
    'clinic_device_admin.get_firmware_package',
    'clinic_device_admin.upload_firmware_package',
    'clinic_device_admin.approve_firmware_package',
    'clinic_device_admin.withdraw_firmware_package',
)
