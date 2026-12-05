"""Negative tests for the medium and low findings of REVIEW-DM-02 (M1, M3-M7, L1).

M2 is a client finding and is tested in the .NET device-service tests. Synthetic data only;
nothing here is evidence for a real workstation, certificate, ingress or device.
"""

import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import OperationalError

from src.app import app, db
from src.clinic import device_management as dm
from src.clinic import routes_device_service as routes
from src.services import audit
from tests.clinic import device_channel_support as support
from tests.clinic.device_channel_support import (
    FINGERPRINT, MASTER, OTHER_FINGERPRINT, PREFIX, PROXY, REPORTED, TARGET, add_recording, audits, auto_job,
    blueprint_client, claim, confirm_device, firmware_job, listed, mark_stored, report, result, rows, send,
    state_item, the_device,
)

channel = support.channel
ROOT = Path(__file__).resolve().parents[2]
VECTORS = ROOT / "apps/windows-import/device/src/Ploudrli.DeviceService/contracts/device-canonical-vectors.json"
OPENAPI = ROOT / "clinic-evidence/contracts/device-channel.openapi.json"


# --- M1: no password or durable verifier in an apply job ---------------------------------------

def test_m1_a_password_or_its_digest_never_enters_a_job(channel):
    assert report(channel).status_code == 200
    device_id = confirm_device(channel["user_id"], channel["station_id"])
    password = "Synthetisch-1234"
    legacy_digest = routes.canonical_sha256(
        {"desired_revision": 1, "settings": TARGET, "encryption_password": password})
    with pytest.raises(dm.DeviceManagementError, match="secret-free"):
        dm.enqueue_job(device_id, "apply_settings", desired_revision=1, expected_settings=TARGET,
                       payload_sha256=legacy_digest)
    assert rows(dm.ClinicDeviceJob) == []
    job = dm.enqueue_job(device_id, "apply_settings", desired_revision=1, expected_settings=TARGET)
    db.session.commit()
    assert job.payload_sha256 == routes.canonical_sha256({"desired_revision": 1, "settings": TARGET})
    for response in [send(channel, "get", "/jobs"), claim(channel, job.id, "claim-m1-1")]:
        assert response.status_code == 200
        assert password not in response.get_data(as_text=True) and legacy_digest not in response.get_data(as_text=True)
        assert "secret" not in response.get_json()
    stored = json.dumps({column.name: str(getattr(job, column.name)) for column in job.__table__.columns})
    assert password not in stored and legacy_digest not in stored


# --- M3: key rotation and certificate replacement ----------------------------------------------

def test_m3_rotation_ends_the_old_lease_and_a_new_certificate_needs_its_own_binding(channel):
    job_id = auto_job(channel)
    claimed = claim(channel, job_id, "claim-rot-1").get_json()
    db.session.rollback()
    db.session.get(dm.ClinicDeviceStation, channel["station_id"]).key_version += 1
    db.session.commit()
    assert claim(channel, job_id, "claim-rot-1").status_code == 409
    assert result(channel, job_id, "result-rot-1", lease_id=claimed["lease_id"])[0].status_code == 409
    db.session.rollback()
    lost = dm.release_station_claims(channel["station_id"], dm.utcnow())
    db.session.commit()
    assert [job.status for job, _ in lost] == ["UNKNOWN"]
    head = listed(channel)[0]
    wire = dict(station_id=channel["station_id"], device_type="DPM8000", serial="SYNTH-07", now=dm.utcnow())
    assert dm.verify_job_wire(dm.derive_station_key(MASTER, channel["station_id"], 2), head, **wire)
    assert not dm.verify_job_wire(dm.derive_station_key(MASTER, channel["station_id"], 1), head, **wire)
    # Certificate replacement: the old station is disabled, the new one only works once bound.
    db.session.get(dm.ClinicDeviceStation, channel["station_id"]).enabled = False
    db.session.commit()
    assert send(channel, "get", "/jobs").status_code == 401
    assert report(channel, fingerprint=OTHER_FINGERPRINT).status_code == 200
    assert listed(channel, fingerprint=OTHER_FINGERPRINT) == []
    dm.bind_station(the_device().id, channel["other_id"], channel["user_id"])
    db.session.commit()
    assert [item["kind"] for item in listed(channel, fingerprint=OTHER_FINGERPRINT)] == ["read_state"]


