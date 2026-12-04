"""WP-ACC-11: software acceptance of device ingest, author assignment and end-of-letter (EOL).

Covers T-003, T-004, T-005, T-006, T-063, X-001, X-008 and X4-003. The agent side uses the routes
of ``register_clinic_operations`` (production wiring); the user side uses the real Flask app with a
browser session. All dictation files, headers, sidecars, the decoder and the speaker service are
synthetic: no evidence for a Philips device, the Windows agent, DS2 encryption or voice recognition.
"Produktbefund" tests state an expected result the product does not deliver yet; they fail until then.
"""
# ruff: noqa: F811 - pytest fixtures imported from sibling test modules are named again as arguments

import io
import json
import re
import struct
import wave
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from src.app import app, db
from src.clinic import agent_channel as ch
from src.clinic import decoder, dictation_upload, import_source_config, policy, pools, speaker_client, voice_consent
from src.clinic import import_centre as ic
from src.clinic import workflow
from src.clinic.author_aliases import add_author_alias
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.models import ProcessingJob, Recording, User, VoiceEmbeddingSpace
from src.services.storage import get_storage_service
from src.tasks.processing import transcribe_audio_task

from test_ds2_upload import _RecordingStub, _make_stub, _stub_failing
from test_wp_author_aliases_wire import machine  # noqa: F401 - registered-route fixture
from test_wp_autosend_evaluator import _eol, _poll, _report, autosend  # noqa: F401 - fixture
from test_wp_device_send_route import _call
from test_wp_v8_agent_routes import _begin, _headers, _item, _json, _put_chunks, _sha
from test_wp_v8_import_routes import _client

REPO = Path(__file__).resolve().parents[2]


def _file(data, source, *, snapshot='v1', root='usb-1', path=None, eol=False, **changes):
    """One inventory entry as the agent sends it, with or without an explicit EOL mark."""
    base = _eol(data=data, snapshot=snapshot) if eol else _item(data, snapshot)
    return {**base, 'source_id': source, 'root_id': root, 'relative_path': path or f'Inbox/{source}.DS2', **changes}


def _draft(data, source, **changes):
    """Size-stable file whose EOL mark is not set (or no longer set)."""
    return _file(data, source, observed_completion='draft', **changes)


def _upload(env, wire, data, *, key, extra=None):
    """Begin, chunks and finalize over HTTP. Returns (ingest id, receipt, finalize callable)."""
    begun = _begin(env, wire, data, key=f'{key}-begin')
    assert begun.status_code == 201, begun.get_json()
    ingest_id = begun.get_json()['ingest_id']
    body = {'chunks': _put_chunks(env, ingest_id, data), 'total_bytes': len(data), 'sha256': _sha(data),
            'source_finished_reading': True, **(extra or {})}

    def finalize():
        reply = _json(env, 'post', f'/ingests/{ingest_id}/finalize', body,
                      headers=_headers(**{'Idempotency-Key': f'{key}-finalize'}))
        assert reply.status_code == 200, reply.get_json()
        db.session.rollback()
        return reply.get_json()

    return ingest_id, finalize(), finalize


def _queued(env, source):
    return [wire for wire in _poll(env) if wire['source_id'] == source]


def _wire(env, source, snapshot='v1'):
    found = [wire for wire in _queued(env, source) if wire['snapshot_version'] == snapshot]
    assert len(found) == 1, found
    return found[0]


def _manual(env, source, root, filename):
    """A person announces the import for ``author`` and asks the agent for the snapshot."""
    ic.create_import_intent(actor_user_id=env['admin_id'], target_author_user_id=env['author_id'],
                            may_assign_author=lambda *_: True, source_kind='device', source_ref=root,
                            expected_files=[filename])
    return ch.create_intent(env['policy'], actor_user_id=env['admin_id'], agent_id=env['agent_id'],
                            source_id=source, snapshot_version='v1')


def _web(user_id):
    """Signed-in browser session on the real application."""
    if db.session.get(ClinicAccountPolicy, user_id) is None:
        db.session.add(ClinicAccountPolicy(user_id=user_id, status='active'))
        db.session.commit()
    return _client(db.session.get(User, user_id))


