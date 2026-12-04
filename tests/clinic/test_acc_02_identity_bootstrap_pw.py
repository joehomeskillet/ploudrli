"""Acceptance T-073, T-074, T-078 and T-079 on the running software."""

import os
import re
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bcrypt
import pytest
from sqlalchemy import create_engine, text
from werkzeug.security import check_password_hash

from src.app import app, db
from src.clinic import entra, identity
from src.init_db import widen_user_password_column
from src.models import AuditEvent, Recording, User
from src.services import audit

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts' / 'clinic_bootstrap_admin.py'
PASSWORD = 'correct horse battery staple'
DEFAULT_PASSWORD = 'administrator123'
POLICY_MESSAGE = (
    'Das Passwort muss 15–128 Zeichen lang sein und darf nicht auf der Sperrliste stehen.'
)
PHRASE_128 = ' ' + ('Südhang ' * 15) + 'αβγδεφ!'  # 128 code points; strip() differs
PUBLIC_ROUTES = (
    '/register', '/signup', '/sign-up', '/auth/register', '/api/register',
    '/forgot-password', '/resend-verification', '/reset-password/synthetic-token',
    '/verify-email/synthetic-token', '/bootstrap', '/setup', '/admin/bootstrap', '/api/bootstrap',
)


@pytest.fixture(autouse=True)
def _browser_csrf(monkeypatch):
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
    monkeypatch.delenv('PLOUDRLI_KEYCLOAK_ISSUER', raising=False)
    monkeypatch.delenv('PLOUDRLI_KEYCLOAK_ENFORCE_ADMISSION', raising=False)


def _csrf(client):
    page = client.get('/login')
    if page.status_code == 200:
        return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.get_data(as_text=True))[1]
    return client.get('/api/csrf-token').json['csrf_token']


def _login(client, name, password):
    return client.post('/login', data={
        'login_id': name, 'password': password, 'csrf_token': _csrf(client),
    })


def _column_password(user_id):
    with app.app_context():
        return db.session.execute(
            text('SELECT password FROM "user" WHERE id = :id'), {'id': user_id},
        ).scalar()


def _local_user(username, password_hash, *, status='active'):
    with app.app_context():
        row = User(username=username, email=f'{username}@example.invalid', password=password_hash)
        db.session.add(row)
        db.session.flush()
        db.session.add(identity.ClinicAccountPolicy(
            user_id=row.id, status=status, login_policy='local_only'))
        db.session.commit()
        return row.id


def _operator_env(db_path, upload, password):
    env = os.environ.copy()
    env.update({
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
        'PLOUDRLI_TEST_SQLITE': '1',
        'UPLOAD_FOLDER': str(upload),
        'SECRET_KEY': 'pytest-acc-02-secret',
        'RATELIMIT_ENABLED': 'false',
        'ENABLE_AUTO_PROCESSING': 'false',
        'DISABLE_VOICE_EMBEDDING_CHECK': 'true',
        'ADMIN_USERNAME': 'admin',
        'ADMIN_EMAIL': 'admin@example.invalid',
        'ADMIN_PASSWORD': DEFAULT_PASSWORD,
    })
    env.pop('CLINIC_BOOTSTRAP_PASSWORD', None)
    env.pop('CLINIC_PASSWORD_BLOCKLIST_FILE', None)
    if password is not None:
        env['CLINIC_BOOTSTRAP_PASSWORD'] = password
    return env


def _run_bootstrap(env, username, email):
    return subprocess.run(
        [sys.executable, str(SCRIPT), '--username', username, '--email', email],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=90, check=False,
    )


def _quiet(result, *secrets):
    output = result.stdout + result.stderr
    for secret in secrets:
        assert secret not in output


def _accounts(db_path):
    engine = create_engine(f'sqlite:///{db_path}')
    try:
        with engine.connect() as conn:
            users = conn.execute(text(
                'SELECT id, username, password, is_admin FROM "user" ORDER BY id')).all()
            policies = conn.execute(text(
                'SELECT user_id, status, login_policy, is_identity_admin '
                'FROM clinic_account_policy ORDER BY user_id')).all()
            markers = conn.execute(text('SELECT id, user_id FROM clinic_bootstrap_marker')).all()
    finally:
        engine.dispose()
    return users, policies, markers


