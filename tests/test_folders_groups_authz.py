"""Authorization tests for retained organizer operations and retired routes."""

import os
import sys
import uuid
from unittest.mock import patch

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.models import (
    User,
    Recording,
    Folder,
    Group,
    GroupMembership,
    SystemSetting,
)

app.config["WTF_CSRF_ENABLED"] = False


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def _setup_user(prefix, is_admin=False):
    suffix = uuid.uuid4().hex[:8]
    user = User(
        username=f"{prefix[:11]}_{suffix}",
        email=f"{prefix}_{suffix}@local.test",
        password="x",
        is_admin=is_admin,
    )
    db.session.add(user)
    db.session.commit()
    return user


def _login(client, user):
    with client.session_transaction() as sess:
        sess["_user_id"] = str(user.id)
        sess["_fresh"] = True
    # These tests wrap setup + multiple HTTP requests inside a single outer
    # app.app_context(). Flask-Login caches the resolved user on `g._login_user`
    # for the lifetime of that context, so a request made as user A leaves a
    # stale cached identity that shadows a later request made as user B. Clear
    # it so each request re-resolves current_user from its own session cookie.
    from flask import g
    for attr in ("_login_user", "_flask_login_user"):
        if hasattr(g, attr):
            try:
                delattr(g, attr)
            except (AttributeError, KeyError):
                pass


def _make_recording(user_id, title="r"):
    rec = Recording(
        user_id=user_id,
        title=title,
        audio_path="/tmp/x.mp3",
        status="COMPLETED",
    )
    db.session.add(rec)
    db.session.commit()
    return rec


def _make_folder(user_id, name=None, group_id=None):
    folder = Folder(
        name=name or f"f_{uuid.uuid4().hex[:8]}",
        user_id=user_id,
        group_id=group_id,
    )
    db.session.add(folder)
    db.session.commit()
    return folder


def _make_group(name=None):
    group = Group(name=name or f"g_{uuid.uuid4().hex[:8]}")
    db.session.add(group)
    db.session.commit()
    return group


def _enable_folders():
    SystemSetting.set_setting("enable_folders", "true", setting_type="boolean")


def _disable_folders():
    SystemSetting.set_setting("enable_folders", "false", setting_type="boolean")


def _cleanup(*objs):
    for obj in objs:
        if obj is None:
            continue
        try:
            existing = db.session.get(type(obj), obj.id)
            if existing is not None:
                db.session.delete(existing)
        except Exception:
            pass
    db.session.commit()


# ==========================================================================
# Personal folders: cross-user IDOR
# ==========================================================================

def test_list_folders_returns_only_own_personal_folders():
    with app.app_context():
        _enable_folders()
        alice = _setup_user("fld_a")
        bob = _setup_user("fld_b")
        alice_folder = _make_folder(alice.id, "alice-private")
        bob_folder = _make_folder(bob.id, "bob-private")

        client = app.test_client()
        _login(client, alice)
        resp = client.get("/api/folders")
        assert resp.status_code == 200
        names = {f["name"] for f in resp.get_json()}
        assert "alice-private" in names
        assert "bob-private" not in names, (
            "Folder listing leaked another user's personal folder"
        )

        _cleanup(alice_folder, bob_folder, alice, bob)


def test_user_cannot_update_other_users_folder():
    with app.app_context():
        _enable_folders()
        alice = _setup_user("fld_upd_a")
        bob = _setup_user("fld_upd_b")
        bob_folder = _make_folder(bob.id, "bob-secret")

        client = app.test_client()
        _login(client, alice)
        resp = client.put(
            f"/api/folders/{bob_folder.id}",
            json={"name": "hijacked"},
        )
        assert resp.status_code == 403, (
            f"Expected 403 editing another user's folder, got {resp.status_code}"
        )
        assert resp.get_json()["code"] == "folder_edit_denied"
        # Ensure the folder was not actually renamed.
        db.session.expire_all()
        assert db.session.get(Folder, bob_folder.id).name == "bob-secret"

        _cleanup(bob_folder, alice, bob)


def test_user_cannot_delete_other_users_folder():
    with app.app_context():
        _enable_folders()
        alice = _setup_user("fld_del_a")
        bob = _setup_user("fld_del_b")
        bob_folder = _make_folder(bob.id, "bob-keep")

        client = app.test_client()
        _login(client, alice)
        resp = client.delete(f"/api/folders/{bob_folder.id}")
        assert resp.status_code == 403, (
            f"Expected 403 deleting another user's folder, got {resp.status_code}"
        )
        assert resp.get_json()["code"] == "folder_delete_denied"
        assert db.session.get(Folder, bob_folder.id) is not None, (
            "Another user's folder was deleted (IDOR)"
        )

        _cleanup(bob_folder, alice, bob)


def test_update_nonexistent_folder_returns_404():
    with app.app_context():
        _enable_folders()
        alice = _setup_user("fld_404")
        client = app.test_client()
        _login(client, alice)
        resp = client.put("/api/folders/999999999", json={"name": "x"})
        assert resp.status_code == 404
        _cleanup(alice)


