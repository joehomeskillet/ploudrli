import hashlib
import hmac
from datetime import datetime, timedelta, timezone

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from src.app import app
from src.database import db

NOW = datetime(2026, 12, 4, 12, tzinfo=timezone.utc)
SHA = "a" * 64
SETTINGS = {"power_saving": {"standby_after_minutes": 5}}


@pytest.fixture
def dm():
    from src.clinic import device_management

    with app.app_context():
        yield device_management
        db.session.rollback()


@pytest.fixture
def device(dm):
    station = dm.ClinicDeviceStation(display_name="SYNTH", credential_fingerprint="1" * 64)
    db.session.add(station)
    db.session.flush()
    row, _ = dm.record_state(
        station.id, device_type=" dpm8000 ", serial="SYNTH-07", adapter="simulator",
        settings={}, capabilities={"power_saving": True}, now=NOW,
    )
    assert row.device_type == "DPM8000"
    return row, station


@pytest.fixture
def people(dm):
    from src.models import User

    users = [User(username=name, email=f"{name}@example.test", password="synthetic")
             for name in ("dm-a", "dm-b", "dm-admin")]
    db.session.add_all(users)
    db.session.flush()
    return [user.id for user in users]


@pytest.mark.parametrize("settings", [
    {"pin_lock": {"enabled": True}},
    {"recording_encryption": {"enabled": False, "password": "synthetic"}},
    {"power_saving": {"standby_after_minutes": True}},
    {"power_saving": {"standby_after_minutes": 999}},
    {"author_list": {"authors": ["SYNTH-A"], "default": "SYNTH-B"}},
])
def test_settings_reject_unknown_or_invalid_values(dm, settings):
    with pytest.raises(dm.DeviceManagementError, match="invalid"):
        dm.validate_settings(settings)
    assert dm.validate_settings(SETTINGS) == SETTINGS


def test_wire_signature_and_device_binding(dm):
    fields = dict(job_id="job-1", kind="read_state", station_id="station-1", device_type="DPM8000",
                  serial="SYNTH-07", payload_sha256=SHA, expires_at="2026-12-04T12:01:00Z")
    master = b"x" * 32
    key = dm.derive_station_key(master, "station-1", 1)
    assert key == hmac.digest(master, b"ploudrli-device-job-key-v1\nstation-1\n1", "sha256")
    raw = ("ploudrli-device-job-v1\njob-1\nread_state\nstation-1\nDPM8000\n"
           f"SYNTH-07\n{SHA}\n2026-12-04T12:01:00Z").encode()
    signature = hmac.new(key, raw, hashlib.sha256).hexdigest()
    assert dm.sign_job(key, **fields) == signature
    wire = {**fields, "signature": signature}
    expected = dict(station_id="station-1", device_type="DPM8000", serial="SYNTH-07")
    assert dm.verify_job_wire(key, wire, **expected, now=NOW)
    assert not dm.verify_job_wire(key, {**wire, "serial": "SYNTH-08"}, **expected, now=NOW)
    assert not dm.verify_job_wire(key, wire, **expected, now=NOW + timedelta(minutes=1))


def test_additive_migration_and_machine_fingerprint_separation(dm):
    from src.clinic.agent_channel import ClinicAgent
    from src.clinic.registry import create_clinic_tables

    create_clinic_tables()
    create_clinic_tables()
    assert {"clinic_device", "clinic_device_station", "clinic_device_profile", "clinic_device_assignment",
            "clinic_device_job", "clinic_firmware_package", "clinic_device_state", "clinic_device_secret"} <= set(
        inspect(db.engine).get_table_names()
    )
    db.session.add(ClinicAgent(display_name="import", allowed_sources="[]", credential_fingerprint="a" * 64))
    db.session.add(dm.ClinicDeviceStation(display_name="device", credential_fingerprint="b" * 64))
    db.session.flush()
    with pytest.raises(IntegrityError), db.session.begin_nested():
        db.session.add(dm.ClinicDeviceStation(display_name="duplicate", credential_fingerprint="a" * 64))
        db.session.flush()
    with pytest.raises(IntegrityError), db.session.begin_nested():
        db.session.add(ClinicAgent(display_name="duplicate", allowed_sources="[]", credential_fingerprint="b" * 64))
        db.session.flush()


