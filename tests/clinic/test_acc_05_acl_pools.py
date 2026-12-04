"""WP-ACC-05 acceptance against the mounted Flask app and synthetic data."""

import hashlib
import io
import json
import os
import re
import wave
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import pytest
from werkzeug.routing import Map

from clinic_support import csrf_header, login
from src.app import app, db
from src.clinic import pools, vocabulary, workflow
from src.clinic.audio_revisions import init_audio_revision
from src.clinic.context_grants import ClinicContextGrantUse
from src.clinic.identity import ClinicAccountPolicy, hash_password
from src.clinic.kis import MockKisAdapter
from src.clinic.models import ClinicContextRevision, ClinicDictation, ClinicOriginal
from src.clinic.release import create_release
from src.clinic.revisions import add_asr_revision
from src.clinic.route_policy import ROUTE_POLICY
from src.models import AuditEvent, Recording, User

CLINIC = '/api/clinic/v1'
POOLS = CLINIC + '/pools'
POOL_ADMIN = CLINIC + '/pool-admin/pools'
ROWS = CLINIC + '/worklist/rows'
ACTIVE_POOL = CLINIC + '/preferences/active-pool'
ACCOUNT = '/admin/users'
CASE_A = 'SYN-0501'
CASE_B = 'SYN-0502'
RANGE = {'Range': 'bytes=0-31'}
PASSWORD = 'synthetic ACC 05 local passphrase'


class AcceptanceMismatch(AssertionError):
    """The specific observed product behaviour tracked by a strict xfail."""


@dataclass(frozen=True)
class Sample:
    recording: int
    dictation: str
    revision: str
    audio_revision: str
    title: str
    text: str
    wav: bytes

    @property
    def url(self):
        return f'{CLINIC}/dictations/{self.dictation}'


def _write(client, method, url, *, expected_status, headers=None, **body):
    csrf = csrf_header(client)
    csrf['X-CSRF-Token'] = csrf['X-CSRFToken']
    response = client.open(url, method=method, json=body, headers=csrf | (headers or {}))
    assert response.status_code == expected_status, (method, url, response.status_code, response.json)
    return response.json


def _hidden(response, sample):
    assert response.status_code in (403, 404), (response.request.path, response.status_code)
    assert 'Content-Range' not in response.headers
    assert 'Content-Disposition' not in response.headers
    assert not response.mimetype.startswith('audio/')
    for marker in (sample.title, sample.text, sample.dictation, sample.revision, sample.audio_revision):
        assert marker.encode() not in response.data
    assert sample.wav not in response.data


def _user(name, *, admin=False, identity_admin=False):
    user = User(username=f'acc05_{name}', email=f'acc05_{name}@example.invalid', is_admin=admin,
                password=hash_password(PASSWORD) if admin else None)
    db.session.add(user)
    db.session.flush()
    db.session.add(ClinicAccountPolicy(user_id=user.id, status='active', is_identity_admin=identity_admin))
    db.session.commit()
    return user.id


