import json
import wave
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import pytest

from src.app import app, db
from src.clinic import pools, startup
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.models import GroupMembership, ProcessingJob, User


URL = '/api/clinic/v1/imports/batch'


@pytest.fixture
def accounts(monkeypatch):
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
    with app.app_context():
        author, typist = [User(username=name, email=f'{name}@example.invalid', password='unused')
                          for name in ('batch-author', 'batch-typist')]
        admin = User(username='batch-admin', email='batch-admin@example.invalid', password='unused', is_admin=True)
        db.session.add_all([author, typist, admin])
        db.session.flush()
        db.session.add_all(ClinicAccountPolicy(user_id=user.id, status='active') for user in (author, typist, admin))
        db.session.commit()
        author_pool = pools.create_author_pool('Stapelimport Autoren', actor_id=admin.id)
        staff_pool = pools.create_staff_pool(f'Stapelimport {uuid4().hex[:8]}', actor_id=admin.id)
        pools.add_author_member(author_pool.id, author.id, actor_id=admin.id)
        pools.link_staff_pool(author_pool.id, staff_pool.id, actor_id=admin.id)
        db.session.add(GroupMembership(group_id=staff_pool.group_id, user_id=typist.id, role='member'))
        db.session.commit()
        return author.id, typist.id, admin.id, author_pool.id


def _wav(value, frames=1600):
    buffer = BytesIO()
    with wave.open(buffer, 'wb') as wav:
        wav.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
        wav.writeframes(value.to_bytes(2, 'little', signed=True) * frames)
    return buffer.getvalue()


def _client(user_id):
    client = app.test_client()
    with client.session_transaction() as session:
        session.update(_user_id=str(user_id), _fresh=True)
    return client


def _post(client, files, *, author=None, key='synthetic-batch-001', csrf=True):
    data = {'files': [(BytesIO(content), name) for name, content in files]}
    if author is not None:
        data['author_user_id'] = str(author)
    headers = {'Idempotency-Key': key}
    if csrf:
        headers['X-CSRF-Token'] = client.get('/api/csrf-token').json['csrf_token']
    return client.post(URL, data=data, headers=headers)


def test_mixed_batch_persists_named_audio_and_replays_without_creating_dictations(accounts):
    author = accounts[0]
    client = _client(author)
    names = ['Erster Bericht.wav', 'Defekt.wav', 'Zweiter Bericht.wav', 'Anhang.pdf']
    files = list(zip(names, [_wav(1), b'RIFF\x24\x00\x00\x00WAVEbroken', _wav(2), b'%PDF-1.7\n']))

    response = _post(client, files)
    assert response.status_code == 200
    assert response.cache_control.no_store
    items = response.json['items']
    assert [item['name'] for item in items] == names
    assert [item['status'] for item in items] == ['stored', 'rejected', 'stored', 'rejected']
    for index, code in ((1, 'invalid'), (3, 'unsupported')):
        assert items[index]['code'] == code
        assert items[index]['message']
        assert items[index]['dictation_id'] is None
        assert items[index]['original_id'] is None

    retry = _post(client, files)
    assert retry.status_code == 200
    repeated = retry.json['items']
    assert [item['status'] for item in repeated] == ['replayed', 'rejected', 'replayed', 'rejected']
    with app.app_context():
        assert ClinicDictation.query.filter_by(author_user_id=author).count() == 2
        assert ClinicOriginal.query.count() == 2
        assert ProcessingJob.query.filter_by(user_id=author, job_type='transcribe').count() == 2
        for index in (0, 2):
            item = items[index]
            assert item['dictation_id'] == repeated[index]['dictation_id']
            assert item['original_id'] == repeated[index]['original_id']
            original = db.session.get(ClinicOriginal, item['original_id'])
            assert original.dictation_id == item['dictation_id']
            assert json.loads(original.receipt)['origin_ref'] == names[index]
            assert db.session.get(ClinicDictation, original.dictation_id).pool_id == accounts[3]
            assert (Path(startup.originals_root(app)) / original.storage_key).read_bytes() == files[index][1]


def test_typist_membership_does_not_extend_single_upload_author_scope(accounts):
    author, typist, admin, pool = accounts
    client = _client(typist)
    files = [('Bericht.wav', _wav(3))]

    assert _post(client, files, author=author).status_code == 403
    assert _post(client, files, author=typist).status_code == 403
    with app.app_context():
        pools.add_author_member(pool, typist, actor_id=admin)
    own = _post(client, files, author=typist)
    assert own.status_code == 200
    assert own.json['items'][0]['status'] == 'stored'
    assert _post(_client(author), files).json['items'][0]['status'] == 'stored'
    with app.app_context():
        assert ClinicDictation.query.filter_by(author_user_id=author).count() == 1
        assert ClinicDictation.query.filter_by(author_user_id=typist).count() == 1


def test_batch_requires_session_csrf_and_idempotency_key(accounts):
    author = accounts[0]
    files = [('Bericht.wav', _wav(4))]
    assert _post(app.test_client(), files, csrf=False).status_code == 401
    assert _post(_client(author), files, csrf=False).status_code == 400
    assert _post(_client(author), files, key='').status_code == 400
    with app.app_context():
        db.session.get(ClinicAccountPolicy, author).status = 'disabled'
        db.session.commit()
    assert _post(_client(author), files).status_code == 403
    with app.app_context():
        assert ClinicDictation.query.count() == 0


def test_batch_enforces_storage_quota_and_still_replays(accounts):
    author = accounts[0]
    with app.app_context():
        db.session.get(User, author).storage_quota_mb = 1
        db.session.commit()
    client = _client(author)
    files = [('Gross.wav', _wav(5, frames=523200)), ('Kein Platz.wav', _wav(6))]

    first = _post(client, files)
    assert first.status_code == 200
    assert [item['status'] for item in first.json['items']] == ['stored', 'failed']
    assert first.json['items'][1]['code'] == 'storage_quota_exceeded'
    retry = _post(client, files)
    assert retry.status_code == 200
    assert [item['status'] for item in retry.json['items']] == ['replayed', 'failed']
    with app.app_context():
        assert ClinicDictation.query.filter_by(author_user_id=author).count() == 1
