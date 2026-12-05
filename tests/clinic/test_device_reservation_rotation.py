"""N1 and M3 follow-ups of REVIEW-2 DM-02: import reservation time limit, audited release, rotation.

Synthetic data only; nothing here is evidence for a real workstation, certificate, ingress or device.
"""

from datetime import timedelta

import pytest
from flask_login import LoginManager
from flask_wtf.csrf import generate_csrf
from sqlalchemy.exc import IntegrityError

from src.app import app, db
from src.clinic import device_management as dm
from src.clinic import routes_device_admin as admin_routes
from src.clinic import routes_device_service as routes
from src.clinic.agent_channel import ChannelPolicy, ClinicAgentIntent, authenticate_agent
from src.clinic.agent_channel_ingest import begin_ingest
from src.clinic.identity import ClinicAccountPolicy
from src.models import User
from src.services import audit
from tests.clinic import device_channel_support as support
from tests.clinic.device_channel_support import (
    FINGERPRINT, MASTER, OTHER_FINGERPRINT, add_recording, audits, auto_job, claim, listed, report, result, rows,
    send,
)

channel = support.channel
NEW_FINGERPRINT = "c" * 64


@pytest.fixture
def admin(channel):
    """The browser administration of the same database, signed in as the synthetic user."""
    from flask import Flask

    web = Flask(__name__)
    web.config.update(
        TESTING=True, SECRET_KEY="synthetic-device-admin",
        SQLALCHEMY_DATABASE_URI=app.config["SQLALCHEMY_DATABASE_URI"],
        SQLALCHEMY_ENGINE_OPTIONS=app.config.get("SQLALCHEMY_ENGINE_OPTIONS", {}))
    db.init_app(web)
    login = LoginManager(web)
    login.user_loader(lambda value: db.session.get(User, int(value.split(":")[0])))
    web.add_url_rule("/csrf", "csrf", lambda: {"token": generate_csrf()})
    web.register_blueprint(admin_routes.create_blueprint(MASTER))
    user = db.session.get(User, channel["user_id"])
    user.is_admin = True
    db.session.add(ClinicAccountPolicy(user_id=user.id, status="active"))
    db.session.commit()
    client = web.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = user.get_id()
    headers = {"X-CSRFToken": client.get("/csrf").json["token"]}

    def post(path, body=None, *, csrf=True):
        db.session.rollback()
        return client.post(admin_routes.PREFIX + path, json=body, headers=headers if csrf else {})

    return post


def _permitted_write(channel):
    job_id = auto_job(channel)
    lease_id = claim(channel, job_id, "claim-hold-1").get_json()["lease_id"]
    assert send(channel, "post", f"/jobs/{job_id}/write-permit", {"lease_id": lease_id}).status_code == 200
    return job_id, lease_id


def _job(job_id):
    db.session.rollback()
    return db.session.get(dm.ClinicDeviceJob, job_id)


def _age(job_id, by):
    """Move lease and reservation of a job into the past."""
    job = _job(job_id)
    for field in ("claimed_at", "lease_until", "import_guard_until"):
        setattr(job, field, dm.aware(getattr(job, field)) - by)
    db.session.commit()


def _importer(channel):
    agent = support.import_agent()
    principal = authenticate_agent(agent.credential_fingerprint)
    digest = add_recording(channel["user_id"], "held.dss", stored=False)
    intent = ClinicAgentIntent(agent_id=agent.id, source_id="src-held.dss", snapshot_version="v1",
                               created_by_user_id=channel["user_id"], expires_at=dm.utcnow() + timedelta(minutes=10))
    db.session.add(intent)
    db.session.commit()
    intent_id = intent.id

    def start():
        db.session.rollback()
        return begin_ingest(principal, ChannelPolicy(master_secret=MASTER), intent_id=intent_id, declared_size=1,
                            declared_sha256=digest, idempotency_key="held-import")

    return start


def _fields():
    return [row.details["fields"][0] for row in audits("admin.device.changed")]


@pytest.mark.parametrize("raw, minutes", [
    (None, 60), ("", 60), ("15", 15), ("1440", 1440), ("14", 60), ("0", 60), ("-5", 60), ("1441", 60), ("soon", 60),
])
def test_n1_the_time_limit_is_configurable_and_unusable_values_keep_the_default(monkeypatch, raw, minutes):
    if raw is None:
        monkeypatch.delenv(dm.IMPORT_HOLD_ENV, raising=False)
    else:
        monkeypatch.setenv(dm.IMPORT_HOLD_ENV, raw)
    assert dm.import_hold() == timedelta(minutes=minutes)


