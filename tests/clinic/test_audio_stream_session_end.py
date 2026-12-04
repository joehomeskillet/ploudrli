"""An open playback stops when the server session ends, and keeps going while it is valid."""

import uuid
from time import time
from types import SimpleNamespace

from sqlalchemy import delete, update

from clinic_support import local_session
from src.app import app, db
from src.clinic import identity, policy
from src.clinic.browser_session import ClinicBrowserSession, _session_id
from src.clinic.media_stream import CHECK_BYTES
from src.models import Recording, User
from src.services import session_policy

_EXTRA = 256 * 1024
_PIECE = 64 * 1024


def _playing(tmp_path):
    tag = uuid.uuid4().hex[:10]
    payload = b'a' * (CHECK_BYTES + _EXTRA)
    path = tmp_path / 'clip.wav'
    path.write_bytes(payload)
    with app.app_context():
        user = User(username=f'end{tag}', email=f'end{tag}@example.invalid', password='x')
        db.session.add(user)
        db.session.flush()
        account = identity.ClinicAccountPolicy(
            user_id=user.id, status='active', login_policy='local_only')
        db.session.add(account)
        recording = Recording(
            user_id=user.id, title='Stream', status='COMPLETED',
            original_filename='clip.wav', mime_type='audio/wav', audio_path=str(path))
        db.session.add(recording)
        db.session.commit()
        client = local_session(user, account)
        return client, user.id, recording.id, payload


def _read_after(response, cut):
    received = bytearray()
    at_cut = None
    try:
        for chunk in response.response:
            received.extend(chunk)
            if at_cut is None:
                at_cut = len(received)
                cut()
    finally:
        response.close()
    return bytes(received), at_cut


def _stopped(received, payload, at_cut):
    assert at_cut is not None and at_cut < len(payload)
    assert 0 < len(received) <= CHECK_BYTES + _PIECE
    assert len(received) < len(payload)
    assert received == payload[:len(received)]


def _patch_clock(monkeypatch):
    clock = {'now': time()}
    monkeypatch.setattr(session_policy, 'time', SimpleNamespace(time=lambda: clock['now']))
    return clock


def _sid(client):
    cookie = client.get_cookie(app.config['SESSION_COOKIE_NAME'])
    loaded = app.session_interface.get_signing_serializer(app).loads(cookie.value)
    return loaded['sid']


def test_revoked_server_session_stops_the_open_playback(tmp_path):
    client, _user_id, recording_id, payload = _playing(tmp_path)
    response = client.get(f'/audio/{recording_id}', buffered=False)
    assert response.status_code == 200

    def revoke():
        with app.app_context():
            db.session.execute(delete(ClinicBrowserSession))
            db.session.commit()

    received, at_cut = _read_after(response, revoke)
    _stopped(received, payload, at_cut)
    assert client.get('/api/notifications/count').status_code == 401


def test_expired_server_row_stops_the_open_playback(tmp_path):
    client, _user_id, recording_id, payload = _playing(tmp_path)
    response = client.get(f'/audio/{recording_id}', buffered=False)
    assert response.status_code == 200

    def expire():
        with app.app_context():
            db.session.execute(update(ClinicBrowserSession).where(
                ClinicBrowserSession.id == _session_id(_sid(client))).values(expires_at=int(time()) - 1))
            db.session.commit()

    received, at_cut = _read_after(response, expire)
    _stopped(received, payload, at_cut)
    assert client.get('/api/notifications/count').status_code == 401


def test_absolute_limit_stops_an_open_playback(tmp_path, monkeypatch):
    client, _user_id, recording_id, payload = _playing(tmp_path)
    clock = _patch_clock(monkeypatch)
    response = client.get(f'/audio/{recording_id}', buffered=False)
    assert response.status_code == 200

    def expire():
        clock['now'] += session_policy.ABSOLUTE_TIMEOUT_SECONDS + 30

    received, at_cut = _read_after(response, expire)
    _stopped(received, payload, at_cut)
    assert client.get('/api/notifications/count').status_code == 401


def test_idle_limit_stops_an_open_playback(tmp_path, monkeypatch):
    client, _user_id, recording_id, payload = _playing(tmp_path)
    monkeypatch.setattr(session_policy, 'idle_timeout_minutes', lambda: 15)
    clock = _patch_clock(monkeypatch)
    response = client.get(f'/audio/{recording_id}', buffered=False)
    assert response.status_code == 200

    def expire():
        clock['now'] += 16 * 60

    received, at_cut = _read_after(response, expire)
    _stopped(received, payload, at_cut)
    assert client.get('/api/notifications/count').status_code == 401


def test_renewed_activity_keeps_a_long_playback_open(tmp_path, monkeypatch):
    """A recording saves a newer idle clock. Playback of a long dictation continues."""
    client, _user_id, recording_id, payload = _playing(tmp_path)
    monkeypatch.setattr(session_policy, 'idle_timeout_minutes', lambda: 15)
    clock = _patch_clock(monkeypatch)
    response = client.get(f'/audio/{recording_id}', buffered=False)
    assert response.status_code == 200

    def renew():
        clock['now'] += 16 * 60
        with app.app_context():
            row = db.session.get(ClinicBrowserSession, _session_id(_sid(client)))
            data = app.session_interface.serializer.loads(row.payload)
            data[session_policy.LAST_ACTIVITY_KEY] = int(clock['now'])
            row.payload = app.session_interface.serializer.dumps(data)
            db.session.commit()

    received, at_cut = _read_after(response, renew)
    assert at_cut is not None and at_cut < len(payload)
    assert received == payload
    assert client.get('/api/notifications/count').status_code == 200


def test_api_v1_audio_stops_when_the_account_is_disabled(tmp_path):
    client, user_id, recording_id, payload = _playing(tmp_path)

    def grants(uid):
        if uid == user_id:
            return [policy.Grant('own', frozenset({'audio_export'}))]
        return []

    policy.register_grant_provider(grants)
    try:
        response = client.get(f'/api/v1/recordings/{recording_id}/audio', buffered=False)
        assert response.status_code == 200, response.status_code

        def disable():
            with app.app_context():
                identity.set_status(user_id, 'disabled')

        received, at_cut = _read_after(response, disable)
    finally:
        policy._grant_providers.remove(grants)

    _stopped(received, payload, at_cut)
    again = client.get(f'/audio/{recording_id}')
    assert again.status_code in (302, 401, 403)
