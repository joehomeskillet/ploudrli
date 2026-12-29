"""T-031: audit events of real actions cannot be altered or removed by the app.

The acceptance action runs end to end in a fresh process against its own
database: app start (which installs the guards), sign-in, admin content access,
assignment, release (Freigabe), export and an admin setting, followed by raw SQL
and ORM attempts to change those rows. Synthetic data only.

The configured test database decides what is proven. Default (SQLite): the
triggers. With ``PYTEST_DATABASE_URI`` of a disposable PostgreSQL and a
superuser login (``scripts/clinic_pg_run.sh -k d_t_031``): the separate table
owner, in databases and roles that the test creates and drops itself.
"""
from __future__ import annotations

import json
import os
import secrets
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError

ROOT = Path(__file__).resolve().parents[2]
PASSWORD = 'Synthetic-Passw0rd!'
PG_URI = os.environ.get('PYTEST_DATABASE_URI', '')
MUTATIONS = (
    "UPDATE audit_event SET outcome = 'failed'",
    'DELETE FROM audit_event',
)


def _child(mode: str, uri: str, tmp_path: Path) -> dict:
    env = {**os.environ, 'SPEAKR_SKIP_BACKGROUND_TASKS': 'true', 'PYTHONPATH': str(ROOT),
           'TRANSCRIPTION_BASE_URL': 'http://127.0.0.1:9/v1', 'SQLALCHEMY_DATABASE_URI': uri,
           'UPLOAD_FOLDER': str(tmp_path / 'uploads'),
           'CLINIC_PROFILE': 'staging'}  # synthetic KIS double; production keeps release closed
    result = subprocess.run([sys.executable, str(Path(__file__).resolve()), mode], env=env, cwd=ROOT,
                            capture_output=True, text=True, timeout=240, check=False)
    assert result.returncode == 0, result.stdout[-4000:] + result.stderr[-6000:]
    line = next(line for line in result.stdout.splitlines() if line.startswith('RESULT '))
    return json.loads(line[len('RESULT '):]) | {'log': result.stdout + result.stderr}


# --- Run in the child process ----------------------------------------------

def _rows():
    from src.database import db

    with db.engine.connect() as conn:
        return [tuple(row) for row in conn.execute(text(
            'SELECT id, event, actor_user_id, recording_id, outcome FROM audit_event ORDER BY id'))]


def _refused(statement: str) -> str:
    from src.database import db

    try:
        with db.engine.begin() as conn:
            conn.execute(text(statement))
    except DBAPIError as exc:
        return getattr(exc.orig, 'pgcode', None) or str(exc.orig)
    return ''


