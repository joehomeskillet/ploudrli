"""Typed device operations. Authenticated, authorised callers own the transaction and audit."""

import hashlib
import hmac
import json
import logging
import os
import re
from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import validates

from src.database import db
from src.models import User

from .agent_channel import AgentChannelError, _uid, aware, stamp, utcnow
from .author_aliases import ClinicAuthorAlias
from .device_import_guard import install as install_import_guard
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
# A station counts as having the device connected while its own latest report is this fresh.
PRESENT = timedelta(minutes=5)
# OQ-8: unanswered automatic jobs of one preset revision are retried at most this often, with doubling pauses.
_AUTO_ATTEMPTS = 3
_AUTO_BACKOFF = timedelta(minutes=15)
# N1: a write permit holds the import source at most this long after its lease ended. The default is far
# longer than any lease or write; a shorter value than the minimum could release a source during a write.
IMPORT_HOLD_ENV = "PLOUDRLI_DEVICE_IMPORT_HOLD_MINUTES"
IMPORT_HOLD_DEFAULT, IMPORT_HOLD_MIN, IMPORT_HOLD_MAX = 60, 15, 24 * 60
# Columns added after the first release of these tables; create_tables adds them to an existing table.
_ADDED_COLUMNS = {
    "clinic_device_state": (("confirmed_at", "TIMESTAMP WITH TIME ZONE"), ("lease_id", "VARCHAR(36)")),
    "clinic_device_job": (("trigger", "VARCHAR(8)"), ("lease_id", "VARCHAR(36)"), ("lease_key_version", "INTEGER"),
                          ("import_guard_root_id", "VARCHAR(128)"), ("claim_request_sha256", "VARCHAR(64)"),
                          ("result_request_sha256", "VARCHAR(64)"), ("import_guard_until", "TIMESTAMP WITH TIME ZONE")),
}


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


class ClinicDeviceStationBinding(db.Model):
    """Administrative permission for one station to serve one device. A device report is presence, not permission."""
    __tablename__ = "clinic_device_station_binding"
    id = _id()
    device_id = _ref("device", nullable=False, index=True)
    station_id = _ref("device_station", nullable=False)
    valid_from = _time(nullable=False)
    valid_to = _time()
    created_by = _user(nullable=False)
    __table_args__ = (
        db.CheckConstraint("valid_to >= valid_from", name="ck_clinic_device_station_binding_period"),
        db.Index("uq_clinic_device_station_binding_current", "device_id", "station_id", unique=True,
                 sqlite_where=_CURRENT, postgresql_where=_CURRENT),
    )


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
    # The same content reported again by the same station only moves this mark; reported_at stays the original time.
    confirmed_at = _time()
    # Set when the state is the read-back of a claimed job (its lease), never for a periodic report.
    lease_id = db.Column(db.String(36))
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
    trigger = db.Column(db.String(8))
    # One generation per claim: the result and every write permit name it, together with the key version.
    lease_id = db.Column(db.String(36))
    lease_key_version = db.Column(db.Integer)
    import_guard_root_id = db.Column(db.String(128))
    import_guard_until = _time()
    claim_request_sha256 = db.Column(db.String(64))
    result_request_sha256 = db.Column(db.String(64))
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
    tables = (ClinicDeviceStation, ClinicDeviceProfile, ClinicDevice, ClinicDeviceAssignment, ClinicDeviceStationBinding,
              ClinicDeviceState, ClinicFirmwarePackage, ClinicDeviceJob)
    db.metadata.create_all(bind=target, tables=[model.__table__ for model in tables], checkfirst=True)
    add_missing_columns(target)
    with target.begin() as conn:
        install_import_guard(conn)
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


