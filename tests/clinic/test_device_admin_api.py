"""HTTP, RBAC, CSRF, revision-conflict, secret-isolation and audit tests for DM-03."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from flask import Flask, request
from flask_login import LoginManager
from flask_wtf.csrf import generate_csrf

from src.app import app as speakr_app
from src.clinic import agent_channel as ch
from src.clinic import device_admin_view as views
from src.clinic import device_management as dm
from src.clinic.author_aliases import ClinicAuthorAlias
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.pools import (
    ClinicAuthorPool,
    ClinicAuthorPoolMember,
    ClinicPoolRoute,
    ClinicStaffPool,
)
from src.clinic.routes_device_admin import PREFIX, create_blueprint
from src.database import db
from src.models import AuditEvent, Group, GroupMembership, User
from src.services import audit

MASTER = b"synthetic-device-admin-master-key!!"
FINGERPRINT = "cd" * 32
NOW = datetime(2026, 12, 4, 12, tzinfo=timezone.utc)


def _add_user(name: str, *, is_admin: bool = False, status: str | None = "active") -> User:
    username = f"{name}-{uuid4().hex[:8]}"
    user = User(username=username, email=f"{username}@example.invalid", password="unused", is_admin=is_admin)
    db.session.add(user)
    db.session.flush()
    if status is not None:
        db.session.add(ClinicAccountPolicy(user_id=user.id, status=status))
    return user


@pytest.fixture
def env(clinic_on):
    test_app = Flask(__name__)
    test_app.config.update(
        TESTING=True,
        SECRET_KEY="synthetic-device-admin-session",
        SQLALCHEMY_DATABASE_URI=speakr_app.config["SQLALCHEMY_DATABASE_URI"],
        SQLALCHEMY_ENGINE_OPTIONS=speakr_app.config.get("SQLALCHEMY_ENGINE_OPTIONS", {}),
    )
    db.init_app(test_app)
    login = LoginManager(test_app)

    @login.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id.split(":")[0]))

    @test_app.get("/csrf")
    def csrf():
        return {"token": generate_csrf()}

    test_app.register_blueprint(create_blueprint(MASTER))
    test_app.register_blueprint(create_blueprint(b""), name="unconfigured_devices", url_prefix="/unconfigured")

    with test_app.app_context():
        admin = _add_user("dm-admin", is_admin=True, status="active")
        revoked_admin = _add_user("dm-revoked", is_admin=True, status="disabled")
        no_policy_admin = _add_user("dm-nopol", is_admin=True, status=None)
        lead = _add_user("dm-lead", is_admin=False, status="active")
        author_in_pool = _add_user("dm-a1", is_admin=False, status="active")
        author_other = _add_user("dm-a2", is_admin=False, status="active")
        disabled_author = _add_user("dm-disabled", is_admin=False, status="disabled")

        for uid, code in ((author_in_pool.id, "SYNTH-A1"), (author_other.id, "SYNTH-A2")):
            db.session.add(ClinicAuthorAlias(
                kind="author", code=code, author_user_id=uid,
                created_by_user_id=admin.id, provenance="synthetic",
            ))

        staff_group = Group(name=f"staff-{uuid4().hex[:8]}")
        db.session.add(staff_group)
        db.session.flush()
        db.session.add(GroupMembership(group_id=staff_group.id, user_id=lead.id, role="admin"))
        staff_pool = ClinicStaffPool(group_id=staff_group.id, created_by=admin.id)
        author_pool = ClinicAuthorPool(name=f"apool-{uuid4().hex[:8]}", created_by=admin.id)
        other_pool = ClinicAuthorPool(name=f"opool-{uuid4().hex[:8]}", created_by=admin.id)
        db.session.add_all([staff_pool, author_pool, other_pool])
        db.session.flush()
        db.session.add(ClinicPoolRoute(author_pool_id=author_pool.id, staff_pool_id=staff_pool.id, created_by=admin.id))
        db.session.add(ClinicAuthorPoolMember(pool_id=author_pool.id, user_id=author_in_pool.id, created_by=admin.id))
        db.session.add(ClinicAuthorPoolMember(pool_id=other_pool.id, user_id=author_other.id, created_by=admin.id))

        station = dm.ClinicDeviceStation(display_name="Lab-1", credential_fingerprint="11" * 32)
        db.session.add(station)
        db.session.flush()
        dev1, _ = dm.record_state(
            station.id, device_type="DPM8000", serial="SYNTH-D1", adapter="simulator",
            firmware_version="2.30",
            settings={"power_saving": {"standby_after_minutes": 10}},
            capabilities={"author_list": True, "power_saving": True, "recording_encryption": False},
            now=NOW,
        )
        dev2, _ = dm.record_state(
            station.id, device_type="LFH9600", serial="SYNTH-D2", adapter="simulator",
            firmware_version="3.93",
            settings={},
            capabilities={"author_list": True, "power_saving": False},
            now=NOW + timedelta(seconds=1),
        )
        dm.replace_assignments(dev1.id, [author_in_pool.id], "personal", admin.id, now=NOW)
        dm.replace_assignments(dev2.id, [author_other.id], "personal", admin.id, now=NOW)
        db.session.commit()

        users = {
            "admin": (admin.id, admin.get_id()),
            "revoked_admin": (revoked_admin.id, revoked_admin.get_id()),
            "no_policy_admin": (no_policy_admin.id, no_policy_admin.get_id()),
            "lead": (lead.id, lead.get_id()),
            "author": (author_in_pool.id, author_in_pool.get_id()),
            "other_author": (author_other.id, author_other.get_id()),
            "disabled_author": (disabled_author.id, disabled_author.get_id()),
        }
        ids = SimpleNamespace(
            station_id=station.id,
            dev1_id=dev1.id,
            dev2_id=dev2.id,
            admin_id=admin.id,
            author1_id=author_in_pool.id,
            author2_id=author_other.id,
            disabled_id=disabled_author.id,
        )

    def client_for(role: str | None = None):
        client = test_app.test_client()
        if role is not None:
            with client.session_transaction() as sess:
                sess["_user_id"] = users[role][1]
        token = client.get("/csrf").json["token"]
        return client, {"X-CSRFToken": token}

    return SimpleNamespace(app=test_app, client=client_for, ids=ids)


def test_role_based_access_and_team_lead_read_scope(env):
    dev1 = env.ids.dev1_id
    dev2 = env.ids.dev2_id

    anon, anon_h = env.client(None)
    assert anon.get(PREFIX).status_code == 401
    assert anon.get(PREFIX, headers={"X-SSL-Client-Fingerprint": FINGERPRINT}).status_code == 401
    assert anon.post(f"{PREFIX}/stations", json={"display_name": "X", "credential_fingerprint": FINGERPRINT},
                     headers=anon_h).status_code == 401

    for role in ("author", "revoked_admin", "no_policy_admin"):
        c, h = env.client(role)
        assert c.get(PREFIX).status_code == 403
        assert c.get(f"{PREFIX}/{dev1}").status_code == 403
        assert c.get(f"{PREFIX}/stations").status_code == 403
        assert c.patch(f"{PREFIX}/{dev1}", json={"label": "Nope"}, headers=h).status_code == 403

    lead_c, lead_h = env.client("lead")
    listed = lead_c.get(PREFIX)
    assert listed.status_code == 200
    assert listed.cache_control.no_store
    assert listed.json["read_only"] is True
    assert [row["device_id"] for row in listed.json["items"]] == [dev1]

    detail1 = lead_c.get(f"{PREFIX}/{dev1}")
    assert detail1.status_code == 200
    assert detail1.json["read_only"] is True
    assert lead_c.get(f"{PREFIX}/{dev1}/states").status_code == 200

    # Device assigned to another pool's author is forbidden to this team lead.
    assert lead_c.get(f"{PREFIX}/{dev2}").status_code == 403
    assert lead_c.get(f"{PREFIX}/{dev2}/states").status_code == 403

    # Team lead cannot mutate devices, profiles, stations, secrets, assignments or jobs.
    assert lead_c.get(f"{PREFIX}/stations").status_code == 403
    assert lead_c.get(f"{PREFIX}/profiles").status_code == 403
    assert lead_c.patch(f"{PREFIX}/{dev1}", json={"label": "Blocked"}, headers=lead_h).status_code == 403
    assert lead_c.put(f"{PREFIX}/{dev1}/assignments", json={"kind": "shared", "user_ids": []}, headers=lead_h).status_code == 403
    assert lead_c.put(f"{PREFIX}/{dev1}/secret", json={"kind": "encryption", "password": "pw"}, headers=lead_h).status_code == 403
    assert lead_c.post(f"{PREFIX}/{dev1}/jobs", json={"kind": "read_state"}, headers=lead_h).status_code == 403


def test_csrf_is_enforced_on_every_mutation(env):
    admin_c, _ = env.client("admin")
    dev1 = env.ids.dev1_id
    station_id = env.ids.station_id
    assert admin_c.patch(f"{PREFIX}/{dev1}", json={"label": "NoCSRF"}).status_code == 403
    assert admin_c.put(f"{PREFIX}/{dev1}/assignments", json={"kind": "shared", "user_ids": []}).status_code == 403
    assert admin_c.put(f"{PREFIX}/{dev1}/secret", json={"kind": "encryption", "password": "pw"}).status_code == 403
    assert admin_c.post(f"{PREFIX}/{dev1}/jobs", json={"kind": "read_state"}).status_code == 403
    assert admin_c.post(f"{PREFIX}/profiles", json={"name": "P", "device_type": "DPM8000", "settings": {}}).status_code == 403
    assert admin_c.post(f"{PREFIX}/stations", json={"display_name": "S", "credential_fingerprint": FINGERPRINT}).status_code == 403
    assert admin_c.patch(f"{PREFIX}/stations/{station_id}", json={"enabled": False}).status_code == 403
    assert admin_c.post(f"{PREFIX}/stations/{station_id}/rotate-key").status_code == 403


def test_station_lifecycle_key_rotation_and_agent_collision(env):
    admin_c, h = env.client("admin")
    assert admin_c.post(
        "/unconfigured/stations",
        json={"display_name": "NoKey", "credential_fingerprint": FINGERPRINT},
        headers=h,
    ).status_code == 503

    created = admin_c.post(
        f"{PREFIX}/stations",
        json={"display_name": "Bern-Desk-1", "credential_fingerprint": FINGERPRINT.upper(), "firmware_allowed": False},
        headers=h,
    )
    assert created.status_code == 201
    assert created.cache_control.no_store
    station_id = created.json["station_id"]
    assert FINGERPRINT not in created.get_data(as_text=True).lower()
    with env.app.app_context():
        assert created.json["signing_key_hex"] == dm.derive_station_key(MASTER, station_id, 1).hex()

    # Duplicate station fingerprint -> 409
    dup = admin_c.post(
        f"{PREFIX}/stations",
        json={"display_name": "Dup", "credential_fingerprint": FINGERPRINT},
        headers=h,
    )
    assert dup.status_code == 409

    # Fingerprint shared with ClinicAgent is also rejected by the DB trigger -> 409
    with env.app.app_context():
        db.session.add(ch.ClinicAgent(display_name="Imp", allowed_sources="[]", credential_fingerprint="ef" * 32))
        db.session.commit()
    agent_dup = admin_c.post(
        f"{PREFIX}/stations",
        json={"display_name": "Collision", "credential_fingerprint": "ef" * 32},
        headers=h,
    )
    assert agent_dup.status_code == 409

    # Toggle enabled and firmware_allowed
    patched = admin_c.patch(
        f"{PREFIX}/stations/{station_id}",
        json={"enabled": False, "firmware_allowed": True, "display_name": "Bern-Desk-1B"},
        headers=h,
    )
    assert patched.status_code == 200
    assert patched.json["enabled"] is False
    assert patched.json["firmware_allowed"] is True
    assert patched.json["display_name"] == "Bern-Desk-1B"

    # Put a CLAIMED job on this station and verify rotate-key increments version and releases lease
    with env.app.app_context():
        dm.ClinicDeviceStation.query.filter_by(id=station_id).update({"enabled": True})
        dev, _ = dm.record_state(
            station_id, device_type="DPM8000", serial="SYNTH-ROT", adapter="simulator",
            settings={}, capabilities={"power_saving": True}, now=dm.utcnow(),
        )
        job = dm.enqueue_job(dev.id, "read_state", now=dm.utcnow())
        dm.claim_job(job.id, station_id, "claim-rot", now=dm.utcnow())
        job_id = job.id
        db.session.commit()

    rotated = admin_c.post(f"{PREFIX}/stations/{station_id}/rotate-key", headers=h)
    assert rotated.status_code == 200
    assert rotated.json["key_version"] == 2
    with env.app.app_context():
        assert rotated.json["signing_key_hex"] == dm.derive_station_key(MASTER, station_id, 2).hex()
        assert db.session.get(dm.ClinicDeviceJob, job_id).status == "OPEN"


def test_profiles_revision_protection_and_no_pin(env):
    admin_c, h = env.client("admin")

    # PIN is rejected per owner decision OQ-4
    pin_profile = admin_c.post(
        f"{PREFIX}/profiles",
        json={"name": "Bad", "device_type": "DPM8000", "settings": {"pin_lock": {"enabled": True}}},
        headers=h,
    )
    assert pin_profile.status_code == 400

    created = admin_c.post(
        f"{PREFIX}/profiles",
        json={"name": "Standard DPM", "device_type": " dpm8000 ", "settings": {"power_saving": {"standby_after_minutes": 5}}},
        headers=h,
    )
    assert created.status_code == 201
    profile_id = created.json["profile_id"]
    assert created.json["device_type"] == "DPM8000"
    assert created.json["revision"] == 1

    updated = admin_c.put(
        f"{PREFIX}/profiles/{profile_id}",
        json={"expected_revision": 1, "settings": {"power_saving": {"standby_after_minutes": 15}}},
        headers=h,
    )
    assert updated.status_code == 200
    assert updated.json["revision"] == 2
    assert updated.json["settings"] == {"power_saving": {"standby_after_minutes": 15}}

    # Stale revision -> 409
    stale = admin_c.put(
        f"{PREFIX}/profiles/{profile_id}",
        json={"expected_revision": 1, "name": "Stale"},
        headers=h,
    )
    assert stale.status_code == 409
    assert stale.json["code"] == "revision_conflict"

    # Mismatched device type cannot be attached to dev2 (LFH9600)
    mismatch = admin_c.patch(f"{PREFIX}/{env.ids.dev2_id}", json={"profile_id": profile_id}, headers=h)
    assert mismatch.status_code == 400


def test_device_sync_status_assignments_secret_and_jobs(env):
    admin_c, h = env.client("admin")
    dev1 = env.ids.dev1_id

    # Create and attach a DPM8000 profile with standby=5 (dev1 reported 10 -> drifted)
    prof = admin_c.post(
        f"{PREFIX}/profiles",
        json={"name": "Soll DPM", "device_type": "DPM8000", "settings": {"power_saving": {"standby_after_minutes": 5}}},
        headers=h,
    ).json
    patched = admin_c.patch(
        f"{PREFIX}/{dev1}",
        json={"label": "Gerät 01", "profile_id": prof["profile_id"]},
        headers=h,
    )
    assert patched.status_code == 200
    assert patched.json["label"] == "Gerät 01"
    assert patched.json["sync_status"] == "drifted"

    # Reject PIN field on device patch and secret endpoint
    assert admin_c.patch(f"{PREFIX}/{dev1}", json={"pin": "1234"}, headers=h).status_code == 400
    assert admin_c.put(f"{PREFIX}/{dev1}/secret", json={"kind": "pin", "password": "1234"}, headers=h).status_code == 400

    # Recording encryption is disabled and the old endpoint never returns the submitted password.
    secret_pw = "SYNTH-enc-secret-value"
    s1 = admin_c.put(
        f"{PREFIX}/{dev1}/secret",
        json={"kind": "encryption", "password": secret_pw, "expected_revision": 0},
        headers=h,
    )
    assert s1.status_code == 403
    assert s1.json == {"error": "recording encryption disabled", "code": "recording_encryption_disabled"}
    assert secret_pw not in s1.get_data(as_text=True)

    # Invalid revision input is still rejected at validation.
    assert admin_c.put(
        f"{PREFIX}/{dev1}/secret",
        json={"kind": "encryption", "password": "new", "expected_revision": -1},
        headers=h,
    ).status_code == 400

    # Assignments: cannot assign disabled user; can switch to shared and back
    assert admin_c.put(
        f"{PREFIX}/{dev1}/assignments",
        json={"kind": "personal", "user_ids": [env.ids.disabled_id]},
        headers=h,
    ).status_code == 400

    assigned = admin_c.put(
        f"{PREFIX}/{dev1}/assignments",
        json={"kind": "shared", "user_ids": [env.ids.author1_id, env.ids.author2_id]},
        headers=h,
    )
    assert assigned.status_code == 200
    assert len(assigned.json["assignments"]) == 2

    # Jobs: stale expected_revision -> 409; valid apply_settings with derive_author_list -> 201; idempotent -> 200
    assert admin_c.post(
        f"{PREFIX}/{dev1}/jobs",
        json={"kind": "apply_settings", "expected_revision": 99},
        headers=h,
    ).status_code == 409

    # Firmware job is blocked until DM-04/DM-09 lab release
    assert admin_c.post(f"{PREFIX}/{dev1}/jobs", json={"kind": "update_firmware"}, headers=h).status_code == 403

    job_res = admin_c.post(
        f"{PREFIX}/{dev1}/jobs",
        json={"kind": "apply_settings", "expected_revision": 1, "derive_author_list": True},
        headers=h,
    )
    assert job_res.status_code == 201
    job_id = job_res.json["job_id"]
    assert job_res.json["expected_settings"]["author_list"]["authors"] == ["SYNTH-A1", "SYNTH-A2"]

    # Idempotent repeat returns 200 with same job_id
    repeat = admin_c.post(
        f"{PREFIX}/{dev1}/jobs",
        json={"kind": "apply_settings", "expected_revision": 1, "derive_author_list": True},
        headers=h,
    )
    assert repeat.status_code == 200
    assert repeat.json["job_id"] == job_id

    # Detail shows in_progress and NEVER contains the encryption password
    detail = admin_c.get(f"{PREFIX}/{dev1}")
    assert detail.status_code == 200
    assert detail.json["sync_status"] == "in_progress"
    assert (detail.json["secret_set"], detail.json["secret_revision"], detail.json["secret_set_at"]) == (False, 0, None)
    assert secret_pw not in detail.get_data(as_text=True)

    # Cancel job, second cancel returns 409
    cancelled = admin_c.post(f"{PREFIX}/{dev1}/jobs/{job_id}/cancel", headers=h)
    assert cancelled.status_code == 200
    assert cancelled.json["status"] == "CANCELLED"
    assert admin_c.post(f"{PREFIX}/{dev1}/jobs/{job_id}/cancel", headers=h).status_code == 409

    # Verify audit rows exist and never contain the secret password
    with env.app.app_context():
        events = AuditEvent.query.order_by(AuditEvent.id).all()
        names = {e.event for e in events}
        assert {"admin.device.changed", "admin.device.assigned", "admin.device.secret_set",
                "admin.device.job_created"} <= names
        assert [(row.outcome, row.details) for row in events if row.event == "admin.device.secret_set"] == [
            ("denied", {"device_id": dev1, "kind": "encryption"}),
        ]
        for row in events:
            assert secret_pw not in repr(row.details)


def test_encryption_refusal_without_key_file_and_audit_rollback(env, monkeypatch):
    admin_c, h = env.client("admin")
    dev1 = env.ids.dev1_id

    monkeypatch.delenv("PLOUDRLI_DEVICE_SECRET_KEY_FILE", raising=False)
    assert admin_c.put(
        f"{PREFIX}/{dev1}/secret",
        json={"kind": "encryption", "password": "pw"},
        headers=h,
    ).status_code == 403

    monkeypatch.setattr(audit, "record_in_tx", lambda *args, **kwargs: None)
    assert admin_c.patch(f"{PREFIX}/{dev1}", json={"label": "RolledBack"}, headers=h).status_code == 503
    with env.app.app_context():
        assert db.session.get(dm.ClinicDevice, dev1).label is None
        assert [row.event for row in AuditEvent.query.all()] == ["admin.device.secret_set"]


def test_personal_assignment_retargets_the_linked_import_source(env, monkeypatch):
    from src.clinic.import_source_config import ClinicImportSourceConfig, create_source_config

    monkeypatch.setenv("CLINIC_IMPORT_ROOT_ALLOWLIST", "/synthetic")
    fingerprint = "ab" * 32
    admin_c, headers = env.client("admin")
    dev1 = env.ids.dev1_id
    with env.app.app_context():
        created = create_source_config(
            actor_user_id=env.ids.admin_id, source_kind="device", source_ref=fingerprint,
            approved_root="/synthetic/device", target_author_user_id=env.ids.admin_id,
            may_assign_author=lambda *_args: True, commit=False,
        )
        dm.record_state(
            env.ids.station_id, device_type="DPM8000", serial="SYNTH-D1", adapter="simulator",
            settings={
                "author_list": {"authors": ["CD"], "default": "CD"},
                "power_saving": {"standby_after_minutes": 10},
            },
            capabilities={"author_list": True, "power_saving": True},
            pnp_instance_id_sha256=fingerprint, now=NOW + timedelta(minutes=5),
        )
        db.session.commit()
        source_id = created["id"]

    detail = admin_c.get(f"{PREFIX}/{dev1}")
    assert detail.status_code == 200
    assert detail.json["import_root_id"] == source_id
    assert detail.json["reported_author"] == "CD"
    assert detail.json["assigned_author"] == "SYNTH-A1"
    assert detail.json["author_mismatch"] is True

    moved = admin_c.put(
        f"{PREFIX}/{dev1}/assignments", headers=headers,
        json={"kind": "personal", "user_ids": [env.ids.author2_id]},
    )
    assert moved.status_code == 200
    with env.app.app_context():
        source = db.session.get(ClinicImportSourceConfig, source_id)
        assert source.target_author_user_id == env.ids.author2_id
        assert source.policy_version == 2
        changed = [
            row for row in AuditEvent.query.filter_by(event="admin.setting.changed")
            if (row.details or {}).get("key") == f"clinic_import_routing:{source_id}"
        ]
        assert len(changed) == 1
        assert changed[0].details["old"] == env.ids.admin_id
        assert changed[0].details["new"] == env.ids.author2_id
        assigned = [
            row for row in AuditEvent.query.filter_by(event="admin.device.assigned")
            if (row.details or {}).get("device_id") == dev1
        ]
        assert assigned
        assert set(assigned[-1].details) <= {"device_id", "kind", "old", "new"}

    shared = admin_c.put(
        f"{PREFIX}/{dev1}/assignments", headers=headers,
        json={"kind": "shared", "user_ids": [env.ids.author1_id, env.ids.author2_id]},
    )
    assert shared.status_code == 200
    with env.app.app_context():
        source = db.session.get(ClinicImportSourceConfig, source_id)
        assert source.target_author_user_id == env.ids.author2_id
        assert source.policy_version == 2
        source.created_by_user_id = env.ids.author1_id
        db.session.commit()

    refused = admin_c.put(
        f"{PREFIX}/{dev1}/assignments", headers=headers,
        json={"kind": "personal", "user_ids": [env.ids.author1_id]},
    )
    assert refused.status_code == 403
    with env.app.app_context():
        source = db.session.get(ClinicImportSourceConfig, source_id)
        assert source.target_author_user_id == env.ids.author2_id
        assert {row.user_id for row in dm._assignments(dev1)} == {env.ids.author1_id, env.ids.author2_id}


def test_team_lead_view_of_shared_device_hides_other_pools(env):
    admin_c, h = env.client("admin")
    lead_c, _ = env.client("lead")
    dev1, own, foreign = env.ids.dev1_id, env.ids.author1_id, env.ids.author2_id

    # dev2 belongs to the foreign pool only; its history later includes nobody of the lead.
    assert [row["device_id"] for row in lead_c.get(PREFIX).json["items"]] == [dev1]

    profile = admin_c.post(f"{PREFIX}/profiles", headers=h, json={
        "name": "Soll", "device_type": "DPM8000", "settings": {"power_saving": {"standby_after_minutes": 5}},
    }).json["profile_id"]
    assert admin_c.patch(f"{PREFIX}/{dev1}", json={"profile_id": profile}, headers=h).status_code == 200
    assert admin_c.put(f"{PREFIX}/{dev1}/secret", headers=h,
                       json={"kind": "encryption", "password": "SYNTH-pw"}).status_code == 403
    for kind, users in (("personal", [foreign]), ("shared", [own, foreign])):
        assert admin_c.put(f"{PREFIX}/{dev1}/assignments", headers=h,
                           json={"kind": kind, "user_ids": users}).status_code == 200
    assert admin_c.post(f"{PREFIX}/{dev1}/jobs", json={"kind": "apply_settings"}, headers=h).status_code == 201

    with env.app.app_context():
        own_name = views.user_names({own})[own]
        foreign_name = views.user_names({foreign})[foreign]

    listed = lead_c.get(PREFIX)
    detail = lead_c.get(f"{PREFIX}/{dev1}")
    states = lead_c.get(f"{PREFIX}/{dev1}/states")
    item = listed.json["items"][0]
    expected = {
        "device_id", "device_type", "serial", "label", "status", "last_seen_at", "last_station_name",
        "assignment_kind", "assignments", "sync_status", "unsupported_capabilities", "firmware_version",
        "firmware_status", "firmware_target_version", "read_only",
        "reported_author", "assigned_author", "author_mismatch",
    }
    assert set(item) == expected
    assert set(detail.json) == expected | {"state_history", "assignment_history"}
    assert [row["display_name"] for row in item["assignments"]] == [own_name]
    assert {row["display_name"] for row in detail.json["assignment_history"]} == {own_name}
    assert all(set(row) <= {"display_name", "kind", "valid_from", "valid_to"}
               for row in item["assignments"] + detail.json["assignment_history"])
    assert all(set(row) == {"reported_at", "firmware_version"}
               for row in states.json["items"] + detail.json["state_history"])
    for response in (listed, detail, states):
        text = response.get_data(as_text=True)
        for hidden in (foreign_name, "SYNTH-A2", "user_id", "secret", "settings", "station_id", profile):
            assert hidden not in text

    full = admin_c.get(f"{PREFIX}/{dev1}").json
    assert {row["user_id"] for row in full["assignments"]} == {own, foreign}
    assert full["secret_set"] is False and full["jobs"]


def _begun_write(env, *, claimed_ago=timedelta(0)):
    """A claimed settings write whose backup the server has accepted."""
    with env.app.app_context():
        then = dm.utcnow() - claimed_ago
        report = dict(device_type="DPM8000", serial="SYNTH-D1", adapter="simulator",
                      settings={}, capabilities={"power_saving": True})
        device, _ = dm.record_state(env.ids.station_id, now=then, **report)
        job = dm.enqueue_job(device.id, "apply_settings", desired_revision=1,
                             expected_settings={"power_saving": {"standby_after_minutes": 5}}, now=then)
        dm.claim_job(job.id, env.ids.station_id, "claim-w", now=then)
        _, before = dm.record_state(env.ids.station_id, now=then, **report)
        dm.save_job_backup(job.id, env.ids.station_id, "claim-w", before.id, now=then)
        db.session.commit()
        return job.id, before.id


def _assert_unknown(env, job_id, before_id):
    with env.app.app_context():
        job = db.session.get(dm.ClinicDeviceJob, job_id)
        assert (job.status, job.before_state_id, job.result) == ("UNKNOWN", before_id, {"outcome": "unknown"})
        recovery = dm.ClinicDeviceJob.query.filter_by(device_id=job.device_id, kind="read_state", status="OPEN").one()
        details = [row.details for row in AuditEvent.query.order_by(AuditEvent.id)]
        assert {"fields": ["job_unknown"], "device_id": job.device_id, "job_id": job_id} in details
        assert any(d.get("job_id") == recovery.id and d.get("trigger") == "auto" for d in details)


def _new_write(env, admin_c, headers):
    return admin_c.post(f"{PREFIX}/{env.ids.dev1_id}/jobs", headers=headers, json={
        "kind": "apply_settings", "desired_revision": 2, "settings": {"power_saving": {"standby_after_minutes": 10}},
    })


def test_begun_write_cannot_be_cancelled_and_key_rotation_makes_it_unknown(env):
    admin_c, h = env.client("admin")
    job_id, before_id = _begun_write(env)

    refused = admin_c.post(f"{PREFIX}/{env.ids.dev1_id}/jobs/{job_id}/cancel", headers=h)
    assert (refused.status_code, refused.json["code"]) == (409, "write_started")
    with env.app.app_context():
        assert db.session.get(dm.ClinicDeviceJob, job_id).status == "CLAIMED"

    assert admin_c.post(f"{PREFIX}/stations/{env.ids.station_id}/rotate-key", headers=h).status_code == 200
    _assert_unknown(env, job_id, before_id)
    assert _new_write(env, admin_c, h).status_code == 409


@pytest.mark.parametrize("trigger", ["new_write", "cancel"])
def test_expired_begun_write_stays_unknown_even_if_the_request_is_refused(env, trigger):
    admin_c, h = env.client("admin")
    job_id, before_id = _begun_write(env, claimed_ago=timedelta(minutes=3))

    if trigger == "new_write":
        response = _new_write(env, admin_c, h)
    else:
        response = admin_c.post(f"{PREFIX}/{env.ids.dev1_id}/jobs/{job_id}/cancel", headers=h)
    assert response.status_code == 409
    _assert_unknown(env, job_id, before_id)

    # Only a fresh actual state allows the next write.
    with env.app.app_context():
        recovery = dm.ClinicDeviceJob.query.filter_by(kind="read_state", status="OPEN").one()
        report = dict(device_type="DPM8000", serial="SYNTH-D1", adapter="simulator", settings={}, capabilities={})
        dm.record_state(env.ids.station_id, **report)
        claimed = dm.claim_job(recovery.id, env.ids.station_id, "claim-r")
        _, after = dm.record_state(env.ids.station_id, lease_id=claimed.lease_id, **report)
        dm.finish_job(recovery.id, env.ids.station_id, "claim-r", "result-r", "unchanged",
                      after_state_id=after.id, lease_id=claimed.lease_id)
        db.session.commit()
    assert _new_write(env, admin_c, h).status_code == 201


def test_audit_rows_name_object_and_trigger_including_replaced_job(env):
    admin_c, h = env.client("admin")
    dev1 = env.ids.dev1_id
    assert admin_c.patch(f"{PREFIX}/{dev1}", json={"label": "G1"}, headers=h).status_code == 200
    profile = admin_c.post(f"{PREFIX}/profiles", headers=h,
                           json={"name": "P", "device_type": "DPM8000", "settings": {}}).json["profile_id"]
    assert admin_c.patch(f"{PREFIX}/stations/{env.ids.station_id}", json={"display_name": "L2"},
                         headers=h).status_code == 200
    first = admin_c.post(f"{PREFIX}/{dev1}/jobs", headers=h, json={
        "kind": "apply_settings", "desired_revision": 1, "settings": {"power_saving": {"standby_after_minutes": 5}},
    }).json["job_id"]
    second = _new_write(env, admin_c, h).json["job_id"]

    with env.app.app_context():
        details = [row.details for row in AuditEvent.query.order_by(AuditEvent.id)]
    assert {"fields": ["label"], "device_id": dev1} in details
    assert {"fields": ["profile_created"], "profile_id": profile} in details
    assert {"fields": ["station_display_name"], "station_id": env.ids.station_id} in details
    assert {"fields": ["job_cancelled"], "device_id": dev1, "job_id": first} in details
    assert [(d["job_id"], d["trigger"]) for d in details if "trigger" in d] == [(first, "manual"), (second, "manual")]


@pytest.mark.parametrize("path, body", [
    ("assignments", {"kind": "shared", "user_ids": [1, "2"]}),
    ("assignments", {"kind": "shared", "user_ids": [{}, {}]}),
    ("assignments", {"kind": "personal", "user_ids": [True]}),
    ("jobs", {"kind": "apply_settings", "desired_revision": 1, "settings": [1], "derive_author_list": True}),
])
def test_malformed_input_is_refused_before_use(env, path, body):
    admin_c, h = env.client("admin")
    method = admin_c.put if path == "assignments" else admin_c.post
    response = method(f"{PREFIX}/{env.ids.dev1_id}/{path}", json=body, headers=h)
    assert (response.status_code, response.json["code"]) == (400, "invalid")


def test_assignee_without_account_policy_is_refused(env):
    admin_c, h = env.client("admin")
    with env.app.app_context():
        user = _add_user("dm-plain", status=None)
        db.session.commit()
        user_id = user.id
    assert admin_c.put(f"{PREFIX}/{env.ids.dev1_id}/assignments", headers=h,
                       json={"kind": "personal", "user_ids": [user_id]}).status_code == 400


def test_body_cap_applies_before_the_global_csrf_hook_reads_a_form(env):
    seen = []
    admin_c, h = env.client("admin")

    # Registered app-wide like CSRFProtect: it runs before the blueprint's own before_request.
    def read_form():
        seen.append(request.max_content_length)

    env.app.before_request_funcs.setdefault(None, []).append(read_form)

    response = admin_c.post(f"{PREFIX}/profiles", data="a=" + "x" * 20000,
                            content_type="application/x-www-form-urlencoded", headers=h)
    assert response.status_code == 413
    assert seen[-1] == 16 * 1024