def test_n1_the_reservation_holds_until_its_limit_even_without_any_further_report(channel, monkeypatch):
    monkeypatch.delenv(dm.IMPORT_HOLD_ENV, raising=False)
    job_id, _ = _permitted_write(channel)
    job = _job(job_id)
    assert dm.aware(job.import_guard_until) - dm.aware(job.lease_until) == timedelta(minutes=60)
    start = _importer(channel)
    # The lease is over, the limit is not: the source stays held.
    _age(job_id, timedelta(minutes=30))
    with pytest.raises(IntegrityError, match="device write holds the import source"):
        start()
    # Past the limit the database lets the import start although no station or administrator called in.
    _age(job_id, timedelta(minutes=40))
    start()
    assert _job(job_id).status == "CLAIMED"


def test_n1_the_next_report_without_the_device_clears_and_audits_an_expired_reservation(channel):
    job_id, lease_id = _permitted_write(channel)
    _age(job_id, timedelta(minutes=90))
    assert send(channel, "put", "/states", {"devices": []}).status_code == 200
    job = _job(job_id)
    assert (job.status, job.import_guard_root_id, job.import_guard_until) == ("UNKNOWN", None, None)
    assert {"job_import_expired", "job_unknown"} <= set(_fields())
    # No write right comes back: the late result is refused and only a read of the device is offered.
    assert result(channel, job_id, "result-too-late", lease_id=lease_id)[0].status_code in (403, 409)
    assert [row.kind for row in rows(dm.ClinicDeviceJob, status="OPEN")] == ["read_state"]
    with pytest.raises(dm.DeviceManagementError, match="reconciliation"):
        dm.enqueue_job(job.device_id, "apply_settings", desired_revision=9, expected_settings=support.TARGET)


def test_n1_an_expired_reservation_is_not_cleared_without_its_audit_row(channel, monkeypatch):
    job_id, _ = _permitted_write(channel)
    _age(job_id, timedelta(minutes=90))
    monkeypatch.setattr(audit, "record_in_tx", lambda *args, **kwargs: None)
    assert send(channel, "put", "/states", {"devices": []}).status_code == 503
    job = _job(job_id)
    assert job.status == "CLAIMED" and job.import_guard_root_id == support.IMPORT_ROOT


def test_n1_a_row_reserved_before_the_limit_existed_gets_one_from_its_lease(channel):
    job_id, _ = _permitted_write(channel)
    job = _job(job_id)
    job.import_guard_until = None
    db.session.commit()
    assert send(channel, "put", "/states", {"devices": []}).status_code == 200
    job = _job(job_id)
    assert job.import_guard_root_id and dm.aware(job.import_guard_until) > dm.utcnow()


def test_n1_administration_releases_only_a_reservation_whose_lease_is_over(channel, admin):
    job_id, _ = _permitted_write(channel)
    path = f"/{_job(job_id).device_id}/jobs/{job_id}/release-import"
    start = _importer(channel)
    assert admin(path, csrf=False).status_code == 403
    live = admin(path)
    assert (live.status_code, live.json["code"]) == (409, "write_in_progress")
    assert admin(f"/{job_id}/jobs/{job_id}/release-import").status_code == 404
    assert admin(path, {"force": True}).status_code == 400
    assert _job(job_id).import_guard_root_id == support.IMPORT_ROOT
    _age(job_id, timedelta(minutes=5))
    released = admin(path)
    assert released.status_code == 200
    assert (released.json["status"], released.json["import_reserved"]) == ("UNKNOWN", False)
    assert "job_import_released" in _fields() and "job_import_expired" not in _fields()
    start()
    again = admin(path)
    assert (again.status_code, again.json["code"]) == (409, "no_import_reservation")


def test_n1_release_needs_administration_and_an_audit_row(channel, admin, monkeypatch):
    job_id, _ = _permitted_write(channel)
    _age(job_id, timedelta(minutes=5))
    path = f"/{_job(job_id).device_id}/jobs/{job_id}/release-import"
    monkeypatch.setattr(audit, "record_in_tx", lambda *args, **kwargs: None)
    assert admin(path).status_code == 503
    assert _job(job_id).import_guard_root_id == support.IMPORT_ROOT
    monkeypatch.undo()
    db.session.get(User, channel["user_id"]).is_admin = False
    db.session.commit()
    assert admin(path).status_code == 403
    assert _job(job_id).import_guard_root_id == support.IMPORT_ROOT