def add_missing_columns(bind):
    """Add the later nullable columns to tables created before them. Idempotent; adds, never drops."""
    added = []
    with bind.begin() as conn:
        inspector = db.inspect(conn)
        for table, columns in _ADDED_COLUMNS.items():
            if not inspector.has_table(table):
                continue
            have = {column["name"] for column in inspector.get_columns(table)}
            for name, sql_type in columns:
                if name not in have:
                    conn.exec_driver_sql(f'ALTER TABLE {table} ADD COLUMN "{name}" {sql_type}')
                    added.append(f"{table}.{name}")
    return added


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
    """Validate the closed JSON schema. Existing devices may report encryption enabled."""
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
        if (kind == "recording_encryption" and values.keys() == {"enabled"}
                and type(values["enabled"]) is bool and (reported or not values["enabled"])):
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
                 firmware_version=None, pnp_instance_id_sha256=None, now=None, lease_id=None):
    """Store a report. Unchanged content from the same station is merged; a job read-back is always new."""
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
    already_bound = ClinicDeviceStationBinding.query.filter_by(device_id=device.id, valid_to=None).first()
    if now >= aware(device.last_seen_at) and (already_bound is None or station_bound(device.id, station_id)):
        device.last_seen_at, device.last_station_id = now, station_id
    report = dict(firmware_version=firmware_version, settings=settings, capabilities=capabilities,
                  adapter=adapter, pnp_instance_id_sha256=pnp_instance_id_sha256)
    digest = _digest(dict(report, device_type=device_type, serial=serial))
    latest = latest_state(device.id, station_id)
    if lease_id is None and latest is not None and latest.sha256 == digest and now >= _seen(latest):
        latest.confirmed_at = now
        db.session.flush()
        return device, latest
    state = ClinicDeviceState(device_id=device.id, station_id=station_id, reported_at=now, sha256=digest,
                              lease_id=lease_id, **report)
    db.session.add(state)
    db.session.flush()
    link_import_source(device)
    return device, state


def latest_state(device_id, station_id):
    """The newest report of this device from this station."""
    return ClinicDeviceState.query.filter_by(device_id=device_id, station_id=station_id).order_by(
        ClinicDeviceState.reported_at.desc(), ClinicDeviceState.id.desc()).first()

def _seen(state):
    return aware(state.confirmed_at or state.reported_at)

def present_at(device_id, station_id, now):
    """Presence: the station itself reported the device within PRESENT. Presence grants nothing."""
    state = latest_state(device_id, station_id)
    return state is not None and timedelta(0) <= aware(now) - _seen(state) <= PRESENT

def _binding(device_id, station_id):
    return ClinicDeviceStationBinding.query.filter_by(device_id=device_id, station_id=station_id, valid_to=None)

def station_bound(device_id, station_id):
    return _binding(device_id, station_id).first() is not None

def require_station_access(device_id, station_id, now, *, presence=True):
    """Object permission from the administrative binding; presence only selects where the device is now."""
    if not station_bound(device_id, station_id):
        raise DeviceManagementError("forbidden", "station is not bound to this device")
    if presence and not present_at(device_id, station_id, now):
        raise DeviceManagementError("forbidden", "device is not present at this station")


def bind_station(device_id, station_id, actor_user_id, *, now=None):
    """Allow one station to serve one device (administration only)."""
    now = aware(now) or utcnow()
    _lock_device(device_id)
    if db.session.get(ClinicDeviceStation, station_id) is None:
        raise DeviceManagementError("not_found", "device station")
    row = _binding(device_id, station_id).one_or_none()
    if row is None:
        row = ClinicDeviceStationBinding(device_id=device_id, station_id=station_id, valid_from=now,
                                         created_by=actor_user_id)
        db.session.add(row)
        db.session.flush()
    return row


def unbind_station(device_id, station_id, *, now=None):
    """Hand the device over: end the binding and settle that station's claims first.

    A begun write becomes UNKNOWN with a read_state job; an unbegun claim is released.
    Returns (lost job, recovery job) pairs for the caller's audit.
    """
    now = aware(now) or utcnow()
    _lock_device(device_id)
    row = _binding(device_id, station_id).one_or_none()
    if row is None:
        return []
    row.valid_to = max(now, aware(row.valid_from))
    lost = []
    for job in _jobs(device_id).filter_by(station_id=station_id, status="CLAIMED").all():
        if write_begun(job):
            lost.append((job, _mark_unknown(job, now)))
        else:
            _reopen(job)
    db.session.flush()
    return lost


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


def import_hold():
    """Configured hold of an import reservation after its lease; an unusable value means the default."""
    raw = os.environ.get(IMPORT_HOLD_ENV, "").strip()
    if not raw:
        return timedelta(minutes=IMPORT_HOLD_DEFAULT)
    if re.fullmatch(r"[0-9]{1,5}", raw) and IMPORT_HOLD_MIN <= int(raw) <= IMPORT_HOLD_MAX:
        return timedelta(minutes=int(raw))
    logging.getLogger(__name__).warning("%s is not within %s..%s minutes; using %s", IMPORT_HOLD_ENV,
                                        IMPORT_HOLD_MIN, IMPORT_HOLD_MAX, IMPORT_HOLD_DEFAULT)
    return timedelta(minutes=IMPORT_HOLD_DEFAULT)


def reserve_import(job, root):
    """Hold the import source for this write until its outcome is known, but not without a time limit."""
    job.import_guard_root_id = root
    job.import_guard_until = aware(job.lease_until) + import_hold()


