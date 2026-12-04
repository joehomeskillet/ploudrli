"""Typed device operations. Authenticated, authorised callers own the transaction and audit."""

import hashlib
import hmac
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import validates

from src.database import db
from src.models import User

from .agent_channel import AgentChannelError, _uid, aware, stamp, utcnow
from .author_aliases import ClinicAuthorAlias
from .firmware_catalog import normalize_device_type

JOB_KINDS = ("read_state", "apply_settings", "update_firmware")
OUTCOMES = {"applied": "DONE", "unchanged": "DONE", "partially_applied": "FAILED",
            "refused": "FAILED", "failed": "FAILED", "unknown": "UNKNOWN"}
_CAPABILITIES = {"author_list", "recording_encryption", "power_saving"}
_SHA = re.compile(r"[0-9a-f]{64}")
_SERIAL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
_WIRE_FIELDS = ("job_id", "kind", "station_id", "device_type", "serial", "payload_sha256", "expires_at")
_LIVE = db.text("status IN ('OPEN', 'CLAIMED')")
_CURRENT = db.text("valid_to IS NULL")


class DeviceManagementError(AgentChannelError):
    """Device operation refused with a stable error code and a safe message."""

def _id():
    return db.Column(db.String(36), primary_key=True, default=_uid)

def _ref(name, **kwargs):
    return db.Column(db.String(36), db.ForeignKey(f"clinic_{name}.id"), **kwargs)

def _user(**kwargs):
    return db.Column(db.Integer, db.ForeignKey("user.id"), **kwargs)

def _time(**kwargs):
    return db.Column(db.DateTime(timezone=True), **kwargs)


class ClinicDeviceStation(db.Model):
    __tablename__ = "clinic_device_station"
    id = _id()
    display_name = db.Column(db.String(120), nullable=False)
    credential_fingerprint = db.Column(db.String(64), nullable=False, unique=True)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    key_version = db.Column(db.Integer, nullable=False, default=1)
    firmware_allowed = db.Column(db.Boolean, nullable=False, default=False)
    created_at = _time(nullable=False, default=utcnow)


class ClinicDeviceProfile(db.Model):
    __tablename__ = "clinic_device_profile"
    id = _id()
    name = db.Column(db.String(120), nullable=False)
    device_type = db.Column(db.String(55), nullable=False)
    settings = db.Column(db.JSON, nullable=False)
    revision = db.Column(db.Integer, nullable=False, default=1)
    updated_by = _user(nullable=False)
    updated_at = _time(nullable=False, default=utcnow, onupdate=utcnow)
    __table_args__ = (db.CheckConstraint("revision > 0", name="ck_clinic_device_profile_revision"),)

    @validates("settings")
    def _validate_settings(self, key, value):
        return validate_settings(value)

    @validates("device_type")
    def _validate_type(self, key, value):
        return _device_type(value)


class ClinicDevice(db.Model):
    __tablename__ = "clinic_device"
    id = _id()
    device_type = db.Column(db.String(55), nullable=False)
    serial = db.Column(db.String(128), nullable=False)
    label = db.Column(db.String(120))
    status = db.Column(db.String(12), nullable=False, default="active")
    profile_id = _ref("device_profile")
    import_root_id = db.Column(db.String(128))
    first_seen_at = _time(nullable=False)
    last_seen_at = _time(nullable=False)
    last_station_id = _ref("device_station", nullable=False)
    __table_args__ = (
        db.UniqueConstraint("device_type", "serial", name="uq_clinic_device_serial"),
        db.CheckConstraint("status IN ('active','retired','lost')", name="ck_clinic_device_status"),
    )


class ClinicDeviceAssignment(db.Model):
    __tablename__ = "clinic_device_assignment"
    id = _id()
    device_id = _ref("device", nullable=False, index=True)
    user_id = _user(nullable=False)
    kind = db.Column(db.String(12), nullable=False)
    valid_from = _time(nullable=False)
    valid_to = _time()
    created_by = _user(nullable=False)
    __table_args__ = (
        db.CheckConstraint("kind IN ('personal','shared')", name="ck_clinic_device_assignment_kind"),
        db.CheckConstraint("valid_to >= valid_from", name="ck_clinic_device_assignment_period"),
        db.Index("uq_clinic_device_assignment_current", "device_id", "user_id", unique=True,
                 sqlite_where=_CURRENT, postgresql_where=_CURRENT),
    )


