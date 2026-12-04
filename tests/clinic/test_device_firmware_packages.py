"""Firmware package upload, approval, withdrawal and claimed-job download tests (DM-04)."""

from __future__ import annotations

import hashlib
import io
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from flask import Flask
from flask_login import LoginManager
from flask_wtf.csrf import generate_csrf

from src.app import app as speakr_app
from src.clinic import agent_channel as ch
from src.clinic import device_management as dm
from src.clinic import firmware_catalog, routes_device_admin, routes_device_service, routes_imports_web
from src.clinic.device_inventory_view import get_firmware_action_status
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.pools import ClinicAuthorPool, ClinicAuthorPoolMember, ClinicPoolRoute, ClinicStaffPool
from src.database import db
from src.models import AuditEvent, Group, GroupMembership, User
from src.services import audit
from src.services.storage import StorageService, reset_storage_service_singleton
from src.services.storage.factory import StorageSettings
from src.services.storage.interfaces import MaterializedFile

MASTER = b"synthetic-dm04-master-key-bytes!!"
PROXY = "synthetic-dm04-device-proxy-secret!"
STATION_FP = "aa" * 32
OTHER_STATION_FP = "bb" * 32
AGENT_FP = "cc" * 32
NOW = datetime(2026, 12, 4, 14, 0, tzinfo=timezone.utc)


def _add_user(name: str, *, is_admin: bool = False, status: str = "active") -> User:
    username = f"{name}-{uuid4().hex[:8]}"
    user = User(username=username, email=f"{username}@example.invalid", password="unused", is_admin=is_admin)
    db.session.add(user)
    db.session.flush()
    db.session.add(ClinicAccountPolicy(user_id=user.id, status=status))
    return user