def _sample(directory, name, owner, pool_id, case, *, released=False):
    text = f'ACCFINDING{name.upper()} synthetic transcript'
    title = f'ACCTITLE{name.upper()}'
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as wav:
        wav.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
        wav.writeframes(bytes((ord(name), 0)) * 1600)
    data = buffer.getvalue()
    path = directory / f'{name}.wav'
    path.write_bytes(data)
    rec = Recording(user_id=owner, title=title, transcription=text, status='COMPLETED',
                    original_filename=path.name, audio_path=str(path), mime_type='audio/wav')
    db.session.add(rec)
    db.session.flush()
    target = ClinicDictation(recording_id=rec.id, author_user_id=owner, pool_id=pool_id)
    db.session.add(target)
    db.session.flush()
    original = ClinicOriginal(
        dictation_id=target.id, storage_key=f'clinic/originals/v1/{directory.name}/{path.name}',
        content_hash=hashlib.sha256(data).hexdigest(), size_bytes=len(data), receipt=name, origin_ref=name,
    )
    context = ClinicContextRevision(dictation_id=target.id, source_system='kis-mock',
                                    tenant_scope='staging', case_ref=case, patient_ref=f'opaque-{name}')
    db.session.add_all([original, context, workflow.ClinicWorkflowDictation(
        id=target.id, author_user_id=owner, pool_id=pool_id, status=workflow.TO_CORRECT,
    )])
    db.session.flush()
    now = datetime.now(timezone.utc)
    db.session.add(ClinicContextGrantUse(
        revision_id=context.id, nonce_digest=hashlib.sha256(uuid4().bytes).hexdigest(),
        issuer='kis-mock', audience='speakr', actor_user_id=owner, subject_reference=name,
        purpose='bind_existing', verified_at=now,
    ))
    revision = add_asr_revision(target, original, text, 'model:acc05')
    audio = init_audio_revision(target, original, 100)
    if released:
        create_release(target, audio, revision, context, revision.normalised_text_hash,
                       owner, {'allowed': True}, now, document_type='report', release_type='clinical')
    db.session.commit()
    return Sample(rec.id, target.id, revision.id, audio.id, title, text, data)


@pytest.fixture
def scene(monkeypatch):
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
    # conftest sets this to the test upload root before the production loaders mount.
    base = Path(os.environ['UPLOAD_FOLDER']) / 'clinic/originals/v1'
    base.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='acc05-', dir=base) as storage:
        identifier = Path(storage).name
        with app.app_context():
            users = {name: _user(name) for name in ('a', 'b', 'c', 'staff_x', 'staff_y')}
            users['admin'] = _user('identity_admin', admin=True, identity_admin=True)
            actor = users['admin']
            shared_name = f'Synthetic same name {identifier}'
            author_x = pools.create_author_pool(shared_name, actor_id=actor).id
            author_y = pools.create_author_pool('Synthetic author Y', actor_id=actor).id
            staff_x = pools.create_staff_pool(f'Synthetic staff X {identifier}', actor_id=actor).id
            staff_y = pools.create_staff_pool(shared_name, actor_id=actor).id
            for pool_id, name in ((author_x, 'a'), (author_x, 'b'), (author_y, 'c')):
                pools.add_author_member(pool_id, users[name], actor_id=actor)
            for author, staff, name in ((author_x, staff_x, 'staff_x'), (author_y, staff_y, 'staff_y')):
                pools.add_staff_member(staff, users[name], actor_id=actor)
                pools.link_staff_pool(author, staff, actor_id=actor)
            samples = {
                name: _sample(Path(storage), name, users[name], pool_id, case, released=name == 'b')
                for name, pool_id, case in (('a', author_x, CASE_A), ('b', author_x, CASE_A),
                                           ('c', author_y, CASE_B))
            }
        yield users, samples, author_x, author_y, staff_x, staff_y


def _local_client(uid):
    client = app.test_client()
    with app.app_context():
        username = db.session.get(User, uid).username
    response = client.post('/login', data={
        'login_id': username, 'password': PASSWORD, 'csrf_token': csrf_header(client)['X-CSRFToken'],
    })
    assert response.status_code == 302
    with client.session_transaction() as session:
        assert session.get('_user_id') == str(uid) and session.get('clinic_provider') == 'local'
    return client


def _grant(client, user, effect, scope, actions, **limits):
    url = f'{CLINIC}/identity/users/{user}/grants'
    current = client.get(url)
    assert current.status_code == 200
    result = _write(client, 'POST', url, expected_status=200, expected_revision=current.json['revision'],
                    effect=effect, scope=scope, actions=actions, **limits)
    assert result['revision'] == current.json['revision'] + 1
    assert {'effect': effect, 'scope': scope, 'actions': actions, **limits} in result['items']