class ClinicDeviceSecret(db.Model):
    __tablename__ = "clinic_device_secret"
    device_id = _ref("device", primary_key=True)
    ciphertext = db.Column(db.LargeBinary, nullable=False)
    revision = db.Column(db.Integer, nullable=False)
    set_by = _user(nullable=False)
    set_at = _time(nullable=False)


class ClinicDeviceState(db.Model):
    __tablename__ = "clinic_device_state"
    id = _id()
    device_id = _ref("device", nullable=False, index=True)
    station_id = _ref("device_station", nullable=False)
    reported_at = _time(nullable=False)
    firmware_version = db.Column(db.String(64))
    settings = db.Column(db.JSON, nullable=False)
    capabilities = db.Column(db.JSON, nullable=False)
    adapter = db.Column(db.String(12), nullable=False)
    sha256 = db.Column(db.String(64), nullable=False)
    pnp_instance_id_sha256 = db.Column(db.String(64))
    __table_args__ = (db.CheckConstraint("adapter IN ('simulator','sdk','file')", name="ck_clinic_device_adapter"),)


class ClinicFirmwarePackage(db.Model):
    __tablename__ = "clinic_firmware_package"
    id = _id()
    device_type = db.Column(db.String(55), nullable=False)
    version = db.Column(db.String(64), nullable=False)
    sha256 = db.Column(db.String(64), nullable=False)
    size = db.Column(db.BigInteger, nullable=False)
    storage_ref = db.Column(db.String(1024), nullable=False)
    origin = db.Column(db.String(1024), nullable=False)
    status = db.Column(db.String(12), nullable=False, default="draft")
    uploaded_by = _user(nullable=False)
    approved_by = _user()
    approved_at = _time()
    lab_evidence_ref = db.Column(db.String(1024))
    __table_args__ = (
        db.CheckConstraint("status IN ('draft','approved','withdrawn')", name="ck_clinic_firmware_status"),
        db.CheckConstraint("size > 0", name="ck_clinic_firmware_size"),
    )


class ClinicDeviceJob(db.Model):
    __tablename__ = "clinic_device_job"
    id = _id()
    device_id = _ref("device", nullable=False, index=True)
    kind = db.Column(db.String(20), nullable=False)
    desired_revision = db.Column(db.Integer)
    expected_settings = db.Column(db.JSON(none_as_null=True))
    payload_sha256 = db.Column(db.String(64), nullable=False)
    firmware_package_id = _ref("firmware_package")
    status = db.Column(db.String(12), nullable=False, default="OPEN")
    station_id = _ref("device_station")
    claimed_at = _time()
    lease_until = _time()
    created_by = _user()
    created_at = _time(nullable=False, default=utcnow)
    expires_at = _time(nullable=False)
    finished_at = _time()
    before_state_id = _ref("device_state")
    after_state_id = _ref("device_state")
    result = db.Column(db.JSON(none_as_null=True))
    claim_key = db.Column(db.String(128))
    claim_history = db.Column(db.JSON, nullable=False, default=list)
    result_key = db.Column(db.String(128))
    __table_args__ = (
        db.CheckConstraint("kind IN ('read_state','apply_settings','update_firmware')", name="ck_clinic_device_job_kind"),
        db.CheckConstraint("status IN ('OPEN','CLAIMED','DONE','FAILED','UNKNOWN','CANCELLED','EXPIRED')",
                           name="ck_clinic_device_job_status"),
        db.Index("uq_clinic_device_live_job", "device_id", "kind", unique=True, sqlite_where=_LIVE, postgresql_where=_LIVE),
        db.UniqueConstraint("station_id", "claim_key", name="uq_clinic_device_claim_key"),
        db.UniqueConstraint("station_id", "result_key", name="uq_clinic_device_result_key"),
    )


