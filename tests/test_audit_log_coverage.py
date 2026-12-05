"""Every route that names a recording is audited, or is listed here as not
audited with the reason. The same holds for the routes on which an
administrator reaches recordings of other users without an id in the address
(ADMIN_AUDITED, ADMIN_NOT_AUDITED).

A new route with ``recording_id`` in its address fails this test until it is
given an audit event (``audit.access`` for a read, ``audit.emits`` beside the
``audit.record_in_tx`` call of a change) or is added to NOT_AUDITED. The
tables are the design: change them deliberately. Modelled on
tests/test_api_v1_scope_coverage.py.

The last test is the content rule as a whole: marker strings placed in every
field a user can fill reach no row and no fallback line.
"""

import json
import logging
import re
import struct
import wave
from pathlib import Path

import pytest

from tests.audit_log_support import (  # noqa: E402
    anonymous_client, api_token, app, audit, bearer, client_for, db, make_recording, make_user,
    max_id, remove_users, reset_audit_settings, rows_after,
)
from src.models import AuditEvent, SystemSetting  # noqa: E402

app.config['WTF_CSRF_ENABLED'] = False
app.config['TESTING'] = True

ROOT = Path(__file__).resolve().parent.parent

VIEWED = {'recording.viewed'}
READ = {'recording.content.read'}
MEDIA = {'recording.media.played', 'recording.media.downloaded'}
DOWNLOADED = {'recording.downloaded'}
EDITED = {'recording.edited'}
REPROCESSED = {'recording.reprocessed'}

# endpoint -> the events its route records
AUDITED = {
    # Web interface
    'recordings.get_recording_detail': VIEWED,
    'recordings.get_audio': MEDIA,
    'speakers.get_snippet_audio': {'recording.media.played'},
    'recordings.download_transcript_with_template': DOWNLOADED,
    'recordings.download_summary_word': DOWNLOADED,
    'recordings.download_notes_word': DOWNLOADED,
    'recordings.update_speakers': EDITED,
    'recordings.update_transcript': EDITED,
    'recordings.update_transcription': EDITED,
    'recordings.toggle_deletion_exempt': EDITED,
    'recordings.generate_summary_endpoint': REPROCESSED,
    'recordings.reprocess_transcription': REPROCESSED,
    'recordings.reprocess_summary': REPROCESSED,
    'recordings.regenerate_title': REPROCESSED,
    'recordings.translate_transcription': REPROCESSED,
    # API v1
    'api_v1.get_recording': VIEWED,
    'api_v1.get_transcript': READ,
    'api_v1.get_summary': READ,
    'api_v1.get_notes': READ,
    'api_v1.get_recording_speakers': READ,
    'api_v1.download_audio': MEDIA,
    'api_v1.update_recording': EDITED,
    'api_v1.replace_notes': EDITED,
    'api_v1.replace_summary': EDITED,
    'api_v1.assign_speakers': EDITED,
    'api_v1.start_transcription': REPROCESSED,
    'api_v1.start_summarization': REPROCESSED,
    'api_v1.api_regenerate_title': REPROCESSED,
    'api_v1.delete_recording': {'recording.deleted'},
    'api_v1.delete_recording_audio': {'recording.audio.deleted'},
}

