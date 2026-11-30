"""The retained create_groups resolver, settings, account grants and API v1 fields.

SHARED-DB: users, groups, grants and the mode setting are removed or reset
afterwards.
"""

import os
import sys
import uuid
from time import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.auth import permissions
from src.auth.permissions import CREATE_GROUPS, set_group_grant, set_user_grant, user_can
from src.clinic.identity import ClinicAccountPolicy
from src.models import Group, GroupMembership, PermissionGrant, SystemSetting, User

app.config["WTF_CSRF_ENABLED"] = False

MODE_KEY = "permission_create_groups"


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def _user(prefix="u", is_admin=False, **extra):
    suffix = uuid.uuid4().hex[:8]
    user = User(username=f"{prefix[:10]}_{suffix}", email=f"{prefix}_{suffix}@local.test",
                password="x", is_admin=is_admin, **extra)
    db.session.add(user)
    db.session.commit()
    return user


def _group(name=None, created_by=None, admins=(), members=()):
    group = Group(name=name or f"g_{uuid.uuid4().hex[:8]}", created_by=created_by)
    db.session.add(group)
    db.session.flush()
    for user in admins:
        db.session.add(GroupMembership(group_id=group.id, user_id=user.id, role="admin"))
    for user in members:
        db.session.add(GroupMembership(group_id=group.id, user_id=user.id, role="member"))
    db.session.commit()
    return group


def _client(user):
    client = app.test_client()
    with client.session_transaction() as sess:
        sess["_user_id"] = str(user.id)
        sess["_fresh"] = True
    from flask import g
    for attr in ("_login_user", "_flask_login_user"):
        if hasattr(g, attr):
            try:
                delattr(g, attr)
            except (AttributeError, KeyError):
                pass
    return client


def _mode(value):
    SystemSetting.set_setting(MODE_KEY, value, setting_type="string")


def _grant_user(user, granted=True):
    set_user_grant(CREATE_GROUPS, user.id, granted)
    db.session.commit()


def _grant_group(group, granted=True):
    set_group_grant(CREATE_GROUPS, group.id, granted)
    db.session.commit()


@pytest.fixture
def ctx():
    """An app context that removes what the test made and resets the mode."""
    with app.app_context():
        before_users = {u.id for u in User.query.with_entities(User.id).all()}
        before_groups = {g.id for g in Group.query.with_entities(Group.id).all()}
        yield
        db.session.rollback()
        for group in Group.query.all():
            if group.id not in before_groups:
                db.session.delete(group)
        db.session.commit()
        for user in User.query.all():
            if user.id not in before_users:
                ClinicAccountPolicy.query.filter_by(user_id=user.id).delete()
                db.session.delete(user)
        db.session.commit()
        _mode("admins")


# --------------------------------------------------------------------------
# Resolver
# --------------------------------------------------------------------------

def test_default_mode_is_admins_only(ctx):
    SystemSetting.query.filter_by(key=MODE_KEY).delete()
    db.session.commit()
    assert permissions.permission_mode(CREATE_GROUPS) == "admins"
    plain = _user("plain")
    assert user_can(plain, CREATE_GROUPS) is False
    assert user_can(_user("site", is_admin=True), CREATE_GROUPS) is True


def test_site_admin_holds_the_permission_in_every_mode(ctx):
    admin = _user("site", is_admin=True)
    for mode in ("admins", "selected", "everyone"):
        _mode(mode)
        assert user_can(admin, CREATE_GROUPS) is True


def test_admins_mode_ignores_grants(ctx):
    _mode("admins")
    user = _user("granted")
    group = _group(members=[user])
    _grant_user(user)
    _grant_group(group)
    assert user_can(user, CREATE_GROUPS) is False


def test_selected_mode_individual_grant(ctx):
    _mode("selected")
    user = _user("granted")
    other = _user("other")
    assert user_can(user, CREATE_GROUPS) is False
    _grant_user(user)
    assert user_can(user, CREATE_GROUPS) is True
    assert user_can(other, CREATE_GROUPS) is False
    _grant_user(user, False)
    assert user_can(user, CREATE_GROUPS) is False


def test_selected_mode_group_grant_covers_every_member(ctx):
    _mode("selected")
    member = _user("member")
    group_admin = _user("gadmin")
    outsider = _user("outsider")
    group = _group(admins=[group_admin], members=[member])
    _grant_group(group)
    assert user_can(member, CREATE_GROUPS) is True
    assert user_can(group_admin, CREATE_GROUPS) is True
    assert user_can(outsider, CREATE_GROUPS) is False
    # Leaving the group ends the permission
    GroupMembership.query.filter_by(group_id=group.id, user_id=member.id).delete()
    db.session.commit()
    assert user_can(member, CREATE_GROUPS) is False
    _grant_group(group, False)
    assert user_can(group_admin, CREATE_GROUPS) is False


def test_everyone_mode(ctx):
    _mode("everyone")
    assert user_can(_user("anyone"), CREATE_GROUPS) is True


def test_unknown_mode_value_counts_as_admins(ctx):
    _mode("nonsense")
    user = _user("granted")
    _grant_user(user)
    assert permissions.permission_mode(CREATE_GROUPS) == "admins"
    assert user_can(user, CREATE_GROUPS) is False