def _get(client, path):
    reply = _call(client, path)
    assert reply.status_code == 200, reply.get_json()
    db.session.rollback()
    return reply.get_json()


def _alias(env, kind, code, user_id):
    add_author_alias(actor_user_id=env['admin_id'], kind=kind, code=code, author_user_id=user_id,
                     provenance='Synthetic approval', may_assign_author=lambda *_: True)


def _ds2(code=None, tail=b'a'):
    header = bytearray(1536)
    header[:4] = b'\x03ds2'
    if code:
        header[0x0c:0x0c + len(code)] = code
        header[0x240:0x246] = b'Author'
        header[0x25e:0x25e + len(code)] = code
    return bytes(header) + tail * 512


def _wav(seconds):
    audio = io.BytesIO()
    with wave.open(audio, 'wb') as out:
        out.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
        out.writeframes(b'\x00\x00' * 16000 * seconds)
    return audio.getvalue()


def _original_bytes(env, original):
    return (env['root'] / original.storage_key).read_bytes()


def _counts():
    db.session.rollback()
    return (ClinicDictation.query.count(), ClinicOriginal.query.count(), ProcessingJob.query.count())


def _assert_stored(receipt):
    assert (receipt['state'], receipt['import']['status']) == ('STORED', 'MATCHED'), receipt


def _assert_locked(env, receipt, data):
    """Not assigned: no dictation, the bytes wait on the clarification list."""
    assert receipt['state'] == 'UNKNOWN', receipt
    assert receipt['dictation_id'] is None
    assert (receipt['import']['status'], receipt['import']['intent_id']) == ('UNASSIGNED', None)
    original = db.session.get(ic.ClinicImportOriginal, receipt['import']['delivery_id'])
    assert _original_bytes(env, original) == data
    assert (original.content_hash, original.size_bytes) == (_sha(data), len(data))


def test_t_003_stable_file_without_verified_eol_waits_for_explicit_confirmation(autosend):
    """T-003: stability is not completion; unknown EOL is only sent after a confirmed web action."""
    env = autosend
    author = env['author_id']
    env['source'](bound_author=author, autosend_enabled=True)  # EOL filter on by default
    policy.register_grant_provider(lambda uid: [policy.Grant('own', frozenset({'import'}))] if uid == author else [])
    data = _wav(1)
    files = [
        _file(data, 'stable-unknown', path='Inbox/unknown.wav'),
        _file(data, 'stable-draft', observed_completion='draft', path='Inbox/draft.wav'),
        _file(data, 'stable-claim', eol=True, evidence_level='unverified', path='Inbox/claim.wav'),
        _file(data, 'stable-only', completion_source='file_stability', path='Inbox/stability.wav'),
        _file(data, 'eol-unstable', eol=True, file_stable=False, path='Inbox/unstable.wav'),
    ]
    for _ in range(3):  # unchanged over repeated reports: stability never turns into completion
        _report(env, *files)
    assert _poll(env) == []
    assert ic.ClinicImportIntent.query.count() == ch.ClinicAgentIntent.query.count() == 0
    assert _counts() == (0, 0, 0)

    client = _web(author)
    rows = {row['source_id']: row for row in _get(client, 'inventory')['items']}
    assert rows['stable-unknown']['completion_source'] == 'unknown'
    batch = {'agent_id': env['agent_id'], 'source_snapshot_ids': [rows['stable-unknown']['snapshot_id']]}
    assert _call(client, 'device-send', body=batch, csrf=False, key='t003-send-0001').status_code == 403
    db.session.rollback()
    assert _poll(env) == []

    sent = _call(client, 'device-send', body=batch, key='t003-send-0001')
    assert sent.status_code == 200, sent.get_json()
    assert [item['status'] for item in sent.get_json()['items']] == ['OPEN']
    db.session.rollback()
    wire, = _poll(env)
    assert wire['source_id'] == 'stable-unknown'
    _, receipt, _ = _upload(env, wire, data, key='t003-upload')
    _assert_stored(receipt)
    assert receipt['import']['intent_id'] == sent.get_json()['items'][0]['intent_id']
    assert db.session.get(ClinicDictation, receipt['dictation_id']).author_user_id == author
    assert ClinicDictation.query.count() == 1
    saved = ch.ClinicAgentInventory.query.filter_by(source_id='stable-unknown').one()
    assert saved.completion_source == 'unknown'  # the confirmation does not invent an EOL mark


