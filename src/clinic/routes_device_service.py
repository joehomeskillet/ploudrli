"""Pull channel for the Windows device service (machine principal only).

The service calls the server. The server never calls the workstation. Routes under
``/api/clinic/v1/device-service`` follow the import-agent shape: problem JSON,
``Cache-Control: no-store``, a size limit, a content-type check, no body in the log,
no session cookie. The trusted ingress forwards the same proxy secret and the
SHA-256 fingerprint of the client certificate. The proxy secret is checked first;
the fingerprint is then resolved in ``clinic_device_station``, never in ``clinic_agent``.

Permission and presence are separate. A station may serve a device only through an
administrative binding (``clinic_device_station_binding``); its own fresh report only
says where the device is now. Each claim opens one lease generation (``lease_id``),
bound to station, job, key version and expiry; the result and every write permit name
it. An expired begun write becomes UNKNOWN with a read_state job before anything else.

The JSON shapes match the device service (DM-06). A PIN is not a field. A state report
of an active device with an assignment, at a bound station, with a preset, opens an
``apply_settings`` job when the preset differs (OQ-8). After a refused, failed, partial
or unknown attempt the same revision is not retried automatically. Writes wait until the
linked import source is reported and has no open transfer. The write permit reserves the
import source until the outcome is known, at most for a configured time after the lease
(an administrator can release it earlier). Recording encryption can only be turned off.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import threading
import time
import uuid
from collections import deque
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from flask import Blueprint, Response, current_app, g, jsonify, request, send_file
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.exceptions import RequestedRangeNotSatisfiable

from src.clinic import device_management as dm
from src.clinic import firmware_catalog
from src.clinic.agent_channel import stamp
from src.clinic.device_import_guard import lock_import_root
from src.database import db
from src.services import audit

PREFIX = '/api/clinic/v1/device-service'
PROXY_SECRET_HEADER = 'X-Clinic-Proxy-Secret'
FINGERPRINT_HEADER = 'X-Clinic-Client-Cert-Sha256'
MAX_JSON_BYTES = 256 * 1024
MAX_FIRMWARE_BYTES = 32 * 1024 * 1024
MIN_SECRET_BYTES = 32
MAX_STATE_DEVICES = 32
MAX_LISTED_JOBS = 32
MAX_RECORDINGS = 512
# Per authenticated station and worker process. A station polls two requests per cycle (15 s) for all its devices.
STATION_BUDGET_PER_MINUTE = 120
INGRESS_BUDGET_PER_MINUTE = 1200
FIRMWARE_PARALLEL = 2
_SHA = re.compile(r'[0-9a-f]{64}')
_TOKEN = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,79}')
_KEY = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{7,127}')
_STATE_KEYS = {'adapter', 'capabilities', 'device_type', 'firmware_version', 'pnp_instance_id_sha256', 'serial', 'settings'}
_RESULT_KEYS = {'outcome', 'results', 'before_state_sha256', 'after_state_sha256', 'after_state',
                'firmware_version_after', 'detail', 'lease_id'}
_RESULT_STATUS = {'applied', 'unchanged', 'unsupported', 'failed'}
_SETTING_KEYS = {'author_list', 'recording_encryption', 'power_saving', 'firmware'}
_STATUS = {'invalid': 400, 'forbidden': 403, 'not_found': 404, 'conflict': 409, 'expired': 410, 'unavailable': 503}
_TITLES = {
    400: 'Ungültige Anfrage', 401: 'Anmeldung des Gerätedienstes erforderlich', 403: 'Zugriff verweigert',
    404: 'Nicht gefunden', 409: 'Konflikt', 410: 'Abgelaufen', 413: 'Anfrage zu gross',
    415: 'Nicht unterstütztes Format', 416: 'Bereich nicht lesbar', 429: 'Zu viele Anfragen',
    500: 'Interner Fehler', 503: 'Dienst nicht verfügbar',
}


class _Refusal(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status, self.code = status, code


def canonical_sha256(body: dict) -> str:
    """SHA-256 of the canonical JSON object the device service hashes (shared vectors: M7)."""
    return dm._digest(body)


def observed_state_sha256(
    device_type: str, serial: str, firmware_version: str, adapter: str, settings: dict,
) -> str:
    """Hash the device service sends as ``observed_state_sha256`` and in a result."""
    return canonical_sha256({
        'adapter': adapter, 'device_type': device_type, 'firmware_version': firmware_version or '',
        'serial': serial, 'settings': settings,
    })


def firmware_document(package: dm.ClinicFirmwarePackage, revision: int | None) -> dict:
    """Claim payload for ``update_firmware``. Its digest is the job's ``payload_sha256``.

    The list of stored recordings is not part of it: the write permit returns it fresh (H5).
    """
    return dm.job_payload('update_firmware', desired_revision=revision, package=package)


def _problem(status, code, *, retry_after=None):
    response = jsonify(type='about:blank', title=_TITLES.get(status, 'Fehler'), status=status, code=code,
                       correlation_id=str(uuid.uuid4()))
    response.status_code = status
    response.mimetype = 'application/problem+json'
    response.headers['Cache-Control'] = 'no-store'
    if retry_after:
        response.headers['Retry-After'] = str(retry_after)
    return response


def _ok(payload, status=200):
    response = jsonify(payload)
    response.status_code = status
    response.headers['Cache-Control'] = 'no-store'
    return response


def _read_limited(limit):
    declared = request.content_length
    if declared is not None and declared > limit:
        raise _Refusal(413, 'payload_too_large')
    data = request.stream.read(limit + 1)
    if len(data) > limit:
        raise _Refusal(413, 'payload_too_large')
    return data


def _json_body():
    if request.mimetype != 'application/json':
        raise _Refusal(415, 'unsupported_media_type')
    try:
        body = json.loads(_read_limited(MAX_JSON_BYTES).decode('utf-8'), object_pairs_hook=_unique_fields)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise _Refusal(400, 'invalid') from None
    if not isinstance(body, dict):
        raise _Refusal(400, 'invalid')
    return body


def _unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate JSON fields')
    return result


def _text(body, name):
    value = body.get(name)
    if not isinstance(value, str) or not value:
        raise _Refusal(400, 'invalid')
    return value


def _sha(value, *, empty=False):
    if empty and value == '':
        return ''
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise _Refusal(400, 'invalid')
    return value


def _idempotency_key():
    key = request.headers.get('Idempotency-Key', '')
    if not _KEY.fullmatch(key):
        raise _Refusal(400, 'invalid')
    return key


def _fingerprint(value):
    text = re.sub(r'[:\s]', '', str(value or '')).lower()
    return text if _SHA.fullmatch(text) else None


def _token(value):
    if not _TOKEN.fullmatch(value or ''):
        raise _Refusal(404, 'not_found')
    return value


def _audit(event, details, *, outcome='success'):
    """Audit in the same transaction; without an effective audit row the device channel refuses (M6)."""
    if audit.record_in_tx(event, actor_kind='system', outcome=outcome, force=True, details=details) is None:
        raise dm.DeviceManagementError('unavailable', 'audit unavailable')


def _audit_created(job):
    _audit('admin.device.job_created', {
        'device_id': job.device_id, 'job_id': job.id, 'kind': job.kind,
        'desired_revision': job.desired_revision, 'trigger': job.trigger or ('manual' if job.created_by else 'auto'),
    })


def _deny_audit(job, device, station, *codes):
    """Audit refusals of this request once the job is known, with a structured reason (M6)."""
    g.device_denial = ({'device_id': device.id, 'job_id': job.id, 'kind': job.kind, 'station_id': station.id},
                       frozenset(codes))


def _reason(exc):
    text = str(exc).split(': ', 1)[-1] if isinstance(exc, dm.DeviceManagementError) else exc.code
    return re.sub(r'[^a-z0-9]+', '_', text.lower()).strip('_')[:60] or 'refused'


def _public_settings(settings, capabilities):
    clean = {}
    for key, values in (settings or {}).items():
        if key not in dm._CAPABILITIES or not capabilities.get(key) or not isinstance(values, dict):
            continue
        if key != 'recording_encryption' or values.get('enabled') is False:
            clean[key] = values
    return clean


def _state_hash(device, state):
    return observed_state_sha256(
        device.device_type, device.serial, state.firmware_version, state.adapter, state.settings)


def _record(station, item, now, *, lease_id=None):
    if (not isinstance(item, dict) or set(item) != _STATE_KEYS or not isinstance(item['settings'], dict)
            or not isinstance(item['capabilities'], dict)):
        raise _Refusal(400, 'invalid')
    return dm.record_state(
        station.id, device_type=item['device_type'], serial=item['serial'], settings=item['settings'],
        capabilities=item['capabilities'], adapter=item['adapter'], firmware_version=_text(item, 'firmware_version'),
        pnp_instance_id_sha256=_sha(item.get('pnp_instance_id_sha256')), now=now, lease_id=lease_id)


def _bind_profile(device):
    if device.profile_id:
        return db.session.get(dm.ClinicDeviceProfile, device.profile_id)
    rows = dm.ClinicDeviceProfile.query.filter_by(device_type=device.device_type).all()
    if len(rows) != 1:
        return None
    device.profile_id = rows[0].id
    _audit('admin.device.changed', {'fields': ['profile_id'], 'device_id': device.id, 'profile_id': rows[0].id})
    return rows[0]


def _target_settings(device, profile, reported, capabilities):
    target = _public_settings(reported, capabilities)
    for key, values in profile.settings.items():
        if (capabilities.get(key) and key in dm._CAPABILITIES
                and (key != 'recording_encryption' or values.get('enabled') is False)):
            target[key] = values
    if capabilities.get('author_list'):
        try:
            target['author_list'] = dm.derive_author_list(device.id)
        except dm.DeviceManagementError:
            target.pop('author_list', None)
    return target


def _auto_apply(device, state, station, now):
    """OQ-8 for a confirmed device only: active, assigned, reported by a bound station, with a preset (H3)."""
    if device.status != 'active' or not dm.station_bound(device.id, station.id) or not dm._assignments(device.id):
        return
    profile = _bind_profile(device)
    if profile is None:
        return
    capabilities = state.capabilities or {}
    target = _target_settings(device, profile, state.settings, capabilities)
    if not target or target == _public_settings(state.settings, capabilities):
        return
    dm.validate_settings(target)
    if dm.auto_blocked(device.id, profile.revision, now):
        return
    live = dm._jobs(device.id).filter_by(kind='apply_settings').filter(dm._LIVE).one_or_none()
    live_id = live.id if live else None
    try:
        job = dm.enqueue_job(device.id, 'apply_settings', desired_revision=profile.revision,
                             expected_settings=target, now=now)
    except dm.DeviceManagementError as exc:
        if exc.code in ('conflict', 'forbidden'):
            return
        raise
    if job.id == live_id:
        return
    if live is not None and live.status in ('CANCELLED', 'EXPIRED'):
        field = 'job_cancelled' if live.status == 'CANCELLED' else 'job_expired'
        _audit('admin.device.changed', {'fields': [field], 'device_id': device.id, 'job_id': live_id})
    _audit_created(job)


def _settle(device_id, now, *, commit=True):
    """Expire claimed writes under the device lock; audit lost and released claims (H2, M6).

    Committed at once by default, so that a later refusal in the same request cannot roll it back.
    """
    claimed = dm._jobs(device_id).filter_by(status='CLAIMED').all()
    lost = dm.settle_writes(device_id, now)
    lost_ids = {job.id for job, _ in lost}
    changed = [job for job in claimed if job.status != 'CLAIMED']
    for job in changed:
        field = 'job_unknown' if job.id in lost_ids else {'OPEN': 'job_released'}.get(job.status, 'job_expired')
        _audit('admin.device.changed', {'fields': [field], 'device_id': job.device_id, 'job_id': job.id})
    for _, recovery in lost:
        _audit_created(recovery)
    if changed and commit:
        db.session.commit()
    return bool(changed)


def _expire_imports(now):
    """N1: release import reservations past their time limit, audited and committed on their own."""
    released = dm.expire_import_reservations(now)
    for job, recovery in released:
        _audit('admin.device.changed',
               {'fields': ['job_import_expired'], 'device_id': job.device_id, 'job_id': job.id})
        if recovery is not None:
            _audit('admin.device.changed', {'fields': ['job_unknown'], 'device_id': job.device_id, 'job_id': job.id})
            _audit_created(recovery)
    db.session.commit()


def _fresh_inventory(device, now):
    from src.clinic.agent_channel import ClinicAgentDeviceReport, ClinicAgentInventory
    since = now - dm.PRESENT
    rows = ClinicAgentInventory.query.filter(
        ClinicAgentInventory.root_id == device.import_root_id,
        ClinicAgentInventory.reported_at >= since).limit(MAX_RECORDINGS + 1).all()
    reported = ClinicAgentDeviceReport.query.filter(
        ClinicAgentDeviceReport.root_id == device.import_root_id, ClinicAgentDeviceReport.reported_at >= since).first()
    return rows, reported is not None or bool(rows)


def _stored(row):
    from src.clinic.agent_channel import ClinicAgentIngest
    return ClinicAgentIngest.query.filter_by(
        agent_id=row.agent_id, source_id=row.source_id, snapshot_version=row.snapshot_version,
        declared_sha256=row.sha256, state='STORED').first() is not None


def _import_status(device, now):
    """``closed``, ``open`` or ``unknown`` for the linked import source (H5).

    Unknown without a link or without a fresh import-agent report of that root. Writes wait unless closed.
    """
    if not device.import_root_id:
        return 'unknown'
    from src.clinic.agent_channel import ClinicAgentIngest, ClinicAgentInventory
    rows, reported = _fresh_inventory(device, now)
    if not reported or len(rows) > MAX_RECORDINGS:
        return 'unknown'
    if any(not _stored(row) for row in rows):
        return 'open'
    if ClinicAgentIngest.query.join(ClinicAgentInventory, db.and_(
            ClinicAgentInventory.agent_id == ClinicAgentIngest.agent_id,
            ClinicAgentInventory.source_id == ClinicAgentIngest.source_id,
            ClinicAgentInventory.snapshot_version == ClinicAgentIngest.snapshot_version,
    )).filter(ClinicAgentInventory.root_id == device.import_root_id,
              ClinicAgentIngest.state.in_(('RECEIVING', 'UNKNOWN')), ClinicAgentIngest.expires_at > now).first():
        return 'open'
    return 'closed'


def _stored_recordings(device, now):
    """Fresh list of the recordings on the device that Ploudrli has stored (firmware permit)."""
    rows, _ = _fresh_inventory(device, now) if device.import_root_id else ([], False)
    found = [{'name': Path(row.relative_path).name, 'sha256': row.sha256, 'stored': True}
             for row in rows if _stored(row)]
    return sorted(found, key=lambda item: (item['name'], item['sha256']))[:MAX_RECORDINGS]


def _payload(job):
    package = None
    if job.kind == 'apply_settings':
        dm.validate_settings(job.expected_settings)
    if job.kind == 'update_firmware':
        package = db.session.get(dm.ClinicFirmwarePackage, job.firmware_package_id)
        if package is None:
            raise dm.DeviceManagementError('not_found', 'firmware package')
    body = dm.job_payload(job.kind, desired_revision=job.desired_revision, settings=job.expected_settings,
                          package=package)
    if canonical_sha256(body) != job.payload_sha256:
        raise dm.DeviceManagementError('conflict', 'payload')
    return body



def _head(job, device, station, key, *, import_open):
    fields = {
        'job_id': job.id, 'kind': job.kind, 'station_id': station.id, 'device_type': device.device_type,
        'serial': device.serial, 'payload_sha256': job.payload_sha256, 'expires_at': stamp(job.expires_at),
    }
    return {**fields, 'signature': dm.sign_job(key, **fields), 'import_transfer_open': import_open}


def _visible_jobs(station, now):
    """Read-only: jobs of devices bound to and present at this station. Listing never changes a lease (H2)."""
    job, binding, state = dm.ClinicDeviceJob, dm.ClinicDeviceStationBinding, dm.ClinicDeviceState
    bound = binding.query.filter_by(station_id=station.id, valid_to=None).with_entities(binding.device_id)
    seen = db.func.coalesce(state.confirmed_at, state.reported_at)
    present = state.query.filter(state.station_id == station.id, seen.between(now - dm.PRESENT, now))
    live = (job.lease_until > now) & (job.station_id == station.id)
    released = (job.lease_until <= now) & ((job.kind == 'read_state') | (job.before_state_id.is_(None)))
    return job.query.filter(job.expires_at > now, job.device_id.in_(bound.statement),
                            job.device_id.in_(present.with_entities(state.device_id).statement),
                            (job.status == 'OPEN') | ((job.status == 'CLAIMED') & (live | released))
                            ).order_by((job.status != 'CLAIMED'), (job.kind != 'read_state'),
                                       job.created_at, job.id).limit(MAX_LISTED_JOBS).all()


def _check_result_shape(body):
    if set(body) != _RESULT_KEYS or not isinstance(body['results'], list) or len(body['results']) > 8:
        raise _Refusal(400, 'invalid')
    for row in body['results']:
        if (not isinstance(row, dict) or set(row) != {'key', 'status'}
                or not isinstance(row['key'], str) or row['key'] not in _SETTING_KEYS
                or not isinstance(row['status'], str) or row['status'] not in _RESULT_STATUS):
            raise _Refusal(400, 'invalid')
    if (not isinstance(body['outcome'], str) or body['outcome'] not in dm.OUTCOMES
            or not isinstance(body['lease_id'], str) or len(body['lease_id']) > 36):
        raise _Refusal(400, 'invalid')
    detail = body['detail']
    if not isinstance(detail, str) or len(detail) > 240 or re.search(r'[\x00-\x1f]', detail):
        raise _Refusal(400, 'invalid')
    firmware_after = body['firmware_version_after']
    if not isinstance(firmware_after, str) or len(firmware_after) > 64:
        raise _Refusal(400, 'invalid')
    _sha(body['before_state_sha256'])
    _sha(body['after_state_sha256'], empty=True)


def _same_setting(actual, wanted):
    return isinstance(actual, dict) and all(actual.get(field) == value for field, value in wanted.items())


def _check_rows(job, before, after, rows, outcome):
    """Each reported setting status must match the stored before and after state (H4)."""
    keys = [row['key'] for row in rows]
    statuses = {row['status'] for row in rows}
    if len(keys) != len(set(keys)):
        raise _Refusal(400, 'invalid')
    if job.kind == 'update_firmware':
        expected_status = 'failed' if outcome == 'partially_applied' else outcome
        if keys != ['firmware'] or statuses != {expected_status}:
            raise dm.DeviceManagementError('conflict', 'setting results')
        return
    expected = job.expected_settings or {}
    for row in rows:
        key, status = row['key'], row['status']
        if key not in expected:
            raise dm.DeviceManagementError('conflict', 'setting results')
        applied = after.capabilities.get(key) and _same_setting(after.settings.get(key), expected[key])
        if ((status in ('applied', 'unchanged') and not applied)
                or (status == 'unchanged' and not _same_setting(before.settings.get(key), expected[key]))
                or (status == 'unsupported' and after.capabilities.get(key))
                or (status == 'failed' and applied)):
            raise dm.DeviceManagementError('conflict', 'setting result differs from the read-back')
    if ((outcome in ('applied', 'unchanged') and set(keys) != set(expected))
            or (outcome == 'applied' and ('applied' not in statuses or statuses - {'applied', 'unchanged'}))
            or (outcome == 'unchanged' and statuses - {'unchanged'})
            or (outcome == 'partially_applied' and not statuses & {'unsupported', 'failed'})
            or (outcome == 'failed' and 'applied' in statuses)):
        raise dm.DeviceManagementError('conflict', 'setting results do not match the outcome')


def _store_after(job, device, station, body, now):
    """Store the actual read-back of this lease as a new state with its lease reference (H4)."""
    outcome, after = body['outcome'], body['after_state']
    if outcome in ('refused', 'unknown'):
        if after is not None or body['after_state_sha256'] != '' or body['firmware_version_after'] != '':
            raise _Refusal(400, 'invalid')
        return None
    if not isinstance(after, dict):
        raise _Refusal(400, 'invalid')
    reported, state = _record(station, after, now, lease_id=job.lease_id)
    if reported.id != device.id:
        raise dm.DeviceManagementError('conflict', 'read-back of another device')
    if (_state_hash(device, state) != body['after_state_sha256']
            or state.firmware_version != body['firmware_version_after']):
        raise dm.DeviceManagementError('conflict', 'readback')
    if job.kind == 'read_state':
        if outcome != 'unchanged' or body['results'] or body['before_state_sha256'] != body['after_state_sha256']:
            raise dm.DeviceManagementError('conflict', 'read-state result')
        return state.id
    backup = db.session.get(dm.ClinicDeviceState, job.before_state_id) if job.before_state_id else None
    if backup is None:
        raise dm.DeviceManagementError('conflict', 'job backup required')
    if _state_hash(device, backup) != body['before_state_sha256']:
        raise dm.DeviceManagementError('conflict', 'before state')
    if state.pnp_instance_id_sha256 != backup.pnp_instance_id_sha256:
        raise dm.DeviceManagementError('conflict', 'read-back of another device instance')
    if state.sha256 != backup.sha256 and not job.import_guard_root_id:
        raise dm.DeviceManagementError('conflict', 'job write permit required')
    _check_rows(job, backup, state, body['results'], outcome)
    return state.id


@lru_cache(maxsize=32)
def _verified_firmware(path, identity, digest):
    with path.open('rb') as stream:
        return (_file_identity(stream) == identity and hashlib.file_digest(stream, 'sha256').hexdigest() == digest
                and _file_identity(stream) == identity)


def _file_identity(stream):
    stat = os.fstat(stream.fileno())
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


def _firmware_file(package, root):
    folder = (Path(root) / 'device-firmware').resolve()
    path = (folder / package.sha256).resolve()
    if path.parent != folder or not path.is_file():
        raise _Refusal(404, 'not_found')
    with path.open('rb') as stream:
        identity = _file_identity(stream)
        size = identity[2]
        if size != package.size or not size:
            raise _Refusal(404, 'not_found')
        if size > MAX_FIRMWARE_BYTES:
            raise _Refusal(413, 'payload_too_large')
        start, end, status, content_range = _firmware_range(size)
        if not _verified_firmware(path, identity, package.sha256):
            raise dm.DeviceManagementError('conflict', 'firmware bytes')
        stream.seek(start)
        data = stream.read(end - start + 1)
        if _file_identity(stream) != identity or len(data) != end - start + 1:
            raise dm.DeviceManagementError('conflict', 'firmware bytes')
        return data, status, content_range


def _firmware_range(size):
    header = request.headers.get('Range', '')
    if header in ('', 'bytes=0-'):
        return 0, size - 1, 200, None
    match = re.fullmatch(r'bytes=([0-9]{1,8})-([0-9]{0,8})', header)
    if match is None:
        raise _Refusal(416, 'invalid')
    start = int(match.group(1))
    end = int(match.group(2)) if match.group(2) else size - 1
    if start > end or start >= size or end >= size:
        raise _Refusal(416, 'invalid')
    return start, end, 206, f'bytes {start}-{end}/{size}'


def create_blueprint(proxy_secret, master_secret, *, firmware_root) -> Blueprint:
    """Machine routes. ``proxy_secret`` is the secret shared with the trusted ingress."""
    secret = proxy_secret.encode('utf-8') if isinstance(proxy_secret, str) else bytes(proxy_secret)
    master = master_secret.encode('utf-8') if isinstance(master_secret, str) else bytes(master_secret)
    if len(secret) < MIN_SECRET_BYTES or len(master) < MIN_SECRET_BYTES:
        raise ValueError('device service secrets must be at least 32 bytes')
    bp = Blueprint('clinic_device_service', __name__, url_prefix=PREFIX)
    calls: dict[str, deque] = {}
    ingress_calls: dict[str, deque] = {}
    calls_lock = threading.Lock()
    firmware_slots = threading.BoundedSemaphore(FIRMWARE_PARALLEL)

    def wait_seconds(bucket, key, limit):
        """Sliding one-minute budget; bound the number of active counters too."""
        now = time.monotonic()
        with calls_lock:
            if key not in bucket and len(bucket) >= 1024:
                expired = [peer for peer, times in bucket.items() if not times or now - times[-1] >= 60]
                for peer in expired:
                    del bucket[peer]
                if len(bucket) >= 1024:
                    return 60
            stamps = bucket.setdefault(key, deque())
            while stamps and now - stamps[0] >= 60:
                stamps.popleft()
            if len(stamps) >= limit:
                return max(1, int(60 - (now - stamps[0])) + 1) if stamps else 60
            stamps.append(now)
            return 0

    @bp.before_request
    def authenticate():
        g.device_denial = None
        retry = wait_seconds(ingress_calls, request.remote_addr, INGRESS_BUDGET_PER_MINUTE)
        if retry:
            return _problem(429, 'too_many_requests', retry_after=retry)
        sent = request.headers.get(PROXY_SECRET_HEADER, '').encode('utf-8')
        if not hmac.compare_digest(sent, secret):
            return _problem(401, 'unauthorized')
        fingerprint = _fingerprint(request.headers.get(FINGERPRINT_HEADER))
        if fingerprint is None:
            return _problem(401, 'unauthorized')
        try:
            station = dm.ClinicDeviceStation.query.filter_by(credential_fingerprint=fingerprint).one_or_none()
        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.error('device service authentication: database error')
            return _problem(503, 'dependency_unavailable')
        if station is None or not station.enabled:
            return _problem(401, 'unauthorized')
        retry = wait_seconds(calls, station.id, STATION_BUDGET_PER_MINUTE)
        if retry:
            return _problem(429, 'too_many_requests', retry_after=retry)
        g.device_station = station
        return None

    def denied(code, reason):
        pending = getattr(g, 'device_denial', None)
        if not pending or code not in pending[1]:
            return
        try:
            audit.record_in_tx('device.job.finished', actor_kind='system', outcome='denied', force=True,
                               details={**pending[0], 'reason': reason})
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()

    def handled(view):
        def run(*args, **kwargs):
            try:
                response = view(*args, **kwargs)
                db.session.commit()
                return response
            except _Refusal as refusal:
                db.session.rollback()
                denied(refusal.code, _reason(refusal))
                return _problem(refusal.status, refusal.code)
            except dm.DeviceManagementError as exc:
                db.session.rollback()
                denied(exc.code, _reason(exc))
                return _problem(_STATUS.get(exc.code, 400), exc.code)
            except IntegrityError:
                db.session.rollback()
                return _problem(409, 'conflict')
            except SQLAlchemyError:
                db.session.rollback()
                return _problem(503, 'dependency_unavailable')
            except Exception as exc:  # noqa: BLE001 - never echo internals; type only, no payload
                db.session.rollback()
                current_app.logger.error(
                    f'device service route {request.endpoint} failed: {type(exc).__name__}')
                return _problem(500, 'internal_error')
        run.__name__ = view.__name__
        return run

    @bp.put('/states')
    @handled
    def states():
        body = _json_body()
        if set(body) != {'devices'} or not isinstance(body['devices'], list) or len(body['devices']) > MAX_STATE_DEVICES:
            raise _Refusal(400, 'invalid')
        station = g.device_station
        now = dm.utcnow()
        _expire_imports(now)
        seen = set()
        for item in body['devices']:
            device, state = _record(station, item, now)
            if device.id in seen:
                raise _Refusal(400, 'invalid')
            seen.add(device.id)
            _settle(device.id, now, commit=False)
            _auto_apply(device, state, station, now)
        return _ok({'accepted': len(seen)})

    @bp.get('/jobs')
    @handled
    def jobs():
        station = g.device_station
        now = dm.utcnow()
        key = dm.derive_station_key(master, station.id, station.key_version)
        listed = []
        for job in _visible_jobs(station, now):
            if job.kind == 'apply_settings':
                try:
                    _payload(job)
                except dm.DeviceManagementError:
                    continue
            device = db.session.get(dm.ClinicDevice, job.device_id)
            import_open = job.kind != 'read_state' and _import_status(device, now) != 'closed'
            listed.append(_head(job, device, station, key, import_open=import_open))
        return _ok({'jobs': listed})

    @bp.post('/jobs/<job_id>/claim')
    @handled
    def claim(job_id):
        body = _json_body()
        if set(body) != {'serial', 'observed_state_sha256'}:
            raise _Refusal(400, 'invalid')
        key_id = _idempotency_key()
        serial = _text(body, 'serial')
        observed = _sha(body.get('observed_state_sha256'))
        request_hash = canonical_sha256(body)
        station = g.device_station
        now = dm.utcnow()
        job, device = _locked(job_id)
        _deny_audit(job, device, station, 'forbidden', 'conflict', 'invalid')
        if _settle(device.id, now):
            job, device = _locked(job_id)
        if serial != device.serial:
            raise dm.DeviceManagementError('conflict', 'claim serial')
        dm.require_station_access(device.id, station.id, now, presence=False)
        if (job.status, job.station_id, job.claim_key) == ('CLAIMED', station.id, key_id):
            # A replay returns the original claim while its lease and key version hold (M4).
            if job.claim_request_sha256 != request_hash:
                raise dm.DeviceManagementError('conflict', 'claim key reused')
            dm.check_lease(job, station.id, job.lease_id, now)
        else:
            dm.require_station_access(device.id, station.id, now)
            if job.kind != 'read_state' and _import_status(device, now) != 'closed':
                raise dm.DeviceManagementError('conflict', 'import transfer is open or not reported')
            latest = dm.latest_state(device.id, station.id)
            if latest is None or _state_hash(device, latest) != observed:
                raise dm.DeviceManagementError('conflict', 'observed state')
            job = dm.claim_job(job.id, station.id, key_id, now=now, request_sha256=request_hash)
            if job.kind != 'read_state':
                dm.save_job_backup(job.id, station.id, key_id, latest.id, now=now)
        key = dm.derive_station_key(master, station.id, station.key_version)
        signed = _head(job, device, station, key, import_open=False)
        signed['lease_until'] = stamp(job.lease_until)
        signed['lease_id'] = job.lease_id
        signed['payload'] = _payload(job)
        g.device_denial = None
        return _ok(signed)

    @bp.post('/jobs/<job_id>/write-permit')
    @handled
    def write_permit(job_id):
        """Checked right before each physical write: lease, binding, presence and import state (H2, H5)."""
        body = _json_body()
        if set(body) != {'lease_id'}:
            raise _Refusal(400, 'invalid')
        lease_id = _text(body, 'lease_id')
        station = g.device_station
        now = dm.utcnow()
        _expire_imports(now)
        job, device = _locked(job_id)
        _deny_audit(job, device, station, 'forbidden', 'conflict')
        if job.kind == 'read_state':
            raise dm.DeviceManagementError('conflict', 'job does not write')
        dm.require_station_access(device.id, station.id, now)
        dm.check_lease(job, station.id, lease_id, now)
        if job.before_state_id is None:
            raise dm.DeviceManagementError('conflict', 'job backup required')
        if job.kind == 'update_firmware':
            if not station.firmware_allowed:
                raise dm.DeviceManagementError('forbidden', 'firmware disabled at this station')
            dm._firmware(device, job.firmware_package_id)
        _payload(job)
        root = device.import_root_id
        if root is None or job.import_guard_root_id not in (None, root):
            raise dm.DeviceManagementError('conflict', 'import transfer is open or not reported')
        lock_import_root(root)
        if _import_status(device, now) != 'closed':
            raise dm.DeviceManagementError('conflict', 'import transfer is open or not reported')
        if dm.ClinicDeviceJob.query.filter(
            dm.ClinicDeviceJob.import_guard_root_id == root, dm.ClinicDeviceJob.id != job.id,
        ).first():
            raise dm.DeviceManagementError('conflict', 'another write holds the import source')
        if job.import_guard_root_id is None:
            _audit('admin.device.changed', {'fields': ['job_write_permitted'], 'device_id': device.id, 'job_id': job.id})
            dm.reserve_import(job, root)
        answer = {'lease_until': stamp(job.lease_until), 'import_transfer_open': False}
        if job.kind == 'update_firmware':
            answer['recordings'] = _stored_recordings(device, now)
        g.device_denial = None
        return _ok(answer)

    @bp.post('/jobs/<job_id>/result')
    @handled
    def result(job_id):
        body = _json_body()
        _check_result_shape(body)
        request_hash = canonical_sha256(body)
        result_key = _idempotency_key()
        station = g.device_station
        now = dm.utcnow()
        job, device = _locked(job_id)
        _deny_audit(job, device, station, 'forbidden', 'conflict', 'invalid')
        dm.require_station_access(device.id, station.id, now, presence=False)
        if (job.station_id, job.result_key) == (station.id, result_key):
            if job.result_request_sha256 != request_hash or job.lease_key_version != station.key_version:
                raise dm.DeviceManagementError('conflict', 'result key reused')
            g.device_denial = None
            return _ok({'status': job.status})
        if _settle(device.id, now):
            job, device = _locked(job_id)
        outcome, lease_id = body['outcome'], body['lease_id']
        dm.check_lease(job, station.id, lease_id, now)
        after_id = _store_after(job, device, station, body, now)
        job = dm.finish_job(
            job.id, station.id, job.claim_key, result_key, outcome, after_state_id=after_id, now=now,
            lease_id=lease_id, results=body['results'], request_sha256=request_hash)
        g.device_denial = None
        _audit('device.job.finished', {
            'device_id': device.id, 'job_id': job.id, 'kind': job.kind, 'outcome': outcome, 'station_id': station.id,
        }, outcome='success' if job.status == 'DONE' else 'failed')
        if job.status == 'UNKNOWN':
            recovery = dm._jobs(device.id).filter_by(kind='read_state', status='OPEN').one_or_none()
            if recovery is not None:
                _audit_created(recovery)
        return _ok({'status': job.status})

    @bp.get('/firmware/<package_id>')
    @bp.get('/firmware/<uuid:package_id>', endpoint='download_firmware')
    @handled
    def firmware(package_id):
        station = g.device_station
        package = db.session.get(dm.ClinicFirmwarePackage, _token(str(package_id)))
        if package is None:
            raise _Refusal(404, 'not_found')
        if not station.firmware_allowed:
            raise _Refusal(403, 'forbidden')
        now = dm.utcnow()
        ids = [row.id for row in dm.ClinicDeviceJob.query.filter_by(
            firmware_package_id=package.id, kind='update_firmware', station_id=station.id, status='CLAIMED')]
        for job_id in ids:
            # Check the current claim under the device lock, including on retries.
            job, device = _locked(job_id)
            if (job.status != 'CLAIMED' or job.station_id != station.id
                    or job.lease_key_version not in (None, station.key_version)
                    or not dm.station_bound(device.id, station.id)):
                continue
            if now >= min(dm.aware(job.lease_until), dm.aware(job.expires_at)):
                _settle(device.id, now)
                continue
            if (dm.aware(job.claimed_at) <= now and dm.present_at(device.id, station.id, now)
                    and _import_status(device, now) == 'closed'):
                break
        else:
            raise _Refusal(403, 'forbidden')
        db.session.refresh(package, with_for_update=True)
        dm._firmware(device, package.id)
        if not firmware_slots.acquire(blocking=False):
            raise _Refusal(503, 'busy')
        try:
            relative = package.storage_ref.replace('\\', '/')
            if relative in (package.sha256, f'device-firmware/{package.sha256}'):
                data, status, content_range = _firmware_file(package, firmware_root)
                response = Response(data, status=status, mimetype='application/octet-stream')
                if content_range:
                    response.headers['Content-Range'] = content_range
            else:
                data, modified = firmware_catalog.read_package_blob(package)
                try:
                    response = send_file(BytesIO(data), mimetype='application/octet-stream', conditional=True,
                                         download_name=f'{package.sha256}.bin', etag=package.sha256,
                                         last_modified=modified)
                except RequestedRangeNotSatisfiable:
                    response = _problem(416, 'invalid')
                    response.headers['Content-Range'] = f'bytes */{len(data)}'
        finally:
            firmware_slots.release()
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-SHA256'] = package.sha256
        response.headers['Accept-Ranges'] = 'bytes'
        return response

    return bp


def _locked(job_id):
    _token(job_id)
    job = db.session.get(dm.ClinicDeviceJob, job_id)
    if job is None:
        raise dm.DeviceManagementError('not_found', 'job')
    device = dm._lock_device(job.device_id)
    db.session.refresh(job)
    return job, device