# endpoint -> why no event is recorded
NOT_AUDITED = {
    # Requested on a timer or with every view of a recording; the view itself is recorded
    'recordings.get_recording_status_only': 'status poll (BACKGROUND_ENDPOINTS)',
    'recordings.get_status': 'status poll (BACKGROUND_ENDPOINTS)',
    'api_v1.get_recording_status': 'status of processing, no content',
    'recordings.get_audio_peaks': 'waveform data, requested with every view',
    'recordings.index': 'the page shell; the content is read through get_recording_detail',
    # Organization and personal state, not content
    'recordings.add_tag_to_recording': 'tag assignment',
    'recordings.remove_tag_from_recording': 'tag assignment',
    'recordings.reorder_recording_tags': 'tag order',
    'folders.assign_recording_folder': 'folder assignment',
    'recordings.toggle_inbox': 'personal state of the viewer',
    'recordings.toggle_highlight': 'personal state of the viewer',
    'recordings.toggle_archive': 'personal state of the viewer',
    # Processing helpers that store no content of their own
    'recordings.get_summary_prompt': 'the prompt of the owner, not the recording',
    'recordings.save_summary_prompt_route': 'the prompt of the owner, not the recording',
    'recordings.reset_status': 'resets a stuck status',
    'speakers.get_speaker_suggestions': 'names of saved speakers for the dialog',
    # Later phase: questions to a model about a recording
    'recordings.auto_identify_speakers': 'phase 2, with chat: a suggestion from the model, nothing is stored',
}


def _marks(view):
    """The audit events a view declares, through its decorators."""
    seen = set()
    while view is not None and id(view) not in seen:
        seen.add(id(view))
        events = getattr(view, '_audit_events', None)
        if events:
            return set(events)
        view = getattr(view, '__wrapped__', None)
    return set()


def _recording_routes():
    found = {}
    for rule in app.url_map.iter_rules():
        if 'recording_id' in rule.arguments:
            found[rule.endpoint] = _marks(app.view_functions[rule.endpoint])
    return found


def test_every_route_with_a_recording_id_is_audited_or_listed():
    routes = _recording_routes()
    unknown = sorted(name for name in routes if name not in AUDITED and name not in NOT_AUDITED)
    assert not unknown, f"routes with recording_id that are neither audited nor listed: {unknown}"
    both = sorted(set(AUDITED) & set(NOT_AUDITED))
    assert not both, f"listed twice: {both}"
    gone = sorted((set(AUDITED) | set(NOT_AUDITED)) - set(routes))
    assert not gone, f"listed routes that no longer exist: {gone}"


def test_audited_routes_carry_their_events():
    routes = _recording_routes()
    wrong = {name: (sorted(routes[name]), sorted(events)) for name, events in AUDITED.items()
             if routes.get(name) != set(events)}
    assert not wrong, f"audit marks differ from the table (actual, expected): {wrong}"
    marked = sorted(name for name in NOT_AUDITED if routes.get(name))
    assert not marked, f"listed as not audited but marked: {marked}"


def test_every_reason_is_stated():
    assert all(isinstance(reason, str) and len(reason) > 8 for reason in NOT_AUDITED.values())


# --- Routes on which an administrator reaches recordings of other users ---------
#
# The tables above cover the routes that name one recording in their address.
# An administrator also reaches recordings through routes that name none: a
# run over every recording, a list of ids in the body, a job id. Every view
# that an administrator enters with more rights than a user (its address is
# under /admin, or its body tests is_admin) and that reads or acts on
# recordings is audited, or is listed here with the reason. A view that
# returns a title, a file name or content of a recording of another user
# to an administrator has no place in ADMIN_NOT_AUDITED.

ADMIN_AUDITED = {
    'admin.run_auto_deletion': {'admin.retention.run'},
    'api_v1.batch_delete_recordings': {'recording.deleted'},
    'recordings.delete_job': {'recording.job.canceled'},
}

ADMIN_NOT_AUDITED = {
    'admin.admin_get_users': 'number and size of the recordings per account, no id or title',
    'admin.admin_get_stats': 'counts and sizes of the instance and per account, no id or title',
    'admin.admin_get_stats_overview': 'counts per day and account; the five latest failed recordings by id, '
                                      'account, time and stored error text, no title or file name',
    'admin.get_auto_deletion_stats': 'counts of the retention rules, no id or title',
    'api_v1.get_stats': 'counts; with scope=all the totals of the instance, no id or title',
    'recordings.get_recordings_paginated': 'the own list; is_admin only sets can_delete on own recordings',
}