# --- M3: certificate replacement and key rotation through the administration routes ------------

def _verifies(channel, head, version):
    return dm.verify_job_wire(
        dm.derive_station_key(MASTER, channel["station_id"], version), head,
        station_id=channel["station_id"], device_type="DPM8000", serial="SYNTH-07", now=dm.utcnow())


def test_m3_certificate_replacement_ends_the_old_credential_and_key_at_once(channel, admin):
    job_id, lease_id = _permitted_write(channel)
    replaced = admin(f"/stations/{channel['station_id']}/replace-certificate",
                     {"credential_fingerprint": NEW_FINGERPRINT.upper()})
    assert replaced.status_code == 200 and replaced.json["key_version"] == 2
    assert replaced.json["signing_key_hex"] == dm.derive_station_key(MASTER, channel["station_id"], 2).hex()
    assert NEW_FINGERPRINT not in replaced.get_data(as_text=True).lower()
    assert {"station_certificate", "station_signing_key", "job_unknown"} <= set(_fields())
    # Old: certificate refused, lease dead even with the new certificate.
    assert send(channel, "get", "/jobs").status_code == 401
    assert send(channel, "post", f"/jobs/{job_id}/write-permit", {"lease_id": lease_id},
                fingerprint=NEW_FINGERPRINT).status_code == 409
    assert result(channel, job_id, "result-old-lease", lease_id=lease_id,
                  fingerprint=NEW_FINGERPRINT)[0].status_code == 409
    # New: same station and binding, jobs signed with the new key only.
    head = listed(channel, fingerprint=NEW_FINGERPRINT)[0]
    assert head["kind"] == "read_state" and _verifies(channel, head, 2) and not _verifies(channel, head, 1)
    # The write was begun, so its import reservation stays until read-back, release or time limit.
    assert _job(job_id).import_guard_root_id == support.IMPORT_ROOT


def test_m3_a_job_that_expired_before_the_rotation_is_not_reopened(channel, admin):
    assert report(channel).status_code == 200
    device_id = support.confirm_device(channel["user_id"], channel["station_id"])
    job = dm.enqueue_job(device_id, "read_state")
    db.session.commit()
    job_id = job.id
    assert claim(channel, job_id, "claim-expired-1").status_code == 200
    job = _job(job_id)
    past = dm.utcnow() - timedelta(minutes=1)
    job.lease_until = job.expires_at = past
    db.session.commit()
    assert admin(f"/stations/{channel['station_id']}/rotate-key").status_code == 200
    assert _job(job_id).status == "EXPIRED"
    assert "job_expired" in _fields() and "job_reopened" not in _fields()
    assert listed(channel) == [] or all(item["job_id"] != job_id for item in listed(channel))


@pytest.mark.parametrize("body, status, code", [
    ({"credential_fingerprint": FINGERPRINT}, 409, "credential_unchanged"),
    ({"credential_fingerprint": OTHER_FINGERPRINT}, 409, "credential_already_registered"),
    ({"credential_fingerprint": "short"}, 400, "invalid"),
    ({}, 400, "invalid"),
    ({"credential_fingerprint": NEW_FINGERPRINT, "enabled": True}, 400, "invalid"),
])
def test_m3_a_refused_replacement_changes_nothing(channel, admin, body, status, code):
    response = admin(f"/stations/{channel['station_id']}/replace-certificate", body)
    assert (response.status_code, response.json["code"]) == (status, code)
    station = rows(dm.ClinicDeviceStation, id=channel["station_id"])[0]
    assert (station.credential_fingerprint, station.key_version) == (FINGERPRINT, 1)
    assert send(channel, "get", "/jobs").status_code == 200


def test_m3_replacement_needs_csrf_and_an_audit_row(channel, admin, monkeypatch):
    path = f"/stations/{channel['station_id']}/replace-certificate"
    body = {"credential_fingerprint": NEW_FINGERPRINT}
    assert admin(path, body, csrf=False).status_code == 403
    monkeypatch.setattr(audit, "record_in_tx", lambda *args, **kwargs: None)
    assert admin(path, body).status_code == 503
    station = rows(dm.ClinicDeviceStation, id=channel["station_id"])[0]
    assert (station.credential_fingerprint, station.key_version) == (FINGERPRINT, 1)