def _exercise() -> dict:
    from src.app import app, bcrypt
    from src.clinic import lease, pools, revisions, workflow
    from src.clinic.context_grants import ClinicContextGrantUse
    from src.clinic.models import (ClinicAudioRevision, ClinicContextRevision, ClinicDictation,
                                   ClinicOriginal)
    from src.database import db
    from src.models import AuditEvent, Recording, User
    from src.services import audit
    from tests.clinic.test_wp_v8_assignment_route import _client, _dictation, _staff_pool, _user

    app.config.update(TESTING=True)
    with app.app_context():
        admin = _user('admin', admin=True)
        author, typist = _user('author'), _user('typist')
        db.session.get(User, admin).password = bcrypt.generate_password_hash(PASSWORD).decode()
        pool = pools.ClinicAuthorPool(name='Authors', created_by=admin)
        db.session.add(pool)
        db.session.flush()
        staff = _staff_pool(admin, 'Staff', [(typist, 'member')])
        db.session.add(pools.ClinicPoolRoute(author_pool_id=pool.id, staff_pool_id=staff, created_by=admin))
        # Release and export are never implied by owning a dictation.
        pools.allow(author, 'own', actor_id=admin, actions=['release', 'export'])
        sent, recording_id = _dictation(author, pool.id, sent=True)
        db.session.get(Recording, recording_id).transcription = 'Synthetischer Text.'

        # A second dictation that is ready for the final release by its author.
        recording = Recording(user_id=author, title='Synthetisch', status='COMPLETED')
        db.session.add(recording)
        db.session.flush()
        item = workflow.start(db.session(), 'create', author_user_id=author, pool_id=pool.id,
                              assignee_user_id=author)
        dictation = ClinicDictation(id=item.id, recording_id=recording.id, author_user_id=author,
                                    pool_id=pool.id, version_counter=0)
        db.session.add(dictation)
        db.session.flush()
        for trigger in ('send_offline', 'skip_recognition'):
            workflow.transition(db.session(), item.id, trigger)
        original = ClinicOriginal(dictation_id=item.id, content_hash='a' * 64, size_bytes=1,
                                  storage_key='original/t031', receipt='stored', origin_ref='test')
        db.session.add(original)
        db.session.flush()
        head = revisions.add_human_revision(dictation, None, 'Freigegebener Text.', author,
                                            original_version=original)
        sound = ClinicAudioRevision(dictation_id=item.id, content_hash='b' * 64)
        context = ClinicContextRevision(dictation_id=item.id, source_system='test', tenant_scope='test',
                                        case_ref='c', patient_ref='p')
        db.session.add_all([sound, context])
        db.session.flush()
        # Provenance of a consumed synthetic KIS grant; without it a release is refused.
        db.session.add(ClinicContextGrantUse(
            revision_id=context.id, nonce_digest='c' * 64, issuer='test', audience='test',
            actor_user_id=author, subject_reference='synthetic', purpose='bind',
            verified_at=datetime.now(timezone.utc)))
        held = lease.acquire(item.id, author, datetime.now(timezone.utc))
        db.session.commit()
        release = {'lease_id': held.id, 'lease_generation': held.generation, 'original_version_id': sound.id,
                   'transcript_revision_id': head.id, 'context_revision_id': context.id,
                   'document_type': 'report', 'mode': 'PLATFORM_REVIEWED_KIS_DRAFT',
                   'text_sha256': head.normalised_text_hash, 'confirmed_content': True,
                   'confirmed_context': True}
        released, released_recording, text_id = item.id, recording.id, head.id
        admin_email = db.session.get(User, admin).email

    # Sign-in and admin actions through the real routes.
    web = app.test_client()
    token = {'X-CSRFToken': web.get('/api/csrf-token').json['csrf_token']}
    signed_in = web.post('/login', data={'email': admin_email, 'password': PASSWORD}, headers=token)
    assert signed_in.status_code == 302, signed_in.status_code
    opened = web.get(f'/api/admin/clinic/dictations/{recording_id}/transcript')
    assert opened.status_code == 200, opened.get_data(as_text=True)
    token = {'X-CSRFToken': web.get('/api/csrf-token').json['csrf_token']}
    setting = web.post('/admin/settings', json={'key': 'audit_log_retention_days', 'value': '400'},
                       headers=token)
    assert setting.status_code == 200, setting.get_data(as_text=True)

    admin_web, headers = _client(app, admin)
    assigned = admin_web.post(f'/api/clinic/v1/dictations/{sent}/assignment', json={'assignee_user_id': typist},
                              headers=headers | {'Idempotency-Key': str(uuid4()), 'If-Match': f'"{sent}:0"'})
    assert assigned.status_code == 200, assigned.get_data(as_text=True)

    author_web, headers = _client(app, author)
    with app.app_context():
        version = db.session.get(ClinicDictation, released).version_counter
    done = author_web.post(f'/api/clinic/v1/dictations/{released}/releases', json=release,
                           headers=headers | {'Idempotency-Key': str(uuid4()),
                                              'If-Match': f'"{released}:{version}"'})
    assert done.status_code == 201, done.get_data(as_text=True)
    exported = author_web.post(f'/api/clinic/v1/dictations/{released}/exports',
                               headers=headers | {'Idempotency-Key': str(uuid4())},
                               json={'revision_id': text_id, 'format': 'txt'})
    assert exported.status_code == 201, exported.get_data(as_text=True)
    download = author_web.get(f"/api/clinic/v1/dictations/{released}/exports/{exported.json['id']}/download")
    assert download.status_code == 200

    admin_web, headers = _client(app, admin)
    log_file = admin_web.get('/admin/audit-log/export?format=jsonl')
    assert log_file.status_code == 200 and log_file.get_data()
    page = admin_web.get('/admin/audit-log?limit=500')
    assert page.status_code == 200
    # The log offers reading only.
    for method in ('delete', 'put', 'patch', 'post'):
        reply = getattr(admin_web, method)('/admin/audit-log', headers=headers)
        assert reply.status_code == 405, (method, reply.status_code)

    with app.app_context():
        assert audit.flush(timeout=15)
        before = _rows()
        refusals = [_refused(statement) for statement in MUTATIONS]
        if db.engine.name == 'postgresql':
            refusals.append(_refused('TRUNCATE audit_event'))
        for attempt in (lambda: AuditEvent.query.delete(synchronize_session=False),
                        lambda: AuditEvent.query.update({'outcome': 'failed'}, synchronize_session=False),
                        lambda: (db.session.delete(AuditEvent.query.first()), db.session.flush())):
            try:
                attempt()
                db.session.commit()
                refusals.append('')
            except (DBAPIError, RuntimeError) as exc:
                db.session.rollback()
                refusals.append(type(exc).__name__)
        after = _rows()
        # Appending still works after the refused attempts.
        assert audit.record_in_tx('admin.user.unlocked', force=True, actor_kind='system') is not None
        db.session.commit()
        appended = len(_rows()) - len(after)

    return {
        'protection': page.json['protection'], 'before': before, 'unchanged': before == after,
        'refusals': refusals, 'appended': appended, 'admin': admin, 'author': author,
        'recording': recording_id, 'released_recording': released_recording,
    }


