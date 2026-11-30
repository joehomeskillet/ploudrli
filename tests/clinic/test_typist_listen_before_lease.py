"""FX-AUDIO-03 (owner Q-F3): the routed staff pool may listen to a Bericht before the lease.

Synthetic data only. A member of the staff pool that a Bericht is routed to may
play its audio before taking over the edit lease. Editing still needs the
lease and its grants, other teams stay blocked, private recording types never
qualify, and an explicit deny wins.
"""

import hashlib
import io
import json
import uuid
import wave
from datetime import datetime, timezone
from io import BytesIO

import pytest
from flask import Flask
from flask_login import LoginManager, login_user

from src.app import app, db
from src.clinic import policy, pool_policy, pools, workflow
from src.clinic.ingest import IngestService
from src.clinic.models import ClinicDictation
from src.clinic.routes_audio import PATH, create_blueprint
from src.models import GroupMembership, User

NOW = datetime(2026, 11, 30, 8, 0, tzinfo=timezone.utc)
MS = 500


def _wav() -> bytes:
    out = io.BytesIO()
    with wave.open(out, 'wb') as writer:
        writer.setparams((1, 2, 16000, 16000 * MS // 1000, 'NONE', 'not compressed'))
        writer.writeframes(b'\x01\x00' * (16000 * MS // 1000))
    return out.getvalue()


def _user(prefix: str, *, admin: bool = False) -> int:
    tag = uuid.uuid4().hex[:8]
    user = User(username=f'{prefix}_{tag}', email=f'{prefix}_{tag}@example.invalid', password='x',
                is_admin=admin)
    db.session.add(user)
    db.session.commit()
    return user.id


@pytest.fixture
def scene(tmp_path, monkeypatch):
    """A routed Bericht: author pool linked to two staff pools, routed to team A."""
    monkeypatch.setenv('CLINIC_ORIGINALS_ROOT', str(tmp_path))
    data = _wav()
    with app.app_context():
        author, admin = _user('fxa3_author'), _user('fxa3_admin', admin=True)
        typist, other = _user('fxa3_typist'), _user('fxa3_other')
        tag = uuid.uuid4().hex[:6]
        author_pool = pools.create_author_pool(f'FXA3 Autoren {tag}', actor_id=admin)
        team = pools.create_staff_pool(f'FXA3 Team A {tag}', actor_id=admin)
        other_team = pools.create_staff_pool(f'FXA3 Team B {tag}', actor_id=admin)
        pools.link_staff_pool(author_pool.id, team.id, actor_id=admin)
        pools.link_staff_pool(author_pool.id, other_team.id, actor_id=admin)
        db.session.add_all([GroupMembership(group_id=team.group_id, user_id=typist, role='member'),
                            GroupMembership(group_id=other_team.group_id, user_id=other, role='member')])
        receipt = IngestService(tmp_path).store_original(
            BytesIO(data), declared_sha256=hashlib.sha256(data).hexdigest(), declared_size=len(data),
            origin='web', origin_ref='web:fx-audio-03', author_user_id=author,
            idempotency_key=f'fx-audio-03:{uuid.uuid4().hex}', now=NOW)
        dictation = db.session.get(ClinicDictation, receipt.dictation_id)
        dictation.pool_id = author_pool.id
        flow = db.session.get(workflow.ClinicWorkflowDictation, dictation.id)
        if flow is None:
            flow = workflow.ClinicWorkflowDictation(
                id=dictation.id, author_user_id=author, pool_id=author_pool.id,
                status=workflow.TO_WRITE, audio_seconds=1)
            db.session.add(flow)
        flow.assignee_user_id = None
        db.session.commit()
        yield dict(root=str(tmp_path), author=author, admin=admin, typist=typist, other=other,
                   dictation=dictation.id, author_pool=author_pool.id, team=team.id, other_team=other_team.id)


def _route(scene, mode='staff_pool', target=None):
    flow = db.session.get(workflow.ClinicWorkflowDictation, scene['dictation'])
    ids = [] if mode == 'self_correction' else [target or scene['team']]
    flow.routing_target_json = json.dumps(dict(mode=mode, target_ids=ids, recipient_user_ids=[],
                                                default_version=1))
    db.session.commit()


def _decisions(user_id, dictation_id):
    dictation = db.session.get(ClinicDictation, dictation_id)
    subject = policy.build_subject(user_id)
    return {action: pool_policy.decide(subject, action, dictation).allowed for action in sorted(policy.ACTIONS)}


@pytest.fixture
def client_for(scene):
    """The audio blueprint with the app's central decision (as ``src.app`` wires it)."""
    flask = Flask(__name__)
    flask.config.update(TESTING=True, SECRET_KEY='synthetic-fx-audio-03',
                        SQLALCHEMY_DATABASE_URI=app.config['SQLALCHEMY_DATABASE_URI'],
                        SQLALCHEMY_ENGINE_OPTIONS=app.config.get('SQLALCHEMY_ENGINE_OPTIONS', {}),
                        UPLOAD_FOLDER=scene['root'])
    db.init_app(flask)
    LoginManager(flask).user_loader(lambda uid: db.session.get(User, int(uid)))

    def authorize(user, action, dictation):
        subject = policy.build_subject(user.id)
        return pool_policy.decide(subject, action, dictation).allowed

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


def _current(scene) -> str:
    return PATH.replace('<uuid:dictation_id>', scene['dictation']) + '/audio-revisions/current'


def test_routed_team_member_hears_the_bericht_before_the_lease_but_cannot_edit(scene, client_for):
    with app.app_context():
        before = _decisions(scene['typist'], scene['dictation'])
        assert before['play'] is False
        _route(scene)
        after = _decisions(scene['typist'], scene['dictation'])
    assert client_for(scene['typist']).get(_current(scene)).status_code == 200
    assert after['play'] is True and after['edit'] is False
    # Only play changed; no other action was widened.
    assert {action for action in after if after[action] != before[action]} == {'play'}


def test_member_of_another_team_stays_blocked(scene, client_for):
    with app.app_context():
        _route(scene)
        assert _decisions(scene['other'], scene['dictation'])['play'] is False
    assert client_for(scene['other']).get(_current(scene)).status_code == 404


def test_only_a_staff_pool_routing_qualifies(scene, client_for):
    with app.app_context():
        _route(scene, mode='self_correction')
        assert _decisions(scene['typist'], scene['dictation'])['play'] is False
        _route(scene, target=scene['other_team'])
        assert _decisions(scene['typist'], scene['dictation'])['play'] is False
    assert client_for(scene['typist']).get(_current(scene)).status_code == 404


@pytest.mark.parametrize('kind', ['sitzung', 'patientengespraech', 'notiz'])
def test_private_type_never_qualifies(scene, client_for, kind):
    with app.app_context():
        _route(scene)
        dictation = db.session.get(ClinicDictation, scene['dictation'])
        dictation.configured_recording_type = kind
        db.session.commit()
        assert not dictation.is_report
        assert _decisions(scene['typist'], scene['dictation'])['play'] is False
    assert client_for(scene['typist']).get(_current(scene)).status_code == 404


def test_explicit_deny_wins(scene, client_for):
    with app.app_context():
        _route(scene)
        pools.deny(scene['typist'], 'pool', pool_id=scene['author_pool'], actor_id=scene['admin'],
                   actions=('play',))
        db.session.commit()
        assert _decisions(scene['typist'], scene['dictation'])['play'] is False
    assert client_for(scene['typist']).get(_current(scene)).status_code == 404


def test_author_is_unchanged(scene, client_for):
    with app.app_context():
        before = _decisions(scene['author'], scene['dictation'])
        _route(scene)
        assert _decisions(scene['author'], scene['dictation']) == before
    assert before['play'] is True and before['edit'] is True
    assert client_for(scene['author']).get(_current(scene)).status_code == 200