def _redock_changed_source(env):
    """First docking, replays, then the same source file with changed content."""
    env['source'](bound_author=env['author_id'], autosend_enabled=True)
    first_data, second_data = _ds2(tail=b'a'), _ds2(tail=b'b')

    def item(data, snapshot):
        return _file(data, 'usb-1:dict1', snapshot=snapshot, eol=True, path='Inbox/Dict1.DS2')

    def intent_counts():
        return ic.ClinicImportIntent.query.count(), ch.ClinicAgentIntent.query.count()

    _report(env, item(first_data, 'v1'))
    wire = _wire(env, 'usb-1:dict1')
    ingest_id, first, finalize = _upload(env, wire, first_data, key='t004-first')
    _assert_stored(first)
    before, intents = _counts(), intent_counts()
    # Re-docking before and after the agent confirmed the transfer.
    _report(env, item(first_data, 'v1'))
    assert finalize() == first
    replay = _begin(env, wire, first_data, key='t004-first-begin').get_json()
    assert (replay['ingest_id'], replay['dictation_id'], replay['original_id']) == (
        ingest_id, first['dictation_id'], first['original_id'])
    outcome = _json(env, 'post', '/outcomes', {'intent_id': wire['intent_id'], 'ingest_id': ingest_id,
                                               'outcome': 'stored'})
    assert outcome.get_json() == {'recorded': True, 'violation': False}
    for _ in range(2):
        _report(env, item(first_data, 'v1'))
        assert _poll(env) == []
    assert (_counts(), intent_counts()) == (before, intents)
    _report(env, item(second_data, 'v1'), status=409)  # changed bytes under the old version are refused

    original = db.session.get(ClinicOriginal, first['original_id'])
    frozen = (original.content_hash, original.size_bytes, original.storage_key, original.receipt)
    _report(env, item(second_data, 'v2'))
    changed = _wire(env, 'usb-1:dict1', 'v2')
    assert changed['intent_id'] != wire['intent_id']
    _, second, _ = _upload(env, changed, second_data, key='t004-second')
    _assert_stored(second)
    assert second['dictation_id'] != first['dictation_id']
    assert second['original_id'] != first['original_id']
    original = db.session.get(ClinicOriginal, first['original_id'])
    assert (original.content_hash, original.size_bytes, original.storage_key, original.receipt) == frozen
    assert _original_bytes(env, original) == first_data
    assert _original_bytes(env, db.session.get(ClinicOriginal, second['original_id'])) == second_data
    return first, second


def test_t_004_redocking_is_idempotent_and_changed_source_keeps_the_first_version(autosend):
    """T-004: same docking gives the same order; a changed source adds a follow-up on the same source."""
    env = autosend
    first, second = _redock_changed_source(env)
    assert ClinicDictation.query.count() == 2
    deliveries = ic.ClinicImportDelivery.query.all()
    assert len(deliveries) == 2
    assert {(d.agent_id, d.source_id, d.relative_path) for d in deliveries} == {
        (env['agent_id'], 'usb-1:dict1', 'Inbox/Dict1.DS2')}
    for receipt, version in ((first, 'v1'), (second, 'v2')):
        stored = json.loads(db.session.get(ClinicOriginal, receipt['original_id']).receipt)
        assert stored['origin_ref'] == f"agent:{env['agent_id']}:usb-1:dict1:{version}"
    rows = _get(_web(env['admin_id']), 'inventory')['items']
    assert sorted((row['source_id'], row['snapshot_version']) for row in rows) == [
        ('usb-1:dict1', 'v1'), ('usb-1:dict1', 'v2')]


def test_t_004_changed_source_shows_a_linked_revision_case(autosend):
    """Produktbefund T-004: "geänderte Quelle erzeugt einen verknüpften Revisionsfall".

    The follow-up is an unrelated second dictation. Neither receipt, web inventory nor history names
    the predecessor (src/clinic/autosend_evaluator.py:27-31 and 70-82, import_centre.py:568-585).
    """
    env = autosend
    first, second = _redock_changed_source(env)
    client = _web(env['admin_id'])
    with app.app_context():
        history = client.get(f"/api/clinic/v1/dictations/{second['dictation_id']}/history")
    assert history.status_code == 200, history.get_data(as_text=True)
    surfaces = json.dumps([second, _get(client, 'inventory'), history.get_json()])
    assert first['dictation_id'] in surfaces, 'follow-up does not name the predecessor dictation'