def test_m3_same_station_replacement_rejects_old_certificate_and_old_permit(channel):
    job_id = auto_job(channel)
    previous = claim(channel, job_id, "claim-before-rotation").get_json()["lease_id"]
    assert send(channel, "post", f"/jobs/{job_id}/write-permit", {"lease_id": previous}).status_code == 200
    db.session.rollback()
    station = db.session.get(dm.ClinicDeviceStation, channel["station_id"])
    station.credential_fingerprint = replacement = "c" * 64
    station.key_version += 1
    dm.release_station_claims(station.id, dm.utcnow())
    db.session.commit()
    assert send(channel, "get", "/jobs").status_code == 401
    assert send(channel, "post", f"/jobs/{job_id}/write-permit", {"lease_id": previous},
                fingerprint=replacement).status_code == 409
    assert [item["kind"] for item in listed(channel, fingerprint=replacement)] == ["read_state"]


# --- M4: idempotency binds the request ---------------------------------------------------------

def test_m4_a_reused_key_must_repeat_the_same_request(channel):
    job_id = auto_job(channel)
    first = claim(channel, job_id, "claim-idem-1")
    other = send(channel, "post", f"/jobs/{job_id}/claim",
                 {"serial": "SYNTH-07", "observed_state_sha256": "f" * 64}, key="claim-idem-1")
    assert other.status_code == 409
    # The import opens after the claim: a true replay still returns the original answer.
    add_recording(channel["user_id"], "after-claim.dss", stored=False)
    db.session.commit()
    again = claim(channel, job_id, "claim-idem-1")
    assert again.status_code == 200 and again.get_json() == first.get_json()
    mark_stored(channel["user_id"], "after-claim.dss")
    db.session.commit()
    assert send(channel, "post", f"/jobs/{job_id}/write-permit", {"lease_id": first.get_json()["lease_id"]}).status_code == 200
    done, body = result(channel, job_id, "result-idem-1", lease_id=first.get_json()["lease_id"])
    assert done.status_code == 200
    replay = send(channel, "post", f"/jobs/{job_id}/result", body, key="result-idem-1")
    assert replay.get_json() == done.get_json() == {"status": "DONE"}
    assert send(channel, "post", f"/jobs/{job_id}/result", dict(body, detail="Anders."),
                key="result-idem-1").status_code == 409


def test_m4_a_legacy_encryption_on_job_cannot_be_replayed(channel):
    job_id = auto_job(channel)
    assert claim(channel, job_id, "claim-legacy-1").status_code == 200
    particular = db.session.get(dm.ClinicDeviceJob, job_id)
    particular.expected_settings = {"recording_encryption": {"enabled": True}}
    db.session.commit()
    replay = claim(channel, job_id, "claim-legacy-1")
    assert replay.status_code == 400
    assert "secret" not in replay.get_json() and "payload" not in replay.get_json()


# --- M5: budgets and limits --------------------------------------------------------------------

def test_m5_proxy_secret_first_merged_reports_and_station_budget(channel, monkeypatch):
    calls = []
    real = routes._fingerprint
    monkeypatch.setattr(routes, "_fingerprint", lambda value: calls.append(value) or real(value))
    wrong = channel["client"].get(PREFIX + "/jobs", headers={routes.PROXY_SECRET_HEADER: "x" * 40,
                                                            routes.FINGERPRINT_HEADER: FINGERPRINT})
    assert wrong.status_code == 401 and calls == []
    for _ in range(3):
        assert report(channel).status_code == 200
    states = rows(dm.ClinicDeviceState)
    assert len(states) == 1 and dm.aware(states[0].confirmed_at) > dm.aware(states[0].reported_at)
    assert report(channel, state_item(settings=TARGET)).status_code == 200
    assert len(rows(dm.ClinicDeviceState)) == 2
    monkeypatch.setattr(routes, "STATION_BUDGET_PER_MINUTE", 0)
    limited = blueprint_client(channel["root"]).get(
        PREFIX + "/jobs", headers={routes.PROXY_SECRET_HEADER: PROXY, routes.FINGERPRINT_HEADER: FINGERPRINT})
    assert limited.status_code == 429 and int(limited.headers["Retry-After"]) >= 1
    assert limited.mimetype == "application/problem+json" and limited.headers["Cache-Control"] == "no-store"