def release_import(job):
    """End the reservation only. The job outcome and the need to reconcile the device stay as they are."""
    job.import_guard_root_id = job.import_guard_until = None


def expire_import_reservations(now):
    """Release reservations past their time limit. Returns (released job, recovery job or None) pairs.

    A claimed write whose lease is long over becomes UNKNOWN first, so the next write still needs a
    fresh read of the device. Rows reserved before the limit existed get one from their lease or end.
    """
    due = ClinicDeviceJob.query.filter(
        ClinicDeviceJob.import_guard_root_id.is_not(None),
        db.or_(ClinicDeviceJob.import_guard_until.is_(None), ClinicDeviceJob.import_guard_until <= now),
    ).order_by(ClinicDeviceJob.device_id, ClinicDeviceJob.id).all()
    released = []
    for row in due:
        job, _ = _locked_job(row.id)
        if job.import_guard_root_id is None:
            continue
        if job.import_guard_until is None:
            job.import_guard_until = aware(job.finished_at or job.lease_until or job.created_at) + import_hold()
        if aware(job.import_guard_until) > now:
            continue
        recovery = _refresh_job(job, now) if job.status == "CLAIMED" else None
        release_import(job)
        released.append((job, recovery))
    db.session.flush()
    return released


def job_payload(kind, *, desired_revision=None, settings=None, package=None):
    """The secret-free claim payload of a job. Its canonical digest is the job's payload_sha256."""
    if kind == "read_state":
        return {"desired_revision": None, "firmware_package_id": None, "settings": None}
    if kind == "apply_settings":
        return {"desired_revision": desired_revision, "settings": settings}
    return {"desired_revision": desired_revision or 0, "package_id": package.id, "version": package.version,
            "sha256": package.sha256, "size": int(package.size)}


def auto_blocked(device_id, desired_revision, now):
    """OQ-8 (plan § 3.3): no automatic job for a revision after a failed, partial or unknown attempt.

    A later DONE job of the revision lifts the block. Unanswered attempts (expired or cancelled)
    are retried at most _AUTO_ATTEMPTS times, each
    pause twice the previous one, then the revision waits for «Erneut übertragen» or a new revision.
    """
    rows = _jobs(device_id).filter_by(kind="apply_settings", desired_revision=desired_revision).filter(
        ClinicDeviceJob.status.notin_(("OPEN", "CLAIMED"))).order_by(
        ClinicDeviceJob.finished_at, ClinicDeviceJob.created_at).all()
    done = [index for index, row in enumerate(rows) if row.status == "DONE"]
    rows = rows[done[-1] + 1:] if done else rows
    if any(row.status in ("FAILED", "UNKNOWN") for row in rows):
        return True
    unanswered = [row for row in rows if row.trigger == "auto"]
    if len(unanswered) >= _AUTO_ATTEMPTS:
        return True
    return bool(unanswered) and aware(now) < aware(unanswered[-1].finished_at) + _AUTO_BACKOFF * 2 ** (len(unanswered) - 1)


def enqueue_job(device_id, kind, *, desired_revision=None, expected_settings=None, firmware_package_id=None,
                payload_sha256=None, created_by=None, now=None, ttl=timedelta(hours=24)):
    """Open a job. The payload digest is computed here and never covers a secret (a mismatching one is refused)."""
    now = aware(now) or utcnow()
    expires = (now + ttl).replace(microsecond=0)
    if kind not in JOB_KINDS or expires <= now or (payload_sha256 is not None and not _matches(_SHA, payload_sha256)):
        raise DeviceManagementError("invalid", "job")
    if kind == "apply_settings":
        if type(desired_revision) is not int or desired_revision <= 0 or not validate_settings(expected_settings):
            raise DeviceManagementError("invalid", "settings job requires version and settings")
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
    package = _firmware(device, firmware_package_id) if kind == "update_firmware" else None
    digest = _digest(job_payload(kind, desired_revision=desired_revision, settings=expected_settings, package=package))
    if payload_sha256 is not None and payload_sha256 != digest:
        raise DeviceManagementError("invalid", "payload digest must cover the secret-free payload")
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
                          created_by=created_by, created_at=now, expires_at=expires,
                          trigger="manual" if created_by else "auto")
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


