"""WP-ACC-04: software execution of T-080, T-081, T-093 and T-094. Synthetic data only.
Acceptance clauses the product misses today are findings in the work package report.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection
from http.cookies import SimpleCookie
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlencode

import pytest
from playwright.sync_api import expect, sync_playwright
from sqlalchemy import select

from src.app import app, db
from src.clinic import identity, live_phrases, live_session, routes_live, routes_live_stream as stream
from src.clinic.models import ClinicDictation, ClinicTranscriptRevision
from src.models import AuditEvent, LoginFailure, Recording, SystemSetting, User
from src.services import audit, session_policy
from test_audit_live_asr_transport import _MODEL
from test_audit_live_stream_api import BEGIN, ORIGIN, PCM, ManualSpeaches, _headers, _wire
from test_wp_identity_login_wire import login as form_login, token as csrf_token

ROOT = Path(__file__).resolve().parents[2]
PASSWORD = 'synthetic acceptance phrase 04'
NEW_PASSWORD = 'synthetic acceptance phrase 40'
THIRD_PASSWORD = 'synthetic acceptance phrase 77'
WRONG = 'wrong synthetic phrase'
TRUSTED_PROXY = '127.0.0.9'
AUDIO = b'RIFF synthetic acceptance audio bytes'
SERVER = ('from werkzeug.serving import make_server\nfrom src.app import app\n'
          'server = make_server("127.0.0.1", 0, app, threaded=True)\n'
          'print(f"ACC04-READY {server.server_port}", flush=True)\nserver.serve_forever()\n')


@pytest.fixture(autouse=True)
def _real_csrf_and_clean_settings(monkeypatch):
    """Real CSRF; settings and lock rows of this file never reach another test."""
    monkeypatch.setitem(app.config, 'WTF_CSRF_ENABLED', True)
    keys = ('login_max_failed_attempts', 'login_lockout_minutes', 'session_idle_timeout_minutes')
    with app.app_context():
        before = [(row.key, row.value, row.setting_type, row.description)
                  for row in SystemSetting.query.filter(SystemSetting.key.in_(keys))]
        LoginFailure.query.delete()
        db.session.commit()
    yield
    with app.app_context():
        SystemSetting.query.filter(SystemSetting.key.in_(keys)).delete(synchronize_session=False)
        for key, value, kind, description in before:
            db.session.add(SystemSetting(key=key, value=value, setting_type=kind, description=description))
        LoginFailure.query.delete()
        db.session.commit()


@pytest.fixture(scope='module')
def password_hash():
    return identity.hash_password(PASSWORD)


def _until(condition, timeout=10):
    """Wait for a condition; never a fixed pause."""
    deadline = time.monotonic() + timeout
    while not (value := condition()):
        assert time.monotonic() < deadline, 'condition not reached in time'
        time.sleep(0.02)
    return value


@pytest.fixture(scope='module')
def servers(tmp_path_factory):
    """Two web processes of the real app on the same database, with a proxy allowlist."""
    folder = tmp_path_factory.mktemp('acc04_servers')
    env = {**os.environ, 'TRUSTED_PROXIES': TRUSTED_PROXY, 'TRUSTED_PROXY_HOPS': '1',
           'RATELIMIT_ENABLED': 'false', 'LOG_LEVEL': 'DEBUG', 'PYTHONUNBUFFERED': '1'}
    running = []
    try:
        for name in ('a', 'b'):
            log = folder / f'{name}.log'
            with log.open('wb') as sink:
                process = subprocess.Popen([sys.executable, '-c', SERVER], cwd=ROOT, env=env,
                                           stdout=sink, stderr=subprocess.STDOUT)
            running.append(SimpleNamespace(process=process, log=log))
        for server in running:
            def ready(server=server):
                text = server.log.read_text(errors='replace')
                assert server.process.poll() is None, text[-4000:]
                return re.search(r'ACC04-READY (\d+)', text)
            server.port = int(_until(ready, 60)[1])
            server.base = f'http://127.0.0.1:{server.port}'
        assert running[0].process.pid != running[1].process.pid
        yield running
    finally:
        for server in running:
            server.process.terminate()
            server.process.wait(timeout=10)


def _account(password_hash, *, policy='local_only', admin=False):
    name = 'acc04' + uuid.uuid4().hex[:10]
    with app.app_context():
        user = User(username=name, email=f'{name}@example.invalid', password=password_hash, is_admin=admin)
        db.session.add(user)
        db.session.flush()
        db.session.add(identity.ClinicAccountPolicy(user_id=user.id, status='active', login_policy=policy,
                                                    is_identity_admin=admin))
        db.session.commit()
        return SimpleNamespace(id=user.id, name=name)


def _policy_version(user_id):
    with app.app_context():
        return db.session.get(identity.ClinicAccountPolicy, user_id).version


def _sign_in(name):
    """The real login form of the app; returns the client and its CSRF token."""
    client = app.test_client()
    assert form_login(client, name, PASSWORD).status_code == 302
    return client, csrf_token(client)


def _replay(cookie):
    """A separate client that holds a copy of one session cookie."""
    client = app.test_client()
    client.set_cookie('session', cookie)
    return client


class Peer:
    """One browser on a chosen loopback address, talking to a real server process."""

    def __init__(self, server, address):
        self.server, self.address, self.cookies = server, address, {}

    def request(self, method, path, *, body=None, headers=None):
        connection = HTTPConnection('127.0.0.1', self.server.port, timeout=30, source_address=(self.address, 0))
        headers = dict(headers or {})
        if self.cookies:
            headers['Cookie'] = '; '.join(f'{key}={value}' for key, value in self.cookies.items())
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        text = response.read().decode('utf-8', 'replace')
        names = []
        for key, value in response.getheaders():
            if key.lower() == 'set-cookie':
                for name, morsel in SimpleCookie(value).items():
                    names.append(name)
                    self.cookies[name] = morsel.value
        connection.close()
        return SimpleNamespace(status=response.status, text=text, cookie_names=sorted(names),
                               headers={key.lower(): value for key, value in response.getheaders()})

    def token(self):
        page = self.request('GET', '/login')
        if page.status == 200:
            return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.text)[1]
        return json.loads(self.request('GET', '/api/csrf-token').text)['csrf_token']

    def login(self, name, password, headers=None):
        body = urlencode({'login_id': name, 'password': password, 'csrf_token': self.token()})
        return self.request('POST', '/login', body=body, headers={
            'Content-Type': 'application/x-www-form-urlencoded', **(headers or {})})

    def json(self, method, path, data, token):
        return self.request(method, path, body=json.dumps(data), headers={
            'Content-Type': 'application/json', 'Accept': 'application/json', 'X-CSRFToken': token})


def _visible_answer(response, login_id):
    """Everything a caller can compare between two refused sign-ins."""
    text = re.sub(r'(name="csrf[-_]token"[^>]*(?:value|content)=")[^"]+', r'\1X', response.text)
    text = re.sub(r"((?:csrfToken|csrf_token)['\"]?\s*[:=]\s*['\"])[^'\"]+", r'\1X', text)
    return (response.status, response.headers.get('location'), response.cookie_names,
            response.headers.get('cache-control'), text.replace(login_id, 'LOGIN'))


def _lock_rows(user_id):
    with app.app_context():
        return {row.address: row.locked_until is not None for row in LoginFailure.query.filter_by(user_id=user_id)}


def test_t_080_shared_lock_across_processes_and_ips_without_enumeration_or_spoofing(servers, password_hash):
    """T-080: two processes, one lock, equal answers; unverified X-Forwarded-For has no effect."""
    first, second = servers
    with app.app_context():
        SystemSetting.set_setting('login_max_failed_attempts', 3, None, 'integer')
        SystemSetting.set_setting('login_lockout_minutes', 15, None, 'integer')
    known, wide, proxied = (_account(password_hash) for _ in range(3))
    unknown = 'nobody' + uuid.uuid4().hex[:10]

    def refused(server, address, name, password=WRONG, spoof=None):
        response = Peer(server, address).login(name, password, {'X-Forwarded-For': spoof} if spoof else None)
        assert response.status == 200 and 'Anmeldung fehlgeschlagen.' in response.text
        return _visible_answer(response, name)

    baseline = refused(first, '127.0.0.2', unknown)
    # Three failures of one peer, split over both processes, each claiming another address.
    for server, spoof in ((first, '198.51.100.1'), (second, '198.51.100.2'), (first, '198.51.100.3')):
        assert refused(server, '127.0.0.2', known.name, spoof=spoof) == baseline
    assert _lock_rows(known.id) == {'127.0.0.2': True, identity.ACCOUNT_LOCK_KEY: False}
    # Locked in both processes, also with the right password and a new claimed address.
    for server in servers:
        assert refused(server, '127.0.0.2', known.name, PASSWORD, '198.51.100.99') == baseline
    for server in servers * 3:
        assert refused(server, '127.0.0.2', unknown, spoof='198.51.100.4') == baseline

    # Account-wide lock: twelve failures spread over four peers and both processes.
    for index, address in enumerate(('127.0.0.3', '127.0.0.4', '127.0.0.5', '127.0.0.6')):
        for attempt in range(3):
            assert refused(servers[(index + attempt) % 2], address, wide.name) == baseline
    assert _lock_rows(wide.id)[identity.ACCOUNT_LOCK_KEY] is True
    for server in servers:
        assert refused(server, '127.0.0.7', wide.name, PASSWORD) == baseline

    # Control: the allowlisted proxy is believed, so the header above was ignored for a reason.
    assert refused(second, TRUSTED_PROXY, proxied.name, spoof='203.0.113.5') == baseline
    assert set(_lock_rows(proxied.id)) == {'203.0.113.5', identity.ACCOUNT_LOCK_KEY}
    with app.app_context():
        assert LoginFailure.query.filter(LoginFailure.user_id.notin_([known.id, wide.id, proxied.id])).count() == 0
    # The lock is no outage: the same account signs in from a peer that did not fail.
    assert Peer(second, '127.0.0.8').login(known.name, PASSWORD).status == 302


def _dictation(author_id, tmp_path):
    path = tmp_path / f'{uuid.uuid4().hex}.wav'
    path.write_bytes(AUDIO)
    with app.app_context():
        recording = Recording(user_id=author_id, title='Synthetic ACC04 dictation', status='COMPLETED',
                              original_filename='synthetic.wav', audio_path=str(path), mime_type='audio/wav')
        db.session.add(recording)
        db.session.flush()
        row = ClinicDictation(recording_id=recording.id, author_user_id=author_id)
        db.session.add(row)
        db.session.commit()
        return SimpleNamespace(id=row.id, recording_id=recording.id, path=path)


def _history(user_id, dictation):
    """Ids of everything a revocation must keep."""
    audit.flush()
    queries = {
        'user': (User, User.id == user_id),
        'recording': (Recording, Recording.id == dictation.recording_id),
        'dictation': (ClinicDictation, ClinicDictation.id == dictation.id),
        'session': (live_session.ClinicLiveSession, live_session.ClinicLiveSession.dictation_id == dictation.id),
        'phrase': (live_phrases.ClinicLivePhrase, live_phrases.ClinicLivePhrase.dictation_id == dictation.id),
        'text': (ClinicTranscriptRevision, ClinicTranscriptRevision.dictation_id == dictation.id),
        'audit': (AuditEvent, db.or_(AuditEvent.actor_user_id == user_id, AuditEvent.target_user_id == user_id)),
    }
    with app.app_context():
        return {key: {row.id for row in model.query.filter(condition)}
                for key, (model, condition) in queries.items()}


@pytest.mark.parametrize('login_policy,revocation,browser', [
    ('local_only', 'disable', 'sends'), ('local_only', 'reset', 'silent'),
    ('local_and_entra', 'disable', 'silent'), ('local_and_entra', 'reset', 'sends'),
])
def test_t_081_revocation_blocks_next_request_ends_live_audio_and_keeps_history(
        login_policy, revocation, browser, password_hash, tmp_path, monkeypatch):
    """T-081: disable or security_version change through the real account administration."""
    admin, admin_token = _sign_in(_account(password_hash, admin=True).name)
    author = _account(password_hash, policy=login_policy)
    dictation = _dictation(author.id, tmp_path)
    client, token = _sign_in(author.name)
    write = {'X-CSRF-Token': token, 'X-CSRFToken': token}
    peer = ManualSpeaches()
    monkeypatch.setenv('CLINIC_LIVE_ASR_BASE_URL', peer.base_url)
    monkeypatch.setenv('CLINIC_LIVE_ASR_MODEL', _MODEL)
    offset, real_monotonic = [0.0], stream.monotonic
    monkeypatch.setattr(stream, 'monotonic', lambda: real_monotonic() + offset[0])
    try:
        command = {'command': 'start_live_session', 'request_id': str(uuid.uuid4()), 'expected_revision': 0,
                   'payload': {'dictation_id': dictation.id, 'profile_revision_id': str(uuid.uuid4()),
                               'capture_mime': 'audio/pcm'}}
        started = client.post('/api/clinic/v1/parity/commands', json=command, headers={
            **write, 'X-Live-Client-Id': BEGIN['client_id'], 'Idempotency-Key': str(uuid.uuid4())})
        assert started.status_code == 200, started.json
        with app.app_context():
            session_id = live_session.ClinicLiveSession.query.filter_by(dictation_id=dictation.id).one().id
        base = f'{routes_live.PREFIX}/sessions/{session_id}'
        resume = f'{routes_live.PREFIX}/dictations/{dictation.id}/resume'
        fence = {'client_id': BEGIN['client_id'], 'generation': 1}
        live = SimpleNamespace(owner=client, csrf=token, url=base + '/stream')

        # One durable phrase first, so that there is live history and phrase audio.
        with _wire(live) as wire:
            assert wire.receive()['status'] == 'ready'
            wire.send(PCM)
            assert wire.receive()['status'] == 'partial'
            wire.send(PCM)
            wire.send('finish')
            assert wire.receive()['status'] == 'server_saved'
        recovered = client.post(resume, headers=write, json=BEGIN)
        assert recovered.status_code == 200, recovered.json
        phrase_audio = recovered.json['events'][0]['audio_url']

        # Baseline: a copy of the cookie reads and mutates while the account is active.
        reads = [f'/api/recordings/{dictation.recording_id}', f'/audio/{dictation.recording_id}', phrase_audio]
        cookie = client.get_cookie('session').value
        for path in reads:
            assert _replay(cookie).get(path, headers={'Range': 'bytes=0-9'}).status_code in (200, 206), path
        assert _replay(cookie).post(resume, headers=write, json=BEGIN).status_code == 200
        assert _replay(cookie).post(base + '/continue', headers=write, json=fence).status_code == 200

        peer.close()  # the synthetic ASR peer serves one turn
        peer = ManualSpeaches()
        monkeypatch.setenv('CLINIC_LIVE_ASR_BASE_URL', peer.base_url)
        with _wire(live, dict(BEGIN, after_sequence=1)) as wire:
            assert wire.receive()['status'] == 'ready'
            wire.send(PCM)
            assert wire.receive()['status'] == 'partial'
            before = _history(author.id, dictation)
            assert all(before.values()), before
            heard, revoked_at = len(peer.audio), time.monotonic()
            change = {'status': 'disabled'} if revocation == 'disable' else {'issue_recovery': True}
            answer = admin.put(f'/admin/users/{author.id}', headers={'X-CSRFToken': admin_token},
                               json=dict(change, expected_version=_policy_version(author.id)))
            assert answer.status_code == (200 if revocation == 'disable' else 201), answer.json
            if browser == 'sends':
                wire.send(PCM)
                code = 'POLICY_DENIED'
            else:
                # A browser that goes quiet: move the server clock past the turn time instead of waiting.
                offset[0] = stream.TURN_TIMEOUT + 1.0
                code = 'DEPENDENCY_UNAVAILABLE'
            ended = wire.receive()
            assert (ended['status'], ended['code']) == ('error', code)
            assert wire.receive() is None
            assert time.monotonic() - revoked_at + offset[0] <= 60
            assert len(peer.audio) == heard  # no audio byte reached recognition after the revocation

        # The very next request of each copy of the old cookie is refused.
        for path in reads:
            response = _replay(cookie).get(path, headers={'Range': 'bytes=0-9'})
            assert response.status_code in (302, 401), (path, response.status_code)
            assert not response.data.startswith(b'RIFF')
        for path, body in ((resume, BEGIN), (base + '/pause', {}), (base + '/continue', fence)):
            response = _replay(cookie).post(path, headers={**write, 'Accept': 'application/json'}, json=body)
            assert response.status_code == 401, (path, response.status_code)
        changed = _replay(cookie).post('/account', data={'user_name': 'changed after revocation'}, headers=write)
        assert changed.status_code in (302, 400, 401)
        reopened = _replay(cookie).get(base + '/stream', base_url=ORIGIN, headers=_headers(token))
        assert reopened.status_code in (302, 401)
        assert form_login(app.test_client(), author.name, PASSWORD).status_code == 200  # no new sign-in

        after = _history(author.id, dictation)
        assert all(before[key] <= after[key] for key in before), (before, after)
        assert dictation.path.read_bytes() == AUDIO
        with app.app_context():
            assert db.session.get(User, author.id).name != 'changed after revocation'
        assert admin.get('/account').status_code == 200  # only the revoked account is affected
    finally:
        peer.close()


def _database_text(*, only=None):
    with app.app_context(), db.engine.connect() as connection:
        present = set(db.inspect(connection).get_table_names())
        tables = [db.metadata.tables[only]] if only else db.metadata.sorted_tables
        return '\n'.join(str(tuple(row)) for table in tables if table.name in present
                         for row in connection.execute(select(table)))


def _stored_hash(name):
    with app.app_context():
        return User.query.filter_by(username=name).one().password


def _chromium(playwright):
    return playwright.chromium.launch(
        args=['--no-sandbox'], executable_path=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE') or None)


def test_t_093_no_secret_in_logs_referrer_audit_or_storage_and_errors_are_no_store(servers):
    """T-093: bootstrap, activation, reset, errors and replay over real processes and Chromium."""
    server = servers[0]
    suffix = uuid.uuid4().hex[:10]
    admin_name, user_name = 'boot' + suffix, 'neu' + suffix
    boot = [sys.executable, 'scripts/clinic_bootstrap_admin.py', '--username', admin_name,
            '--email', f'{admin_name}@example.invalid', '--password-stdin']
    boot_output = ''
    for _ in range(2):  # the second run is the replay of the bootstrap
        done = subprocess.run(boot, cwd=ROOT, input=PASSWORD + '\n', capture_output=True, text=True,
                              timeout=60, env={**os.environ, 'LOG_LEVEL': 'DEBUG'})
        assert done.returncode == 0, done.stderr[-3000:]
        boot_output += done.stdout + done.stderr
    assert 'nothing changed' in boot_output
    log_start = len(server.log.read_bytes())
    hashes = [_stored_hash(admin_name)]

    admin = Peer(server, '127.0.0.20')
    assert admin.login(admin_name, PASSWORD).status == 302
    token = admin.token()
    created = admin.json('POST', '/admin/users',
                         {'username': user_name, 'email': f'{user_name}@example.invalid'}, token)
    assert created.status == 201, created.text
    user_id = json.loads(created.text)['id']

    def issue():
        answer = admin.json('PUT', f'/admin/users/{user_id}',
                            {'issue_recovery': True, 'expected_version': _policy_version(user_id)}, token)
        assert answer.status == 201, answer.text
        assert 'no-store' in answer.headers['cache-control']
        assert answer.headers['referrer-policy'] == 'strict-origin-when-cross-origin'
        return json.loads(answer.text)['code']

    activation = issue()
    wrong = 'synthetic-wrong-code-' + suffix
    rejected = 'rejected zq9'
    pages, requests = [], []
    with sync_playwright() as playwright:
        browser = _chromium(playwright)
        try:
            page = browser.new_page(viewport={'width': 1440, 'height': 900})
            page.on('request', lambda item: requests.append(item))

            def redeem(code, password, confirmation, message):
                page.goto(server.base + '/login?activate=1')
                page.fill('input[name="code"]', code)
                page.fill('input[name="new_password"]', password)
                page.fill('input[name="confirmation"]', confirmation)
                with page.expect_navigation():
                    page.press('input[name="confirmation"]', 'Enter')
                expect(page.get_by_text(message).first).to_be_visible()
                pages.append(page.content())

            refused = 'Der Einmalcode ist ungültig'
            redeem(wrong, NEW_PASSWORD, NEW_PASSWORD, refused)
            redeem(activation, NEW_PASSWORD, THIRD_PASSWORD, 'Die Passwörter stimmen nicht überein')
            redeem(activation, 'PasswordPassword', 'PasswordPassword', 'Das Passwort muss')
            redeem(activation, NEW_PASSWORD, NEW_PASSWORD, 'Ihr Konto ist aktiviert.')
            redeem(activation, THIRD_PASSWORD, THIRD_PASSWORD, refused)  # replay
            traffic = [(item.url, item.all_headers().get('referer', '')) for item in requests]
        finally:
            browser.close()
    hashes.append(_stored_hash(user_name))

    reset = issue()
    visitor = Peer(server, '127.0.0.21')

    def redeem_json(code, password, purpose='reset_local'):
        return visitor.json('POST', '/login', {'code': code, 'purpose': purpose, 'new_password': password,
                                              'confirmation': password}, visitor.token())

    errors = [redeem_json(reset, THIRD_PASSWORD, 'activate_local'), redeem_json(reset, rejected),
              redeem_json(wrong, THIRD_PASSWORD)]
    success = redeem_json(reset, THIRD_PASSWORD)
    assert success.status == 204 and success.text == ''
    errors.append(redeem_json(reset, NEW_PASSWORD))  # replay
    expired = issue()
    with app.app_context():
        row = identity.ClinicLocalRecovery.query.filter_by(
            token_hash=hashlib.sha256(expired.encode()).hexdigest()).one()
        row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.session.commit()
    errors.append(redeem_json(expired, NEW_PASSWORD))
    for answer in errors:
        assert answer.status == 400 and 'no-store' in answer.headers['cache-control']
    hashes.append(_stored_hash(user_name))

    codes = (activation, reset, expired)
    plain = (*codes, wrong, rejected, PASSWORD, NEW_PASSWORD, THIRD_PASSWORD)
    digests = [hashlib.sha256(code.encode()).hexdigest() for code in codes]
    assert all(value.startswith('scrypt:') for value in hashes)
    _until(lambda: 'auth.password.changed' in _database_text(only='audit_event'))
    logs = server.log.read_bytes()[log_start:].decode('utf-8', 'replace')
    assert 'POST /login' in logs and 'clinic identity:' in logs  # the capture really sees the server
    audit_text = _database_text(only='audit_event')
    for secret in (*plain, *digests, *hashes):
        assert secret not in logs, 'secret in server log'
        assert secret not in boot_output, 'secret in bootstrap output'
        assert secret not in audit_text, 'secret in audit rows'
        assert all(secret not in answer.text for answer in errors)
    everything = _database_text()
    assert any(referrer for _url, referrer in traffic)
    for secret in plain:
        assert secret not in everything, 'plain secret in the database'
        assert all(secret not in content for content in pages)
        for form in (secret, secret.replace(' ', '+'), secret.replace(' ', '%20')):
            assert all(form not in url and form not in referrer for url, referrer in traffic)
    assert all(digest in _database_text(only='clinic_local_recovery') for digest in digests)


def test_t_094_two_browser_profiles_rotate_stay_separate_and_end_on_logout_and_reset(servers, password_hash):
    """T-094: two real Chromium profiles; fixation, rotation, CSRF, logout and reset."""
    server = servers[1]
    one, two = _account(password_hash), _account(password_hash)
    admin = Peer(server, '127.0.0.30')
    assert admin.login(_account(password_hash, admin=True).name, PASSWORD).status == 302
    with sync_playwright() as playwright:
        browser = _chromium(playwright)
        try:
            contexts = [browser.new_context(base_url=server.base, viewport={'width': 1440, 'height': 900})
                        for _ in range(3)]
            first, second, attacker = contexts
            pages = [context.new_page() for context in contexts]

            def session_cookie(context):
                return next(item for item in context.cookies() if item['name'] == 'session')

            def account_status(context):
                return context.request.get('/account', max_redirects=0).status

            # The attacker obtains an anonymous session and plants it in the first profile.
            pages[2].goto('/login')
            planted = session_cookie(attacker)
            planted_token = pages[2].input_value('input[name="csrf_token"]')
            first.add_cookies([planted])
            for page, user in zip(pages[:2], (one, two)):
                page.goto('/login')
                page.fill('input[name="email"]', user.name)
                page.fill('input[name="password"]', PASSWORD)
                with page.expect_navigation():
                    page.press('input[name="password"]', 'Enter')
            assert session_cookie(first)['value'] != planted['value']
            assert session_cookie(first)['value'] != session_cookie(second)['value']
            assert session_cookie(first)['httpOnly'] and session_cookie(first)['sameSite'] == 'Lax'
            assert not any(item['name'] == 'remember_token' for item in first.cookies())
            assert account_status(attacker) == 302 and account_status(first) == account_status(second) == 200
            for page, own, other in ((pages[0], one, two), (pages[1], two, one)):
                page.goto('/account')
                assert own.name in page.content() and other.name not in page.content()
            tokens = [context.request.get('/api/csrf-token').json()['csrf_token'] for context in (first, second)]

            # CSRF: no token, the planted token and the other profile's token are all refused.
            for headers in ({}, {'X-CSRFToken': planted_token}, {'X-CSRFToken': tokens[1]}):
                refused = first.request.post('/account', form={'user_name': 'forged'}, headers=headers,
                                             max_redirects=0)
                assert refused.status == 400, headers
            with app.app_context():
                assert db.session.get(User, one.id).name != 'forged'

            gone = first.request.post('/logout', headers={'X-CSRFToken': tokens[0]}, max_redirects=0)
            assert gone.status == 302
            assert account_status(first) == 302 and account_status(second) == 200
            answer = admin.json('PUT', f'/admin/users/{two.id}',
                                {'issue_recovery': True, 'expected_version': _policy_version(two.id)},
                                admin.token())
            assert answer.status == 201, answer.text
            assert account_status(second) == 302
            assert admin.request('GET', '/account').status == 200
        finally:
            browser.close()


def test_t_094_configured_idle_timeout_expires_despite_background_polls(password_hash, monkeypatch):
    """T-094: controlled time, 15 minutes idle; passive polls do not extend the session."""
    now = [time.time()]
    monkeypatch.setattr(session_policy, 'time', SimpleNamespace(time=lambda: now[0]))
    with app.app_context():
        SystemSetting.set_setting('session_idle_timeout_minutes', 15, None, 'integer')
    user = _account(password_hash)
    client, token = _sign_in(user.name)
    assert client.get('/account').status_code == 200
    now[0] += 14 * 60
    assert client.get('/account').status_code == 200  # real activity renews
    now[0] += 14 * 60
    assert client.get('/api/csrf-token').status_code == 200  # a timer request
    cookie = client.get_cookie('session').value
    now[0] += 2 * 60
    assert client.get('/account').status_code == 302
    with client.session_transaction() as state:
        assert '_user_id' not in state
    late = _replay(cookie).post('/account', data={'user_name': 'after expiry'}, headers={'X-CSRFToken': token})
    assert late.status_code in (302, 400, 401)
    with app.app_context():
        assert db.session.get(User, user.id).name != 'after expiry'


def test_t_094_password_change_needs_the_current_password_and_rotates(password_hash):
    """T-094: an old sign-in alone cannot change the password; success rotates and ends other sessions."""
    user = _account(password_hash)
    client, token = _sign_in(user.name)
    other, _ = _sign_in(user.name)
    with client.session_transaction() as state:
        state['clinic_reauth_at'] -= 3600
    data = {'new_password': NEW_PASSWORD, 'confirm_password': NEW_PASSWORD}
    headers = {'X-CSRFToken': token, 'Accept': 'application/json'}
    for extra in ({}, {'current_password': WRONG}):
        assert client.post('/change_password', data={**data, **extra}, headers=headers).status_code == 403
    with app.app_context():
        assert db.session.get(User, user.id).password == password_hash
    before = client.get_cookie('session').value
    assert client.post('/change_password', data={**data, 'current_password': PASSWORD},
                       headers=headers).status_code == 204
    assert client.get_cookie('session').value != before
    assert client.get('/account').status_code == 200
    assert other.get('/account').status_code == 302
    assert _replay(before).get('/account').status_code == 302