def test_t_073_parallel_subprocess_bootstrap_has_one_admin_and_no_default_password(tmp_path):
    """T-073: two processes and a repeat create exactly one administrator."""
    db_path = tmp_path / 'bootstrap.db'
    upload = tmp_path / 'uploads'
    missing = _run_bootstrap(
        _operator_env(db_path, upload, None), 'operator_a', 'a@example.invalid')
    assert missing.returncode == 2
    assert 'no password supplied' in missing.stderr
    _quiet(missing, PASSWORD, DEFAULT_PASSWORD)
    assert not db_path.exists()

    weak = _run_bootstrap(
        _operator_env(db_path, upload, DEFAULT_PASSWORD), 'operator_weak', 'weak@example.invalid')
    assert weak.returncode == 2, weak.stderr[-1500:]
    assert 'blocklisted' in weak.stderr
    _quiet(weak, PASSWORD, DEFAULT_PASSWORD)
    users, policies, markers = _accounts(db_path)
    assert users == [] and policies == [] and markers == []

    env = _operator_env(db_path, upload, PASSWORD)
    with ThreadPoolExecutor(max_workers=2) as pool:
        race = list(pool.map(
            lambda spec: _run_bootstrap(env, *spec),
            (('operator_a', 'a@example.invalid'), ('operator_b', 'b@example.invalid')),
        ))
    for result in race:
        assert result.returncode == 0, result.stderr[-1500:]
        _quiet(result, PASSWORD, DEFAULT_PASSWORD)
    created = [result.stdout for result in race if 'created' in result.stdout]
    idle = [result.stdout for result in race if 'nothing changed' in result.stdout]
    assert len(created) == 1 and len(idle) == 1

    users, policies, markers = _accounts(db_path)
    assert len(users) == 1 and len(policies) == 1 and len(markers) == 1
    user, policy, marker = users[0], policies[0], markers[0]
    assert user.username in {'operator_a', 'operator_b'}
    assert user.username != 'admin'
    assert user.is_admin in (1, True)
    assert PASSWORD not in user.password and DEFAULT_PASSWORD not in user.password
    assert user.password.startswith('scrypt:131072:8:1$') and len(user.password) > 60
    assert check_password_hash(user.password, PASSWORD)
    assert not check_password_hash(user.password, DEFAULT_PASSWORD)
    assert (policy.status, policy.login_policy) == ('active', 'local_only')
    assert policy.is_identity_admin in (1, True)
    assert marker.id == 1 and marker.user_id == user.id
    snapshot = (user.password, user.username, len(users))

    again = _run_bootstrap(env, 'operator_c', 'c@example.invalid')
    assert again.returncode == 0, again.stderr[-1500:]
    assert 'nothing changed' in again.stdout
    _quiet(again, PASSWORD, DEFAULT_PASSWORD)
    users, policies, markers = _accounts(db_path)
    assert (users[0].password, users[0].username, len(users)) == snapshot
    assert len(policies) == 1 and len(markers) == 1


def test_t_073_public_registration_routes_return_404():
    """T-073: no public registration and no web bootstrap."""
    rules = {rule.rule for rule in app.url_map.iter_rules()}
    with app.app_context():
        before = User.query.count()
        markers = identity.ClinicBootstrapMarker.query.count()
    client = app.test_client()
    for path in PUBLIC_ROUTES:
        assert path not in rules
        for method in ('GET', 'POST'):
            response = client.open(path, method=method, data={
                'username': 'public_register', 'email': 'public@example.invalid',
                'password': PASSWORD,
            })
            assert response.status_code == 404, (method, path, response.status_code)
    with app.app_context():
        assert User.query.count() == before
        assert identity.ClinicBootstrapMarker.query.count() == markers
        assert User.query.filter_by(username='public_register').first() is None


