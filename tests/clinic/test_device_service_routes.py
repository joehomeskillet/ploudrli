"""HTTP routes of the device-service channel (DM-02).

Synthetic station, preset and firmware only. Nothing here is evidence for a real
workstation, certificate or dictation device.
"""

import hashlib
import json
import uuid
from datetime import timedelta

import pytest
from flask import Flask

from src.app import app, db
from src.clinic import device_management as dm
from src.clinic import routes_device_service as routes
from src.clinic.agent_channel import ClinicAgent
from src.models import AuditEvent, User
from tests.clinic.device_channel_support import confirm_device

PROXY = "p" * 40
MASTER = b"m" * 32
FINGERPRINT = "1" * 64
AGENT_FINGERPRINT = "ab" * 32
PNP = "a" * 64
REPORTED = {"power_saving": {"standby_after_minutes": 5}}
TARGET = {"power_saving": {"standby_after_minutes": 10}}
PREFIX = routes.PREFIX


def _headers(fingerprint=FINGERPRINT, proxy=PROXY, **extra):
    base = {}
    if proxy is not None:
        base[routes.PROXY_SECRET_HEADER] = proxy
    if fingerprint is not None:
        base[routes.FINGERPRINT_HEADER] = fingerprint
    return {**base, **extra}


def _state(serial="SYNTH-07", settings=None, capabilities=None, device_type="DPM8000"):
    return {
        "adapter": "simulator",
        "capabilities": {"power_saving": True} if capabilities is None else capabilities,
        "device_type": device_type,
        "firmware_version": "1.0.0",
        "pnp_instance_id_sha256": PNP,
        "serial": serial,
        "settings": REPORTED if settings is None else settings,
    }


def _observed(settings, serial="SYNTH-07", firmware="1.0.0", device_type="DPM8000"):
    return routes.observed_state_sha256(device_type, serial, firmware, "simulator", settings)


@pytest.fixture
def channel(tmp_path):
    with app.app_context():
        dm.create_tables()
        user = User(username="dm02-" + uuid.uuid4().hex[:8], email=uuid.uuid4().hex[:8] + "@example.invalid",
                    password="synthetic")
        station = dm.ClinicDeviceStation(display_name="Suedhang", credential_fingerprint=FINGERPRINT)
        db.session.add_all([user, station])
        db.session.flush()
        db.session.add(dm.ClinicDeviceProfile(
            name="Vorgabe", device_type="DPM8000", settings=TARGET, updated_by=user.id))
        db.session.commit()
        flask = Flask(__name__)
        flask.config.update(
            TESTING=True, SECRET_KEY="synthetic-device-test",
            SQLALCHEMY_DATABASE_URI=app.config["SQLALCHEMY_DATABASE_URI"],
            SQLALCHEMY_ENGINE_OPTIONS=app.config.get("SQLALCHEMY_ENGINE_OPTIONS", {}))
        db.init_app(flask)
        flask.register_blueprint(routes.create_blueprint(PROXY, MASTER, firmware_root=tmp_path))
        yield {"client": flask.test_client(), "flask": flask, "user_id": user.id,
               "station_id": station.id, "root": tmp_path}
        db.session.rollback()


def _send(channel, method, path, body=None, headers=None, **kwargs):
    kwargs.setdefault("content_type", "application/json")
    if body is not None:
        kwargs["data"] = json.dumps(body)
    return getattr(channel["client"], method)(
        PREFIX + path, headers=_headers() if headers is None else headers, **kwargs)


def _report(channel, item=None):
    return _send(channel, "put", "/states", {"devices": [_state() if item is None else item]})


def _confirm(channel):
    """Administrative confirmation of the reported device (binding, assignment, reported import source)."""
    return confirm_device(channel["user_id"], channel["station_id"])


def _jobs(channel):
    db.session.rollback()
    return dm.ClinicDeviceJob.query.order_by(dm.ClinicDeviceJob.id).all()


def _audits(event):
    db.session.rollback()
    return AuditEvent.query.filter_by(event=event).all()


