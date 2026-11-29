"""Cover startup deduplication and uniqueness for stored upload idempotency keys.

The overlapping retry test was removed with the external v1 upload endpoint
and its webhook. The migration still handles keys in existing databases.
"""

import os
import secrets
import sys

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.init_db import unique_upload_idempotency_key
from src.models import Recording, User


@pytest.fixture
def world():
    with app.app_context():
        suffix = secrets.token_hex(4)
        owner = User(username=f"idem_owner_{suffix}", email=f"idem_owner_{suffix}@local.test", password="x")
        guest = User(username=f"idem_guest_{suffix}", email=f"idem_guest_{suffix}@local.test", password="x")
        db.session.add_all([owner, guest])
        db.session.flush()
        ids = {"owner": owner.id, "guest": guest.id}
        db.session.commit()
    try:
        yield ids
    finally:
        with app.app_context():
            Recording.query.filter(Recording.user_id.in_(ids.values())).delete()
            User.query.filter(User.id.in_(ids.values())).delete()
            db.session.commit()


def _index(engine, name):
    return next((i for i in inspect(engine).get_indexes("recording") if i["name"] == name), None)


def test_the_migration_keeps_the_newest_of_duplicated_keys(world):
    with app.app_context():
        engine = db.engine
        try:
            # The schema before #476: a plain index that let a key in twice.
            with engine.begin() as conn:
                conn.execute(text("DROP INDEX ux_recording_user_idem"))
                conn.execute(text('CREATE INDEX ix_recording_user_idem ON "recording" '
                                  "(user_id, upload_idempotency_key)"))
            rows = [Recording(user_id=user, title="r", status="COMPLETED", original_filename="r.wav",
                              upload_idempotency_key=key)
                    for user, key in [("owner", "dup"), ("owner", "dup"), ("owner", "dup"),
                                      ("owner", "solo"), ("guest", "dup")]]
            for r, user in zip(rows, ["owner"] * 4 + ["guest"]):
                r.user_id = world[user]
            db.session.add_all(rows)
            db.session.flush()
            ids = [r.id for r in rows]
            db.session.commit()   # an open session would block the DDL on PostgreSQL

            unique_upload_idempotency_key(app, engine)
            unique_upload_idempotency_key(app, engine)   # second start: no-op

            db.session.expire_all()
            keys = [db.session.get(Recording, i).upload_idempotency_key for i in ids]
            assert keys == [None, None, "dup", "solo", "dup"]
            assert _index(engine, "ux_recording_user_idem")["unique"]
            assert _index(engine, "ix_recording_user_idem") is None
            db.session.add(Recording(user_id=world["owner"], title="r", status="COMPLETED",
                                     original_filename="r.wav", upload_idempotency_key="solo"))
            with pytest.raises(IntegrityError):
                db.session.commit()
            db.session.rollback()
        finally:
            db.session.rollback()
            unique_upload_idempotency_key(app, engine)