def create_tables(bind=None):
    target = bind or db.engine
    tables = (ClinicDeviceStation, ClinicDeviceProfile, ClinicDevice, ClinicDeviceAssignment,
              ClinicDeviceSecret, ClinicDeviceState, ClinicFirmwarePackage, ClinicDeviceJob)
    db.metadata.create_all(bind=target, tables=[model.__table__ for model in tables], checkfirst=True)
    with target.begin() as conn:
        for table, other in (("clinic_device_station", "clinic_agent"), ("clinic_agent", "clinic_device_station")):
            name = f"{table}_separate_fingerprint"
            collision = f"SELECT 1 FROM {other} WHERE credential_fingerprint = NEW.credential_fingerprint"
            if conn.dialect.name == "postgresql":
                conn.exec_driver_sql(f"""
                    CREATE OR REPLACE FUNCTION {name}() RETURNS trigger LANGUAGE plpgsql AS $$
                    BEGIN
                        PERFORM pg_advisory_xact_lock(hashtext('clinic_device_fingerprint:' || NEW.credential_fingerprint));
                        IF EXISTS ({collision}) THEN
                            RAISE EXCEPTION 'machine fingerprint already registered' USING ERRCODE = '23505';
                        END IF;
                        RETURN NEW;
                    END; $$
                    """)
                conn.exec_driver_sql(f"DROP TRIGGER IF EXISTS {name} ON {table}")
                conn.exec_driver_sql(f"CREATE TRIGGER {name} BEFORE INSERT OR UPDATE OF credential_fingerprint "
                                     f"ON {table} FOR EACH ROW EXECUTE FUNCTION {name}()")
            elif conn.dialect.name == "sqlite":
                for op in ("INSERT", "UPDATE OF credential_fingerprint"):
                    conn.exec_driver_sql(f"""
                        CREATE TRIGGER IF NOT EXISTS {name}_{op.split()[0]} BEFORE {op} ON {table}
                        WHEN EXISTS ({collision}) BEGIN
                            SELECT RAISE(ABORT, 'machine fingerprint already registered');
                        END
                        """)


def _device_type(value):
    if normalized := normalize_device_type(value):
        return normalized
    raise DeviceManagementError("invalid", "device type")

def _matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None

def _author_code(value):
    return (isinstance(value, str) and 0 < len(value) <= 255 and value == value.strip()
            and value.isprintable())


def validate_settings(settings, *, reported=False):
    """Validate the closed JSON schema. Reports may give password presence as a boolean."""
    if not isinstance(settings, dict) or settings.keys() - _CAPABILITIES:
        raise DeviceManagementError("invalid", "settings fields")
    for kind, values in settings.items():
        if not isinstance(values, dict):
            raise DeviceManagementError("invalid", kind)
        if kind == "author_list" and values.keys() == {"authors", "default"}:
            authors = values["authors"]
            if (isinstance(authors, list) and len(authors) <= 128 and all(map(_author_code, authors))
                    and len(authors) == len(set(authors))
                    and (values["default"] in authors or (not authors and values["default"] is None))):
                continue
        if (kind == "power_saving" and values.keys() == {"standby_after_minutes"}
                and type(minutes := values["standby_after_minutes"]) is int and minutes in (5, 10, 15, 30)):
            continue
        encryption_fields = {"enabled"} | ({"password_set"} if reported else set())
        if (kind == "recording_encryption" and {"enabled"} <= values.keys() <= encryption_fields
                and all(type(value) is bool for value in values.values())):
            continue
        raise DeviceManagementError("invalid", kind)
    return settings


def _lock_device(device_id):
    # A no-op UPDATE also serialises writers on SQLite, where FOR UPDATE is ignored.
    found = ClinicDevice.query.filter_by(id=device_id).update({ClinicDevice.status: ClinicDevice.status},
                                                             synchronize_session=False)
    if not found:
        raise DeviceManagementError("not_found", "device")
    return db.session.get(ClinicDevice, device_id, populate_existing=True)

def _assignments(device_id):
    return ClinicDeviceAssignment.query.filter_by(device_id=device_id, valid_to=None).all()