def test_create_personal_folder_succeeds_for_self():
    with app.app_context():
        _enable_folders()
        alice = _setup_user("fld_create")
        client = app.test_client()
        _login(client, alice)
        resp = client.post("/api/folders", json={"name": "my-folder"})
        assert resp.status_code == 201
        created = resp.get_json()
        assert created["name"] == "my-folder"
        folder = db.session.get(Folder, created["id"])
        assert folder is not None and folder.user_id == alice.id

        _cleanup(folder, alice)


# ==========================================================================
# Folders feature gate
# ==========================================================================

def test_folder_endpoints_refuse_when_feature_disabled():
    with app.app_context():
        _disable_folders()
        alice = _setup_user("fld_gate")
        folder = _make_folder(alice.id, "gated")
        client = app.test_client()
        _login(client, alice)

        # POST create is rejected with 403 (specifically the feature gate, not
        # an incidental CSRF/auth 403).
        resp = client.post("/api/folders", json={"name": "nope"})
        assert resp.status_code == 403
        assert resp.get_json()["code"] == "folders_disabled"

        # PUT update is rejected with 403.
        resp = client.put(f"/api/folders/{folder.id}", json={"name": "x"})
        assert resp.status_code == 403
        assert resp.get_json()["code"] == "folders_disabled"

        # DELETE is rejected with 403.
        resp = client.delete(f"/api/folders/{folder.id}")
        assert resp.status_code == 403
        assert resp.get_json()["code"] == "folders_disabled"

        # GET list returns an empty array (feature-off sentinel, not an error).
        resp = client.get("/api/folders")
        assert resp.status_code == 200
        assert resp.get_json() == []

        _cleanup(folder, alice)
        _enable_folders()


# ==========================================================================
# Move recording to folder: ownership + folder-access checks
# ==========================================================================

def test_cannot_move_recording_you_dont_own():
    with app.app_context():
        _enable_folders()
        alice = _setup_user("mv_own_a")
        bob = _setup_user("mv_own_b")
        bob_rec = _make_recording(bob.id, "bob rec")
        alice_folder = _make_folder(alice.id, "alice-target")

        client = app.test_client()
        _login(client, alice)
        resp = client.put(
            f"/api/recordings/{bob_rec.id}/folder",
            json={"folder_id": alice_folder.id},
        )
        assert resp.status_code == 404, (
            f"Expected 404 moving another user's recording, got {resp.status_code}"
        )
        db.session.expire_all()
        assert db.session.get(Recording, bob_rec.id).folder_id is None

        _cleanup(bob_rec, alice_folder, alice, bob)


def test_cannot_move_own_recording_into_other_users_folder():
    with app.app_context():
        _enable_folders()
        alice = _setup_user("mv_fld_a")
        bob = _setup_user("mv_fld_b")
        alice_rec = _make_recording(alice.id, "alice rec")
        bob_folder = _make_folder(bob.id, "bob-folder")

        client = app.test_client()
        _login(client, alice)
        resp = client.put(
            f"/api/recordings/{alice_rec.id}/folder",
            json={"folder_id": bob_folder.id},
        )
        assert resp.status_code == 403, (
            f"Expected 403 targeting another user's folder, got {resp.status_code}"
        )
        db.session.expire_all()
        assert db.session.get(Recording, alice_rec.id).folder_id is None, (
            "Recording was moved into a folder the user has no access to (IDOR)"
        )

        _cleanup(alice_rec, bob_folder, alice, bob)


def test_move_own_recording_into_own_folder_succeeds():
    with app.app_context():
        _enable_folders()
        alice = _setup_user("mv_ok")
        rec = _make_recording(alice.id, "rec")
        folder = _make_folder(alice.id, "target")

        client = app.test_client()
        _login(client, alice)
        resp = client.put(
            f"/api/recordings/{rec.id}/folder",
            json={"folder_id": folder.id},
        )
        assert resp.status_code == 200
        db.session.expire_all()
        assert db.session.get(Recording, rec.id).folder_id == folder.id

        _cleanup(rec, folder, alice)


# ==========================================================================
# Bulk folder move: the #287 IDOR surface
# ==========================================================================

def test_bulk_folder_move_only_affects_own_recordings():
    """Bulk move must silently skip recordings the caller can't edit, while
    still moving the caller's own. A victim's recording id slipped into the
    list must not be moved into the attacker's folder."""
    with app.app_context():
        _enable_folders()
        attacker = _setup_user("bulk_att")
        victim = _setup_user("bulk_vic")
        attacker_rec = _make_recording(attacker.id, "attacker rec")
        victim_rec = _make_recording(victim.id, "victim rec")
        attacker_folder = _make_folder(attacker.id, "attacker-folder")

        client = app.test_client()
        _login(client, attacker)
        resp = client.post(
            "/api/recordings/bulk/folder",
            json={
                "recording_ids": [attacker_rec.id, victim_rec.id],
                "folder_id": attacker_folder.id,
            },
        )
        assert resp.status_code == 200
        body = resp.get_json()
        # Only the attacker's own recording should have been updated.
        assert body["updated_count"] == 1, (
            f"Expected 1 updated, got {body['updated_count']} — victim record "
            "may have been moved (IDOR)"
        )
        db.session.expire_all()
        assert db.session.get(Recording, attacker_rec.id).folder_id == attacker_folder.id
        assert db.session.get(Recording, victim_rec.id).folder_id is None, (
            "Victim's recording was moved into the attacker's folder (IDOR)"
        )

        _cleanup(attacker_rec, victim_rec, attacker_folder, attacker, victim)