def _row(client, sample, **kwargs):
    return client.get(ROWS, query_string={'dictation_id': sample.dictation}, **kwargs)


def _search(client, query, *, hidden):
    response = client.get('/api/v1/search', query_string={'fields': 'transcript', 'q': query})
    assert response.status_code == 200, response.json
    assert hidden.title.encode() not in response.data and hidden.text.encode() not in response.data
    return {entry['recording_id'] for entry in response.json['results']}


def test_t_011_foreign_object_audio_search_export_and_revisions(scene):
    users, samples, *_ = scene
    own, foreign, other_pool = (samples[name] for name in ('a', 'b', 'c'))
    author, owner, staff = (login(users[name]) for name in ('a', 'b', 'staff_x'))
    _grant(login(users['admin']), users['b'], 'allow', 'own', ['export'])
    assert author.get(f'/api/recordings/{own.recording}').json['transcription'] == own.text
    assert owner.get(f'/api/recordings/{foreign.recording}').json['transcription'] == foreign.text

    audio = owner.get(foreign.url + '/audio/derived', headers=RANGE)
    assert audio.status_code == 206 and audio.data == foreign.wav[:32]
    assert audio.headers['Content-Range'] == f'bytes 0-31/{len(foreign.wav)}'
    correction = owner.get(foreign.url + '/correction')
    assert correction.status_code == 200 and correction.json['text_revision_id'] == foreign.revision
    history = owner.get(foreign.url + '/history')
    assert history.status_code == 200
    assert ('revision', foreign.revision) in {(event['kind'], event['id']) for event in history.json['events']}
    revision = owner.get(foreign.url + '/audio-revisions/current')
    assert revision.status_code == 200 and foreign.audio_revision.encode() in revision.data

    payload = {'revision_id': foreign.revision, 'format': 'txt'}
    created = _write(owner, 'POST', foreign.url + '/exports', expected_status=201,
                     headers={'Idempotency-Key': str(uuid4())}, **payload)
    assert created['status'] == 'ready'
    download = f"{foreign.url}/exports/{created['id']}/download"
    exported = owner.get(download)
    assert exported.status_code == 200 and foreign.text.encode() in exported.data

    for url in (f'/api/recordings/{foreign.recording}', foreign.url + '/correction',
                foreign.url + '/history', foreign.url + '/audio-revisions/current', download):
        _hidden(author.get(url), foreign)
    _hidden(author.get(foreign.url + '/audio/derived', headers=RANGE), foreign)
    _hidden(author.post(foreign.url + '/exports', json=payload,
                        headers=csrf_header(author) | {'Idempotency-Key': str(uuid4())}), foreign)
    assert _search(owner, 'ACCFINDINGB', hidden=own) == {foreign.recording}
    assert _search(author, 'ACCFINDINGB', hidden=foreign) == set()
    visible = _row(staff, foreign)
    assert visible.status_code == 200 and visible.json['items'][0]['dictation_id'] == foreign.dictation
    _hidden(_row(staff, other_pool), other_pool)
    _hidden(staff.get(foreign.url + '/audio/derived', headers=RANGE), foreign)
    _hidden(staff.get(download), foreign)