def test_anonymous_and_unknown_permission(ctx):
    _mode("everyone")
    assert user_can(None, CREATE_GROUPS) is False
    from flask_login import AnonymousUserMixin
    assert user_can(AnonymousUserMixin(), CREATE_GROUPS) is False
    with pytest.raises(ValueError):
        user_can(_user("x"), "fly")


def test_grants_are_not_duplicated(ctx):
    user = _user("dup")
    _grant_user(user)
    _grant_user(user)
    assert PermissionGrant.query.filter_by(permission=CREATE_GROUPS, user_id=user.id).count() == 1


def test_grants_go_with_their_user_and_group(ctx):
    user = _user("gone")
    group = _group()
    _grant_user(user)
    _grant_group(group)
    db.session.delete(group)
    db.session.delete(user)
    db.session.commit()
    assert PermissionGrant.query.filter_by(user_id=user.id).count() == 0
    assert PermissionGrant.query.filter_by(group_id=group.id).count() == 0


def test_hard_delete_refusal_preserves_creator_and_group(ctx):
    admin = _user("site", is_admin=True)
    creator = _user("creator")
    creator_id = creator.id
    group_id = _group(created_by=creator_id, admins=[creator]).id
    resp = _client(admin).delete(f"/admin/users/{creator_id}")
    assert resp.status_code == 403
    assert resp.get_json()["code"] == "clinic_feature_disabled"  # guard: locked hard delete
    assert resp.get_json()["feature"] == "clinical_user_hard_delete"
    db.session.expire_all()
    assert db.session.get(User, creator_id) is not None
    kept = db.session.get(Group, group_id)
    assert kept is not None and kept.created_by == creator_id
    membership = GroupMembership.query.filter_by(group_id=group_id, user_id=creator_id).one()
    assert membership.role == "admin"


def test_group_admin_cannot_search_account_inventory(ctx):
    group_admin = _user("gadmin")
    member = _user("member")
    stranger = _user("stranger")
    _group(admins=[group_admin], members=[member])
    client = _client(group_admin)
    for target in (group_admin, member, stranger):
        resp = client.get(f"/admin/users?search={target.username}")
        assert resp.status_code == 403
        assert "users" not in resp.json


# --------------------------------------------------------------------------
# Admin endpoints for grants and the mode
# --------------------------------------------------------------------------

def test_identity_admin_sets_and_revokes_the_user_grant(ctx):
    _mode("selected")
    admin = _user("site", is_admin=True)
    user = _user("target")
    db.session.add_all([
        ClinicAccountPolicy(user_id=admin.id, status="active", is_identity_admin=True),
        ClinicAccountPolicy(user_id=user.id, status="active"),
    ])
    db.session.commit()
    client = _client(admin)
    with client.session_transaction() as sess:
        sess.update(clinic_provider="local", clinic_security_version=0, clinic_reauth_at=time())
    client.environ_base["HTTP_X_CSRFTOKEN"] = client.get("/api/csrf-token").json["csrf_token"]
    path = f"/admin/users/{user.id}"
    for version, granted in enumerate((True, False), start=1):
        resp = client.put(path, json={"expected_version": version, "create_groups_granted": granted})
        assert resp.status_code == 200, resp.data
        assert resp.get_json()["version"] == version + 1
        assert permissions.user_has_grant(CREATE_GROUPS, user.id) is granted
        assert user_can(user, CREATE_GROUPS) is granted
        rows = client.get(f"/admin/users?search={user.username}").get_json()["users"]
        assert next(row for row in rows if row["id"] == user.id)["create_groups_granted"] is granted


def test_mode_setting_accepts_only_known_modes(ctx):
    admin = _user("site", is_admin=True)
    client = _client(admin)
    resp = client.post("/admin/settings", json={"key": MODE_KEY, "value": "some", "setting_type": "string"})
    assert resp.status_code == 400
    assert resp.get_json()["code"] == "invalid_permission_mode"
    resp = client.post("/admin/settings", json={"key": MODE_KEY, "value": "Selected", "setting_type": "string"})
    assert resp.status_code == 200
    assert permissions.permission_mode(CREATE_GROUPS) == "selected"
    assert _client(_user("plain")).post("/admin/settings", json={"key": MODE_KEY, "value": "everyone"}).status_code == 403


# --------------------------------------------------------------------------
# Pages and API v1
# --------------------------------------------------------------------------

def test_stock_create_permission_does_not_grant_clinic_admin_pages(ctx):
    _mode("everyone")
    user = _user("anyone")
    client = _client(user)
    assert client.get("/group-management").status_code == 403
    assert user_can(user, CREATE_GROUPS) is True
    assert client.get("/api/admin/groups").status_code == 404
    assert client.get("/admin").status_code == 403


def test_unpermitted_user_is_kept_out(ctx):
    client = _client(_user("plain"))
    assert client.get("/group-management").status_code == 403
    assert client.get("/api/admin/groups").status_code == 404


def test_api_v1_reports_can_create_groups(ctx):
    user = _user("api")
    client = _client(user)
    assert client.get("/api/v1/users/me").get_json()["can_create_groups"] is False
    assert client.get("/api/v1/capabilities").get_json()["features"]["can_create_groups"] is False
    _mode("selected")
    _grant_user(user)
    assert client.get("/api/v1/users/me").get_json()["can_create_groups"] is True
    assert client.get("/api/v1/capabilities").get_json()["features"]["can_create_groups"] is True