def test_t_005_conflicting_or_missing_author_stays_locked_despite_login_and_voice(autosend, monkeypatch):
    """T-005: device binding, header author and shared use are judged separately; no silent substitute."""
    env = autosend
    author, other, admin = env['author_id'], env['other_id'], env['admin_id']
    env['source'](bound_author=author, autosend_enabled=True)
    _alias(env, 'author', 'QA-B', other)
    login = db.session.get(User, author).username
    hints = {'desktop_login': login, 'windows_user': login, 'author_user_id': author,
             'embedded_author': 'QA-A', 'voice_suggestion_user_id': author}
    # 1. Device says author, file header says another person.
    conflict = _ds2(b'QA-B')
    _report(env, _file(conflict, 'conflict', eol=True, claimed_author_code='QA-A', desktop_login=login))
    _, receipt, _ = _upload(env, _wire(env, 'conflict'), conflict, key='t005-conflict', extra=hints)
    _assert_locked(env, receipt, conflict)
    # 2. Neither device binding nor header author: Windows login and claims do not fill the gap.
    audio = _wav(4)
    _report(env, _file(audio, 'missing', eol=True, root='usb-2', path='Inbox/missing.wav',
                       claimed_author_code='QA-A', desktop_login=login))
    assert _queued(env, 'missing') == []
    wire = _manual(env, 'missing', 'usb-2', 'missing.wav')
    ingest_id, missing, finalize = _upload(env, wire, audio, key='t005-missing', extra=hints)
    _assert_locked(env, missing, audio)
    # 3. Shared device: two people bound to it. Not queued, and a delivery stays locked.
    _alias(env, 'device', 'usb-1', other)
    shared = _ds2(tail=b's')
    _report(env, _file(shared, 'shared', eol=True, desktop_login=login))
    assert _queued(env, 'shared') == []
    wire = _manual(env, 'shared', 'usb-1', 'shared.ds2')
    _, receipt, _ = _upload(env, wire, shared, key='t005-shared', extra=hints)
    _assert_locked(env, receipt, shared)
    assert _counts() == (0, 0, 0)

    # 4. A matching voice is only a suggestion.
    author_pool = pools.create_author_pool('ACC-11 authors', actor_id=admin)
    pools.add_author_member(author_pool.id, author, actor_id=admin)
    staff = pools.create_staff_pool(f'ACC-11 typists {author_pool.id}', actor_id=admin)
    pools.link_staff_pool(author_pool.id, staff.id, actor_id=admin)
    space = VoiceEmbeddingSpace(dimension=3, backend_fingerprint='speaker-service:acc11')
    db.session.add(space)
    db.session.commit()
    space_id = space.id
    _web(author)  # candidates need an active clinic account
    try:
        voice_consent.grant_consent(actor_user_id=author, user_id=author, statement_text='Synthetic consent')
        voice_consent.enrol(author, voice_consent.EmbeddingRef(struct.pack('<3f', 1, 0, 0), 3, space_id))
        replies = {'/diarize': {'segments': [{'start': 0, 'end': 4, 'speaker': 'SPEAKER_00'}]},
                   '/healthz': {'status': 'ok', 'model': 'acc11'}, '/embed': {'embedding': [1, 0, 0]}}
        monkeypatch.setattr(speaker_client, '_request', lambda method, path, **_: replies[path])
        client = _web(admin)
        delivery_id = missing['import']['delivery_id']
        suggestion = _get(client, f'unassigned/{delivery_id}/suggestion')
        assert suggestion == {'candidates': [author], 'band': 'single', 'reasons': ['single_match']}
        assert finalize() == missing
        delivery = db.session.get(ic.ClinicImportDelivery, delivery_id, populate_existing=True)
        assert (delivery.status, delivery.intent_id, delivery.assigned_at) == ('UNASSIGNED', None, None)
        assert _counts() == (0, 0, 0)
        # Only the explicit choice of a person releases it.
        choice = {'expected_snapshot_version': db.session.get(ch.ClinicAgentIngest, ingest_id).snapshot_version,
                  'target_author_user_id': author, 'target_pool_id': author_pool.id}
        with app.app_context():
            assigned = client.post(f'/api/clinic/v1/imports/unassigned/{delivery_id}/assign', json=choice)
        assert assigned.status_code == 200, assigned.get_json()
        db.session.rollback()
        assert db.session.get(ClinicDictation, assigned.get_json()['dictation_id']).author_user_id == author
        assert ClinicDictation.query.count() == 1
    finally:
        db.session.rollback()
        VoiceEmbeddingSpace.query.filter_by(id=space_id).delete()
        db.session.commit()