def replace_assignments(device_id, user_ids, kind, actor_user_id, *, now=None):
    """Close old assignments and open the replacement as one operation."""
    now = aware(now) or utcnow()
    if (kind not in ("personal", "shared") or not isinstance(user_ids, (list, tuple))
            or len(user_ids) > 128 or any(type(user_id) is not int or user_id <= 0 for user_id in user_ids)
            or len(set(user_ids)) != len(user_ids) or (user_ids and (len(user_ids) == 1) != (kind == "personal"))):
        raise DeviceManagementError("invalid", "assignments")
    _lock_device(device_id)
    if User.query.filter(User.id.in_(user_ids)).count() != len(user_ids):
        raise DeviceManagementError("invalid", "unknown assignee")
    current = _assignments(device_id)
    if {(row.user_id, row.kind) for row in current} == {(user_id, kind) for user_id in user_ids}:
        return current
    if any(aware(row.valid_from) > now for row in current):
        raise DeviceManagementError("conflict", "assignment timestamp")
    for row in current:
        row.valid_to = now
    db.session.flush()
    rows = [ClinicDeviceAssignment(device_id=device_id, user_id=user_id, kind=kind, valid_from=now,
                                   created_by=actor_user_id) for user_id in user_ids]
    db.session.add_all(rows)
    db.session.flush()
    return rows


def link_import_source(device):
    """Bind the device to the one device-source whose source_ref is the reported PnP hash.

    import_root_id stores that source's id. No fingerprint leaves an existing link.
    A fingerprint with no matching source clears a stale link.
    """
    state = ClinicDeviceState.query.filter_by(device_id=device.id).order_by(
        ClinicDeviceState.reported_at.desc(), ClinicDeviceState.id.desc()).first()
    fingerprint = state.pnp_instance_id_sha256 if state is not None else None
    if not fingerprint:
        return None
    from .import_source_config import ClinicImportSourceConfig
    row = ClinicImportSourceConfig.query.filter_by(source_kind="device", source_ref=fingerprint).one_or_none()
    device.import_root_id = row.id if row is not None else None
    return row


def sync_import_author(device, user_ids, kind, actor_user_id):
    """Point the linked source at the one assigned person, in the caller's transaction.

    Returns (previous_author_id, new_author_id, source_id) when the target changes.
    """
    source = link_import_source(device)
    if source is None or kind != "personal" or len(user_ids) != 1:
        return None
    author_id = user_ids[0]
    if source.target_author_user_id == author_id:
        return None
    if source.created_by_user_id != actor_user_id:
        db.session.rollback()
        raise DeviceManagementError("forbidden", "import source")
    from .import_source_config import update_source_config
    previous = source.target_author_user_id
    update_source_config(
        actor_user_id=actor_user_id, config_id=source.id, expected_version=source.policy_version,
        target_author_user_id=author_id, may_assign_author=lambda *_args: True, commit=False,
    )
    return previous, author_id, source.id


def derive_author_list(device_id, *, default=None):
    users = {row.user_id for row in _assignments(device_id)}
    aliases = ClinicAuthorAlias.query.filter(ClinicAuthorAlias.kind == "author",
                                             ClinicAuthorAlias.author_user_id.in_(users)).all()
    codes = sorted({row.code for row in aliases})
    if len(codes) != len(users) or len({(row.author_user_id, row.code) for row in aliases}) != len(users):
        raise DeviceManagementError("conflict", "each assignee requires one distinct author alias")
    if ClinicAuthorAlias.query.filter(ClinicAuthorAlias.kind == "author", ClinicAuthorAlias.code.in_(codes),
                                      ClinicAuthorAlias.author_user_id.notin_(users)).first():
        raise DeviceManagementError("conflict", "ambiguous author alias")
    values = {"authors": codes, "default": default if default is not None else next(iter(codes), None)}
    return validate_settings({"author_list": values})["author_list"]


def _digest(value):
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

def _station(station_id):
    station = db.session.get(ClinicDeviceStation, station_id, populate_existing=True)
    if station is None or not station.enabled:
        raise DeviceManagementError("forbidden", "device station")
    return station