@pytest.fixture
def env(tmp_path, monkeypatch, clinic_on):
    storage_root = tmp_path / "storage"
    staging_dir = tmp_path / "staging"
    storage_root.mkdir()
    staging_dir.mkdir()
    storage = StorageService(StorageSettings(
        backend="local",
        local_root=str(storage_root),
        key_prefix="recordings",
        staging_dir=str(staging_dir),
        presign_ttl_seconds=900,
        presign_public_ttl_seconds=300,
    ))
    monkeypatch.setattr("src.clinic.firmware_catalog.get_storage_service", lambda: storage)
    reset_storage_service_singleton()

    test_app = Flask(__name__)
    test_app.config.update(
        TESTING=True,
        SECRET_KEY="synthetic-dm04-session",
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

    test_app.register_blueprint(routes_device_admin.create_blueprint(MASTER))
    test_app.register_blueprint(routes_device_service.create_blueprint(PROXY, MASTER, firmware_root=tmp_path))
    test_app.register_blueprint(routes_imports_web.blueprint)

    with test_app.app_context():
        admin = _add_user("fw-admin", is_admin=True, status="active")
        lead = _add_user("fw-lead", is_admin=False, status="active")
        author = _add_user("fw-author", is_admin=False, status="active")

        staff_group = Group(name=f"fw-staff-{uuid4().hex[:8]}")
        db.session.add(staff_group)
        db.session.flush()
        db.session.add(GroupMembership(group_id=staff_group.id, user_id=lead.id, role="admin"))
        staff_pool = ClinicStaffPool(group_id=staff_group.id, created_by=admin.id)
        author_pool = ClinicAuthorPool(name=f"fw-apool-{uuid4().hex[:8]}", created_by=admin.id)
        db.session.add_all([staff_pool, author_pool])
        db.session.flush()
        db.session.add(ClinicPoolRoute(author_pool_id=author_pool.id, staff_pool_id=staff_pool.id, created_by=admin.id))
        db.session.add(ClinicAuthorPoolMember(pool_id=author_pool.id, user_id=author.id, created_by=admin.id))

        station = dm.ClinicDeviceStation(
            display_name="FW-Station-1", credential_fingerprint=STATION_FP, firmware_allowed=True,
        )
        other_station = dm.ClinicDeviceStation(
            display_name="FW-Station-2", credential_fingerprint=OTHER_STATION_FP, firmware_allowed=True,
        )
        agent = ch.ClinicAgent(
            display_name="Import-Only-Agent", allowed_sources='["usb-1"]', credential_fingerprint=AGENT_FP,
        )
        db.session.add_all([station, other_station, agent])
        db.session.flush()

        device, _ = dm.record_state(
            station.id, device_type="DPM8000", serial="SYNTH-FW-1", adapter="simulator",
            firmware_version="2.30", settings={}, capabilities={"power_saving": True}, now=dm.utcnow(),
        )
        device.import_root_id = "usb-1"
        db.session.add(ch.ClinicAgentDeviceReport(agent_id=agent.id, root_id="usb-1", devices=[], reported_at=dm.utcnow()))
        dm.replace_assignments(device.id, [author.id], "personal", admin.id, now=dm.utcnow())
        db.session.commit()

        users = {
            "admin": (admin.id, admin.get_id()),
            "lead": (lead.id, lead.get_id()),
            "author": (author.id, author.get_id()),
        }
        ids = SimpleNamespace(
            admin_id=admin.id, station_id=station.id, other_station_id=other_station.id, device_id=device.id,
        )

    def client_for(role: str | None = None):
        client = test_app.test_client()
        if role is not None:
            with client.session_transaction() as sess:
                sess["_user_id"] = users[role][1]
        token = client.get("/csrf").json["token"]
        return client, {"X-CSRFToken": token}

    def machine_headers(fingerprint: str = STATION_FP, proxy: str = PROXY):
        headers = {}
        if proxy is not None:
            headers[routes_device_service.PROXY_SECRET_HEADER] = proxy
        if fingerprint is not None:
            headers[routes_device_service.FINGERPRINT_HEADER] = fingerprint
        return headers

    return SimpleNamespace(
        app=test_app, client=client_for, machine_headers=machine_headers,
        storage=storage, storage_root=storage_root, ids=ids,
    )


def _upload(client, headers, blob: bytes, *, device_type="dpm8000", version="2.34",
            origin="Philips Support 2026-12-04", filename="synthetic-blob.bin", extra=None):
    data = {
        "device_type": device_type,
        "version": version,
        "origin": origin,
        "file": (io.BytesIO(blob), filename),
    }
    if extra:
        data.update(extra)
    return client.post(
        f"{routes_device_admin.PREFIX}/firmware-packages",
        data=data,
        content_type="multipart/form-data",
        headers=headers,
    )


def test_upload_stores_via_storage_service_ignores_filename_and_validates_limits(env, monkeypatch):
    admin_c, h = env.client("admin")
    blob = b"SYNTHETIC-FIRMWARE-BLOB-V234"
    digest = hashlib.sha256(blob).hexdigest()

    # Filename claims LFH9600 v9.99, form says dpm8000 v2.34 -> form wins, never guessed from filename.
    res = _upload(
        admin_c, h, blob,
        device_type=" dpm8000 ", version=" 2.34 ", filename="LFH9600-v9.99.bin",
        extra={"sha256": digest.upper()},
    )
    assert res.status_code == 201
    assert res.cache_control.no_store
    payload = res.json
    assert payload["device_type"] == "DPM8000"
    assert payload["version"] == "2.34"
    assert payload["sha256"] == digest
    assert payload["size"] == len(blob)
    assert payload["status"] == "draft"
    assert payload["origin"] == "Philips Support 2026-12-04"
    assert "storage_ref" not in payload

    stored_path = env.storage_root / "clinic" / "firmware" / "v1" / digest
    assert stored_path.is_file()
    assert stored_path.read_bytes() == blob

    # Duplicate active (device_type, version, sha256) -> 409
    assert _upload(admin_c, h, blob).status_code == 409

    # Mismatched expected SHA-256 -> 400
    assert _upload(admin_c, h, b"other-blob", extra={"sha256": "0" * 64}).status_code == 400

    # Empty upload -> 400
    assert _upload(admin_c, h, b"").status_code == 400

    # Unknown form field -> 400
    assert _upload(admin_c, h, b"abc", extra={"firmware_flash": "true"}).status_code == 400

    # Non-multipart JSON upload -> 400
    assert admin_c.post(
        f"{routes_device_admin.PREFIX}/firmware-packages",
        json={"device_type": "DPM8000", "version": "2.34", "origin": "x"},
        headers=h,
    ).status_code == 400

    # Size limit -> 413 and no file stored
    monkeypatch.setattr(firmware_catalog, "MAX_PACKAGE_BYTES", 16)
    oversized = b"X" * (70 * 1024)
    over_res = _upload(admin_c, h, oversized, version="2.35")
    assert over_res.status_code == 413
    assert not (env.storage_root / "clinic" / "firmware" / "v1" / hashlib.sha256(oversized).hexdigest()).exists()

    # Audit failure rolls back DB row and cleans up newly uploaded file
    monkeypatch.setattr(firmware_catalog, "MAX_PACKAGE_BYTES", 1024 * 1024)
    clean_blob = b"ROLLBACK-BLOB"
    clean_digest = hashlib.sha256(clean_blob).hexdigest()
    monkeypatch.setattr(audit, "record_in_tx", lambda *args, **kwargs: None)
    assert _upload(admin_c, h, clean_blob, version="2.36").status_code == 503
    assert not (env.storage_root / "clinic" / "firmware" / "v1" / clean_digest).exists()
    with env.app.app_context():
        assert dm.ClinicFirmwarePackage.query.filter_by(sha256=clean_digest).first() is None


def test_package_rbac_csrf_approve_withdraw_and_catalog_binding(env):
    admin_c, h = env.client("admin")
    blob = b"SYNTHETIC-DPM8000-2.34"

    # RBAC and CSRF checks
    anon_c, anon_h = env.client(None)
    assert anon_c.get(f"{routes_device_admin.PREFIX}/firmware-packages").status_code == 401
    assert anon_c.post(f"{routes_device_admin.PREFIX}/firmware-packages", headers=anon_h).status_code == 401
    for role in ("lead", "author"):
        rc, rh = env.client(role)
        assert rc.get(f"{routes_device_admin.PREFIX}/firmware-packages").status_code == 403
        assert _upload(rc, rh, blob).status_code == 403

    assert _upload(admin_c, {}, blob).status_code == 403  # missing CSRF

    created = _upload(admin_c, h, blob).json
    pkg_id = created["package_id"]
    assert admin_c.post(f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/approve").status_code == 403
    assert admin_c.post(f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/withdraw").status_code == 403

    # Cannot approve before catalog target matches package version (409)
    assert admin_c.post(
        f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/approve", headers=h,
    ).status_code == 409

    # Set catalog target to a different version -> still 409
    assert admin_c.put(
        "/api/clinic/v1/imports/firmware/DPM8000",
        json={"target_version": "2.33", "expected_version": 0},
        headers=h,
    ).status_code == 200
    assert admin_c.post(
        f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/approve", headers=h,
    ).status_code == 409

    # Set catalog target to matching version 2.34 -> approve succeeds
    assert admin_c.put(
        "/api/clinic/v1/imports/firmware/DPM8000",
        json={"target_version": "2.34", "expected_version": 1},
        headers=h,
    ).status_code == 200

    # Reject unknown fields on approve/withdraw
    assert admin_c.post(
        f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/approve",
        json={"firmware_flash": True}, headers=h,
    ).status_code == 400

    approved = admin_c.post(
        f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/approve", headers=h,
    )
    assert approved.status_code == 200
    assert approved.json["status"] == "approved"
    assert approved.json["approved_by"] == env.ids.admin_id
    assert approved.json["approved_at"] is not None

    # Second approve or second approved package for same model+version -> 409
    assert admin_c.post(
        f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/approve", headers=h,
    ).status_code == 409
    second = _upload(admin_c, h, b"SYNTHETIC-DPM8000-2.34-ALT").json
    assert admin_c.post(
        f"{routes_device_admin.PREFIX}/firmware-packages/{second['package_id']}/approve", headers=h,
    ).status_code == 409

    # No device execution in DM-04: update_firmware job creation remains blocked and action status stays blocked
    assert admin_c.post(
        f"{routes_device_admin.PREFIX}/{env.ids.device_id}/jobs",
        json={"kind": "update_firmware"},
        headers=h,
    ).status_code == 403
    assert get_firmware_action_status()["status"] == "blocked"

    # List & filter
    listed = admin_c.get(f"{routes_device_admin.PREFIX}/firmware-packages?device_type=dpm8000&status=approved")
    assert listed.status_code == 200
    assert [row["package_id"] for row in listed.json["items"]] == [pkg_id]
    assert admin_c.get(f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}").status_code == 200
    assert admin_c.get(f"{routes_device_admin.PREFIX}/firmware-packages?status=bad").status_code == 400

    # Withdraw transitions approved -> withdrawn and blocks re-withdraw or re-approve
    withdrawn = admin_c.post(
        f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/withdraw", headers=h,
    )
    assert withdrawn.status_code == 200
    assert withdrawn.json["status"] == "withdrawn"
    assert admin_c.post(
        f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/withdraw", headers=h,
    ).status_code == 409
    assert admin_c.post(
        f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/approve", headers=h,
    ).status_code == 409

    # Audit rows recorded for draft, approved, withdrawn
    with env.app.app_context():
        fw_events = AuditEvent.query.filter_by(event="admin.firmware.package_changed").order_by(AuditEvent.id).all()
        assert [(e.details["device_type"], e.details["version"], e.details["status"]) for e in fw_events] == [
            ("DPM8000", "2.34", "draft"),
            ("DPM8000", "2.34", "approved"),
            ("DPM8000", "2.34", "draft"),
            ("DPM8000", "2.34", "withdrawn"),
        ]


def test_withdraw_cancels_open_update_firmware_jobs(env):
    admin_c, h = env.client("admin")
    assert admin_c.put(
        "/api/clinic/v1/imports/firmware/DPM8000",
        json={"target_version": "2.34", "expected_version": 0},
        headers=h,
    ).status_code == 200
    pkg = _upload(admin_c, h, b"SYNTHETIC-OPEN-JOB-BLOB").json
    pkg_id = pkg["package_id"]
    with env.app.app_context():
        firmware_catalog.approve_package(pkg_id, actor_user_id=env.ids.admin_id, lab_evidence_ref="LAB-SYNTH-1")
        job = dm.enqueue_job(env.ids.device_id, "update_firmware", firmware_package_id=pkg_id, now=dm.utcnow())
        job_id = job.id
        db.session.commit()

    assert admin_c.post(f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/withdraw", headers=h).status_code == 200
    with env.app.app_context():
        assert db.session.get(dm.ClinicDeviceJob, job_id).status == "CANCELLED"


def test_machine_download_requires_claimed_job_supports_range_and_checks_integrity(env, tmp_path, monkeypatch):
    admin_c, h = env.client("admin")
    blob = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    digest = hashlib.sha256(blob).hexdigest()

    assert admin_c.put(
        "/api/clinic/v1/imports/firmware/DPM8000",
        json={"target_version": "2.34", "expected_version": 0},
        headers=h,
    ).status_code == 200
    pkg = _upload(admin_c, h, blob).json
    pkg_id = pkg["package_id"]
    url = f"{routes_device_service.PREFIX}/firmware/{pkg_id}"
    mc = env.app.test_client()

    # Auth refusals (401): missing proxy secret, wrong proxy secret, missing fp, import-agent fp, disabled station
    assert mc.get(url).status_code == 401
    assert mc.get(url, headers=env.machine_headers(proxy="wrong" * 10)).status_code == 401
    assert mc.get(url, headers=env.machine_headers(fingerprint=AGENT_FP)).status_code == 401
    assert mc.get(url, headers=env.machine_headers(fingerprint="00" * 32)).status_code == 401

    # Approve WITH lab_evidence_ref for machine-channel download verification
    with env.app.app_context():
        firmware_catalog.approve_package(pkg_id, actor_user_id=env.ids.admin_id, lab_evidence_ref="LAB-SYNTH-2")
        db.session.commit()

    # No job yet -> 403
    assert mc.get(url, headers=env.machine_headers()).status_code == 403

    # Unknown package -> 404
    assert mc.get(f"{routes_device_service.PREFIX}/firmware/{uuid4()}", headers=env.machine_headers()).status_code == 404

    # OPEN job (not claimed) -> 403
    with env.app.app_context():
        job = dm.enqueue_job(env.ids.device_id, "update_firmware", firmware_package_id=pkg_id, now=dm.utcnow())
        job_id = job.id
        db.session.commit()
    assert mc.get(url, headers=env.machine_headers()).status_code == 403

    # A claim cannot replace administrative permission at either station.
    with env.app.app_context():
        dm.claim_job(job_id, env.ids.station_id, "claim-fw-1", now=dm.utcnow(), lease=timedelta(minutes=5))
        db.session.commit()
    assert mc.get(url, headers=env.machine_headers(fingerprint=OTHER_STATION_FP)).status_code == 403
    assert mc.get(url, headers=env.machine_headers()).status_code == 403
    with env.app.app_context():
        dm.bind_station(env.ids.device_id, env.ids.station_id, env.ids.admin_id)
        db.session.commit()

    full = mc.get(url, headers=env.machine_headers())
    assert full.status_code == 200
    assert full.data == blob
    assert full.headers["X-Content-SHA256"] == digest
    assert full.headers["Accept-Ranges"] == "bytes"
    assert "no-store" in full.headers["Cache-Control"]

    # Range request -> 206 Partial Content
    partial = mc.get(url, headers=env.machine_headers() | {"Range": "bytes=4-11"})
    assert partial.status_code == 206
    assert partial.data == blob[4:12]
    assert partial.headers["Content-Range"] == f"bytes 4-11/{len(blob)}"
    assert partial.headers["X-Content-SHA256"] == digest

    # Out-of-range -> 416
    assert mc.get(url, headers=env.machine_headers() | {"Range": "bytes=9999-10000"}).status_code == 416

    # Materialized temp file cleanup when cleanup_required=True (S3-style backend)
    temp_copy = tmp_path / "materialized-copy.bin"
    temp_copy.write_bytes(blob)

    class _FakeCm:
        def __enter__(self):
            return MaterializedFile(local_path=str(temp_copy), cleanup_required=True)

        def __exit__(self, *args):
            temp_copy.unlink(missing_ok=True)

    with monkeypatch.context() as patch:
        patch.setattr(env.storage, "materialize", lambda _loc: _FakeCm())
        s3_res = mc.get(url, headers=env.machine_headers())
        assert s3_res.status_code == 200
        assert s3_res.data == blob
        s3_res.close()
    assert not temp_copy.exists()

    # Station with firmware_allowed=False -> 403
    with env.app.app_context():
        db.session.get(dm.ClinicDeviceStation, env.ids.station_id).firmware_allowed = False
        db.session.commit()
    assert mc.get(url, headers=env.machine_headers()).status_code == 403

    # Disabled station -> 401
    with env.app.app_context():
        st = db.session.get(dm.ClinicDeviceStation, env.ids.station_id)
        st.firmware_allowed = True
        st.enabled = False
        db.session.commit()
    assert mc.get(url, headers=env.machine_headers()).status_code == 401

    # Re-enable station, then tamper stored file -> 503
    with env.app.app_context():
        db.session.get(dm.ClinicDeviceStation, env.ids.station_id).enabled = True
        db.session.commit()
    stored_path = env.storage_root / "clinic" / "firmware" / "v1" / digest
    stored_path.write_bytes(b"TAMPERED" + blob[8:])
    assert mc.get(url, headers=env.machine_headers()).status_code == 503

    # Withdrawn package -> 403 even if job was already claimed
    stored_path.write_bytes(blob)
    assert admin_c.post(f"{routes_device_admin.PREFIX}/firmware-packages/{pkg_id}/withdraw", headers=h).status_code == 200
    assert mc.get(url, headers=env.machine_headers()).status_code == 403


def test_expired_lease_cannot_download_and_releases_job(env, monkeypatch):
    admin_c, h = env.client("admin")
    blob = b"SYNTHETIC-EXPIRED-LEASE"
    assert admin_c.put(
        "/api/clinic/v1/imports/firmware/DPM8000",
        json={"target_version": "2.34", "expected_version": 0},
        headers=h,
    ).status_code == 200
    pkg_id = _upload(admin_c, h, blob).json["package_id"]
    with env.app.app_context():
        firmware_catalog.approve_package(pkg_id, actor_user_id=env.ids.admin_id, lab_evidence_ref="LAB-SYNTH-3")
        claimed_at = dm.utcnow()
        dm.bind_station(env.ids.device_id, env.ids.station_id, env.ids.admin_id, now=claimed_at)
        job = dm.enqueue_job(env.ids.device_id, "update_firmware", firmware_package_id=pkg_id, now=claimed_at)
        dm.claim_job(job.id, env.ids.station_id, "claim-expired", now=claimed_at, lease=timedelta(minutes=1))
        job_id = job.id
        db.session.commit()

    monkeypatch.setattr(dm, "utcnow", lambda: claimed_at + timedelta(minutes=10))
    res = env.app.test_client().get(
        f"{routes_device_service.PREFIX}/firmware/{pkg_id}",
        headers=env.machine_headers(),
    )
    assert res.status_code == 403
    with env.app.app_context():
        assert db.session.get(dm.ClinicDeviceJob, job_id).status == "OPEN"