def test_t_052_stock_routes_and_retired_sse_deny_foreign_data(scene):
    users, samples, *_ = scene
    author, owner = login(users['a']), login(users['c'])
    foreign = samples['c']
    adapter = app.url_map.bind('localhost')
    rules = list(app.url_map.iter_rules())
    assert {rule.endpoint for rule in rules} <= ROUTE_POLICY.keys()
    csrf = csrf_header(author)
    played = owner.get(f'/audio/{foreign.recording}', headers=RANGE)
    assert played.status_code == 206 and played.data == foreign.wav[:32]

    for rule in rules:
        kind = ROUTE_POLICY[rule.endpoint].kind
        if rule.endpoint.startswith('admin.'):
            if kind not in ('admin', 'disabled'):
                continue
        elif not ('recording_id' in rule.arguments and
                  (rule.endpoint.startswith(('recordings.', 'api_v1.')) or
                   rule.endpoint == 'speakers.get_snippet_audio') and 'GET' in rule.methods):
            continue
        values = {arg: {'recording_id': foreign.recording, 'user_id': users['c']}[arg]
                  for arg in rule.arguments}
        _, url = rule.build(values, append_unknown=False)
        for method in sorted(rule.methods - {'HEAD', 'OPTIONS'}):
            assert adapter.match(url, method=method)[0] == rule.endpoint
            _hidden(author.open(url, method=method, headers=csrf | RANGE, json={}), foreign)

    targeted = {'recording_ids': str(foreign.recording)}
    for url in ('/api/v1/search', '/speakers/search', '/api/v1/recordings/changes', '/group-management'):
        _hidden(author.get(url, query_string=targeted | {'q': foreign.title}), foreign)
    for url in ('/chat', '/api/inquire/chat', '/api/v1/inquire', '/api/recordings/incognito/chat',
                f'/api/v1/recordings/{foreign.recording}/chat'):
        response = author.post(url, json={'recording_id': foreign.recording, 'prompt': 'Synthetic query'},
                               headers=csrf | {'Accept': 'text/event-stream'}, buffered=False)
        with response:
            assert response.status_code == 404 and response.mimetype != 'text/event-stream', url
            _hidden(response, foreign)


def test_t_052_new_unclassified_route_is_denied_and_own_route_works(scene, monkeypatch):
    users, samples, *_ = scene
    own = samples['a']
    client = login(users['a'])
    called = []

    def dummy():
        called.append(True)
        return own.text

    # Isolate the registration so later tests keep the original URL map.
    monkeypatch.setattr(app, 'url_map', Map(
        [rule.empty() for rule in app.url_map.iter_rules()], converters=app.url_map.converters,
    ))
    monkeypatch.setattr(app, 'view_functions', app.view_functions.copy())
    monkeypatch.setattr(app, '_got_first_request', False)
    app.add_url_rule('/api/acc05/unclassified', 'acc05_dummy', dummy)
    response = client.get('/api/acc05/unclassified')
    assert response.status_code == 403 and response.json['code'] == 'clinic_unclassified_route'
    assert not called and own.text.encode() not in response.data
    correction = client.get(own.url + '/correction')
    assert correction.status_code == 200 and correction.json['text'] == own.text


def test_t_066_shared_author_pool_shows_only_own_recordings(scene):
    users, samples, author_x, *_ = scene
    author, peer = login(users['a']), login(users['b'])
    own, foreign = samples['a'], samples['b']
    for client, uid in ((author, users['a']), (peer, users['b'])):
        response = client.get(POOLS)
        assert response.status_code == 200
        assert [(row['id'], row['member_user_ids']) for row in response.json['author_pools']] == [(author_x, [uid])]
        assert response.json['staff_pools'] == []
    _hidden(author.get(f'/api/v1/recordings/{foreign.recording}'), foreign)
    rows = author.get(ROWS)
    assert rows.status_code == 200 and rows.json['total'] == 1
    assert [row['dictation_id'] for row in rows.json['items']] == [own.dictation]
    stats = author.get('/api/v1/stats')
    assert stats.status_code == 200 and stats.json['recordings']['total'] == 1
    assert _search(author, 'ACCFINDING', hidden=foreign) == {own.recording}
    assert _search(peer, 'ACCFINDING', hidden=own) == {foreign.recording}


def _create_account(admin):
    return _write(admin, 'POST', ACCOUNT, expected_status=201, username='acc05_new',
                  email='acc05_new@example.invalid')