def _import_encrypted_original(env, monkeypatch, tmp_path):
    """Synthetic DS2 with priority, EOL, device claims and a decoder that reports encryption."""
    monkeypatch.setenv(decoder.DSS_CODEC_BIN_ENV, _make_stub(
        tmp_path, _stub_failing('Error decoding x: file is encrypted, password required')))
    pool = pools.create_author_pool('ACC-11 priority', actor_id=env['admin_id'])
    pools.add_author_member(pool.id, env['author_id'], actor_id=env['admin_id'])
    env['source'](bound_author=env['author_id'], autosend_enabled=True, target_pool_id=pool.id, priority=128)
    _alias(env, 'author', 'QA-A', env['author_id'])
    data = _ds2(b'QA-A')
    item = _file(data, 'usb-1:meta', eol=True, path='Inbox/Meta.DS2', claimed_author_code='QA-A',
                 device_type='philips-9600', firmware_version='1.2.3')
    _report(env, item)
    device = {'device_id': 'usb-1', 'device_type': 'philips-9600', 'driver_status': 'available',
              'capabilities': {'recording_encryption': False}}
    reply = _json(env, 'put', '/inventory', {'items': [], 'device_reports': [{'root_id': 'usb-1', 'devices': [device]}]})
    assert reply.status_code == 200, reply.get_json()
    ingest_id, receipt, _ = _upload(env, _wire(env, 'usb-1:meta'), data, key='t006-meta')
    _assert_stored(receipt)
    return data, item, ingest_id, receipt


def test_t_006_original_hash_metadata_priority_eol_version_and_encryption_stay_traceable(
        autosend, monkeypatch, tmp_path):
    """T-006: bytes, SHA-256, source metadata, import version, priority, EOL and encryption, each on its own."""
    env = autosend
    data, item, ingest_id, receipt = _import_encrypted_original(env, monkeypatch, tmp_path)
    original = db.session.get(ClinicOriginal, receipt['original_id'])
    assert _original_bytes(env, original) == data
    assert (original.content_hash, original.size_bytes) == (_sha(data), len(data))
    assert (receipt['sha256'], receipt['size'], receipt['snapshot_version']) == (_sha(data), len(data), 'v1')
    stored = json.loads(original.receipt)
    assert (stored['sha256'], stored['size'], stored['origin']) == (_sha(data), len(data), 'agent')
    assert stored['origin_ref'] == f"agent:{env['agent_id']}:usb-1:meta:v1"
    session_row = db.session.get(ch.ClinicAgentIngest, ingest_id)
    assert (session_row.snapshot_version, session_row.declared_sha256) == ('v1', _sha(data))
    # Priority comes from the approved source rule, EOL from the explicit device mark.
    assert db.session.get(workflow.ClinicWorkflowDictation, receipt['dictation_id']).priority == 128
    worker_id = int(re.fullmatch(r'upload:recording:(\d+):time=upload', original.origin_ref)[1])
    client = _web(env['admin_id'])
    row, = _get(client, 'inventory')['items']
    for name in ('source_id', 'root_id', 'relative_path', 'size', 'sha256', 'snapshot_version'):
        assert row[name] == item[name], name
    assert row['mtime_utc'] == '2026-11-18T07:00:00Z'
    assert (row['completion_source'], row['evidence_level'], row['claimed_author_code']) == (
        'philips_eol', 'fixture', 'QA-A')
    assert (row['device_type'], row['firmware_version']) == ('PHILIPS-9600', '1.2.3')
    shown, = _get(client, 'devices')['items']
    assert shown['capabilities'] == {'recording_encryption': False}  # shown as "nicht unterstützt"

    # An encrypted file is reported as such by recognition; the original stays untouched.
    with app.app_context():
        with get_storage_service().materialize(db.session.get(Recording, worker_id).audio_path) as local, \
                patch('src.services.transcription.get_connector', return_value=_RecordingStub({})), \
                patch('src.tasks.processing.generate_title_task'), \
                patch('src.services.job_queue.job_queue.enqueue'):
            result = transcribe_audio_task(app.app_context(), worker_id, str(local.local_path), 'Diktat.ds2',
                                           datetime.utcnow(), language='de')
    assert result == dictation_upload.MSG_ENCRYPTED
    db.session.rollback()
    worker = db.session.get(Recording, worker_id, populate_existing=True)
    assert (worker.status, worker.error_message) == ('FAILED', dictation_upload.MSG_ENCRYPTED)
    assert not worker.transcription
    assert _original_bytes(env, db.session.get(ClinicOriginal, receipt['original_id'])) == data