_RECORDING_DATA = re.compile(r'\bRecording\b|TranscriptChunk|ProcessingJob|\.recordings\b|process_recording_chunks|'
                             r'process_auto_deletion|delete_recording_completely|build_overview')
_ADMIN_GATE = re.compile(r'is_admin|admin_required')
# A title, a file name or text of a recording, read from a row.
_RECORDING_CONTENT = re.compile(
    r'\b(recording|rec|r)\.(title|original_filename|transcription|summary|notes|participants|audio_path)\b')


def _admin_recording_routes():
    """endpoint -> (audit marks, source) of the views described above."""
    import inspect
    found = {}
    for rule in app.url_map.iter_rules():
        if 'recording_id' in rule.arguments:
            continue                      # covered by AUDITED and NOT_AUDITED
        view = app.view_functions[rule.endpoint]
        try:
            source = inspect.getsource(inspect.unwrap(view))
        except (OSError, TypeError):
            continue
        if not ('/admin' in rule.rule or _ADMIN_GATE.search(source)):
            continue
        if _RECORDING_DATA.search(source):
            found[rule.endpoint] = (_marks(view), source)
    return found


def test_every_admin_route_that_reaches_recordings_is_audited_or_listed():
    routes = _admin_recording_routes()
    unknown = sorted(name for name in routes if name not in ADMIN_AUDITED and name not in ADMIN_NOT_AUDITED)
    assert not unknown, f"admin routes that reach recordings and are neither audited nor listed: {unknown}"
    both = sorted(set(ADMIN_AUDITED) & set(ADMIN_NOT_AUDITED))
    assert not both, f"listed twice: {both}"
    gone = sorted((set(ADMIN_AUDITED) | set(ADMIN_NOT_AUDITED)) - set(routes))
    assert not gone, f"listed routes that the scan no longer finds: {gone}"
    wrong = {name: (sorted(routes[name][0]), sorted(events)) for name, events in ADMIN_AUDITED.items()
             if routes[name][0] != set(events)}
    assert not wrong, f"audit marks differ from the table (actual, expected): {wrong}"
    marked = sorted(name for name in ADMIN_NOT_AUDITED if routes[name][0])
    assert not marked, f"listed as not audited but marked: {marked}"
    assert all(isinstance(reason, str) and len(reason) > 8 for reason in ADMIN_NOT_AUDITED.values())


def test_no_view_under_admin_reads_a_title_a_file_name_or_content():
    """Generic admin views must not read recording content, even for a count."""
    import inspect
    reading = []
    for rule in app.url_map.iter_rules():
        if not rule.endpoint.startswith('admin.'):
            continue
        source = inspect.getsource(inspect.unwrap(app.view_functions[rule.endpoint]))
        if _RECORDING_CONTENT.search(source):
            reading.append(rule.endpoint)
    # The statistics of the admin page are built in a service.
    import src.services.admin_stats as admin_stats
    if _RECORDING_CONTENT.search(inspect.getsource(admin_stats)):
        reading.append('src.services.admin_stats')
    assert not reading, sorted(set(reading))


def test_the_auto_deletion_preview_is_gone():
    assert not [rule.rule for rule in app.url_map.iter_rules() if 'auto-deletion/preview' in rule.rule]


def test_every_current_event_of_the_registry_is_recorded_somewhere():
    """Historical event names remain readable, but current ones need an emitter."""
    historical = {
        'admin.user.deleted',        # account hard-delete is refused
        'admin.user.password_set',  # direct password edits use recovery instead
    }
    sources = '\n'.join(path.read_text(encoding='utf-8') for path in (ROOT / 'src').rglob('*.py')
                        if path.name != 'audit.py' or path.parent.name != 'services')
    service = (ROOT / 'src' / 'services' / 'audit.py').read_text(encoding='utf-8')
    registry_end = service.index('EVENT_GROUPS = ')
    after_registry = service[registry_end:]
    missing = []
    for name in audit.EVENTS.keys() - audit.HISTORICAL_EVENTS.keys():
        if f"'{name}'" not in sources and f"'{name}'" not in after_registry:
            missing.append(name)
    assert set(missing) == historical, f"events that nothing records: {missing}"