def _account_audit(actor, target, *changed_fields):
    with app.app_context():
        events = AuditEvent.query.filter_by(actor_user_id=actor, target_user_id=target, outcome='success')
        assert events.filter_by(event='admin.user.created').one().details['username'] == 'acc05_new'
        changes = events.filter_by(event='admin.user.changed').order_by(AuditEvent.id).all()
        assert [event.details['fields'] for event in changes] == [[field] for field in changed_fields]


def _set_members(admin, kind, id_, members):
    current = admin.get(POOLS)
    assert current.status_code == 200
    row = next(row for row in current.json[f'{kind}_pools'] if row['id'] == id_)
    updated = _write(admin, 'PUT', f'{POOLS}/{kind}/{id_}', expected_status=200, name=row['name'],
                     expected_revision=current.json['revision'], member_user_ids=members)
    saved = next(row for row in updated[f'{kind}_pools'] if row['id'] == id_)
    assert set(saved['member_user_ids']) == set(members)


def test_t_072_audited_account_lifecycle_and_pool_rights(scene):
    users, samples, author_x, author_y, _, staff_y = scene
    admin_id = users['admin']
    with app.app_context():
        added_staff = _user('new_staff')
    admin, author, staff = _local_client(admin_id), login(users['a']), login(added_staff)
    created = _create_account(admin)
    target = f"{ACCOUNT}/{created['id']}"
    assert created['status'] == 'pending_activation'
    changed = _write(admin, 'PUT', target, expected_status=200, expected_version=created['version'],
                     name='Synthetic edited')
    assert changed['name'] == 'Synthetic edited'
    disabled = _write(admin, 'PUT', target, expected_status=200, expected_version=changed['version'], status='disabled')
    assert disabled['status'] == 'disabled'

    _set_members(admin, 'author', author_y, [users['a'], users['c']])
    assert _write(author, 'PUT', ACTIVE_POOL, expected_status=200, pool_id=author_y)['pool_id'] == author_y
    assert author.get(ACTIVE_POOL).json['pool_id'] == author_y
    assert author.get(POOLS).json['staff_pools'] == []
    _hidden(author.get(samples['c'].url + '/correction'), samples['c'])
    _hidden(_row(staff, samples['c']), samples['c'])
    _set_members(admin, 'staff', staff_y, [users['staff_y'], added_staff])
    role_path = f'{POOL_ADMIN}/staff/{staff_y}/members/{added_staff}/role'
    assert _write(admin, 'PUT', role_path, expected_status=200, role='lead')['role'] == 'lead'
    staff_pool, = staff.get(POOLS).json['staff_pools']
    assert staff_pool['id'] == staff_y
    assert staff_pool['members'] == [{'user_id': added_staff, 'role': 'lead'}]
    allowed = _row(staff, samples['c'])
    assert allowed.status_code == 200 and allowed.json['items'][0]['dictation_id'] == samples['c'].dictation
    _hidden(_row(staff, samples['b']), samples['b'])
    assert {row['id'] for row in author.get(POOLS).json['author_pools']} == {author_x, author_y}
    _account_audit(admin_id, created['id'], 'name', 'status')
    with app.app_context():
        events = pools.ClinicPoolHistory.query.filter_by(actor_user_id=admin_id, entity='membership')
        assert {'kind': 'author', 'pool_id': author_y, 'user_id': users['a']} in [
            json.loads(row.detail) for row in events.filter_by(change='added')
        ]
        assert {'kind': 'staff', 'pool_id': staff_y, 'user_id': added_staff} in [
            json.loads(row.detail) for row in events.filter_by(entity_id=staff_y, change='added')
        ]
        assert json.loads(events.filter_by(entity_id=staff_y, change='role_changed').one().detail) == {
            'kind': 'staff', 'pool_id': staff_y, 'user_id': added_staff,
            'old': {'role': 'member'}, 'new': {'role': 'lead'},
        }


@pytest.fixture
def user_admin():
    with app.app_context():
        uid = _user('account_admin', admin=True)
    return _local_client(uid), uid