def _start_only() -> dict:
    """A further app start on an existing database: migrations and one append."""
    import logging

    errors = []

    class Collect(logging.Handler):
        def emit(self, record):
            if record.levelno >= logging.ERROR:
                errors.append(record.getMessage())

    logging.getLogger().addHandler(Collect())
    from src.app import app
    from src.clinic.audit_db_guards import audit_protection
    from src.database import db
    from src.init_db import initialize_database
    from src.services import audit

    app.logger.addHandler(Collect())
    with app.app_context():
        initialize_database(app)
        assert audit.record_in_tx('admin.user.unlocked', force=True, actor_kind='system') is not None
        db.session.commit()
        assert audit.record('audit.viewed', actor_kind='system') and audit.flush(timeout=15)
        return {'protection': audit_protection(db.engine), 'errors': errors, 'rows': len(_rows()),
                'refusals': [_refused(statement) for statement in MUTATIONS]}


# --- Checks ----------------------------------------------------------------

def _assert_acceptance(result: dict, protection: str) -> None:
    rows = result['before']
    events = {row[1] for row in rows}
    assert {'auth.login.succeeded', 'recording.content.read', 'recording.edited', 'admin.setting.changed',
            'audit.exported', 'audit.viewed'} <= events, events
    admin, author = result['admin'], result['author']

    def logged(event, actor, recording):
        return any(row[1:4] == [event, actor, recording] for row in rows)

    assert logged('recording.content.read', admin, result['recording'])  # access
    assert logged('recording.edited', admin, result['recording'])  # assignment
    assert logged('recording.edited', author, result['released_recording'])  # release
    assert logged('recording.content.read', author, result['released_recording'])  # export
    assert result['refusals'] and all(result['refusals']), result['refusals']
    assert result['unchanged'] and result['appended'] == 1
    assert result['protection'] == protection


