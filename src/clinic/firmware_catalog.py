import hashlib
import hmac
import json
import re
import tempfile
from datetime import datetime
from pathlib import Path
from sqlite3 import Connection
from typing import BinaryIO, cast

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Query

from src.clinic.presets import SYSTEM_SCOPE_ID, ClinicPreset
from src.database import db
from src.services.storage import StorageService, get_storage_service

_PREFIX = "firmware:"
_DEVICE_TYPE = re.compile(r"[A-Z0-9][A-Z0-9._-]*")
_VERSION = re.compile(r"[0-9]+(?:\.[0-9]+)*")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_CHUNK_BYTES = 64 * 1024
MAX_PACKAGE_BYTES = 64 * 1024 * 1024
PACKAGE_STATUSES = ("draft", "approved", "withdrawn")


class RevisionConflict(Exception):
    pass


def normalize_device_type(value: object) -> str | None:
    if not isinstance(value, str) or not value.isascii():
        return None
    key = value.strip().upper()
    return key if len(key) <= 64 - len(_PREFIX) and _DEVICE_TYPE.fullmatch(key) else None


def normalize_version(value: object) -> str | None:
    if not isinstance(value, str) or not value.isascii():
        return None
    version = value.strip()
    return version if len(version) <= 64 and _VERSION.fullmatch(version) else None


def _system_presets() -> Query:
    return db.session.query(ClinicPreset).filter_by(scope="system", scope_id=SYSTEM_SCOPE_ID)


def list_targets() -> dict[str, dict]:
    rows = _system_presets().with_entities(ClinicPreset.key, ClinicPreset.value_json)
    targets = {}
    for key, value_json in rows.filter(ClinicPreset.key.startswith(_PREFIX)):
        device_type = key.removeprefix(_PREFIX)
        targets[device_type] = {**json.loads(value_json), "device_type": device_type}
    return targets


def set_target(device_type: str, target_version: object, expected_version: object) -> dict:
    key_type = normalize_device_type(device_type)
    target = normalize_version(target_version)
    if key_type is None or target is None or type(expected_version) is not int or expected_version < 0:
        raise ValueError("Invalid device type, target version, or expected revision")

    key = f"{_PREFIX}{key_type}"
    value = {"target_version": target, "version": expected_version + 1}
    value_json = json.dumps(value)
    connection = db.session.connection()
    if connection.dialect.name == "sqlite":
        driver = cast(Connection, connection.connection.driver_connection)
        if not driver.in_transaction:
            connection.exec_driver_sql("BEGIN IMMEDIATE")

    query = _system_presets().filter_by(key=key)
    raw_value = query.with_entities(ClinicPreset.value_json)
    conflict = f"Firmware target revision changed for {key_type}"
    if expected_version == 0:
        savepoint = db.session.begin_nested()
        try:
            with savepoint:
                db.session.add(ClinicPreset(scope="system", scope_id=SYSTEM_SCOPE_ID, key=key, value_json=value_json))
                db.session.flush()
        except IntegrityError as exc:
            if raw_value.scalar() is None:
                raise
            raise RevisionConflict(conflict) from exc
    else:
        original = raw_value.scalar()
        if original is None or json.loads(original)["version"] != expected_version:
            raise RevisionConflict(conflict)
        if query.filter_by(value_json=original).update({ClinicPreset.value_json: value_json}) != 1:
            raise RevisionConflict(conflict)
    return {"device_type": key_type, **value}


def _numeric_version(version: str) -> tuple[int, ...]:
    parts = [int(part) for part in version.split(".")]
    while parts and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def compare(item: dict, targets: dict) -> dict:
    device_type = normalize_device_type(item.get("device_type"))
    firmware = normalize_version(item.get("firmware_version"))
    target = normalize_version(targets.get(device_type, {}).get("target_version")) if device_type else None
    status = "unknown"
    if firmware is not None and target is not None:
        observed, desired = _numeric_version(firmware), _numeric_version(target)
        status = "older" if observed < desired else "newer" if observed > desired else "equal"
    return {
        "source_id": item.get("source_id"),
        "root_id": item.get("root_id"),
        "snapshot_version": item.get("snapshot_version"),
        "device_type": device_type,
        "firmware_version": firmware,
        "target_version": target,
        "comparison_status": status,
    }


def _clean_text(value: object, what: str, *, max_len: int = 1024) -> str:
    if not isinstance(value, str):
        raise _error("invalid", what)
    cleaned = value.strip()
    if not 1 <= len(cleaned) <= max_len or not cleaned.isprintable():
        raise _error("invalid", what)
    return cleaned


def _clean_sha256(value: object) -> str:
    if not isinstance(value, str):
        raise _error("invalid", "sha256")
    cleaned = value.strip().lower()
    if _SHA256.fullmatch(cleaned) is None:
        raise _error("invalid", "sha256")
    return cleaned


def _error(code: str, message: str):
    from src.clinic.device_management import DeviceManagementError

    return DeviceManagementError(code, message)