def test_every_event_is_documented():
    page = (ROOT / 'docs' / 'admin-guide' / 'audit-log.md').read_text(encoding='utf-8')
    missing = [name for name in audit.EVENTS if f'`{name}`' not in page]
    assert not missing, f"events missing from docs/admin-guide/audit-log.md: {missing}"
    for key in ('audit_log_enabled', 'audit_log_retention_days', 'audit_log_store_ip', 'audit_log_record_views'):
        assert f'`{key}`' in page


# --- No content, in rows and in fallback lines ----------------------------------

MARK = 'ZZSENTINELZZ'


@pytest.fixture
def created():
    with app.app_context():
        reset_audit_settings()
        audit.flush()
        audit.reset_memory()
        users = []
        yield users
        audit.flush()
        with audit._lost_lock:
            audit._lost.clear()
        db.session.rollback()
        remove_users(users)


def _wav(tmp_path):
    path = tmp_path / 'audio.wav'
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(8000)
        out.writeframes(struct.pack('<h', 0) * 4000)
    return str(path)


def _tour(owner, reader, recording, token):
    from tests.clinic.clinic_support import csrf_header
    """Reads and changes that carry the marker wherever a user can type."""
    client = client_for(owner)
    base = f'/api/v1/recordings/{recording.id}'
    client.get(f'/api/recordings/{recording.id}')
    client.get(f'/audio/{recording.id}').close()
    # Clinic setup: an original-file download needs an explicit audio_export grant.
    from src.clinic import policy

    def own_audio_export(_user_id):
        return [policy.Grant('own', frozenset({'audio_export'}))]

    policy.register_grant_provider(own_audio_export)
    try:
        client.get(f'/audio/{recording.id}?download=true&name={MARK}').close()
    finally:
        policy._grant_providers.remove(own_audio_export)
    client.get(f'/recording/{recording.id}/download/transcript?format={MARK}')
    client.get(f'/recording/{recording.id}/download/summary?format={MARK}')
    headers = csrf_header(client)
    client.post('/save', headers=headers, json={'id': recording.id, 'title': f'{MARK} title', 'notes': f'{MARK} notes',
                               'summary': f'{MARK} summary', 'participants': f'{MARK} person'})
    client.post(f'/recording/{recording.id}/update_transcription', headers=headers, json={'transcription': f'{MARK} text'})
    client.post('/admin/settings', headers=headers, json={'key': f'{MARK}_key', 'value': f'{MARK} value'})
    client.post('/admin/settings', headers=headers, json={'key': 'help_center_label', 'value': f'{MARK} label'})
    retired = client.post('/api/admin/groups', headers=headers,
                          json={'name': f'{MARK}grp', 'description': f'{MARK} description'})
    assert retired.status_code == 404
    client.get(f'/admin/audit-log?user={MARK}')
    denied = anonymous_client().get(f'{base}/transcript?format=text&q={MARK}', headers=bearer(token))
    assert denied.status_code == 401
    client = client_for(owner)
    client.get(f'{base}/transcript?format=text&q={MARK}')
    headers = csrf_header(client)
    client.patch(base, headers=headers, json={'title': f'{MARK} api title'})
    client.put(f'{base}/notes', headers=headers, json={'notes': f'{MARK} api notes'})
    stranger = anonymous_client()
    stranger.post('/login', headers=csrf_header(stranger), data={'email': f'{MARK}@example.com', 'password': f'{MARK}-Passw0rd!'})
    stranger.post('/login', headers=csrf_header(stranger), data={'email': owner.email, 'password': f'{MARK}-Passw0rd!'})
    client_for(reader).get(f'/recording/{recording.id}/download/notes?x={MARK}')


