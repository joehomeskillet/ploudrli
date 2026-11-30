"""FX-AUDIO-01: an initial audio revision that ingest deferred is created later, exactly once.

Ingest keeps the immutable original even when the first duration probe fails
and then has no ``ClinicAudioSessionState``. The first authorized read of
``audio-revisions/current`` retries the probe and creates the one initial
revision. An unauthorized reader still gets 404 and creates nothing.
"""

import hashlib
import io
import uuid
import wave
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import pytest
from flask import Flask
from flask_login import LoginManager, login_user

from src.app import app, db
from src.clinic.audio_revisions import ClinicAudioSessionState
from src.clinic.ingest import IngestError, IngestService, init_deferred_audio_revision
from src.clinic.models import ClinicAudioRevision, ClinicDictation, ClinicOriginal
from src.clinic.routes_audio import PATH, create_blueprint
from src.models import Recording, User

NOW = datetime(2026, 11, 30, 8, 0, tzinfo=timezone.utc)
MS = 500


def _wav(ms: int = MS, rate: int = 16000) -> bytes:
    out = io.BytesIO()
    with wave.open(out, 'wb') as writer:
        writer.setparams((1, 2, rate, rate * ms // 1000, 'NONE', 'not compressed'))
        writer.writeframes(b'\x01\x00' * (rate * ms // 1000))
    return out.getvalue()


def _user(prefix: str) -> int:
    tag = uuid.uuid4().hex[:8]
    user = User(username=f'{prefix}_{tag}', email=f'{prefix}_{tag}@example.invalid', password='x')
    db.session.add(user)
    db.session.commit()
    return user.id


def _revisions(dictation_id: str) -> int:
    return ClinicAudioRevision.query.filter_by(dictation_id=dictation_id).count()


@pytest.fixture
def deferred(tmp_path, monkeypatch):
    """A web-ingested dictation whose first duration probe failed (synthetic audio)."""
    monkeypatch.setenv('CLINIC_ORIGINALS_ROOT', str(tmp_path))
    data = _wav()
    with app.app_context():
        author, stranger = _user('fxa_author'), _user('fxa_stranger')

        def refuse(path, content_hash):
            raise IngestError('audio_unsupported', 'synthetic: first probe fails')

        with monkeypatch.context() as patch:
            patch.setattr('src.clinic.ingest.probe_original_duration_ms', refuse)
            receipt = IngestService(tmp_path).store_original(
                BytesIO(data), declared_sha256=hashlib.sha256(data).hexdigest(), declared_size=len(data),
                origin='web', origin_ref='web:fx-audio-01', author_user_id=author,
                idempotency_key=f'fx-audio-01:{uuid.uuid4().hex}', now=NOW)
        original = db.session.get(ClinicOriginal, receipt.original_id)
        stored = Path(tmp_path) / original.storage_key
        yield dict(root=str(tmp_path), author=author, stranger=stranger, dictation=receipt.dictation_id,
                   original=original.id, stored=stored, bytes=data)


@pytest.fixture
def client_for(deferred):
    flask = Flask(__name__)
    flask.config.update(TESTING=True, SECRET_KEY='synthetic-fx-audio-01',
                        SQLALCHEMY_DATABASE_URI=app.config['SQLALCHEMY_DATABASE_URI'],
                        SQLALCHEMY_ENGINE_OPTIONS=app.config.get('SQLALCHEMY_ENGINE_OPTIONS', {}),
                        UPLOAD_FOLDER=deferred['root'])
    db.init_app(flask)
    LoginManager(flask).user_loader(lambda uid: db.session.get(User, int(uid)))

    def authorize(user, action, dictation):
        return user.id == dictation.author_user_id and action in ('play', 'edit')

    flask.register_blueprint(create_blueprint(authorize=authorize, run_once=None, load_sources=None))

    @flask.get('/synthetic-login/<int:uid>')
    def login(uid):
        login_user(db.session.get(User, uid))
        return {}

    def make(uid: int):
        client = flask.test_client()
        client.get(f'/synthetic-login/{uid}')
        return client

    return make


def _current(deferred) -> str:
    return PATH.replace('<uuid:dictation_id>', deferred['dictation']) + '/audio-revisions/current'


def test_failed_first_probe_leaves_the_original_without_revision(deferred):
    with app.app_context():
        assert _revisions(deferred['dictation']) == 0
        assert ClinicAudioSessionState.query.filter_by(dictation_id=deferred['dictation']).count() == 0
    assert deferred['stored'].read_bytes() == deferred['bytes']


def test_authorized_read_creates_exactly_one_initial_revision(deferred, client_for):
    author = client_for(deferred['author'])
    first = author.get(_current(deferred))
    assert first.status_code == 200, first.get_data(as_text=True)
    assert first.json['undo_depth'] == 0 and first.json['redo_depth'] == 0
    assert first.json['segments'] == [{'source_id': deferred['original'], 'start_ms': 0, 'end_ms': MS}]
    second = author.get(_current(deferred))
    assert second.status_code == 200
    assert second.json['revision_id'] == first.json['revision_id']
    with app.app_context():
        assert _revisions(deferred['dictation']) == 1
        assert ClinicAudioSessionState.query.filter_by(dictation_id=deferred['dictation']).count() == 1
    assert deferred['stored'].read_bytes() == deferred['bytes']


def test_unauthorized_reader_gets_404_and_creates_nothing(deferred, client_for):
    stranger = client_for(deferred['stranger'])
    assert stranger.get(_current(deferred)).status_code == 404
    with app.app_context():
        assert _revisions(deferred['dictation']) == 0
    author = client_for(deferred['author'])
    assert author.get(_current(deferred)).status_code == 200
    assert stranger.get(_current(deferred)).status_code == 404
    assert deferred['stored'].read_bytes() == deferred['bytes']


def test_still_undecodable_original_stays_404_without_revision(deferred, client_for, monkeypatch):
    def refuse(path, content_hash):
        raise IngestError('audio_unsupported', 'synthetic: still not decodable')

    monkeypatch.setattr('src.clinic.ingest.probe_original_duration_ms', refuse)
    assert client_for(deferred['author']).get(_current(deferred)).status_code == 404
    with app.app_context():
        assert _revisions(deferred['dictation']) == 0
    assert deferred['stored'].read_bytes() == deferred['bytes']


def test_service_is_idempotent(deferred):
    with app.app_context():
        dictation = db.session.get(ClinicDictation, deferred['dictation'])
        first = init_deferred_audio_revision(dictation, deferred['root'])
        db.session.commit()
        again = init_deferred_audio_revision(dictation, deferred['root'])
        db.session.commit()
        assert first is not None and again.id == first.id
        assert _revisions(deferred['dictation']) == 1
    assert deferred['stored'].read_bytes() == deferred['bytes']


def test_pending_code_only_for_an_authorized_reader_with_an_original(deferred, client_for, monkeypatch):
    """FX-AUDIO-02: the 404 tells the Schreibplatz "still being prepared" apart from "no audio"."""
    def refuse(path, content_hash):
        raise IngestError('audio_unsupported', 'synthetic: still not decodable')

    monkeypatch.setattr('src.clinic.ingest.probe_original_duration_ms', refuse)
    pending = client_for(deferred['author']).get(_current(deferred))
    assert pending.status_code == 404
    assert pending.get_json()['code'] == 'AUDIO_PENDING'
    hidden = client_for(deferred['stranger']).get(_current(deferred))
    assert hidden.status_code == 404
    assert hidden.get_json()['code'] == 'NOT_FOUND'
    with app.app_context():
        recording = Recording(user_id=deferred['author'], title='Synthetisch ohne Original', status='PENDING')
        db.session.add(recording)
        db.session.flush()
        bare = ClinicDictation(recording_id=recording.id, author_user_id=deferred['author'])
        db.session.add(bare)
        db.session.commit()
        bare_id = bare.id
    missing = client_for(deferred['author']).get(_current({**deferred, 'dictation': bare_id}))
    assert missing.status_code == 404
    assert missing.get_json()['code'] == 'NOT_FOUND'