def _package_storage_key(sha256_hex: str) -> str:
    return f"clinic/firmware/v1/{sha256_hex}"


def _verify_stored_blob(local_path: str, expected_size: int, expected_sha256: str) -> bool:
    hasher = hashlib.sha256()
    size = 0
    try:
        with open(local_path, "rb") as stream:
            while chunk := stream.read(_CHUNK_BYTES):
                size += len(chunk)
                hasher.update(chunk)
    except OSError:
        return False
    return size == expected_size and hmac.compare_digest(hasher.hexdigest(), expected_sha256)


def serialize_package(pkg) -> dict:
    from src.clinic import agent_channel

    return {
        "package_id": pkg.id,
        "device_type": pkg.device_type,
        "version": pkg.version,
        "sha256": pkg.sha256,
        "size": pkg.size,
        "origin": pkg.origin,
        "status": pkg.status,
        "uploaded_by": pkg.uploaded_by,
        "approved_by": pkg.approved_by,
        "approved_at": agent_channel.stamp(pkg.approved_at) if pkg.approved_at is not None else None,
        "lab_evidence_ref": pkg.lab_evidence_ref,
    }


def cleanup_unreferenced_storage(storage_ref: str | None, *, storage: StorageService | None = None) -> None:
    if not storage_ref:
        return
    from src.clinic.device_management import ClinicFirmwarePackage

    if ClinicFirmwarePackage.query.filter_by(storage_ref=storage_ref).first() is None:
        (storage or get_storage_service()).delete(storage_ref, missing_ok=True)


def register_package(
    stream: BinaryIO,
    *,
    device_type: object,
    version: object,
    origin: object,
    actor_user_id: int,
    expected_sha256: object = None,
    max_bytes: int | None = None,
    storage: StorageService | None = None,
):
    """Stream, hash, validate and store a firmware package as a draft."""
    from src.clinic.device_management import ClinicFirmwarePackage

    norm_type = normalize_device_type(device_type)
    norm_version = normalize_version(version)
    if norm_type is None or norm_version is None:
        raise _error("invalid", "device_type or version")
    clean_origin = _clean_text(origin, "origin")
    clean_expected = _clean_sha256(expected_sha256) if expected_sha256 is not None else None
    limit = MAX_PACKAGE_BYTES if max_bytes is None else max_bytes
    if type(limit) is not int or limit <= 0:
        raise _error("invalid", "max_bytes")

    with tempfile.TemporaryDirectory(prefix="clinic-firmware-") as tmp_dir:
        tmp_path = Path(tmp_dir) / "package.bin"
        hasher = hashlib.sha256()
        size = 0
        with tmp_path.open("wb") as out:
            while True:
                chunk = stream.read(_CHUNK_BYTES)
                if not chunk:
                    break
                if not isinstance(chunk, (bytes, bytearray)):
                    raise _error("invalid", "binary firmware stream expected")
                size += len(chunk)
                if size > limit:
                    raise _error("payload_too_large", "firmware package exceeds size limit")
                hasher.update(chunk)
                out.write(chunk)

        if size <= 0:
            raise _error("invalid", "empty firmware package")
        digest = hasher.hexdigest()
        if clean_expected is not None and not hmac.compare_digest(digest, clean_expected):
            raise _error("invalid", "sha256 mismatch")

        duplicate = ClinicFirmwarePackage.query.filter(
            ClinicFirmwarePackage.device_type == norm_type,
            ClinicFirmwarePackage.version == norm_version,
            ClinicFirmwarePackage.sha256 == digest,
            ClinicFirmwarePackage.status != "withdrawn",
        ).first()
        if duplicate is not None:
            raise _error("conflict", "firmware package already registered")

        store = storage or get_storage_service()
        key = _package_storage_key(digest)
        existed_before = store.exists(store.build_default_locator(key))
        stored = store.upload_local_file(
            str(tmp_path), key, content_type="application/octet-stream", delete_source=True,
        )

    pkg = ClinicFirmwarePackage(
        device_type=norm_type,
        version=norm_version,
        sha256=digest,
        size=size,
        storage_ref=stored.locator,
        origin=clean_origin,
        status="draft",
        uploaded_by=actor_user_id,
    )
    db.session.add(pkg)
    try:
        db.session.flush()
    except Exception:
        if not existed_before:
            store.delete(stored.locator, missing_ok=True)
        raise
    return pkg


def list_packages(*, device_type: object = None, status: object = None) -> list:
    from src.clinic.device_management import ClinicFirmwarePackage

    query = ClinicFirmwarePackage.query
    if device_type is not None:
        norm_type = normalize_device_type(device_type)
        if norm_type is None:
            raise _error("invalid", "device_type")
        query = query.filter_by(device_type=norm_type)
    if status is not None:
        if status not in PACKAGE_STATUSES:
            raise _error("invalid", "status")
        query = query.filter_by(status=status)
    return query.order_by(
        ClinicFirmwarePackage.device_type, ClinicFirmwarePackage.version, ClinicFirmwarePackage.id,
    ).all()


