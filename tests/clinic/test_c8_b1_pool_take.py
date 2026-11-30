"""C8-B1 (owner Q-WORKLIST-POOL): a Sekretariat member sees and takes untaken pool dictations.

Real clinic Flask startup and database, synthetic accounts only. Covers:
* a pool member sees the unassigned pool dictation in the worklist, a non-member does not;
* «Diktat übernehmen und schreiben»: take assigns to the member, then the write lease opens it editable;
* a member without the edit right, a non-member and a second taker cannot take.
"""

import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from src.clinic import pools, workflow
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.models import ClinicDictation
from src.database import db
from src.models import AuditEvent, Group, GroupMembership, Recording, User

ROOT = Path(__file__).resolve().parents[2]


def test_real_app_pool_take(tmp_path):
    env = {**os.environ, 'CLINIC_MODE': '1', 'SPEAKR_SKIP_BACKGROUND_TASKS': 'true', 'PYTHONPATH': str(ROOT),
           'TRANSCRIPTION_BASE_URL': 'http://127.0.0.1:9/v1',
           'SQLALCHEMY_DATABASE_URI': f'sqlite:///{tmp_path / "pool_take.db"}',
           'UPLOAD_FOLDER': str(tmp_path / 'uploads')}
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve())],
        env=env, cwd=ROOT, capture_output=True, text=True, timeout=120, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def _user(name, *, admin=False):
    user = User(username=name, name=name.capitalize(), email=f'{name}@example.invalid',
                password='synthetic', is_admin=admin)
    db.session.add(user)
    db.session.flush()
    db.session.add(ClinicAccountPolicy(user_id=user.id, status='active'))
    return user.id


def _staff_pool(owner, name, members):
    group = Group(name=name, created_by=owner)
    db.session.add(group)
    db.session.flush()
    staff = pools.ClinicStaffPool(group_id=group.id, created_by=owner)
    db.session.add(staff)
    db.session.flush()
    db.session.add_all(GroupMembership(group_id=group.id, user_id=user_id, role=role)
                       for user_id, role in members)
    return staff.id


def _dictation(author, pool):
    rec = Recording(user_id=author, title='Synthetisches Diktat', status='COMPLETED', original_filename='s.wav')
    db.session.add(rec)
    db.session.flush()
    item = workflow.start(db.session(), 'create', author_user_id=author, pool_id=pool)
    db.session.add(ClinicDictation(id=item.id, recording_id=rec.id, author_user_id=author,
                                   pool_id=pool, version_counter=0))
    workflow.transition(db.session(), item.id, 'send_online')
    workflow.transition(db.session(), item.id, 'recognition_done')
    return item.id, rec.id


def _client(app, actor):
    client = app.test_client()
    with client.session_transaction() as session:
        session.update(_user_id=str(actor), _fresh=True)
    return client, {'X-CSRFToken': client.get('/api/csrf-token').json['csrf_token']}


def _exercise():
    from src.app import app
    from src.init_db import initialize_database

    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        admin = _user('admin', admin=True)
        author, lead, typist, reader, outsider = map(_user, ('author', 'lead', 'typist', 'reader', 'outsider'))
        pool = pools.ClinicAuthorPool(name='Autoren', created_by=admin)
        db.session.add(pool)
        db.session.flush()
        staff = _staff_pool(admin, 'Sekretariat Bern', [(lead, 'admin'), (typist, 'member'), (reader, 'member')])
        _staff_pool(admin, 'Sekretariat Thun', [(outsider, 'member')])
        db.session.add(pools.ClinicPoolRoute(author_pool_id=pool.id, staff_pool_id=staff, created_by=admin))
        pool_id = pool.id
        db.session.commit()
        target, recording_id = _dictation(author, pool_id)
        second, _ = _dictation(author, pool_id)
        db.session.commit()
        # Fachrecht «Bearbeiten» im Geltungsbereich Pool, for the typist and the outsider only.
        pools.allow(typist, 'pool', pool_id=pool_id, actions=['view', 'play', 'edit'], actor_id=admin)
        pools.allow(outsider, 'pool', pool_id=pool_id, actions=['view', 'play', 'edit'], actor_id=admin)

    base = '/api/clinic/v1/dictations/'
    typist_b, reader_b, outsider_b, lead_b = (_client(app, user) for user in (typist, reader, outsider, lead))

    def worklist(browser):
        response = browser[0].get('/api/clinic/v1/worklist/rows')
        assert response.status_code == 200, response.json
        return {row['dictation_id']: row for row in response.json['items']}

    def state(browser, dictation=target):
        return browser[0].get(base + dictation + '/assignment/take')

    def take(browser, dictation=target, key=None, omit=()):
        c, csrf = browser
        headers = {**csrf, 'Idempotency-Key': key or str(uuid4())}
        return c.post(base + dictation + '/assignment/take',
                      headers={name: value for name, value in headers.items() if name not in omit})

    # Pool members see the untaken dictations of their Sekretariat; a non-member does not.
    assert {target, second} <= set(worklist(typist_b))
    assert {target, second} <= set(worklist(reader_b))
    assert not {target, second} & set(worklist(outsider_b))

    assert state(typist_b).json == {'may_take': True, 'member': True}
    assert state(reader_b).json == {'may_take': False, 'member': True}
    assert state(outsider_b).json == {'may_take': False, 'member': False}
    assert state(lead_b).json['member'] is True

    # Without the edit right, outside the routed Sekretariat or without the request proof: no take.
    assert take(reader_b).status_code == 409
    assert take(outsider_b).status_code == 409
    assert take(typist_b, omit=('X-CSRFToken',)).status_code == 400
    assert take(typist_b, omit=('Idempotency-Key',)).status_code == 400

    key = str(uuid4())
    taken = take(typist_b, key=key)
    assert taken.status_code == 200, taken.json
    assert taken.json['assignee_user_id'] == typist
    assert taken.json['etag'] == f'"{target}:1"'
    assert take(typist_b, key=key).json == taken.json  # replay, no second write
    assert take(typist_b).json['code'] == 'NOT_TAKEABLE'
    assert state(typist_b).json['may_take'] is False

    # The same click then opens the dictation editable: the write lease is granted.
    c, csrf = typist_b
    lease_state = c.get(base + target + '/leases')
    assert lease_state.status_code == 200 and lease_state.json['may_acquire'] is True
    acquired = c.post(base + target + '/leases', headers={**csrf, 'Idempotency-Key': str(uuid4())})
    assert acquired.status_code == 200, acquired.json
    assert acquired.json['holder_user_id'] == typist

    # The taken dictation leaves the other members' pool list; the second one stays.
    assert target not in worklist(reader_b) and second in worklist(reader_b)
    assert worklist(typist_b)[target]['assignee_user_id'] == typist

    with app.app_context():
        assert db.session.get(workflow.ClinicWorkflowDictation, target).assignee_user_id == typist
        events = AuditEvent.query.filter_by(event='recording.edited', recording_id=recording_id)
        assert [(row.actor_user_id, row.target_user_id, row.details) for row in events][0] == (
            typist, typist, {'fields': ['assignee', f'dictation:{target}']})


if __name__ == '__main__':
    _exercise()