@pytest.mark.parametrize('mutation,fields', [
    pytest.param({'status': 'disabled'}, ['status'], id='disable'),
    pytest.param({'is_admin': False}, ['is_admin', 'is_identity_admin'], id='deprivilege'),
    pytest.param({'login_policy': 'entra_only'}, ['login_policy'], id='entra_only'),
])
def test_t_074_last_local_identity_admin_blocked_until_second_admin(mutation, fields):
    """T-074: the last local identity administrator stays until a second one is active."""
    label = next(iter(mutation))
    with app.app_context():
        audit.flush()
        assert identity.bootstrap_first_admin(
            f'id_admin_{label}', f'{label}@example.invalid', PASSWORD)
        first = User.query.filter_by(username=f'id_admin_{label}').one()
        first_id = first.id
        password_hash = first.password
        recording = Recording(user_id=first_id, title='Synthetic dictation', original_filename='acc02.wav')
        db.session.add(recording)
        if 'login_policy' in mutation:
            db.session.add(entra.ClinicExternalIdentity(
                user_id=first_id, issuer='https://issuer.example.invalid', tenant_id='synthetic',
                subject=f'subject-{label}', created_by=first_id))
        db.session.commit()
        recording_id = recording.id
        existing = {row.id for row in AuditEvent.query.filter_by(
            event='admin.user.changed', target_user_id=first_id)}

    client = app.test_client()
    assert _login(client, f'id_admin_{label}', PASSWORD).status_code == 302

    def change():
        return client.put(
            f'/admin/users/{first_id}',
            json={'expected_version': 1, **mutation},
            headers={'X-CSRFToken': _csrf(client)},
        )

    refused = change()
    assert refused.status_code == 409 and refused.json['code'] == 'last_local_identity_admin'
    with app.app_context():
        audit.flush()
        assert {row.id for row in AuditEvent.query.filter_by(
            event='admin.user.changed', target_user_id=first_id)} == existing
        policy = db.session.get(identity.ClinicAccountPolicy, first_id)
        assert (policy.status, policy.login_policy, policy.is_identity_admin) == ('active', 'local_only', True)
        assert db.session.get(User, first_id).is_admin is True
        second = User(username=f'second_{label}', email=f'second-{label}@example.invalid',
                      password=password_hash, is_admin=True)
        db.session.add(second)
        db.session.flush()
        second_id = second.id
        db.session.add(identity.ClinicAccountPolicy(
            user_id=second_id, status='pending_activation', login_policy='local_only',
            is_identity_admin=True))
        db.session.commit()

    assert change().status_code == 409
    with app.app_context():
        db.session.get(identity.ClinicAccountPolicy, second_id).status = 'active'
        db.session.commit()

    changed = change()
    assert changed.status_code == 200 and changed.json['version'] == 2
    assert client.get('/account').status_code == 302
    with app.app_context():
        audit.flush()
        event = AuditEvent.query.filter_by(
            event='admin.user.changed', target_user_id=first_id).filter(
            AuditEvent.id.not_in(existing)).one()
        assert event.actor_user_id == first_id and event.details['fields'] == fields
        assert db.session.get(User, first_id) is not None
        assert db.session.get(Recording, recording_id).user_id == first_id
        if 'login_policy' in mutation:
            assert db.session.get(User, first_id).password is None


def _migrated_bcrypt(tmp_path, password):
    """T-078: VARCHAR(60) fixture widened to TEXT; bcrypt bytes stay intact."""
    engine = create_engine('sqlite:///' + (tmp_path / 'legacy.db').as_posix())
    raw = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=4)).decode()
    assert len(raw) == 60 and len(password.encode()) <= 72
    try:
        with engine.begin() as conn:
            conn.execute(text(
                'CREATE TABLE "user" ('
                'id INTEGER PRIMARY KEY, username VARCHAR(20) NOT NULL, '
                'email VARCHAR(120) NOT NULL, password VARCHAR(60), ui_language VARCHAR(10))'
            ))
            conn.execute(text(
                'INSERT INTO "user" (id, username, email, password) '
                'VALUES (1, \'legacy\', \'legacy@example.invalid\', :password)'
            ), {'password': raw})
        assert widen_user_password_column(engine) is True
        with engine.connect() as conn:
            kept = conn.execute(text('SELECT password FROM "user" WHERE id = 1')).scalar()
            columns = conn.execute(text('PRAGMA table_info("user")')).fetchall()
    finally:
        engine.dispose()
    kind = next(row[2] for row in columns if row[1] == 'password')
    assert kind.upper() == 'TEXT' and kept == raw
    return raw


def test_t_078_http_login_rehashes_migrated_legacy_bcrypt(tmp_path):
    """T-078: POST /login upgrades a migrated bcrypt hash to scrypt."""
    legacy_password = 'legacy clinic passphrase'
    stored = _migrated_bcrypt(tmp_path, legacy_password)
    uid = _local_user('legacy_login', stored)
    assert _column_password(uid) == stored and len(stored) == 60
    client = app.test_client()
    assert _login(client, 'legacy_login', 'legacy clinic passphras').status_code == 200
    assert _column_password(uid) == stored
    assert _login(client, 'legacy_login', legacy_password).status_code == 302
    upgraded = _column_password(uid)
    assert upgraded.startswith('scrypt:131072:8:1$') and len(upgraded) > 60 and upgraded != stored
    assert identity.verify_password(upgraded, legacy_password) == (True, False)
    assert _login(app.test_client(), 'legacy_login', legacy_password).status_code == 302
    assert _column_password(uid) == upgraded