def test_t_006_instruction_audio_is_proven_or_marked_unsupported(autosend, monkeypatch, tmp_path):
    """Produktbefund T-006: "Instruktions-/Hauptaudio ... nachgewiesen oder als nicht unterstützt markiert".

    Instruction audio is neither imported nor marked: src/clinic/agent_channel.py:55 has no such
    capability; receipt, web inventory, device view and compose-import.js do not mention it.
    """
    env = autosend
    receipt = _import_encrypted_original(env, monkeypatch, tmp_path)[3]
    client = _web(env['admin_id'])
    surfaces = json.dumps([receipt, _get(client, 'inventory'), _get(client, 'devices')])
    surfaces += (REPO / 'static/js/clinic/compose-import.js').read_text(encoding='utf-8')
    assert re.search(r'instru[ck]tion', surfaces, re.IGNORECASE), 'instruction audio is not marked at all'


def test_x_001_stable_file_is_sent_only_once_eol_is_set_and_removal_is_not_resent(autosend):
    """X-001 (R-003, R-004): EOL false, then set, then removed, then a changed version."""
    env = autosend
    env['source'](bound_author=env['author_id'], autosend_enabled=True)
    data, revised = _ds2(tail=b'a'), _ds2(tail=b'r')
    for _ in range(3):
        _report(env, _draft(data, 'x001'))
    assert _poll(env) == []
    assert ic.ClinicImportIntent.query.count() == 0
    _report(env, _file(data, 'x001', eol=True))
    wire = _wire(env, 'x001')
    _report(env, _draft(data, 'x001'))
    client = _web(env['admin_id'])
    row, = _get(client, 'inventory')['items']
    assert (row['completion_source'], row['snapshot_version']) == ('unknown', 'v1')
    _report(env, _file(data, 'x001', eol=True))
    assert [w['intent_id'] for w in _poll(env)] == [wire['intent_id']]
    assert ic.ClinicImportIntent.query.count() == ch.ClinicAgentIntent.query.count() == 1
    # A revision of the file without EOL is a separate version and is not sent.
    _report(env, _draft(revised, 'x001', snapshot='v2'))
    rows = {r['snapshot_version']: r for r in _get(client, 'inventory')['items']}
    assert set(rows) == {'v1', 'v2'}
    assert (rows['v1']['sha256'], rows['v2']['sha256']) == (_sha(data), _sha(revised))
    assert rows['v2']['completion_source'] == 'unknown'
    assert [w['intent_id'] for w in _poll(env)] == [wire['intent_id']]
    assert _counts() == (0, 0, 0)