def test_t_092_account_admin_can_manage_and_audit_but_cannot_escalate(user_admin):
    admin, actor = user_admin
    created = _create_account(admin)
    changed = _write(admin, 'PUT', f"{ACCOUNT}/{created['id']}", expected_status=200,
                     expected_version=created['version'], name='Synthetic edited')
    assert changed['name'] == 'Synthetic edited'
    refused = _write(admin, 'PUT', f'{ACCOUNT}/{actor}', expected_status=403,
                     expected_version=1, is_identity_admin=True)
    assert refused['code'] == 'identity_admin_required'
    _account_audit(actor, created['id'], 'name')
    with app.app_context():
        policy = db.session.get(ClinicAccountPolicy, actor)
        assert policy.is_identity_admin is False and policy.version == 1
        assert AuditEvent.query.filter_by(actor_user_id=actor, target_user_id=actor,
                                         event='admin.user.changed').count() == 0


@pytest.mark.parametrize('path', [
    pytest.param('/audio/derived', id='audio', marks=pytest.mark.xfail(
        strict=True, raises=AcceptanceMismatch,
        reason='src/app.py:1210 allows report audio for site admins. Expected 403/404, got 200 with WAV.',
    )),
    pytest.param('/correction', id='transcript', marks=pytest.mark.xfail(
        strict=True, raises=AcceptanceMismatch,
        reason='src/clinic/pool_policy.py:76 allows report view for site admins. Expected 403/404, got 200 with text.',
    )),
])
def test_t_092_account_admin_cannot_read_foreign_content(scene, user_admin, path):
    users, samples, *_ = scene
    admin, _ = user_admin
    foreign = samples['b']
    owner_response = login(users['b']).get(foreign.url + path)
    assert owner_response.status_code == 200
    response = admin.get(foreign.url + path)
    if response.status_code == 200 and response.data == owner_response.data:
        raise AcceptanceMismatch(f'{path}: expected 403/404, got the same HTTP 200 content as the owner')
    _hidden(response, foreign)


def test_x4_001_same_name_pools_keep_memberships_acl_routing_and_vocabulary_separate(scene):
    users, samples, author_x, author_y, staff_x, staff_y = scene
    admin, author, same_name_staff = (login(users[name]) for name in ('admin', 'a', 'staff_y'))
    inventory = admin.get(POOLS).json
    author_pool = next(row for row in inventory['author_pools'] if row['id'] == author_x)
    staff_pool = next(row for row in inventory['staff_pools'] if row['id'] == staff_y)
    assert author_pool['name'] == staff_pool['name'] and author_x != staff_y
    assert set(author_pool['member_user_ids']) == {users['a'], users['b']}
    assert staff_pool['member_user_ids'] == [users['staff_y']]
    assert author_pool['staff_pool_ids'] == [staff_x]

    with app.app_context():
        vocabulary.add_vocabulary_entry('pool', 'AccVocabAlpha', pool_id=author_x)
        vocabulary.add_vocabulary_entry('pool', 'AccVocabGamma', pool_id=author_y)
        db.session.commit()
    _set_members(admin, 'author', author_y, [users['a'], users['c']])
    assert {row['id'] for row in author.get(POOLS).json['author_pools']} == {author_x, author_y}
    linked_staff = next(row for row in inventory['staff_pools'] if row['id'] == staff_x)
    for pool_id, word, team in ((author_x, 'AccVocabAlpha', linked_staff['name']),
                                (author_y, 'AccVocabGamma', staff_pool['name'])):
        assert _write(author, 'PUT', ACTIVE_POOL, expected_status=200, pool_id=pool_id)['pool_id'] == pool_id
        options = author.get(CLINIC + '/recording-takes/preflight')
        assert options.status_code == 200 and options.json['pool_route']['names'] == [team]
        terms = author.get(CLINIC + '/vocabulary/export', query_string={'scope': 'effective'})
        assert terms.status_code == 200 and terms.json['content'].splitlines() == [word]

    denied = same_name_staff.get(CLINIC + '/vocabulary/search',
                                 query_string={'scope': 'pool', 'pool_id': author_x})
    assert denied.status_code == 403 and b'AccVocabAlpha' not in denied.data
    assert _row(same_name_staff, samples['c']).status_code == 200
    _hidden(_row(same_name_staff, samples['b']), samples['b'])
    _hidden(_row(author, samples['c']), samples['c'])