def test_one_open_job_per_kind_and_new_revision_replaces_open_job(dm, device):
    row, _ = device
    first = dm.enqueue_job(row.id, "apply_settings", desired_revision=1, expected_settings=SETTINGS, now=NOW)
    again = dm.enqueue_job(row.id, "apply_settings", desired_revision=1, expected_settings=SETTINGS, now=NOW)
    assert again.id == first.id
    second = dm.enqueue_job(row.id, "apply_settings", desired_revision=2, expected_settings=SETTINGS, now=NOW)
    assert first.status == "CANCELLED"
    assert second.status == "OPEN"
    assert second.desired_revision == 2
    with pytest.raises(IntegrityError), db.session.begin_nested():
        db.session.add(dm.ClinicDeviceJob(device_id=row.id, kind=second.kind, desired_revision=2,
                                        payload_sha256=SHA, expires_at=second.expires_at))
        db.session.flush()
    assert dm.enqueue_job(row.id, "read_state", now=NOW).status == "OPEN"


def _state(dm, station, settings, seconds):
    _, state = dm.record_state(station.id, device_type="DPM8000", serial="SYNTH-07", adapter="simulator",
                              settings=settings, capabilities={"power_saving": True},
                              now=NOW + timedelta(seconds=seconds))
    return state


def test_unknown_requires_fresh_recovery_before_another_write(dm, device):
    row, station = device
    job = dm.enqueue_job(row.id, "apply_settings", desired_revision=1, expected_settings=SETTINGS, now=NOW)
    dm.claim_job(job.id, station.id, "claim-1", now=NOW)
    before = _state(dm, station, SETTINGS, 1)
    dm.save_job_backup(job.id, station.id, "claim-1", before.id, now=NOW + timedelta(seconds=1))
    dm.finish_job(job.id, station.id, "claim-1", "result-1", "unknown", now=NOW + timedelta(seconds=2))
    assert job.status == "UNKNOWN"
    recovery = dm.ClinicDeviceJob.query.filter_by(device_id=row.id, kind="read_state", status="OPEN").one()
    now = NOW + timedelta(seconds=3)
    with pytest.raises(dm.DeviceManagementError, match="reconciliation"):
        dm.enqueue_job(row.id, "apply_settings", desired_revision=2, expected_settings=SETTINGS, now=now)
    dm.claim_job(recovery.id, station.id, "claim-2", now=now)
    with pytest.raises(dm.DeviceManagementError):
        dm.finish_job(recovery.id, station.id, "claim-2", "result-2", "unchanged", after_state_id=before.id, now=now)
    after = _state(dm, station, {}, 4)
    now = NOW + timedelta(seconds=4)
    dm.finish_job(recovery.id, station.id, "claim-2", "result-2", "unchanged", after_state_id=after.id, now=now)
    assert dm.enqueue_job(row.id, "apply_settings", desired_revision=2, expected_settings=SETTINGS, now=now).status == "OPEN"


def test_write_requires_backup_and_verified_readback(dm, device):
    row, station = device
    job = dm.enqueue_job(row.id, "apply_settings", desired_revision=1, expected_settings=SETTINGS, now=NOW)
    dm.claim_job(job.id, station.id, "claim-1", now=NOW)
    after = _state(dm, station, {}, 2)
    now = NOW + timedelta(seconds=2)
    with pytest.raises(dm.DeviceManagementError, match="backup"):
        dm.finish_job(job.id, station.id, "claim-1", "result-1", "applied", after_state_id=after.id, now=now)
    dm.save_job_backup(job.id, station.id, "claim-1", after.id, now=now)
    mismatch = _state(dm, station, {"power_saving": {"standby_after_minutes": 10}}, 3)
    now = NOW + timedelta(seconds=3)
    with pytest.raises(dm.DeviceManagementError, match="readback"):
        dm.finish_job(job.id, station.id, "claim-1", "result-1", "applied", after_state_id=mismatch.id, now=now)
    matching = _state(dm, station, SETTINGS, 4)
    now = NOW + timedelta(seconds=4)
    assert dm.finish_job(job.id, station.id, "claim-1", "result-1", "applied",
                         after_state_id=matching.id, now=now).status == "DONE"