@pytest.mark.parametrize("headers", [
    {},
    {routes.FINGERPRINT_HEADER: FINGERPRINT},
    {routes.PROXY_SECRET_HEADER: "x" * 40, routes.FINGERPRINT_HEADER: FINGERPRINT},
    {routes.PROXY_SECRET_HEADER: PROXY, routes.FINGERPRINT_HEADER: "not-a-fingerprint"},
])
def test_missing_or_unknown_credential_is_401(channel, headers):
    response = channel["client"].get(PREFIX + "/jobs", headers=headers)
    assert response.status_code == 401
    assert response.mimetype == "application/problem+json"
    assert response.headers["Cache-Control"] == "no-store"
    assert response.get_json()["code"] == "unauthorized"


def test_import_agent_certificate_is_401(channel):
    db.session.add(ClinicAgent(display_name="Import", allowed_sources="[]",
                               credential_fingerprint=AGENT_FINGERPRINT))
    db.session.commit()
    response = channel["client"].get(PREFIX + "/jobs", headers=_headers(fingerprint=AGENT_FINGERPRINT))
    assert response.status_code == 401


def test_disabled_station_is_401(channel):
    station = db.session.get(dm.ClinicDeviceStation, channel["station_id"])
    station.enabled = False
    db.session.commit()
    assert _send(channel, "get", "/jobs").status_code == 401


def test_browser_session_is_not_a_credential(channel):
    with channel["client"].session_transaction() as sess:
        sess["_user_id"] = str(channel["user_id"])
    assert channel["client"].get(PREFIX + "/jobs").status_code == 401


def test_short_secret_is_refused(tmp_path):
    with pytest.raises(ValueError):
        routes.create_blueprint(b"short", MASTER, firmware_root=tmp_path)


def test_pin_lock_is_rejected_and_stores_nothing(channel):
    item = _state(settings={"pin_lock": {"enabled": True}})
    response = _report(channel, item)
    assert response.status_code == 400
    db.session.rollback()
    assert dm.ClinicDevice.query.count() == 0


def test_a_second_preset_does_not_transfer(channel):
    db.session.add(dm.ClinicDeviceProfile(
        name="Zweite", device_type="DPM8000",
        settings={"power_saving": {"standby_after_minutes": 15}}, updated_by=channel["user_id"]))
    db.session.commit()
    response = _report(channel)
    assert (response.status_code, response.get_json()["accepted"]) == (200, 1)
    db.session.rollback()
    device = dm.ClinicDevice.query.one()
    assert device.profile_id is None
    assert dm.ClinicDeviceJob.query.count() == 0