def claim_job(job_id, station_id, claim_key, *, now=None, lease=timedelta(minutes=2), request_sha256=None):
    """Claim under the device lock. Each claim opens a new lease generation bound to the station key version."""
    now = aware(now) or utcnow()
    station = _station(station_id)
    job, device = _locked_job(job_id)
    if (not _matches(_SERIAL, claim_key) or lease <= timedelta(0)
            or (request_sha256 is not None and not _matches(_SHA, request_sha256))):
        raise DeviceManagementError("invalid", "claim")
    _refresh_job(job, now)
    if not present_at(device.id, station_id, now):
        raise DeviceManagementError("forbidden", "device is not present at this station")
    if job.status == "CLAIMED" and (job.station_id, job.claim_key) == (station_id, claim_key):
        if request_sha256 is not None and job.claim_request_sha256 != request_sha256:
            raise DeviceManagementError("conflict", "claim key reused")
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
    job.lease_id, job.lease_key_version = _uid(), station.key_version
    job.claim_request_sha256 = request_sha256
    db.session.flush()
    return job


def _leased(job, station_id, claim_key, now, *, lease_id=None):
    station = _station(station_id)
    if ((job.status, job.station_id, job.claim_key) != ("CLAIMED", station_id, claim_key)
            or not aware(job.claimed_at) <= now < aware(job.lease_until)
            or (lease_id is not None and lease_id != job.lease_id)
            or job.lease_key_version not in (None, station.key_version)):
        raise DeviceManagementError("conflict", "job lease")

def check_lease(job, station_id, lease_id, now):
    """The caller's lease generation is the current, unexpired one under the current station key."""
    if not lease_id:
        raise DeviceManagementError("conflict", "job lease")
    _leased(job, station_id, job.claim_key, aware(now), lease_id=lease_id)

def _job_state(job, state_id, now, *, backup=False):
    """A state of this device from the claiming station; a backup may be the report the claim was based on."""
    state = db.session.get(ClinicDeviceState, state_id) if state_id else None
    earliest = aware(job.claimed_at) - (PRESENT if backup else timedelta(0)) if job.claimed_at else None
    seen = (_seen(state) if backup else aware(state.reported_at)) if state else None
    if (not state or earliest is None or (state.device_id, state.station_id) != (job.device_id, job.station_id)
            or aware(state.reported_at) > now or not earliest <= seen):
        raise DeviceManagementError("conflict", "fresh job state required")
    return state

def save_job_backup(job_id, station_id, claim_key, state_id, *, now=None):
    now = aware(now) or utcnow()
    _station(station_id)
    job, _ = _locked_job(job_id)
    _leased(job, station_id, claim_key, now)
    if job.kind == "read_state" or job.before_state_id not in (None, state_id):
        raise DeviceManagementError("conflict", "job backup")
    before = _job_state(job, state_id, now, backup=True)
    if job.expected_settings and any(not before.capabilities.get(key) for key in job.expected_settings):
        raise DeviceManagementError("forbidden", "device lacks a requested capability")
    job.before_state_id = before.id
    return job

def finish_job(job_id, station_id, claim_key, result_key, outcome, *, after_state_id=None, now=None,
               lease_id=None, results=None, request_sha256=None):
    """Finish the current lease. ``results`` keeps the status of each setting; a replay must repeat the request."""
    now = aware(now) or utcnow()
    _station(station_id)
    job, device = _locked_job(job_id)
    if not _matches(_SERIAL, result_key) or not isinstance(outcome, str) or outcome not in OUTCOMES:
        raise DeviceManagementError("invalid", "job result")
    if (job.station_id, job.claim_key, job.result_key) == (station_id, claim_key, result_key):
        if ((job.result or {}).get("outcome"), job.after_state_id) != (outcome, after_state_id) or (
                request_sha256 is not None and job.result_request_sha256 != request_sha256):
            raise DeviceManagementError("conflict", "result key reused")
        return job
    _leased(job, station_id, claim_key, now, lease_id=lease_id)
    status = OUTCOMES[outcome]
    verified_write = job.kind != "read_state" and outcome not in ("refused", "unknown")
    after = _job_state(job, after_state_id, now) if after_state_id or status == "DONE" or verified_write else None
    if verified_write:
        if not job.before_state_id:
            raise DeviceManagementError("conflict", "job backup required")
        before = _job_state(job, job.before_state_id, now, backup=True)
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
    job.after_state_id = after_state_id
    job.result = {"outcome": outcome, **({"results": list(results)} if results is not None else {})}
    job.result_request_sha256 = request_sha256
    if status != "UNKNOWN":
        release_import(job)
    if job.kind == "read_state" and status == "DONE" and after.lease_id == job.lease_id:
        for uncertain in _jobs(device.id).filter(ClinicDeviceJob.status == "UNKNOWN",
                ClinicDeviceJob.finished_at < after.reported_at, ClinicDeviceJob.import_guard_root_id.is_not(None)):
            release_import(uncertain)
    db.session.flush()
    if status == "UNKNOWN" and job.kind != "read_state":
        _enqueue_recovery(device.id, now)
    return job