def test_lease_releases_job_and_rejects_old_result(dm, device):
    row, station = device
    job = dm.enqueue_job(row.id, "read_state", now=NOW)
    dm.claim_job(job.id, station.id, "claim-1", now=NOW, lease=timedelta(seconds=1))
    now = NOW + timedelta(seconds=2)
    dm.claim_job(job.id, station.id, "claim-2", now=now, lease=timedelta(seconds=1))
    with pytest.raises(dm.DeviceManagementError, match="lease"):
        dm.finish_job(job.id, station.id, "claim-1", "result-1", "refused", now=now)
    now += timedelta(seconds=2)
    with pytest.raises(dm.DeviceManagementError, match="lease"):
        dm.claim_job(job.id, station.id, "claim-1", now=now)
    dm.claim_job(job.id, station.id, "claim-3", now=now)
    assert dm.finish_job(job.id, station.id, "claim-3", "result-3", "refused", now=now).status == "FAILED"


def test_encryption_password_is_bound_and_stored_as_ciphertext(dm, device, people, monkeypatch, tmp_path):
    row, _ = device
    password = "SYNTH-encryption-password"
    old_key = Fernet.generate_key()
    key_file = tmp_path / "device-keys"
    key_file.write_bytes(old_key)
    monkeypatch.setenv("PLOUDRLI_DEVICE_SECRET_KEY_FILE", str(key_file))
    assert dm.set_encryption_password(row.id, password, people[2], now=NOW) == 1
    saved = db.session.get(dm.ClinicDeviceSecret, row.id)
    assert password.encode() not in saved.ciphertext
    key_file.write_bytes(Fernet.generate_key() + b"\n" + old_key)
    assert dm.get_encryption_password(row.id) == password
    saved.revision += 1
    with pytest.raises(dm.DeviceManagementError, match="secret"):
        dm.get_encryption_password(row.id)


def test_assignment_history_and_author_list(dm, device, people):
    from src.clinic.author_aliases import ClinicAuthorAlias

    row, _ = device
    a, b, actor = people
    for user_id, code in ((a, "SYNTH-A"), (b, "SYNTH-B")):
        db.session.add(ClinicAuthorAlias(kind="author", code=code, author_user_id=user_id,
                                        created_by_user_id=actor, provenance="synthetic"))
    dm.replace_assignments(row.id, [a], "personal", actor, now=NOW)
    assert dm.derive_author_list(row.id) == {"authors": ["SYNTH-A"], "default": "SYNTH-A"}
    dm.replace_assignments(row.id, [b, a], "shared", actor, now=NOW + timedelta(seconds=1))
    assert dm.derive_author_list(row.id, default="SYNTH-B") == {
        "authors": ["SYNTH-A", "SYNTH-B"], "default": "SYNTH-B",
    }
    rows = dm.ClinicDeviceAssignment.query.filter_by(device_id=row.id).all()
    assert len(rows) == 3
    assert next(item for item in rows if item.kind == "personal").valid_to is not None


def _admin(user_id):
    from src.models import User

    user = db.session.get(User, user_id)
    user.is_admin = True
    return user


def _device_source(actor_id, fingerprint, target_id):
    from src.clinic.import_source_config import create_source_config

    return create_source_config(
        actor_user_id=actor_id, source_kind="device", source_ref=fingerprint,
        approved_root="/synthetic/device", target_author_user_id=target_id,
        may_assign_author=lambda *_args: True, commit=False,
    )


def _report(dm, station, when, fingerprint, settings=None):
    return dm.record_state(
        station.id, device_type="DPM8000", serial="SYNTH-07", adapter="simulator",
        settings=settings if settings is not None else {},
        capabilities={"power_saving": True, "author_list": True},
        pnp_instance_id_sha256=fingerprint, now=when,
    )


def test_reported_fingerprint_links_and_personal_assignment_retargets(dm, device, people, monkeypatch):
    from src.clinic.import_source_config import ClinicImportSourceConfig

    row, station = device
    owner, other, actor = people
    _admin(actor)
    monkeypatch.setenv("CLINIC_IMPORT_ROOT_ALLOWLIST", "/synthetic")
    fingerprint = "ab" * 32
    created = _device_source(actor, fingerprint, actor)
    linked, _ = _report(dm, station, NOW + timedelta(seconds=1), fingerprint)
    assert linked.id == row.id
    assert linked.import_root_id == created["id"]

    dm.replace_assignments(linked.id, [other], "personal", actor, now=NOW + timedelta(seconds=2))
    assert dm.sync_import_author(linked, [other], "personal", actor) == (actor, other, created["id"])
    source = db.session.get(ClinicImportSourceConfig, created["id"])
    assert source.target_author_user_id == other
    assert source.policy_version == 2
    assert dm.sync_import_author(linked, [other], "personal", actor) is None

    dm.replace_assignments(linked.id, [owner, other], "shared", actor, now=NOW + timedelta(seconds=3))
    assert dm.sync_import_author(linked, [owner, other], "shared", actor) is None
    assert source.target_author_user_id == other


