"""Recording PATCH still saves changes after the webhook models were dropped (DB-01)."""

import uuid

from src.app import app, db
from src.models import User


app.config["WTF_CSRF_ENABLED"] = False


def _make_user(prefix):
    suffix = uuid.uuid4().hex[:8]
    user = User(
        username=f"{prefix[:11]}_{suffix}",
        email=f"{prefix}_{suffix}@local.test",
        password="x",
    )
    db.session.add(user)
    db.session.commit()
    return user


def _login(client, user):
    from flask import g
    with client.session_transaction() as sess:
        sess.clear()
        sess["_user_id"] = str(user.id)
        sess["_fresh"] = True
    try:
        g.pop("_login_user", None)
    except RuntimeError:
        pass



def test_api_v1_patch_recording_saves_changes_without_a_webhook():
    with app.app_context():
        from src.models import Recording

        user = _make_user('wh_upd')
        recording = Recording(
            user_id=user.id, title='before', audio_path='/tmp/u.mp3', status='COMPLETED',
        )
        db.session.add(recording)
        db.session.commit()
        rid = recording.id

        client = app.test_client()
        _login(client, user)
        resp = client.patch(
            f'/api/v1/recordings/{rid}',
            json={'title': 'after', 'notes': 'fresh notes'},
        )
        assert resp.status_code == 200, resp.data

        db.session.refresh(recording)
        assert (recording.title, recording.notes) == ('after', 'fresh notes')
        db.session.delete(recording)
        db.session.delete(user)
        db.session.commit()
