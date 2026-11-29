"""Legacy personal credentials are inert for every former transport."""

import os
import secrets
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.models import APIToken, Recording, User
from tests.clinic.clinic_support import hash_legacy_token


@pytest.mark.parametrize('transport', ['Authorization', 'X-API-Token', 'API-Token', 'query'])
@pytest.mark.parametrize('clinic_mode', ['0', '1'])
def test_legacy_token_cannot_read_or_write(transport, clinic_mode, monkeypatch):
    monkeypatch.setenv('CLINIC_MODE', clinic_mode)
    plaintext = secrets.token_urlsafe(32)
    with app.app_context():
        name = f'legacy_{secrets.token_hex(4)}'
        user = User(username=name, email=f'{name}@local.test', password='x')
        db.session.add(user)
        db.session.flush()
        token = APIToken(user_id=user.id, token_hash=hash_legacy_token(plaintext), name='test')
        recording = Recording(user_id=user.id, title='original', status='COMPLETED')
        db.session.add_all([token, recording])
        db.session.commit()
        user_id, token_id, recording_id = user.id, token.id, recording.id

    try:
        client = app.test_client()
        path = f'/api/v1/recordings/{recording_id}'
        headers = {}
        if transport == 'query':
            path = f'{path}?token={plaintext}'
        else:
            headers[transport] = f'Bearer {plaintext}' if transport == 'Authorization' else plaintext
        for method in ('GET', 'HEAD', 'PATCH'):
            kwargs = {'json': {'title': 'changed'}} if method == 'PATCH' else {}
            response = client.open(path, method=method, headers=headers, **kwargs)
            assert response.status_code in ((400, 401) if method == 'PATCH' else (401,))
            assert 'Deprecation' not in response.headers
            assert 'WWW-Authenticate' not in response.headers
        with app.app_context():
            assert db.session.get(Recording, recording_id).title == 'original'
            assert db.session.get(APIToken, token_id).last_used_at is None
    finally:
        with app.app_context():
            db.session.delete(db.session.get(Recording, recording_id))
            db.session.delete(db.session.get(User, user_id))
            db.session.commit()