def test_missing_fingerprint_keeps_the_link_and_an_unknown_one_clears_it(dm, device, people, monkeypatch):
    row, station = device
    _, _, actor = people
    _admin(actor)
    monkeypatch.setenv("CLINIC_IMPORT_ROOT_ALLOWLIST", "/synthetic")
    created = _device_source(actor, "ab" * 32, actor)
    row.import_root_id = created["id"]
    kept, _ = _report(dm, station, NOW + timedelta(seconds=1), None)
    assert kept.import_root_id == created["id"]
    cleared, _ = _report(dm, station, NOW + timedelta(seconds=2), "cd" * 32)
    assert cleared.import_root_id is None


def test_foreign_import_source_rolls_the_assignment_back(dm, device, people, monkeypatch):
    from src.clinic.import_source_config import ClinicImportSourceConfig

    row, station = device
    owner, other, actor = people
    _admin(owner)
    monkeypatch.setenv("CLINIC_IMPORT_ROOT_ALLOWLIST", "/synthetic")
    created = _device_source(owner, "ab" * 32, owner)
    db.session.commit()
    source_id = created["id"]
    try:
        linked, _ = _report(dm, station, NOW + timedelta(seconds=1), "ab" * 32)
        dm.replace_assignments(linked.id, [other], "personal", actor, now=NOW + timedelta(seconds=2))
        with pytest.raises(dm.DeviceManagementError, match="import source"):
            dm.sync_import_author(linked, [other], "personal", actor)
        assert dm._assignments(row.id) == []
        source = db.session.get(ClinicImportSourceConfig, source_id)
        assert source.target_author_user_id == owner
        assert source.policy_version == 1
    finally:
        from src.models import User

        db.session.rollback()
        source = db.session.get(ClinicImportSourceConfig, source_id)
        if source is not None:
            db.session.delete(source)
        if db.session.get(dm.ClinicDevice, row.id) is not None:
            dm.ClinicDeviceAssignment.query.filter_by(device_id=row.id).delete(synchronize_session=False)
            dm.ClinicDeviceState.query.filter_by(device_id=row.id).delete(synchronize_session=False)
            db.session.delete(db.session.get(dm.ClinicDevice, row.id))
        station_row = db.session.get(dm.ClinicDeviceStation, station.id)
        if station_row is not None:
            db.session.delete(station_row)
        User.query.filter(User.username.in_(("dm-a", "dm-b", "dm-admin"))).delete(synchronize_session=False)
        db.session.commit()


def test_author_mismatch_compares_the_reported_default_with_one_alias(dm, device, people):
    from src.clinic.author_aliases import ClinicAuthorAlias
    from src.clinic.device_admin_view import build_device_items

    row, station = device
    person, other, actor = people
    db.session.add(ClinicAuthorAlias(kind="author", code="ab", author_user_id=person,
                                    created_by_user_id=actor, provenance="synthetic"))
    dm.replace_assignments(row.id, [person], "personal", actor, now=NOW)
    reported = {"author_list": {"authors": ["CD"], "default": "CD"}}
    _report(dm, station, NOW + timedelta(seconds=1), None, reported)
    item = build_device_items([row])[0]
    assert item["reported_author"] == "CD"
    assert item["assigned_author"] == "ab"
    assert item["author_mismatch"] is True

    _report(dm, station, NOW + timedelta(seconds=2), None, {"author_list": {"authors": ["AB"], "default": "AB"}})
    item = build_device_items([row])[0]
    assert item["author_mismatch"] is False

    db.session.add(ClinicAuthorAlias(kind="author", code="ZZ", author_user_id=person,
                                    created_by_user_id=actor, provenance="synthetic"))
    item = build_device_items([row])[0]
    assert item["assigned_author"] is None
    assert item["author_mismatch"] is True

    dm.replace_assignments(row.id, [other], "personal", actor, now=NOW + timedelta(seconds=3))
    item = build_device_items([row])[0]
    assert item["assigned_author"] is None
    assert item["author_mismatch"] is True

    dm.replace_assignments(row.id, [person, other], "shared", actor, now=NOW + timedelta(seconds=4))
    item = build_device_items([row])[0]
    assert item["author_mismatch"] is False
    assert item["assigned_author"] is None