@pytest.mark.parametrize('stored', [
    pytest.param('plaintext-password-value', id='plaintext'),
    pytest.param('$2b$12$short', id='truncated-bcrypt'),
    pytest.param('x' * 200, id='two-hundred-chars'),
])
def test_t_078_http_login_refuses_unknown_hash(stored):
    """T-078: unknown password text is refused and read back uncut."""
    uid = _local_user('unknown_' + str(len(stored)), stored)
    assert _column_password(uid) == stored
    assert _login(app.test_client(), 'unknown_' + str(len(stored)), PASSWORD).status_code == 200
    assert _column_password(uid) == stored


def test_t_078_http_login_keeps_passphrase_beyond_72_bytes():
    """T-078: a passphrase longer than the bcrypt byte limit is not cut."""
    phrase = 'ü' * 40
    prefix = 'ü' * 36
    assert len(phrase.encode()) == 80 and len(prefix.encode()) == 72
    stored = identity.hash_password(phrase)
    assert len(stored) > 60
    uid = _local_user('long_unicode', stored)
    assert _column_password(uid) == stored
    client = app.test_client()
    assert _login(client, 'long_unicode', prefix).status_code == 200
    assert _column_password(uid) == stored
    assert _login(client, 'long_unicode', phrase).status_code == 302
    assert _column_password(uid) == stored
    with client.session_transaction() as state:
        assert state.get('_user_id') == str(uid)


def test_t_079_activation_rejects_weak_and_accepts_128_character_passphrase(tmp_path, monkeypatch):
    """T-079: POST /login?activate=1 applies the local blocklist and the full passphrase."""
    assert len(PHRASE_128) == 128
    assert PHRASE_128 != PHRASE_128.strip() and ' ' in PHRASE_128
    blocklist = tmp_path / 'blocklist.txt'
    blocklist.write_text('# kommentar\n\nKlinik Südhang Geheim\n', encoding='utf-8')
    monkeypatch.setenv(identity.BLOCKLIST_FILE_ENV, str(blocklist))
    calls = []

    def _refuse_network(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError('external password service contacted')

    monkeypatch.setattr(socket, 'create_connection', _refuse_network)
    uid = _local_user('activate_me', None, status='pending_activation')
    with app.app_context():
        issued = identity.issue_recovery(uid, issued_by=uid, expected_version=1)
    client = app.test_client()

    def submit(password):
        response = client.post('/login?activate=1', data={
            'csrf_token': _csrf(client), 'purpose': 'activate_local', 'code': issued.code,
            'new_password': password, 'confirmation': password,
        })
        assert response.status_code == 303, response.status_code
        page = client.get(response.location)
        return response, page.get_data(as_text=True)

    for weak in ('a' * 14, 'passwordpassword', 'klinik südhang geheim'):
        response, body = submit(weak)
        assert response.location.endswith('/login?activate=1')
        assert POLICY_MESSAGE in body
        assert weak not in body and issued.code not in body
        with app.app_context():
            user = db.session.get(User, uid)
            policy = db.session.get(identity.ClinicAccountPolicy, uid)
            assert user.password is None and policy.status == 'pending_activation'

    response, body = submit(PHRASE_128)
    assert 'activate=1' not in response.location
    assert 'Ihr Konto ist aktiviert.' in body
    assert PHRASE_128 not in body and issued.code not in body
    with app.app_context():
        stored = _column_password(uid)
        status = db.session.get(identity.ClinicAccountPolicy, uid).status
    assert status == 'active'
    assert stored.startswith('scrypt:131072:8:1$') and PHRASE_128 not in stored
    assert identity.verify_password(stored, PHRASE_128) == (True, False)
    assert identity.verify_password(stored, PHRASE_128.strip()) == (False, False)
    assert identity.verify_password(stored, PHRASE_128[:72]) == (False, False)
    assert _login(client, 'activate_me', PHRASE_128.strip()).status_code == 200
    assert _login(client, 'activate_me', PHRASE_128).status_code == 302
    assert calls == []