def test_connect_transfers_the_preset_and_claim_and_result_are_idempotent(channel):
    # A new device gets nothing (H3); the transfer starts once the device is confirmed.
    assert _report(channel).status_code == 200
    assert _jobs(channel) == []
    _confirm(channel)
    reported = _report(channel)
    assert reported.status_code == 200, reported.get_data(as_text=True)
    assert reported.headers["Cache-Control"] == "no-store"
    listed = _send(channel, "get", "/jobs")
    assert listed.status_code == 200
    body = listed.get_json()
    assert len(body["jobs"]) == 1
    job = body["jobs"][0]
    assert set(job) == {
        "job_id", "kind", "station_id", "device_type", "serial", "payload_sha256",
        "expires_at", "signature", "import_transfer_open",
    }
    assert job["kind"] == "apply_settings" and job["import_transfer_open"] is False
    assert "encryption_password" not in listed.get_data(as_text=True)
    key = dm.derive_station_key(MASTER, channel["station_id"], 1)
    assert dm.verify_job_wire(
        key, job, station_id=channel["station_id"], device_type="DPM8000", serial="SYNTH-07", now=dm.utcnow())
    claim_body = {"serial": "SYNTH-07", "observed_state_sha256": _observed(REPORTED)}
    claim_headers = _headers(**{"Idempotency-Key": "00000000-0000-0000-0000-000000000001"})
    first = _send(channel, "post", f"/jobs/{job['job_id']}/claim", claim_body, headers=claim_headers)
    second = _send(channel, "post", f"/jobs/{job['job_id']}/claim", claim_body, headers=claim_headers)
    assert first.status_code == 200, first.get_data(as_text=True)
    assert first.get_json() == second.get_json()
    claimed = first.get_json()
    assert claimed["payload"] == {"desired_revision": 1, "settings": TARGET}
    assert "encryption_password" not in claimed["payload"]
    before = _observed(REPORTED)
    after = _observed(TARGET)
    result_body = {
        "outcome": "applied",
        "results": [{"key": "power_saving", "status": "applied"}],
        "before_state_sha256": before,
        "after_state_sha256": after,
        "after_state": _state(settings=TARGET),
        "firmware_version_after": "1.0.0",
        "detail": "Uebertragen.",
        "lease_id": claimed["lease_id"],
    }
    result_headers = _headers(**{"Idempotency-Key": "00000000-0000-0000-0000-000000000002"})
    assert _send(channel, "post", f"/jobs/{job['job_id']}/result", result_body, headers=result_headers).status_code == 409
    permit = _send(channel, "post", f"/jobs/{job['job_id']}/write-permit", {"lease_id": claimed["lease_id"]})
    assert permit.status_code == 200
    done = _send(channel, "post", f"/jobs/{job['job_id']}/result", result_body, headers=result_headers)
    replay = _send(channel, "post", f"/jobs/{job['job_id']}/result", result_body, headers=result_headers)
    assert done.get_json() == replay.get_json() == {"status": "DONE"}
    db.session.rollback()
    assert dm.ClinicDevice.query.one().profile_id is not None
    created = _audits("admin.device.job_created")
    finished = _audits("device.job.finished")
    changed = _audits("admin.device.changed")
    assert len(created) == 1 and len(finished) == len(changed) == 2
    assert any(entry.details.get("reason") == "job_write_permit_required" for entry in finished)
    assert any(entry.outcome == "success" and entry.details.get("outcome") == "applied" for entry in finished)
    text = json.dumps([row.details for row in (*created, *finished, *changed)])
    assert "encryption_password" not in text and "pin" not in text


def test_expired_lease_rejects_the_old_result_and_the_old_claim_key(channel):
    assert _report(channel).status_code == 200
    _confirm(channel)
    assert _report(channel).status_code == 200
    job_id = _send(channel, "get", "/jobs").get_json()["jobs"][0]["job_id"]
    claim_headers = _headers(**{"Idempotency-Key": "claim-key-old"})
    claim_body = {"serial": "SYNTH-07", "observed_state_sha256": _observed(REPORTED)}
    claimed = _send(channel, "post", f"/jobs/{job_id}/claim", claim_body, headers=claim_headers)
    assert claimed.status_code == 200
    db.session.rollback()
    job = db.session.get(dm.ClinicDeviceJob, job_id)
    job.lease_until = dm.utcnow() - timedelta(seconds=5)
    db.session.commit()
    late = _send(channel, "post", f"/jobs/{job_id}/result", {
        "outcome": "applied",
        "results": [{"key": "power_saving", "status": "applied"}],
        "before_state_sha256": _observed(REPORTED),
        "after_state_sha256": _observed(TARGET),
        "after_state": _state(settings=TARGET),
        "firmware_version_after": "1.0.0",
        "detail": "Zu spaet.",
        "lease_id": claimed.get_json()["lease_id"],
    }, headers=_headers(**{"Idempotency-Key": "result-key-late"}))
    assert late.status_code == 409
    db.session.rollback()
    denied = _audits("device.job.finished")
    assert len(denied) == 1 and denied[0].outcome == "denied"
    old = _send(channel, "post", f"/jobs/{job_id}/claim", claim_body, headers=claim_headers)
    assert old.status_code == 409
    # H2: the write may have begun, so the job is not released again. Its outcome is UNKNOWN
    # and a read_state job asks for the actual state first.
    fresh = _send(channel, "post", f"/jobs/{job_id}/claim", claim_body,
                  headers=_headers(**{"Idempotency-Key": "claim-key-new"}))
    assert fresh.status_code == 409, fresh.get_data(as_text=True)
    db.session.rollback()
    assert db.session.get(dm.ClinicDeviceJob, job_id).status == "UNKNOWN"
    listed = _send(channel, "get", "/jobs").get_json()["jobs"]
    assert [item["kind"] for item in listed] == ["read_state"]


