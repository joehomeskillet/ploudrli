"""A playback that already started ends when the account is disabled."""

import uuid

from clinic_support import local_session
from src.app import app, db
from src.clinic import identity
from src.clinic.media_stream import CHECK_BYTES
from src.models import Recording, User

_EXTRA = 256 * 1024
_PIECE = 64 * 1024


def _playing(tmp_path):
    tag = uuid.uuid4().hex[:10]
    payload = b'a' * (CHECK_BYTES + _EXTRA)
    path = tmp_path / 'clip.wav'
    path.write_bytes(payload)
    with app.app_context():
        user = User(username=f'stream{tag}', email=f'stream{tag}@example.invalid', password='x')
        db.session.add(user)
        db.session.flush()
        policy = identity.ClinicAccountPolicy(
            user_id=user.id, status='active', login_policy='local_only')
        db.session.add(policy)
        recording = Recording(
            user_id=user.id, title='Stream', status='COMPLETED',
            original_filename='clip.wav', mime_type='audio/wav', audio_path=str(path))
        db.session.add(recording)
        db.session.commit()
        user_id = user.id
        recording_id = recording.id
        client = local_session(user, policy)
        return client, user_id, recording_id, payload


def _body(response) -> bytes:
    try:
        return b''.join(response.response)
    finally:
        response.close()


def test_active_account_streams_the_whole_file(tmp_path):
    client, _user_id, recording_id, payload = _playing(tmp_path)
    url = f'/audio/{recording_id}'

    whole = client.get(url)
    assert whole.status_code == 200
    assert whole.data == payload
    assert whole.content_length == len(payload)
    assert whole.headers['Content-Security-Policy'] == 'sandbox'

    partial = client.get(url, headers={'Range': 'bytes=0-9'})
    assert partial.status_code == 206
    assert partial.data == payload[:10]
    assert partial.headers['Content-Range'] == f'bytes 0-9/{len(payload)}'


def test_deactivation_stops_the_stream_within_one_megabyte(tmp_path):
    client, user_id, recording_id, payload = _playing(tmp_path)
    url = f'/audio/{recording_id}'
    response = client.get(url, buffered=False)
    assert response.status_code == 200
    assert response.content_length == len(payload)

    received = bytearray()
    disabled = False
    try:
        for chunk in response.response:
            received.extend(chunk)
            if not disabled:
                with app.app_context():
                    identity.set_status(user_id, 'disabled')
                disabled = True
    finally:
        response.close()

    assert disabled
    assert 0 < len(received) <= CHECK_BYTES + _PIECE
    assert len(received) < len(payload)
    assert bytes(received) == payload[:len(received)]

    again = client.get(url)
    assert again.status_code in (302, 401)
    assert payload[:32] not in again.data
