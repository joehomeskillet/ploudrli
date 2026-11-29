"""Regression tests for the retained historical models and recording PATCH."""

import uuid

from src.app import app, db
from src.models import User, Webhook, WebhookDelivery, generate_webhook_secret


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



def test_event_list_setter_dedupes_and_validates():
    with app.app_context():
        user = _make_user("wh_model")
        wh = Webhook(user_id=user.id, name="t", url="https://example.com/x")
        wh.event_list = ['recording.created', 'recording.created', 'recording.deleted']
        assert wh.event_list == ['recording.created', 'recording.deleted']
        try:
            wh.event_list = ['not.a.real.event']
            assert False, "expected ValueError"
        except ValueError:
            pass
        db.session.delete(user)
        db.session.commit()


def test_generate_webhook_secret_returns_distinct_values():
    a = generate_webhook_secret()
    b = generate_webhook_secret()
    assert a and b and a != b
    assert len(a) >= 32


def test_to_dict_omits_secret_by_default():
    with app.app_context():
        user = _make_user("wh_secret")
        wh = Webhook(user_id=user.id, name="t", url="https://example.com/x", secret="topsecret")
        wh.event_list = ['recording.created']
        db.session.add(wh)
        db.session.commit()
        assert 'secret' not in wh.to_dict()
        assert wh.to_dict(include_secret=True)['secret'] == 'topsecret'
        db.session.delete(wh)
        db.session.delete(user)
        db.session.commit()



def test_api_v1_patch_recording_saves_changes_without_a_webhook():
    with app.app_context():
        from src.models import Recording

        user = _make_user('wh_upd')
        wh = Webhook(user_id=user.id, name='u', url='https://example.com/u', enabled=True)
        wh.event_list = ['recording.updated']
        db.session.add(wh)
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
        assert WebhookDelivery.query.filter_by(webhook_id=wh.id).count() == 0
        db.session.delete(wh)
        db.session.delete(recording)
        db.session.delete(user)
        db.session.commit()