class _Server:
    """Own databases and roles on a disposable server, dropped afterwards."""

    def __init__(self):
        self.url = make_url(PG_URI)
        self.admin = create_engine(self.url, isolation_level='AUTOCOMMIT')
        self.tag = 't031_' + secrets.token_hex(4)
        self.password = secrets.token_hex(12)
        self.roles, self.databases = [], []
        with self.admin.connect() as conn:
            assert conn.execute(text('SELECT rolsuper FROM pg_roles WHERE rolname = current_user')).scalar(), \
                'the PostgreSQL proof needs a superuser on a disposable server'

    def sql(self, statement):
        with self.admin.connect() as conn:
            conn.exec_driver_sql(statement)

    def role(self, name, attributes=''):
        name = f'{self.tag}_{name}'
        self.sql(f"CREATE ROLE {name} LOGIN {attributes} PASSWORD '{self.password}'")
        self.roles.append(name)
        return name

    def database(self, name, owner):
        name = f'{self.tag}_{name}'
        self.sql(f'CREATE DATABASE {name} OWNER {owner}')
        self.databases.append(name)
        return name

    def uri(self, database, role=None):
        url = self.url.set(database=database)
        if role:
            url = url.set(username=role, password=self.password)
        return url.render_as_string(hide_password=False)

    def owner_script(self, database, *args):
        env = {**os.environ, 'AUDIT_ADMIN_DATABASE_URL': self.uri(database),
               'AUDIT_APP_PASSWORD': self.password, 'PYTHONPATH': str(ROOT)}
        return subprocess.run([sys.executable, str(ROOT / 'scripts' / 'clinic_audit_owner.py'), *args],
                              env=env, cwd=ROOT, capture_output=True, text=True, timeout=120, check=False)

    def query(self, database, sql, role=None):
        engine = create_engine(self.uri(database, role))
        try:
            with engine.begin() as conn:
                result = conn.execute(text(sql))
                return result.scalar() if result.returns_rows else None
        finally:
            engine.dispose()

    def close(self):
        for name in self.databases:
            self.sql(f'DROP DATABASE IF EXISTS {name} WITH (FORCE)')
        for name in reversed(self.roles):
            self.sql(f'DROP ROLE IF EXISTS {name}')
        self.admin.dispose()


@contextmanager
def _server():
    box = _Server()
    try:
        yield box
    finally:
        box.close()


def _owner_of(server, database):
    return server.query(database, "SELECT tableowner FROM pg_tables WHERE tablename = 'audit_event'")


def _postgres_separate_owner(server, tmp_path):
    """The app signs in as a plain login that owns its database (w064)."""
    owner = f'{server.tag}_audit'
    server.roles.append(owner)  # created by the script
    app_role = server.role('app')
    database = server.database('db', app_role)
    uri = server.uri(database, app_role)
    args = ('--app-role', app_role, '--owner-role', owner)

    first = _child('start', uri, tmp_path)
    assert first['protection'] == 'basic' and all(first['refusals'])

    dry = server.owner_script(database, *args)
    assert dry.returncode == 0 and 'DRY RUN' in dry.stdout, dry.stdout + dry.stderr
    assert _owner_of(server, database) == app_role
    assert server.query(database, f"SELECT count(*) FROM pg_roles WHERE rolname = '{owner}'") == 0

    for _ in range(2):  # idempotent
        applied = server.owner_script(database, *args, '--apply')
        assert applied.returncode == 0, applied.stdout + applied.stderr
        assert _owner_of(server, database) == owner

    result = _child('exercise', uri, tmp_path)
    _assert_acceptance(result, 'locked')
    assert result['refusals'][:3] == ['42501'] * 3
    again = _child('start', uri, tmp_path)
    assert again['protection'] == 'locked' and again['errors'] == [], again['errors']
    assert server.query(database, "SELECT count(*) FROM pg_trigger WHERE tgenabled = 'O' AND tgname IN ("
                        "'clinic_audio_invalidation_event_immutable', 'clinic_release_supersession_append_only', "
                        "'clinic_vocabulary_review_decision_append_only')", app_role) == 3

    # A wrongly owned clinic table must raise the existing migration error while audit stays locked.
    server.query(database, f'ALTER TABLE clinic_audio_invalidation_event OWNER TO {owner}')
    try:
        denied = _child('start', uri, tmp_path)
        assert denied['protection'] == 'locked'
        assert any("Migration section 'clinic integrity' failed" in error and
                   'must be owner of relation clinic_audio_invalidation_event' in error
                   for error in denied['errors']), denied['errors']
    finally:
        server.query(database, f'ALTER TABLE clinic_audio_invalidation_event OWNER TO {app_role}')

    for statement in (
            'ALTER TABLE audit_event DISABLE TRIGGER USER',
            'DROP TRIGGER audit_event_append_only ON audit_event',
            'DROP TABLE audit_event',
            'DROP SCHEMA public CASCADE',
            'CREATE OR REPLACE FUNCTION audit_event_locked() RETURNS trigger LANGUAGE plpgsql '
            'AS $$ BEGIN RETURN NEW; END $$',
            f'SET ROLE {owner}',
            "SET session_replication_role = 'replica'",
            "SELECT setval(pg_get_serial_sequence('audit_event', 'id'), 1)",
    ):
        with pytest.raises(DBAPIError) as caught:
            server.query(database, statement, app_role)
        assert caught.value.orig.pgcode == '42501', statement

    for _ in range(2):
        undone = server.owner_script(database, *args, '--rollback', '--apply')
        assert undone.returncode == 0, undone.stdout + undone.stderr
        assert _owner_of(server, database) == app_role
    assert _child('start', uri, tmp_path)['protection'] == 'basic'