def test_no_marker_reaches_a_row_or_a_fallback_line(created, tmp_path, monkeypatch, caplog):
    owner = make_user(created, prefix='own', is_admin=True)
    reader = make_user(created, prefix='rdr')
    recording = make_recording(owner, title=f'{MARK} title', original_filename=f'{MARK}.wav',
                               notes=f'{MARK} notes', summary=f'{MARK} summary', participants=f'{MARK} person',
                               transcription=f'[{{"speaker": "SPEAKER_00", "sentence": "{MARK} words", '
                                             f'"start_time": 0, "end_time": 1}}]',
                               audio_path=_wav(tmp_path), mime_type='audio/wav')
    token, _ = api_token(owner, name=f'{MARK} token')
    secrets = [MARK, token, owner.email, reader.email, reader.username]

    # First with a database the writer cannot write: every queued event
    # becomes a fallback line.
    start = max_id()
    real_write = audit._write_batch
    monkeypatch.setattr(audit, 'RETRY_DELAYS', ())
    monkeypatch.setattr(audit, '_write_batch',
                        lambda main, rows: (_ for _ in ()).throw(RuntimeError(f'{MARK} database error')))
    with caplog.at_level(logging.ERROR, logger='speakr.audit'):
        _tour(owner, reader, recording, token)
        assert audit.flush(timeout=20)
    lines = [r.getMessage() for r in caplog.records if r.name == 'speakr.audit']
    fallback = [line for line in lines if line.startswith('AUDIT-FALLBACK ')]
    # Clinic answer: the stock transcript, summary and notes downloads are locked
    # (stock_unversioned_export) and refused before their handler, so they write
    # no recording.downloaded line; the original-file download writes its own.
    assert len(fallback) >= 7, lines
    events_in_lines = {json.loads(line[len('AUDIT-FALLBACK '):])['event'] for line in fallback}
    assert {'recording.viewed', 'recording.media.played', 'recording.media.downloaded',
            'auth.login.failed', 'recording.content.read', 'audit.viewed'} <= events_in_lines
    for line in lines:
        for secret in secrets:
            assert secret not in line, f'{secret!r} in a log line of the audit log'

    # Then with the writer working again, in new time buckets.
    monkeypatch.setattr(audit, '_write_batch', real_write)
    with audit._lost_lock:
        audit._lost.clear()
    audit.reset_memory()
    later = audit.time.time() + 7200
    monkeypatch.setattr(audit, '_epoch', lambda: later)
    recording.title = f'{MARK} title'
    db.session.commit()
    _tour(owner, reader, recording, token)
    from tests.clinic.clinic_support import csrf_header
    client = client_for(owner)
    client.delete(f'/api/v1/recordings/{recording.id}', headers=csrf_header(client))

    rows = rows_after(start)
    names = {row.event for row in rows}
    # Clinic answer: stock downloads and the hard delete are locked
    # (stock_unversioned_export, clinical_user_hard_delete), so the tour writes
    # no recording.downloaded or recording.deleted row.
    assert {'recording.viewed', 'recording.media.played', 'recording.media.downloaded',
            'recording.edited', 'recording.content.read',
            'admin.setting.changed', 'auth.login.failed', 'audit.viewed'} <= names, sorted(names)
    assert not names & {'recording.downloaded', 'recording.deleted'}, sorted(names)
    assert names.isdisjoint(audit.HISTORICAL_EVENTS)
    dump = json.dumps([dict(row.to_dict(), dedup_key=row.dedup_key) for row in rows])
    for secret in secrets:
        assert secret not in dump, f'{secret!r} in an audit row'
    # The only names in the rows of this tour are event names and codes.
    values = [value for row in rows for value in (row.details or {}).values() if isinstance(value, str)]
    assert all(re.fullmatch(r'[a-z0-9_.\- ]{1,40}', value) for value in values), values
    from src.models import Group
    for group in Group.query.filter(Group.name.like(f'{MARK}%')).all():
        db.session.delete(group)
    SystemSetting.query.filter(SystemSetting.key.like(f'{MARK}%')).delete(synchronize_session=False)
    SystemSetting.set_setting('help_center_label', None, None, None)
    db.session.commit()
    assert AuditEvent.query.filter(AuditEvent.id > start).count() == len(rows)


