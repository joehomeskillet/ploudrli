"""The retained exact account lookup never matches a partial identifier."""

import os
import sys
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.models import User
from src.services import user_lookup


@pytest.fixture
def account():
    with app.app_context():
        token = uuid.uuid4().hex[:8]
        user = User(username=f"{token}mate", email=f"{token}Mate@Corp.local.test", password="x")
        db.session.add(user)
        db.session.commit()
        user_id = user.id
        try:
            yield token, user_id
        finally:
            db.session.rollback()
            db.session.delete(db.session.get(User, user_id))
            db.session.commit()


def test_exact_account_lookup(account):
    token, user_id = account
    assert user_lookup.find_user_exactly(f"{token}mate").id == user_id
    assert user_lookup.find_user_exactly(f"  {token}MATE@corp.local.test  ").id == user_id
    for partial in (f"{token}mat", f"{token}mate@corp", '@corp.local.test', f"{token}MATE",
                    '%', f"{token}_%", '', None):
        assert user_lookup.find_user_exactly(partial) is None