def test_m5_listing_firmware_and_ip_limits_are_capped(channel, monkeypatch):
    assert report(channel).status_code == 200
    device_id = confirm_device(channel["user_id"], channel["station_id"])
    dm.enqueue_job(device_id, "read_state")
    dm.enqueue_job(device_id, "apply_settings", desired_revision=1, expected_settings=TARGET)
    db.session.commit()
    assert len(listed(channel)) == 2
    monkeypatch.setattr(routes, "MAX_LISTED_JOBS", 1)
    assert len(listed(channel)) == 1
    from src.app import limiter
    assert "clinic_device_service" in limiter._blueprint_exemptions
    job, package = firmware_job(channel, device_id)
    assert claim(channel, job.id, "claim-busy-1").status_code == 200
    monkeypatch.setattr(routes, "FIRMWARE_PARALLEL", 0)
    busy = blueprint_client(channel["root"]).get(
        f"{PREFIX}/firmware/{package.id}", headers={routes.PROXY_SECRET_HEADER: PROXY,
                                                     routes.FINGERPRINT_HEADER: FINGERPRINT, "Range": "bytes=0-"})
    assert busy.status_code == 503 and busy.get_json()["code"] == "busy"


def test_m5_firmware_ranges_reuse_verification_and_reject_changed_bytes(channel):
    assert report(channel).status_code == 200
    device_id = confirm_device(channel["user_id"], channel["station_id"])
    data = b"firmware-bits"
    job, package = firmware_job(channel, device_id, data)
    assert claim(channel, job.id, "claim-fw-range").status_code == 200
    path = f"/firmware/{package.id}"
    routes._verified_firmware.cache_clear()
    for _ in range(2):
        part = channel["client"].get(PREFIX + path, headers=support.headers(Range="bytes=1-3"))
        assert part.status_code == 206 and part.data == data[1:4]
    assert routes._verified_firmware.cache_info().hits == 1
    (channel["root"] / "device-firmware" / package.sha256).write_bytes(b"x" * len(data))
    assert send(channel, "get", path).status_code == 409


# --- M6: audit trigger, replacement, refusals and an effective audit ----------------------------

def test_m6_replacement_refusal_and_failure_are_audited(channel):
    job_id = auto_job(channel)
    db.session.rollback()
    dm.ClinicDeviceProfile.query.one().revision = 2
    db.session.commit()
    assert report(channel).status_code == 200
    changed = [row.details for row in audits("admin.device.changed")]
    assert {"fields": ["job_cancelled"], "device_id": the_device().id, "job_id": job_id} in changed
    new_id = rows(dm.ClinicDeviceJob, status="OPEN")[0].id
    assert claim(channel, new_id, "claim-m6-1", fingerprint=OTHER_FINGERPRINT).status_code == 403
    lease_id = claim(channel, new_id, "claim-m6-2").get_json()["lease_id"]
    response, _ = result(channel, new_id, "result-m6-1", lease_id=lease_id, outcome="failed", after=REPORTED,
                         results=[{"key": "power_saving", "status": "failed"}])
    assert response.status_code == 200
    finished = [(row.outcome, row.details.get("outcome"), row.details.get("reason"))
                for row in audits("device.job.finished")]
    assert finished == [("denied", None, "station_is_not_bound_to_this_device"), ("failed", "failed", None)]


def test_m6_without_an_audit_row_the_channel_changes_nothing(channel, monkeypatch):
    assert report(channel).status_code == 200
    confirm_device(channel["user_id"], channel["station_id"])
    monkeypatch.setattr(audit, "record_in_tx", lambda *args, **kwargs: None)
    assert report(channel).status_code == 503
    assert rows(dm.ClinicDeviceJob) == []
    assert the_device().profile_id is None


# --- M7: shared canonical bytes and closed claim variants ---------------------------------------