def test_bulk_folder_move_rejects_other_users_target_folder():
    """If the target folder belongs to another user, the whole bulk op is
    rejected with 403 before any recording is touched."""
    with app.app_context():
        _enable_folders()
        attacker = _setup_user("bulk_tgt_att")
        victim = _setup_user("bulk_tgt_vic")
        attacker_rec = _make_recording(attacker.id, "attacker rec")
        victim_folder = _make_folder(victim.id, "victim-folder")

        client = app.test_client()
        _login(client, attacker)
        resp = client.post(
            "/api/recordings/bulk/folder",
            json={
                "recording_ids": [attacker_rec.id],
                "folder_id": victim_folder.id,
            },
        )
        assert resp.status_code == 403, (
            f"Expected 403 targeting another user's folder, got {resp.status_code}"
        )
        db.session.expire_all()
        assert db.session.get(Recording, attacker_rec.id).folder_id is None

        _cleanup(attacker_rec, victim_folder, attacker, victim)


# ==========================================================================
# Group folders: membership / admin gating
# ==========================================================================

def test_non_admin_member_cannot_create_group_folder_via_api_folders():
    """POST /api/folders with a group_id requires the caller to be an *admin*
    of that group. A plain member is rejected with 403."""
    with app.app_context():
        _enable_folders()
        member = _setup_user("gf_member")
        group = _make_group("gf-group")
        db.session.add(GroupMembership(user_id=member.id, group_id=group.id, role="member"))
        db.session.commit()

        client = app.test_client()
        _login(client, member)
        resp = client.post(
            "/api/folders",
            json={"name": "team-folder", "group_id": group.id},
        )
        assert resp.status_code == 403, (
            f"Expected 403 for non-admin creating group folder, got {resp.status_code}"
        )

        _cleanup(
            GroupMembership.query.filter_by(group_id=group.id).first(),
            group, member,
        )


def test_outsider_cannot_create_group_folder():
    """A user who is not a member at all cannot create a group folder."""
    with app.app_context():
        _enable_folders()
        outsider = _setup_user("gf_outsider")
        group = _make_group("gf-group2")

        client = app.test_client()
        _login(client, outsider)
        resp = client.post(
            "/api/folders",
            json={"name": "team-folder", "group_id": group.id},
        )
        assert resp.status_code == 403

        _cleanup(group, outsider)


def test_group_admin_can_create_group_folder():
    with app.app_context():
        _enable_folders()
        admin = _setup_user("gf_admin")
        group = _make_group("gf-group3")
        db.session.add(GroupMembership(user_id=admin.id, group_id=group.id, role="admin"))
        db.session.commit()

        client = app.test_client()
        _login(client, admin)
        resp = client.post(
            "/api/folders",
            json={"name": "team-folder", "group_id": group.id},
        )
        assert resp.status_code == 201
        created = resp.get_json()
        folder = db.session.get(Folder, created["id"])
        assert folder is not None and folder.group_id == group.id

        _cleanup(
            folder,
            GroupMembership.query.filter_by(group_id=group.id).first(),
            group, admin,
        )


@pytest.mark.parametrize("is_admin", [False, True])
def test_retired_organizer_routes_do_not_change_data(is_admin):
    with app.app_context():
        _enable_folders()
        actor = _setup_user("retired_routes", is_admin=is_admin)
        group = _make_group()
        membership = GroupMembership(user_id=actor.id, group_id=group.id, role="admin")
        db.session.add(membership)
        folder = _make_folder(actor.id, group_id=group.id)
        recording = _make_recording(actor.id)
        recording.folder_id = folder.id
        db.session.commit()
        client = app.test_client()
        _login(client, actor)
        team = f"/api/admin/groups/{group.id}"
        member = f"{team}/members/{actor.id}"
        shared = f"/api/groups/{group.id}/folders"
        folder_url = f"/api/recordings/{recording.id}/folder"
        try:
            for method, path in (
                ("GET", "/api/admin/groups"), ("POST", "/api/admin/groups"),
                ("GET", team), ("PUT", team), ("DELETE", team),
                ("POST", f"{team}/members"), ("PUT", member), ("DELETE", member),
                ("GET", shared), ("POST", shared), ("GET", "/api/permissions/can-delete"),
            ):
                assert client.open(path, method=method, json={"name": "unused"}).status_code == 404
            retired = client.delete(folder_url)
            assert retired.status_code == 405
            assert "PUT" in retired.headers["Allow"]
            db.session.expire_all()
            assert db.session.get(Group, group.id) is not None
            assert db.session.get(GroupMembership, membership.id).role == "admin"
            assert db.session.get(Recording, recording.id).folder_id == folder.id
        finally:
            _cleanup(recording, folder, membership, group, actor)