def _postgres_app_on_superuser(server, tmp_path):
    """The app signs in as a superuser (POSTGRES_USER): it gets a new plain login."""
    owner, app_role = f'{server.tag}_audit2', f'{server.tag}_plain'
    server.roles.extend([owner, app_role])  # created by the script
    boss = server.role('boss', 'SUPERUSER')
    database = server.database('db2', boss)
    assert _child('start', server.uri(database, boss), tmp_path)['protection'] == 'basic'

    refused = server.owner_script(database, '--app-role', boss, '--owner-role', owner, '--apply')
    assert refused.returncode == 1 and 'REFUSED' in refused.stdout, refused.stdout + refused.stderr
    assert _owner_of(server, database) == boss

    args = ('--app-role', app_role, '--owner-role', owner, '--apply')
    applied = server.owner_script(database, *args)
    assert applied.returncode == 0, applied.stdout + applied.stderr
    assert server.password not in applied.stdout
    started = _child('start', server.uri(database, app_role), tmp_path)
    assert started['protection'] == 'locked' and all(started['refusals'])
    assert started['errors'] == [], started['errors']

    undone = server.owner_script(database, *args, '--rollback')
    assert undone.returncode == 0, undone.stdout + undone.stderr
    assert _owner_of(server, database) == boss
    assert server.query(database, "SELECT count(*) FROM pg_tables WHERE schemaname = 'public' "
                                  f"AND tableowner = '{app_role}'") == 0
    assert _child('start', server.uri(database, boss), tmp_path)['errors'] == []


# --- Tests -----------------------------------------------------------------

def test_t031_app_cannot_alter_or_delete_its_audit_events(tmp_path):
    if PG_URI.startswith('postgresql'):
        with _server() as server:
            _postgres_separate_owner(server, tmp_path)
            _postgres_app_on_superuser(server, tmp_path)
        print('T-031 proven on PostgreSQL')
        return
    result = _child('exercise', f'sqlite:///{tmp_path / "t031.db"}', tmp_path)
    _assert_acceptance(result, 'basic')
    assert 'Audit log is only partly protected' in result['log']
    print('T-031 proven on SQLite (triggers)')


def test_database_without_triggers_reports_missing():
    from src.clinic.audit_db_guards import audit_protection

    engine = create_engine('sqlite://')
    assert audit_protection(engine) == 'missing'
    engine.dispose()


def test_admin_page_names_every_protection_level():
    page = (ROOT / 'templates' / 'admin.html').read_text(encoding='utf-8')
    assert 'auditProtection.value = data.protection' in page
    assert 'auditHasFilters, auditProtection,' in page  # returned from setup(), else never shown
    for words in ('Schutz der Einträge: Vollständig', 'Schutz der Einträge: Nur teilweise',
                  'Schutz der Einträge: Fehlt'):
        assert words in page


if __name__ == '__main__':
    outcome = {'exercise': _exercise, 'start': _start_only}[sys.argv[1]]()
    print('RESULT ' + json.dumps(outcome, default=str), flush=True)