def test_x_001_later_eol_removal_is_separately_visible(autosend):
    """Produktbefund X-001: "späterer Widerruf/Revision separat sichtbar".

    Removing EOL on the same snapshot only overwrites completion_source (agent_channel.py:541-545).
    No revocation is recorded or shown, the inventory row equals a never-completed file and the
    issued autosend intent stays OPEN (src/clinic/autosend_evaluator.py:28-31).
    """
    env = autosend
    env['source'](bound_author=env['author_id'], autosend_enabled=True)
    data = _ds2()
    _report(env, _file(data, 'revoked', eol=True), _draft(data, 'never'))
    _report(env, _draft(data, 'revoked'), _draft(data, 'never'))
    rows = {r['source_id']: r for r in _get(_web(env['admin_id']), 'inventory')['items']}

    def state(source):
        return {k: v for k, v in rows[source].items() if k not in ('source_id', 'snapshot_id', 'relative_path')}

    assert state('revoked') != state('never'), 'revoked EOL looks exactly like never completed'


def test_x_008_same_name_on_other_device_shared_use_and_pc_change_never_mix(autosend):
    """X-008 (R-004, R-005): no silent wrong author and no merging."""
    env = autosend
    author, other, admin = env['author_id'], env['other_id'], env['admin_id']
    env['source'](bound_author=author, autosend_enabled=True)
    import_source_config.create_source_config(
        actor_user_id=admin, source_kind='device', source_ref='usb-2', approved_root=str(env['root'] / 'usb-2'),
        target_author_user_id=other, autosend_enabled=True, may_assign_author=lambda *_: True)
    _alias(env, 'device', 'usb-2', other)
    _alias(env, 'author', 'QA-B', other)
    data = _ds2()

    def twin(root):
        return _file(data, f'{root}:dict1', eol=True, root=root, path='Inbox/Dict1.DS2')

    # Same file name and identical bytes on two devices.
    _report(env, twin('usb-1'), twin('usb-2'))
    wires = {root: _wire(env, f'{root}:dict1') for root in ('usb-1', 'usb-2')}
    receipts = {root: _upload(env, wire, data, key=f'x008-{root}')[1] for root, wire in wires.items()}
    for root, expected in (('usb-1', author), ('usb-2', other)):
        _assert_stored(receipts[root])
        assert db.session.get(ClinicDictation, receipts[root]['dictation_id']).author_user_id == expected
    for name in ('dictation_id', 'original_id', 'ingest_id'):
        assert receipts['usb-1'][name] != receipts['usb-2'][name], name
    _report(env, twin('usb-1'), twin('usb-2'))
    assert ClinicDictation.query.count() == 2
    # Shared device: another person's recording on the bound device.
    foreign = _ds2(b'QA-B', tail=b'f')
    _report(env, _file(foreign, 'usb-1:foreign', eol=True))
    _, locked, _ = _upload(env, _wire(env, 'usb-1:foreign'), foreign, key='x008-foreign')
    _assert_locked(env, locked, foreign)
    # Card and PC change: a second PC claims the same device name and reports the same source id.
    ch.register_agent(env['policy'], actor_user_id=admin, display_name='Second synthetic PC',
                      allowed_sources=['usb-1'], credential_fingerprint='bb' * 20)
    headers = _headers(fingerprint='bb' * 20)
    intents = ch.ClinicAgentIntent.query.count()
    reply = _json(env, 'put', '/inventory', {'items': [twin('usb-1')]}, headers=headers)
    assert reply.status_code == 200, reply.get_json()
    moved = _ds2(tail=b'm')
    _report(env, _file(moved, 'usb-1:moved', eol=True))
    assert _json(env, 'get', '/intents', headers=headers).get_json() == {'intents': []}
    db.session.rollback()
    assert ch.ClinicAgentIntent.query.count() == intents
    wire = _manual(env, 'usb-1:moved', 'usb-1', 'usb-1:moved.ds2')
    _, locked, _ = _upload(env, wire, moved, key='x008-moved')
    _assert_locked(env, locked, moved)
    same = ch.ClinicAgentInventory.query.filter_by(source_id='usb-1:dict1', snapshot_version='v1',
                                                    root_id='usb-1')
    assert len({row.agent_id for row in same}) == same.count() == 2  # kept per PC, never merged
    assert ClinicDictation.query.count() == 2
    assert {d.author_user_id for d in ClinicDictation.query.all()} == {author, other}


