"""Synthetic set-up for the device-service channel tests.

Synthetic station, device, import root and files only. Nothing here is evidence for a
real workstation, certificate, import agent or dictation device.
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
from src.clinic.agent_channel import (
    ClinicAgent, ClinicAgentDeviceReport, ClinicAgentIngest, ClinicAgentIntent, ClinicAgentInventory,
)
from src.models import AuditEvent, User

IMPORT_ROOT = "synthetic-root"
PROXY = "p" * 40
MASTER = b"m" * 32
FINGERPRINT = "1" * 64
OTHER_FINGERPRINT = "2" * 64
PNP = "a" * 64
REPORTED = {"power_saving": {"standby_after_minutes": 5}}
TARGET = {"power_saving": {"standby_after_minutes": 10}}
PREFIX = routes.PREFIX


def import_agent():
    agent = ClinicAgent.query.filter_by(display_name="Synthetic import").one_or_none()
    if agent is None:
        agent = ClinicAgent(display_name="Synthetic import", allowed_sources=json.dumps([IMPORT_ROOT]),
                            credential_fingerprint=hashlib.sha256(uuid.uuid4().bytes).hexdigest())
        db.session.add(agent)
        db.session.flush()
    return agent


def report_import_root(*, at=None):
    """The import agent reported the linked root (no open transfer by itself)."""
    agent = import_agent()
    row = db.session.get(ClinicAgentDeviceReport, (agent.id, IMPORT_ROOT))
    if row is None:
        row = ClinicAgentDeviceReport(agent_id=agent.id, root_id=IMPORT_ROOT, devices=[], reported_at=dm.utcnow())
        db.session.add(row)
    row.reported_at = at or dm.utcnow()
    db.session.flush()
    return agent


def add_recording(user_id, name, *, stored, at=None):
    """A file the import agent sees on the linked root. ``stored`` adds its STORED ingest."""
    agent = import_agent()
    now = at or dm.utcnow()
    digest = hashlib.sha256(name.encode()).hexdigest()
    source = f"src-{name}"
    db.session.add(ClinicAgentInventory(
        agent_id=agent.id, source_id=source, root_id=IMPORT_ROOT, relative_path=f"DPM/{name}", size=1,
        mtime_utc=now, sha256=digest, snapshot_version="v1", reported_at=now))
    if stored:
        mark_stored(user_id, name)
    db.session.flush()
    return digest


def mark_stored(user_id, name):
    agent = import_agent()
    source = f"src-{name}"
    intent = ClinicAgentIntent(agent_id=agent.id, source_id=source, snapshot_version="v1", created_by_user_id=user_id,
                               expires_at=dm.utcnow() + timedelta(hours=1), status="STORED")
    db.session.add(intent)
    db.session.flush()
    db.session.add(ClinicAgentIngest(
        agent_id=agent.id, intent_id=intent.id, idempotency_key=f"ingest-{name}", source_id=source,
        snapshot_version="v1", declared_sha256=hashlib.sha256(name.encode()).hexdigest(), declared_size=1,
        state="STORED", expires_at=dm.utcnow() + timedelta(hours=1)))
    db.session.flush()


def confirm_device(user_id, station_id, *, device_id=None, bind=True, assign=True, link_import=True):
    """Administrative confirmation: bind the station, assign the device, link and report the import source."""
    db.session.rollback()
    device = db.session.get(dm.ClinicDevice, device_id) if device_id else dm.ClinicDevice.query.one()
    if bind:
        dm.bind_station(device.id, station_id, user_id)
    if assign:
        dm.replace_assignments(device.id, [user_id], "personal", user_id)
    if link_import:
        device.import_root_id = IMPORT_ROOT
        report_import_root()
    db.session.commit()
    return device.id


# --- Channel with two synthetic stations and HTTP helpers ------------------------------------------

@pytest.fixture
def channel(tmp_path):
    with app.app_context():
        dm.create_tables()
        user = User(username="dm02s-" + uuid.uuid4().hex[:8], email=uuid.uuid4().hex[:8] + "@example.invalid",
                    password="synthetic")
        station = dm.ClinicDeviceStation(display_name="Suedhang", credential_fingerprint=FINGERPRINT)
        other = dm.ClinicDeviceStation(display_name="Bern", credential_fingerprint=OTHER_FINGERPRINT)
        db.session.add_all([user, station, other])
        db.session.flush()
        db.session.add(dm.ClinicDeviceProfile(name="Vorgabe", device_type="DPM8000", settings=TARGET,
                                              updated_by=user.id))
        db.session.commit()
        yield {"client": blueprint_client(tmp_path), "user_id": user.id, "station_id": station.id,
               "other_id": other.id, "root": tmp_path}
        db.session.rollback()


def blueprint_client(firmware_root):
    flask = Flask(__name__)
    flask.config.update(
        TESTING=True, SECRET_KEY="synthetic-device-test",
        SQLALCHEMY_DATABASE_URI=app.config["SQLALCHEMY_DATABASE_URI"],
        SQLALCHEMY_ENGINE_OPTIONS=app.config.get("SQLALCHEMY_ENGINE_OPTIONS", {}))
    db.init_app(flask)
    flask.register_blueprint(routes.create_blueprint(PROXY, MASTER, firmware_root=firmware_root))
    return flask.test_client()


def state_item(settings=None, capabilities=None, firmware="1.0.0"):
    return {
        "adapter": "simulator",
        "capabilities": {"power_saving": True} if capabilities is None else capabilities,
        "device_type": "DPM8000",
        "firmware_version": firmware,
        "pnp_instance_id_sha256": PNP,
        "serial": "SYNTH-07",
        "settings": REPORTED if settings is None else settings,
    }


def observed(settings, firmware="1.0.0"):
    return routes.observed_state_sha256("DPM8000", "SYNTH-07", firmware, "simulator", settings)


def headers(fingerprint=FINGERPRINT, **extra):
    return {routes.PROXY_SECRET_HEADER: PROXY, routes.FINGERPRINT_HEADER: fingerprint, **extra}


def send(channel, method, path, body=None, *, fingerprint=FINGERPRINT, key=None):
    extra = {"Idempotency-Key": key} if key else {}
    kwargs = {"content_type": "application/json"}
    if body is not None:
        kwargs["data"] = json.dumps(body)
    return getattr(channel["client"], method)(PREFIX + path, headers=headers(fingerprint, **extra), **kwargs)


def report(channel, item=None, *, fingerprint=FINGERPRINT):
    return send(channel, "put", "/states", {"devices": [item or state_item()]}, fingerprint=fingerprint)


def listed(channel, *, fingerprint=FINGERPRINT):
    response = send(channel, "get", "/jobs", fingerprint=fingerprint)
    assert response.status_code == 200, response.get_data(as_text=True)
    return response.get_json()["jobs"]


def claim(channel, job_id, key, settings=None, *, fingerprint=FINGERPRINT, firmware="1.0.0"):
    body = {"serial": "SYNTH-07", "observed_state_sha256": observed(REPORTED if settings is None else settings, firmware)}
    return send(channel, "post", f"/jobs/{job_id}/claim", body, fingerprint=fingerprint, key=key)


def result(channel, job_id, key, *, lease_id, outcome="applied", before=None, after=None, results=None,
           fingerprint=FINGERPRINT):
    """Post a result with the read-back ``after`` (None for refused and unknown). Returns (response, body)."""
    before = REPORTED if before is None else before
    after_state = None if outcome in ("refused", "unknown") else state_item(settings=TARGET if after is None else after)
    body = {
        "outcome": outcome,
        "results": [{"key": "power_saving", "status": "applied"}] if results is None else results,
        "before_state_sha256": observed(before),
        "after_state_sha256": "" if after_state is None else observed(after_state["settings"]),
        "after_state": after_state,
        "firmware_version_after": "" if after_state is None else "1.0.0",
        "detail": "Synthetisch.",
        "lease_id": lease_id,
    }
    return send(channel, "post", f"/jobs/{job_id}/result", body, fingerprint=fingerprint, key=key), body


def rows(model, **filters):
    db.session.rollback()
    return model.query.filter_by(**filters).all()


def audits(event):
    return rows(AuditEvent, event=event)


def the_device():
    db.session.rollback()
    return dm.ClinicDevice.query.one()


def firmware_job(channel, device_id, data=b"synthetic-firmware"):
    """An approved synthetic package in the firmware folder and its update_firmware job (station allowed)."""
    db.session.get(dm.ClinicDeviceStation, channel["station_id"]).firmware_allowed = True
    digest = hashlib.sha256(data).hexdigest()
    folder = channel["root"] / "device-firmware"
    folder.mkdir(exist_ok=True)
    (folder / digest).write_bytes(data)
    package = dm.ClinicFirmwarePackage(
        device_type="DPM8000", version="2.0.0", sha256=digest, size=len(data), storage_ref=digest,
        origin="synthetic", status="approved", uploaded_by=channel["user_id"], lab_evidence_ref="lab:synthetic")
    db.session.add(package)
    db.session.flush()
    job = dm.enqueue_job(device_id, "update_firmware", firmware_package_id=package.id, created_by=channel["user_id"])
    db.session.commit()
    return job, package


def auto_job(channel):
    """Report, confirm, report again: the automatic apply job of preset revision 1 (OQ-8)."""
    assert report(channel).status_code == 200
    confirm_device(channel["user_id"], channel["station_id"])
    assert report(channel).status_code == 200
    jobs = listed(channel)
    assert [item["kind"] for item in jobs] == ["apply_settings"]
    return jobs[0]["job_id"]