def test_device_admin_markers_never_reach_audit_rows_or_fallback(created, caplog):
    from src.clinic import device_management as dm
    from src.clinic.identity import ClinicAccountPolicy
    from tests.clinic.clinic_support import csrf_header

    owner = make_user(created, prefix='dmown', is_admin=True)
    assignee = make_user(created, prefix='dmasg')
    db.session.add_all([
        ClinicAccountPolicy(user_id=owner.id, status='active'),
        ClinicAccountPolicy(user_id=assignee.id, status='active'),
    ])
    station = dm.ClinicDeviceStation(display_name=f'{MARK}-st', credential_fingerprint='33' * 32)
    db.session.add(station)
    db.session.flush()
    device, _ = dm.record_state(
        station.id, device_type='DPM8000', serial='SYNTH-AUD-1', adapter='simulator',
        settings={}, capabilities={'power_saving': True},
    )
    db.session.commit()

    client = client_for(owner)
    headers = csrf_header(client)
    base = f'/api/admin/clinic/devices/{device.id}'
    secret_pw = f'{MARK}-SecretPw!'
    secrets = [MARK, secret_pw]
    start = max_id()

    try:
        prof = client.post('/api/admin/clinic/devices/profiles', headers=headers, json={
            'name': f'{MARK} profile', 'device_type': 'DPM8000',
            'settings': {'power_saving': {'standby_after_minutes': 5}},
        })
        assert prof.status_code == 201
        profile_id = prof.get_json()['profile_id']
        assert client.patch(f'/api/admin/clinic/devices/stations/{station.id}', headers=headers, json={
            'display_name': f'{MARK} station',
        }).status_code == 200
        assert client.patch(base, headers=headers, json={'label': f'{MARK} label', 'profile_id': profile_id}).status_code == 200
        assert client.put(f'{base}/assignments', headers=headers, json={'kind': 'personal', 'user_ids': [assignee.id]}).status_code == 200
        assert client.put(f'{base}/secret', headers=headers, json={'kind': 'encryption', 'password': secret_pw}).status_code == 403
        job = client.post(f'{base}/jobs', headers=headers, json={'kind': 'apply_settings'})
        assert job.status_code == 201
        assert client.post(f"{base}/jobs/{job.get_json()['job_id']}/cancel", headers=headers).status_code == 200

        rows = rows_after(start)
        assert {'admin.device.changed', 'admin.device.assigned',
                'admin.device.secret_set', 'admin.device.job_created'} <= {r.event for r in rows}
        assert [r.outcome for r in rows if r.event == 'admin.device.secret_set'] == ['denied']
        dump = json.dumps([dict(row.to_dict(), dedup_key=row.dedup_key) for row in rows])
        for secret in secrets:
            assert secret not in dump
            assert secret not in caplog.text
        str_values = [v for row in rows for v in (row.details or {}).values() if isinstance(v, str)]
        assert all(re.fullmatch(r'[a-z0-9_.\- ]{1,40}', value) for value in str_values), str_values
    finally:
        db.session.rollback()
        for model in (dm.ClinicDeviceJob, dm.ClinicDeviceAssignment,
                      dm.ClinicDeviceState, dm.ClinicDevice, dm.ClinicDeviceProfile, dm.ClinicDeviceStation):
            model.query.delete(synchronize_session=False)
        ClinicAccountPolicy.query.filter(ClinicAccountPolicy.user_id.in_([owner.id, assignee.id])).delete(synchronize_session=False)
        db.session.commit()