def get_package(package_id: str):
    from src.clinic.device_management import ClinicFirmwarePackage

    return db.session.get(ClinicFirmwarePackage, package_id)


def approve_package(
    package_id: str,
    *,
    actor_user_id: int,
    lab_evidence_ref: object = None,
    now: datetime | None = None,
    storage: StorageService | None = None,
):
    from src.clinic import agent_channel
    from src.clinic.device_management import ClinicFirmwarePackage

    pkg = db.session.get(ClinicFirmwarePackage, package_id, with_for_update=True, populate_existing=True)
    if pkg is None:
        raise _error("not_found", "firmware package")
    if pkg.status != "draft":
        raise _error("conflict", "only draft packages can be approved")
    clean_lab_ref = _clean_text(lab_evidence_ref, "lab_evidence_ref") if lab_evidence_ref is not None else None

    target = list_targets().get(pkg.device_type)
    if target is None or target.get("target_version") != pkg.version:
        raise _error("conflict", "package version does not match catalog target")

    other_approved = ClinicFirmwarePackage.query.filter(
        ClinicFirmwarePackage.device_type == pkg.device_type,
        ClinicFirmwarePackage.version == pkg.version,
        ClinicFirmwarePackage.status == "approved",
        ClinicFirmwarePackage.id != pkg.id,
    ).first()
    if other_approved is not None:
        raise _error("conflict", "approved package already exists for this version")

    store = storage or get_storage_service()
    if not store.exists(pkg.storage_ref):
        raise _error("unavailable", "firmware package missing from storage")
    with store.materialize(pkg.storage_ref) as materialized:
        if not _verify_stored_blob(materialized.local_path, pkg.size, pkg.sha256):
            raise _error("unavailable", "firmware package integrity mismatch")

    pkg.status = "approved"
    pkg.approved_by = actor_user_id
    pkg.approved_at = agent_channel.aware(now) or agent_channel.utcnow()
    if clean_lab_ref is not None:
        pkg.lab_evidence_ref = clean_lab_ref
    db.session.flush()
    return pkg


def withdraw_package(package_id: str, *, now: datetime | None = None):
    from src.clinic import agent_channel
    from src.clinic.device_management import ClinicDeviceJob, ClinicFirmwarePackage

    moment = agent_channel.aware(now) or agent_channel.utcnow()
    pkg = db.session.get(ClinicFirmwarePackage, package_id, with_for_update=True, populate_existing=True)
    if pkg is None:
        raise _error("not_found", "firmware package")
    if pkg.status == "withdrawn":
        raise _error("conflict", "firmware package already withdrawn")
    pkg.status = "withdrawn"
    for job in ClinicDeviceJob.query.filter_by(
        firmware_package_id=pkg.id, kind="update_firmware", status="OPEN",
    ).all():
        job.status = "CANCELLED"
        job.finished_at = moment
    db.session.flush()
    return pkg


def prepare_package_download(
    station_id: str,
    package_id: str,
    *,
    now: datetime | None = None,
    storage: StorageService | None = None,
):
    """Authorize and materialize a firmware package for a station's active claimed job."""
    from src.clinic import agent_channel
    from src.clinic import device_management as dm

    moment = agent_channel.aware(now) or agent_channel.utcnow()
    station = dm._station(station_id)
    if not station.firmware_allowed:
        raise dm.DeviceManagementError("forbidden", "firmware disabled at this station")
    pkg = db.session.get(dm.ClinicFirmwarePackage, package_id)
    if pkg is None:
        raise dm.DeviceManagementError("not_found", "firmware package")

    claimed_jobs = dm.ClinicDeviceJob.query.filter_by(
        station_id=station_id, kind="update_firmware", firmware_package_id=package_id, status="CLAIMED",
    ).all()
    active_job = None
    for job in claimed_jobs:
        dm._refresh_job(job, moment)
        if (job.status == "CLAIMED" and agent_channel.aware(job.claimed_at) <= moment < agent_channel.aware(job.lease_until)
                and moment < agent_channel.aware(job.expires_at)):
            active_job = job
            break
    db.session.flush()
    if active_job is None:
        raise dm.DeviceManagementError("forbidden", "no active claimed firmware job")

    device = db.session.get(dm.ClinicDevice, active_job.device_id)
    if device is None:
        raise dm.DeviceManagementError("forbidden", "device missing")
    dm._firmware(device, package_id)

    store = storage or get_storage_service()
    if not store.exists(pkg.storage_ref):
        raise dm.DeviceManagementError("unavailable", "firmware package missing from storage")
    cm = store.materialize(pkg.storage_ref)
    materialized = cm.__enter__()
    try:
        if not _verify_stored_blob(materialized.local_path, pkg.size, pkg.sha256):
            raise dm.DeviceManagementError("unavailable", "firmware package integrity mismatch")
    except Exception:
        cm.__exit__(None, None, None)
        raise
    return pkg, cm, materialized