def _sidecar_entry(tmp_path, *, simulator_mode):
    """T-063 directory fixture (sidecar finished=true) as SidecarReader.cs/ToWire would report it.

    The .NET agent is not executed here; its production mode never reads the sidecar.
    """
    recording = tmp_path / 'Sim.DS2'
    recording.write_bytes(_ds2())
    side = tmp_path / 'Sim.DS2.simulator.json'
    side.write_text(json.dumps({'simulator': True, 'finished': True}), encoding='utf-8')
    entry = _file(recording.read_bytes(), 'sim', path=recording.name)
    mark = json.loads(side.read_text(encoding='utf-8'))
    if simulator_mode and mark['simulator'] and mark['finished']:
        entry.update(completion_source='philips_eol', observed_completion='completed', evidence_level='fixture')
    return entry


# The third case is a Produktbefund: the production server accepts evidence_level=fixture as Philips EOL
# and queues the autosend (autosend_evaluator.py:46-47, migration_inventory_hints.py:129-153).
@pytest.mark.parametrize(('profile', 'simulator_mode', 'completion', 'queued'), [
    pytest.param('staging', True, 'philips_eol', 1, id='simulator'),
    pytest.param('production', False, 'unknown', 0, id='production-agent'),
    pytest.param('production', True, 'unknown', 0, id='production-server-refuses-fixture'),
])
def test_t_063_simulator_sidecar_counts_only_in_simulator_mode(
        autosend, monkeypatch, tmp_path, profile, simulator_mode, completion, queued):
    """T-063 (R-003, R-046): only the simulator may turn the finished=true sidecar into completion."""
    env = autosend
    monkeypatch.setenv('CLINIC_PROFILE', profile)
    env['source'](bound_author=env['author_id'], autosend_enabled=True)
    _report(env, _sidecar_entry(tmp_path, simulator_mode=simulator_mode))
    assert (len(_poll(env)), ch.ClinicAgentInventory.query.one().completion_source) == (queued, completion)
    assert ic.ClinicImportIntent.query.count() == queued


def test_x4_003_only_the_allowed_policy_processes_non_eol_and_unknown_identity_stays_blocked(autosend):
    """X4-003 (V4-002, PAR-IMP-004): EOL filter on, off, unknown identity, autosend off."""
    env = autosend
    config = env['source'](bound_author=env['author_id'], autosend_enabled=True)
    data = _ds2()
    plain = _file(data, 'plain')

    def change(version, **settings):
        import_source_config.update_source_config(
            actor_user_id=env['admin_id'], config_id=config['id'], expected_version=version, **settings)

    _report(env, plain)  # filter on
    assert _poll(env) == []
    change(1, eol_filter_enabled=False)
    _report(env, plain)
    _, receipt, _ = _upload(env, _wire(env, 'plain'), data, key='x4003-plain')
    _assert_stored(receipt)
    assert db.session.get(ClinicDictation, receipt['dictation_id']).author_user_id == env['author_id']
    saved = ch.ClinicAgentInventory.query.filter_by(source_id='plain').one()
    assert (saved.completion_source, saved.evidence_level) == ('unknown', 'unverified')
    # Unknown identity with the filter off: a header author nobody approved stays locked.
    unknown = _ds2(b'NOBODY', tail=b'u')
    _report(env, _file(unknown, 'unknown-header'))
    _, locked, _ = _upload(env, _wire(env, 'unknown-header'), unknown, key='x4003-header')
    _assert_locked(env, locked, unknown)
    # A device without any approved binding is not queued, and a requested delivery stays locked.
    _report(env, _file(data, 'unbound', root='usb-2'))
    assert _queued(env, 'unbound') == []
    wire = _manual(env, 'unbound', 'usb-2', 'unbound.ds2')
    _, blocked, _ = _upload(env, wire, data, key='x4003-unbound')
    _assert_locked(env, blocked, data)
    change(2, autosend_enabled=False)  # nothing is sent, not even a confirmed EOL
    _report(env, _file(data, 'off-plain'), _file(data, 'off-eol', eol=True))
    assert _queued(env, 'off-plain') == _queued(env, 'off-eol') == []
    rows = {r.source_id: r.completion_source for r in ch.ClinicAgentInventory.query.all()}
    assert (rows['off-plain'], rows['unbound'], rows['unknown-header']) == ('unknown',) * 3
    assert ClinicDictation.query.count() == 1