def test_x4_002_own_to_pool_to_all_on_http_detail(scene):
    users, samples, author_x, *_ = scene
    admin, author = login(users['admin']), login(users['a'])
    own, same_pool, other_pool = (samples[name] for name in ('a', 'b', 'c'))
    assert author.get(own.url + '/correction').json['text'] == own.text
    for sample in (same_pool, other_pool):
        _hidden(author.get(sample.url + '/correction'), sample)
    _grant(admin, users['a'], 'allow', 'pool', ['view'], pool_id=author_x)
    within_pool = author.get(same_pool.url + '/correction')
    assert within_pool.status_code == 200 and within_pool.json['text'] == same_pool.text
    _hidden(author.get(other_pool.url + '/correction'), other_pool)
    _grant(admin, users['a'], 'allow', 'all', ['view'])
    for sample in (same_pool, other_pool):
        opened = author.get(sample.url + '/correction')
        assert opened.status_code == 200 and opened.json['text'] == sample.text
    _grant(admin, users['a'], 'deny', 'all', ['view'], author_ids=[users['c']])
    _hidden(author.get(other_pool.url + '/correction'), other_pool)
    assert author.get(same_pool.url + '/correction').json['text'] == same_pool.text


@pytest.mark.xfail(
    strict=True, raises=AcceptanceMismatch,
    reason='src/clinic/worklist_entries.py:256 omits explicit scopes from candidates. Matching case expected 200, got 404.',
)
@pytest.mark.parametrize('scope', ['pool', 'all'])
def test_x4_002_case_view_intersects_explicit_author_scope(scene, monkeypatch, scope):
    users, samples, author_x, *_ = scene
    monkeypatch.setenv('CLINIC_PROFILE', 'staging')
    monkeypatch.setitem(app.extensions, 'clinic_kis_adapter', MockKisAdapter())
    admin, author = login(users['admin']), login(users['a'])
    own, foreign = samples['a'], samples['b']
    _hidden(_row(author, foreign), foreign)
    _grant(admin, users['a'], 'allow', scope, ['view'], **({'pool_id': author_x} if scope == 'pool' else {}))
    opened = author.get(foreign.url + '/correction')
    assert opened.status_code == 200 and opened.json['text'] == foreign.text

    def case_header(case):
        handoff = author.get('/', query_string={'fall_id': case})
        assert handoff.status_code == 303 and handoff.location == '/fall'
        page = author.get(handoff.location)
        assert page.status_code == 200
        marker = re.search(r'data-clinic-case-view="([0-9a-f]{64})"', page.get_data(as_text=True))
        assert marker
        return {'X-Clinic-Case-View': marker[1]}

    matching = case_header(CASE_A)
    own_row = _row(author, own, headers=matching)
    assert own_row.status_code == 200 and own_row.json['items'][0]['dictation_id'] == own.dictation
    allowed = _row(author, foreign, headers=matching)
    different = case_header(CASE_B)
    _hidden(_row(author, own, headers=different), own)
    _hidden(_row(author, foreign, headers=different), foreign)
    if allowed.status_code == 404 and allowed.json['code'] == 'NOT_FOUND':
        raise AcceptanceMismatch(f'{scope}: direct read passed, exact row in verified matching case returned 404')
    assert allowed.status_code == 200
    assert [row['dictation_id'] for row in allowed.json['items']] == [foreign.dictation]