def test_only_switching_recording_encryption_off_is_claimable(channel):
    off = {"recording_encryption": {"enabled": False}}
    on = {"recording_encryption": {"enabled": True}}
    assert _report(channel, _state(settings=on, capabilities={"recording_encryption": True})).status_code == 200
    _confirm(channel)
    device = dm.ClinicDevice.query.one()
    with pytest.raises(dm.DeviceManagementError, match="recording_encryption"):
        dm.enqueue_job(device.id, "apply_settings", desired_revision=1, expected_settings=on)
    job = dm.enqueue_job(device.id, "apply_settings", desired_revision=1, expected_settings=off)
    db.session.commit()
    listed = _send(channel, "get", "/jobs")
    assert listed.status_code == 200 and "encryption_password" not in listed.get_data(as_text=True)
    claimed = _send(channel, "post", f"/jobs/{job.id}/claim", {
        "serial": "SYNTH-07", "observed_state_sha256": _observed(on),
    }, headers=_headers(**{"Idempotency-Key": "claim-off-01"}))
    assert claimed.status_code == 200, claimed.get_data(as_text=True)
    assert claimed.get_json()["payload"]["settings"] == off
    assert "secret" not in claimed.get_json() and "encryption_password" not in claimed.get_data(as_text=True)


def test_firmware_download_requires_the_claimed_job(channel):
    assert _report(channel, _state(settings={}, capabilities={})).status_code == 200
    _confirm(channel)
    device = dm.ClinicDevice.query.one()
    station = db.session.get(dm.ClinicDeviceStation, channel["station_id"])
    station.firmware_allowed = True
    data = b"synthetic-firmware"
    digest = hashlib.sha256(data).hexdigest()
    folder = channel["root"] / "device-firmware"
    folder.mkdir()
    (folder / digest).write_bytes(data)
    package = dm.ClinicFirmwarePackage(
        device_type="DPM8000", version="2.0.0", sha256=digest, size=len(data), storage_ref=digest,
        origin="synthetic", status="approved", uploaded_by=channel["user_id"], lab_evidence_ref="lab:synthetic")
    db.session.add(package)
    db.session.flush()
    document = routes.firmware_document(package, None)
    job = dm.enqueue_job(
        device.id, "update_firmware", firmware_package_id=package.id,
        payload_sha256=routes.canonical_sha256(document))
    db.session.commit()
    blocked = channel["client"].get(
        f"{PREFIX}/firmware/{package.id}", headers=_headers(Range="bytes=0-"))
    assert blocked.status_code == 403
    claimed = _send(channel, "post", f"/jobs/{job.id}/claim", {
        "serial": "SYNTH-07", "observed_state_sha256": _observed({}),
    }, headers=_headers(**{"Idempotency-Key": "claim-firmware-1"}))
    assert claimed.status_code == 200, claimed.get_data(as_text=True)
    assert claimed.get_json()["payload"] == document
    downloaded = channel["client"].get(
        f"{PREFIX}/firmware/{package.id}", headers=_headers(Range="bytes=0-"))
    assert downloaded.status_code == 200
    assert downloaded.data == data
    assert downloaded.headers["X-Content-SHA256"] == digest
    assert downloaded.headers["Cache-Control"] == "no-store"


def test_station_credential_cannot_open_dictation_account_or_import_routes():
    from src.app import app as real
    client = real.test_client()
    headers = _headers()
    detail = client.get(f"/api/clinic/v1/dictations/{uuid.uuid4()}/detail", headers=headers)
    account = client.get("/account", headers=headers)
    posted = client.post("/account", data={"user_name": "Nicht gesetzt"}, headers=headers)
    intents = client.get("/api/clinic/v1/agent/intents", headers=headers)
    assert detail.status_code != 200
    assert account.status_code != 200
    assert posted.status_code != 200
    assert intents.status_code == 401
    # CSRF runs before the view. An exempt machine route reaches station auth and answers 401.
    states = client.put(PREFIX + "/states", data="{}", content_type="application/json", headers=headers)
    assert states.status_code == 401
    assert states.get_json()["code"] == "unauthorized"