def test_people_list_markers_never_reach_audit_rows_or_fallback(created, caplog):
    from src.clinic.identity import ClinicAccountPolicy

    owner = make_user(created, prefix='plown', is_admin=True, name=f'{MARK} owner')
    other = make_user(created, prefix='ploth', name=f'{MARK} person')
    db.session.add(ClinicAccountPolicy(user_id=owner.id, status='active'))
    db.session.commit()
    start = max_id()
    try:
        response = client_for(owner).get('/api/clinic/v1/identity/grant-people')
        assert response.status_code == 200
        people = response.get_json()['people']
        assert {owner.id, other.id} <= {person['id'] for person in people}
        rows = rows_after(start, 'clinic.team.people.read')
        assert [(row.actor_user_id, row.details) for row in rows] == [(owner.id, {'count': len(people)})]
        dump = json.dumps([dict(row.to_dict(), dedup_key=row.dedup_key) for row in rows])
        assert MARK not in dump
        assert MARK not in caplog.text
    finally:
        db.session.rollback()
        ClinicAccountPolicy.query.filter_by(user_id=owner.id).delete(synchronize_session=False)
        db.session.commit()


def test_firmware_package_markers_never_reach_audit_rows(created, tmp_path, monkeypatch):
    import io
    from src.clinic import device_management as dm, firmware_catalog
    from src.clinic.identity import ClinicAccountPolicy
    from src.clinic.presets import ClinicPreset
    from src.services.storage import StorageService
    from src.services.storage.factory import StorageSettings
    from tests.clinic.clinic_support import csrf_header

    storage_root = tmp_path / 'fw-storage'
    staging = tmp_path / 'fw-staging'
    storage_root.mkdir()
    staging.mkdir()
    storage = StorageService(StorageSettings(
        backend='local', local_root=str(storage_root), key_prefix='recordings',
        staging_dir=str(staging), presign_ttl_seconds=900, presign_public_ttl_seconds=300,
    ))
    monkeypatch.setattr('src.clinic.firmware_catalog.get_storage_service', lambda: storage)

    owner = make_user(created, prefix='fwown', is_admin=True)
    db.session.add(ClinicAccountPolicy(user_id=owner.id, status='active'))
    db.session.commit()

    client = client_for(owner)
    headers = csrf_header(client)
    start = max_id()
    try:
        assert client.put(
            '/api/clinic/v1/imports/firmware/DPM8000',
            headers=headers,
            json={'target_version': '2.34', 'expected_version': 0},
        ).status_code == 200
        up = client.post(
            '/api/admin/clinic/devices/firmware-packages',
            headers=headers,
            data={
                'device_type': 'DPM8000',
                'version': '2.34',
                'origin': f'{MARK} vendor-origin',
                'file': (io.BytesIO(b'SYNTH-AUDIT-FW'), f'{MARK}-filename.bin'),
            },
            content_type='multipart/form-data',
        )
        assert up.status_code == 201
        pkg_id = up.get_json()['package_id']
        assert client.post(f'/api/admin/clinic/devices/firmware-packages/{pkg_id}/approve', headers=headers).status_code == 200
        assert client.post(f'/api/admin/clinic/devices/firmware-packages/{pkg_id}/withdraw', headers=headers).status_code == 200

        rows = rows_after(start)
        fw_rows = [r for r in rows if r.event == 'admin.firmware.package_changed']
        assert [r.details for r in fw_rows] == [
            {'device_type': 'DPM8000', 'version': '2.34', 'status': 'draft'},
            {'device_type': 'DPM8000', 'version': '2.34', 'status': 'approved'},
            {'device_type': 'DPM8000', 'version': '2.34', 'status': 'withdrawn'},
        ]
        dump = json.dumps([dict(row.to_dict(), dedup_key=row.dedup_key) for row in rows])
        assert MARK not in dump
    finally:
        db.session.rollback()
        dm.ClinicFirmwarePackage.query.delete(synchronize_session=False)
        ClinicPreset.query.filter_by(key='firmware:DPM8000').delete(synchronize_session=False)
        ClinicAccountPolicy.query.filter_by(user_id=owner.id).delete(synchronize_session=False)
        db.session.commit()