def record_state(station_id, *, device_type, serial, settings, capabilities, adapter,
                 firmware_version=None, pnp_instance_id_sha256=None, now=None):
    now = aware(now) or utcnow()
    _station(station_id)
    device_type = _device_type(device_type)
    if not _matches(_SERIAL, serial) or adapter not in ("simulator", "sdk", "file"):
        raise DeviceManagementError("invalid", "reported device")
    validate_settings(settings, reported=True)
    if (not isinstance(capabilities, dict) or capabilities.keys() - _CAPABILITIES
            or any(type(value) is not bool for value in capabilities.values())):
        raise DeviceManagementError("invalid", "reported capabilities")
    if firmware_version is not None and (not _author_code(firmware_version) or len(firmware_version) > 64):
        raise DeviceManagementError("invalid", "reported firmware version")
    if pnp_instance_id_sha256 is not None and not _matches(_SHA, pnp_instance_id_sha256):
        raise DeviceManagementError("invalid", "PnP fingerprint")
    query = ClinicDevice.query.filter_by(device_type=device_type, serial=serial)
    device = query.one_or_none()
    if device is None:
        try:
            with db.session.begin_nested():
                device = ClinicDevice(device_type=device_type, serial=serial, first_seen_at=now,
                                      last_seen_at=now, last_station_id=station_id)
                db.session.add(device)
                db.session.flush()
        except IntegrityError:
            device = query.one_or_none()
            if device is None:
                raise
    device = _lock_device(device.id)
    if now >= aware(device.last_seen_at):
        device.last_seen_at, device.last_station_id = now, station_id
    report = dict(firmware_version=firmware_version, settings=settings, capabilities=capabilities,
                  adapter=adapter, pnp_instance_id_sha256=pnp_instance_id_sha256)
    state = ClinicDeviceState(device_id=device.id, station_id=station_id, reported_at=now,
                              sha256=_digest(dict(report, device_type=device_type, serial=serial)), **report)
    db.session.add(state)
    db.session.flush()
    link_import_source(device)
    return device, state


def derive_station_key(master_secret, station_id, key_version):
    if not isinstance(master_secret, bytes) or len(master_secret) < 32:
        raise DeviceManagementError("invalid", "master secret must be at least 32 bytes")
    return hmac.digest(master_secret, f"ploudrli-device-job-key-v1\n{station_id}\n{key_version}".encode(), "sha256")

def sign_job(key, **fields):
    raw = ["ploudrli-device-job-v1", *(fields[name] for name in _WIRE_FIELDS)]
    if any(not isinstance(value, str) or not value or "\n" in value or "\r" in value for value in raw):
        raise DeviceManagementError("invalid", "job signature fields")
    return hmac.digest(key, "\n".join(raw).encode("utf-8"), "sha256").hex()