def test_m7_canonical_bytes_match_the_shared_vectors():
    document = json.loads(VECTORS.read_text(encoding="utf-8"))
    for vector in document["vectors"]:
        canonical = json.dumps(vector["value"], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        assert canonical == vector["canonical"], vector["name"]
        assert routes.canonical_sha256(vector["value"]) == vector["sha256"], vector["name"]
    assert {"unicode_authors", "non_bmp", "quotes_backslash_html", "controls", "times", "read_state_payload",
            "apply_payload_all_settings", "firmware_payload"} <= {vector["name"] for vector in document["vectors"]}


def _fits(schema, value, schemas):
    """Closed-object check of the contract: required keys present, no other key, also in the payload."""
    if "$ref" in schema:
        return _fits(schemas[schema["$ref"].rsplit("/", 1)[1]], value, schemas)
    if schema.get("type") != "object" or not isinstance(value, dict):
        return True
    if set(value) - set(schema["properties"]) or set(schema.get("required", ())) - set(value):
        return False
    if "kind" in schema["properties"] and value.get("kind") not in schema["properties"]["kind"]["enum"]:
        return False
    return all(_fits(schema["properties"][key], value[key], schemas) for key in ("payload",) if key in value)


def test_m7_each_claim_answer_fits_exactly_one_closed_variant(channel):
    schemas = json.loads(OPENAPI.read_text(encoding="utf-8"))["components"]["schemas"]
    variants = schemas["ClaimResponse"]["oneOf"]
    assert report(channel).status_code == 200
    device_id = confirm_device(channel["user_id"], channel["station_id"])
    read = dm.enqueue_job(device_id, "read_state")
    apply = dm.enqueue_job(device_id, "apply_settings", desired_revision=1, expected_settings=TARGET)
    firmware, _ = firmware_job(channel, device_id)
    answers = [claim(channel, read.id, "claim-m7-1").get_json(),
               claim(channel, firmware.id, "claim-m7-2").get_json()]
    assert result(channel, firmware.id, "result-m7-1", lease_id=answers[1]["lease_id"], outcome="refused",
                  results=[])[0].status_code == 200
    answers.append(claim(channel, apply.id, "claim-m7-3").get_json())
    assert all("secret" not in answer for answer in answers)
    for answer in answers:
        assert [_fits(item, answer, schemas) for item in variants].count(True) == 1, answer["kind"]
    broken = dict(answers[1], payload=dict(answers[1]["payload"], encryption_password="x"))
    assert [_fits(item, broken, schemas) for item in variants].count(True) == 0


# --- L1: the error path itself stays problem JSON ------------------------------------------------

def test_l1_errors_in_views_and_in_authentication_stay_problem_json(channel, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("synthetic")

    monkeypatch.setattr(routes, "_visible_jobs", broken)
    failed = send(channel, "get", "/jobs")
    assert failed.status_code == 500 and failed.get_json()["code"] == "internal_error"
    assert failed.mimetype == "application/problem+json" and failed.headers["Cache-Control"] == "no-store"

    class BrokenQuery:
        def filter_by(self, **kwargs):
            raise OperationalError("SELECT", {}, Exception("synthetic"))

    monkeypatch.setattr(dm.ClinicDeviceStation, "query", BrokenQuery())
    unavailable = send(channel, "get", "/jobs")
    assert unavailable.status_code == 503 and unavailable.get_json()["code"] == "dependency_unavailable"
    assert unavailable.mimetype == "application/problem+json"


def test_existing_tables_get_the_new_columns(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE clinic_device_job (id VARCHAR(36) PRIMARY KEY)")
        conn.exec_driver_sql("CREATE TABLE clinic_device_state (id VARCHAR(36) PRIMARY KEY)")
    with app.app_context():
        added = dm.add_missing_columns(engine)
        assert dm.add_missing_columns(engine) == []
    assert "clinic_device_job.lease_id" in added and "clinic_device_state.confirmed_at" in added
    columns = {column["name"] for column in inspect(engine).get_columns("clinic_device_job")}
    assert {"trigger", "lease_id", "lease_key_version", "import_guard_root_id"} <= columns