def verify_job_wire(key, wire, *, station_id, device_type, serial, now):
    """Reference check for the device service; claim payload must also match its digest."""
    try:
        fields = {name: wire[name] for name in _WIRE_FIELDS}
        expiry = datetime.strptime(fields["expires_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        return (fields["expires_at"] == stamp(expiry) and aware(now) < expiry
                and (fields["station_id"], fields["device_type"], fields["serial"]) == (station_id, device_type, serial)
                and fields["kind"] in JOB_KINDS and _matches(_SHA, fields["payload_sha256"])
                and hmac.compare_digest(sign_job(key, **fields), wire["signature"]))
    except (DeviceManagementError, KeyError, TypeError, ValueError):
        return False


def _cipher():
    try:
        lines = Path(os.environ["PLOUDRLI_DEVICE_SECRET_KEY_FILE"]).read_bytes().splitlines()
        return MultiFernet([Fernet(line.strip()) for line in lines if line.strip()])
    except (KeyError, OSError, ValueError, TypeError):
        raise DeviceManagementError("unavailable", "device secret store") from None

def set_encryption_password(device_id, password, actor_user_id, *, now=None):
    if not _author_code(password):
        raise DeviceManagementError("invalid", "encryption password")
    _lock_device(device_id)
    row = db.session.get(ClinicDeviceSecret, device_id)
    revision = row.revision + 1 if row else 1
    ciphertext = _cipher().encrypt(json.dumps([device_id, revision, password]).encode("utf-8"))
    if row is None:
        row = ClinicDeviceSecret(device_id=device_id)
        db.session.add(row)
    row.revision, row.ciphertext, row.set_by, row.set_at = revision, ciphertext, actor_user_id, aware(now) or utcnow()
    db.session.flush()
    return revision

def get_encryption_password(device_id):
    """Internal secret read for an authorised claim or decoder."""
    row = db.session.get(ClinicDeviceSecret, device_id)
    if row is None:
        return None
    try:
        bound_device, revision, password = json.loads(_cipher().decrypt(row.ciphertext))
        if (bound_device, revision) == (device_id, row.revision) and _author_code(password):
            return password
    except (InvalidToken, ValueError, TypeError):
        pass
    raise DeviceManagementError("unavailable", "device secret integrity")


def _jobs(device_id):
    return ClinicDeviceJob.query.filter_by(device_id=device_id)

def _firmware(device, package_id):
    package = db.session.get(ClinicFirmwarePackage, package_id) if package_id else None
    if not package or (package.device_type, package.status) != (device.device_type, "approved") or not package.lab_evidence_ref:
        raise DeviceManagementError("forbidden", "firmware package lacks approval or lab evidence")
    return package

def _require_reconciled(device_id):
    unknown = _jobs(device_id).filter_by(status="UNKNOWN").order_by(ClinicDeviceJob.finished_at.desc()).first()
    if unknown and not _jobs(device_id).filter_by(kind="read_state", status="DONE").join(
        ClinicDeviceState, ClinicDeviceJob.after_state_id == ClinicDeviceState.id,
    ).filter(ClinicDeviceState.reported_at > unknown.finished_at).first():
        raise DeviceManagementError("conflict", "device state requires reconciliation")

def write_begun(job):
    """The station may write once its backup was accepted; the job can then no longer be withdrawn."""
    return job.status == "CLAIMED" and job.kind != "read_state" and job.before_state_id is not None

def _enqueue_recovery(device_id, now):
    """Replace any pending read with a fresh one, so that only a later report reconciles."""
    pending = _jobs(device_id).filter_by(kind="read_state").filter(_LIVE).one_or_none()
    if pending:
        pending.status, pending.finished_at = "CANCELLED", now
    db.session.flush()
    return enqueue_job(device_id, "read_state", now=now)

def _mark_unknown(job, now):
    """Outcome of a begun write is open: keep the backup reference and ask for the actual state."""
    job.status, job.finished_at, job.result = "UNKNOWN", now, {"outcome": "unknown"}
    db.session.flush()
    return _enqueue_recovery(job.device_id, now)

def _reopen(job):
    job.status = "OPEN"
    job.claimed_at = job.lease_until = job.before_state_id = None

def _refresh_job(job, now):
    """Apply expiry. Returns the recovery job if a begun write became UNKNOWN."""
    if write_begun(job) and now >= min(aware(job.lease_until), aware(job.expires_at)):
        return _mark_unknown(job, now)
    if job.status in ("OPEN", "CLAIMED") and now >= aware(job.expires_at):
        job.status, job.finished_at = "EXPIRED", now
    elif job.status == "CLAIMED" and now >= aware(job.lease_until):
        _reopen(job)
    return None

def settle_writes(device_id, now):
    """Apply expiry to claimed writes. Returns (lost job, recovery job) pairs for the caller's audit."""
    _lock_device(device_id)
    claimed = _jobs(device_id).filter(ClinicDeviceJob.kind != "read_state", ClinicDeviceJob.status == "CLAIMED")
    return [(job, recovery) for job in claimed.all() if (recovery := _refresh_job(job, now))]

def release_station_claims(station_id, now):
    """Withdraw a station's claims (key rotation). Returns (lost job, recovery job) pairs."""
    lost = []
    for job in ClinicDeviceJob.query.filter_by(station_id=station_id, status="CLAIMED").all():
        job, _ = _locked_job(job.id)
        if job.status != "CLAIMED":
            continue
        recovery = _mark_unknown(job, now) if write_begun(job) else _refresh_job(job, now)
        if recovery:
            lost.append((job, recovery))
        elif job.status == "CLAIMED":
            _reopen(job)
    return lost


def enqueue_job(device_id, kind, *, desired_revision=None, expected_settings=None, firmware_package_id=None,
                payload_sha256=None, created_by=None, now=None, ttl=timedelta(hours=24), encryption_ready=False):
    now = aware(now) or utcnow()
    expires = (now + ttl).replace(microsecond=0)
    if kind not in JOB_KINDS or expires <= now or (payload_sha256 is not None and not _matches(_SHA, payload_sha256)):
        raise DeviceManagementError("invalid", "job")
    if kind == "apply_settings":
        if type(desired_revision) is not int or desired_revision <= 0 or not validate_settings(expected_settings):
            raise DeviceManagementError("invalid", "settings job requires version and settings")
        if expected_settings.get("recording_encryption", {}).get("enabled") and encryption_ready is not True:
            raise DeviceManagementError("forbidden", "recording encryption awaits lab validation")
    elif desired_revision is not None or expected_settings is not None:
        raise DeviceManagementError("invalid", "unexpected settings")
    if (kind == "update_firmware") != bool(firmware_package_id):
        raise DeviceManagementError("invalid", "firmware package")
    device = _lock_device(device_id)
    if kind != "read_state":
        settle_writes(device_id, now)
        _require_reconciled(device_id)
        if device.status != "active":
            raise DeviceManagementError("forbidden", "inactive device")
    if kind == "update_firmware":
        _firmware(device, firmware_package_id)
    digest = payload_sha256 or _digest({"desired_revision": desired_revision, "settings": expected_settings,
                                        "firmware_package_id": firmware_package_id})
    live = _jobs(device_id).filter_by(kind=kind).filter(_LIVE).one_or_none()
    if live:
        _refresh_job(live, now)
        if live.status in ("OPEN", "CLAIMED"):
            if (live.desired_revision, live.payload_sha256, live.expected_settings, live.firmware_package_id) == (
                desired_revision, digest, expected_settings, firmware_package_id,
            ):
                return live
            if kind != "apply_settings" or live.status != "OPEN":
                raise DeviceManagementError("conflict", "device job already in flight")
            if live.desired_revision > desired_revision:
                raise DeviceManagementError("conflict", "stale settings version")
            live.status, live.finished_at = "CANCELLED", now
        db.session.flush()
    job = ClinicDeviceJob(device_id=device_id, kind=kind, desired_revision=desired_revision, payload_sha256=digest,
                          expected_settings=expected_settings, firmware_package_id=firmware_package_id,
                          created_by=created_by, created_at=now, expires_at=expires)
    db.session.add(job)
    db.session.flush()
    return job

def _locked_job(job_id):
    job = db.session.get(ClinicDeviceJob, job_id)
    if job is None:
        raise DeviceManagementError("not_found", "job")
    device = _lock_device(job.device_id)
    db.session.refresh(job)
    return job, device


def claim_job(job_id, station_id, claim_key, *, now=None, lease=timedelta(minutes=2)):
    now = aware(now) or utcnow()
    station = _station(station_id)
    job, device = _locked_job(job_id)
    if not _matches(_SERIAL, claim_key) or lease <= timedelta(0):
        raise DeviceManagementError("invalid", "claim")
    _refresh_job(job, now)
    if (device.last_station_id != station_id or not timedelta(0) <= now - aware(device.last_seen_at) <= timedelta(minutes=5)):
        raise DeviceManagementError("forbidden", "device is not present at this station")
    if job.status == "CLAIMED" and (job.station_id, job.claim_key) == (station_id, claim_key):
        return job
    claim = _digest([station_id, claim_key])
    if job.status != "OPEN" or claim in job.claim_history:
        raise DeviceManagementError("conflict", "claim lease")
    if job.kind != "read_state":
        settle_writes(device.id, now)
        _require_reconciled(device.id)
        if device.status != "active":
            raise DeviceManagementError("forbidden", "inactive device")
        if _jobs(device.id).filter(ClinicDeviceJob.kind != "read_state", ClinicDeviceJob.id != job.id,
                                   ClinicDeviceJob.status == "CLAIMED").first():
            raise DeviceManagementError("conflict", "another write holds the device lease")
    if job.kind == "update_firmware":
        if not station.firmware_allowed:
            raise DeviceManagementError("forbidden", "firmware disabled at this station")
        _firmware(device, job.firmware_package_id)
    job.status, job.station_id, job.claim_key = "CLAIMED", station_id, claim_key
    job.claim_history = [*job.claim_history, claim]
    job.claimed_at, job.lease_until = now, min(now + lease, aware(job.expires_at))
    db.session.flush()
    return job


def _leased(job, station_id, claim_key, now):
    if ((job.status, job.station_id, job.claim_key) != ("CLAIMED", station_id, claim_key)
            or not aware(job.claimed_at) <= now < aware(job.lease_until)):
        raise DeviceManagementError("conflict", "job lease")

def _job_state(job, state_id, now):
    state = db.session.get(ClinicDeviceState, state_id) if state_id else None
    if (not state or (state.device_id, state.station_id) != (job.device_id, job.station_id)
            or not aware(job.claimed_at) <= aware(state.reported_at) <= now):
        raise DeviceManagementError("conflict", "fresh job state required")
    return state

def save_job_backup(job_id, station_id, claim_key, state_id, *, now=None):
    now = aware(now) or utcnow()
    _station(station_id)
    job, _ = _locked_job(job_id)
    _leased(job, station_id, claim_key, now)
    if job.kind == "read_state" or job.before_state_id not in (None, state_id):
        raise DeviceManagementError("conflict", "job backup")
    before = _job_state(job, state_id, now)
    if job.expected_settings and any(not before.capabilities.get(key) for key in job.expected_settings):
        raise DeviceManagementError("forbidden", "device lacks a requested capability")
    job.before_state_id = before.id
    return job

def finish_job(job_id, station_id, claim_key, result_key, outcome, *, after_state_id=None, now=None):
    now = aware(now) or utcnow()
    _station(station_id)
    job, device = _locked_job(job_id)
    if not _matches(_SERIAL, result_key) or not isinstance(outcome, str) or outcome not in OUTCOMES:
        raise DeviceManagementError("invalid", "job result")
    if (job.station_id, job.claim_key, job.result_key) == (station_id, claim_key, result_key):
        if (job.result, job.after_state_id) != ({"outcome": outcome}, after_state_id):
            raise DeviceManagementError("conflict", "result key reused")
        return job
    _leased(job, station_id, claim_key, now)
    status = OUTCOMES[outcome]
    verified_write = job.kind != "read_state" and outcome not in ("refused", "unknown")
    after = _job_state(job, after_state_id, now) if after_state_id or status == "DONE" or verified_write else None
    if verified_write:
        if not job.before_state_id:
            raise DeviceManagementError("conflict", "job backup required")
        before = _job_state(job, job.before_state_id, now)
        if (aware(after.reported_at) < aware(before.reported_at)
                or (outcome != "unchanged" and aware(after.reported_at) == aware(before.reported_at))
                or (outcome in ("unchanged", "failed") and before.sha256 != after.sha256)):
            raise DeviceManagementError("conflict", "invalid readback evidence")
        if status == "DONE" and job.kind == "apply_settings" and any(
            not after.capabilities.get(key) or any(after.settings.get(key, {}).get(field) != value for field, value in values.items())
            for key, values in job.expected_settings.items()
        ):
            raise DeviceManagementError("conflict", "settings readback differs from the job")
        if (status == "DONE" and job.kind == "update_firmware"
                and after.firmware_version != _firmware(device, job.firmware_package_id).version):
            raise DeviceManagementError("conflict", "firmware readback differs from the job")
    job.status, job.finished_at, job.result_key = status, now, result_key
    job.after_state_id, job.result = after_state_id, {"outcome": outcome}
    db.session.flush()
    if status == "UNKNOWN" and job.kind != "read_state":
        _enqueue_recovery(device.id, now)
    return job
