"""Pull channel for the Windows device service (machine principal only).

The service calls the server. The server never calls the workstation. Routes under
``/api/clinic/v1/device-service`` follow the import-agent shape: problem JSON,
``Cache-Control: no-store``, a size limit, a content-type check, no body in the log,
no session cookie. The trusted ingress forwards the same proxy secret and the
SHA-256 fingerprint of the client certificate. The fingerprint is resolved in
``clinic_device_station``, never in ``clinic_agent``.

The JSON shapes match the device service (DM-06). A PIN is not a field. Connecting
a device stores the report and, when the model preset differs, opens an
``apply_settings`` job. The claim answer is the only response that may contain an
encryption password. Turning encryption on stays out of that automatic job.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import uuid
from datetime import timedelta
from pathlib import Path

from flask import Blueprint, Response, g, jsonify, request
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from src.clinic import device_management as dm
from src.clinic.agent_channel import stamp
from src.database import db
from src.services import audit

PREFIX = '/api/clinic/v1/device-service'
PROXY_SECRET_HEADER = 'X-Clinic-Proxy-Secret'
FINGERPRINT_HEADER = 'X-Clinic-Client-Cert-Sha256'
MAX_JSON_BYTES = 256 * 1024
MAX_FIRMWARE_BYTES = 32 * 1024 * 1024
MIN_SECRET_BYTES = 32
_PRESENT = timedelta(minutes=5)
_SHA = re.compile(r'[0-9a-f]{64}')
_TOKEN = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,79}')
_KEY = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{7,127}')
_STATE_KEYS = {'adapter', 'capabilities', 'device_type', 'firmware_version', 'pnp_instance_id_sha256', 'serial', 'settings'}
_RESULT_KEYS = {'outcome', 'results', 'before_state_sha256', 'after_state_sha256', 'firmware_version_after', 'detail'}
_RESULT_STATUS = {'applied', 'unchanged', 'unsupported', 'failed'}
_SETTING_KEYS = {'author_list', 'recording_encryption', 'power_saving', 'firmware'}
_STATUS = {'invalid': 400, 'forbidden': 403, 'not_found': 404, 'conflict': 409, 'expired': 410, 'unavailable': 503}
_TITLES = {
    400: 'Ungültige Anfrage', 401: 'Anmeldung des Gerätedienstes erforderlich', 403: 'Zugriff verweigert',
    404: 'Nicht gefunden', 409: 'Konflikt', 410: 'Abgelaufen', 413: 'Anfrage zu gross',
    415: 'Nicht unterstütztes Format', 416: 'Bereich nicht lesbar', 500: 'Interner Fehler',
    503: 'Dienst nicht verfügbar',
}


class _Refusal(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status, self.code = status, code


def canonical_sha256(body: dict) -> str:
    """SHA-256 of the canonical JSON object the device service hashes."""
    return dm._digest(body)


def observed_state_sha256(
    device_type: str, serial: str, firmware_version: str, adapter: str, settings: dict,
) -> str:
    """Hash the device service sends as ``observed_state_sha256`` and in a result."""
    return canonical_sha256({
        'adapter': adapter, 'device_type': device_type, 'firmware_version': firmware_version or '',
        'serial': serial, 'settings': settings,
    })


def firmware_document(
    package: dm.ClinicFirmwarePackage, revision: int | None, recordings: list[dict],
) -> dict:
    """Claim payload for ``update_firmware``. Its digest is the job's ``payload_sha256``."""
    return {
        'desired_revision': revision or 0, 'package_id': package.id, 'version': package.version,
        'sha256': package.sha256, 'size': int(package.size), 'recordings': list(recordings),
    }


def _problem(status, code):
    response = jsonify(type='about:blank', title=_TITLES.get(status, 'Fehler'), status=status, code=code,
                       correlation_id=str(uuid.uuid4()))
    response.status_code = status
    response.mimetype = 'application/problem+json'
    response.headers['Cache-Control'] = 'no-store'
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
        body = json.loads(_read_limited(MAX_JSON_BYTES).decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        raise _Refusal(400, 'invalid') from None
    if not isinstance(body, dict):
        raise _Refusal(400, 'invalid')
    return body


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


def _public_settings(settings, capabilities):
    clean = {}
    for key, values in (settings or {}).items():
        if key not in dm._CAPABILITIES or not capabilities.get(key) or not isinstance(values, dict):
            continue
        clean[key] = {name: item for name, item in values.items() if name != 'password_set'}
    return clean


def _latest_state(device_id):
    return dm.ClinicDeviceState.query.filter_by(device_id=device_id).order_by(
        dm.ClinicDeviceState.reported_at.desc(), dm.ClinicDeviceState.id.desc()).first()


def _state_hash(device, state):
    return observed_state_sha256(
        device.device_type, device.serial, state.firmware_version, state.adapter, state.settings)


def _bind_profile(device):
    if device.profile_id:
        return db.session.get(dm.ClinicDeviceProfile, device.profile_id)
    if device.status != 'active':
        return None
    rows = dm.ClinicDeviceProfile.query.filter_by(device_type=device.device_type).all()
    if len(rows) != 1:
        return None
    device.profile_id = rows[0].id
    audit.record_in_tx('admin.device.changed', actor_kind='system', details={'fields': ['profile_id']})
    return rows[0]


def _target_settings(device, reported, capabilities):
    profile = _bind_profile(device)
    target = _public_settings(reported, capabilities)
    if profile is not None:
        for key, values in profile.settings.items():
            if capabilities.get(key) and key in dm._CAPABILITIES:
                target[key] = values
    if capabilities.get('author_list') and dm._assignments(device.id):
        try:
            target['author_list'] = dm.derive_author_list(device.id)
        except dm.DeviceManagementError:
            target.pop('author_list', None)
    encryption = target.get('recording_encryption')
    reported_encryption = _public_settings(reported, capabilities).get('recording_encryption')
    if isinstance(encryption, dict) and encryption.get('enabled') is True and not (reported_encryption or {}).get('enabled'):
        if reported_encryption:
            target['recording_encryption'] = reported_encryption
        else:
            target.pop('recording_encryption', None)
    return (profile.revision if profile is not None else 1), target


def _auto_apply(device, state, now):
    """Open an apply job when the connected device differs from its preset."""
    if device.status != 'active':
        return
    capabilities = state.capabilities or {}
    revision, target = _target_settings(device, state.settings, capabilities)
    if not target or target == _public_settings(state.settings, capabilities):
        return
    dm.validate_settings(target)
    digest = canonical_sha256({'desired_revision': revision, 'settings': target})
    existing = {row.id for row in dm._jobs(device.id).filter(dm._LIVE)}
    try:
        job = dm.enqueue_job(
            device.id, 'apply_settings', desired_revision=revision, expected_settings=target,
            payload_sha256=digest, now=now)
    except dm.DeviceManagementError as exc:
        if exc.code in ('conflict', 'forbidden'):
            return
        raise
    if job.id not in existing:
        audit.record_in_tx(
            'admin.device.job_created', actor_kind='system',
            details={'device_id': device.id, 'kind': job.kind, 'desired_revision': job.desired_revision})


def _import_open(device):
    if not device.import_root_id:
        return False
    from src.clinic.agent_channel import ClinicAgentIngest, ClinicAgentInventory
    rows = ClinicAgentInventory.query.filter_by(root_id=device.import_root_id).all()
    for row in rows:
        stored = ClinicAgentIngest.query.filter_by(
            source_id=row.source_id, snapshot_version=row.snapshot_version, state='STORED').first()
        if stored is None:
            return True
    return False


def _stored_recordings(device):
    if not device.import_root_id:
        return []
    from src.clinic.agent_channel import ClinicAgentIngest, ClinicAgentInventory
    rows = ClinicAgentInventory.query.filter_by(root_id=device.import_root_id).all()
    found = []
    for row in rows:
        stored = ClinicAgentIngest.query.filter_by(
            source_id=row.source_id, snapshot_version=row.snapshot_version, state='STORED').first()
        if stored is None:
            continue
        name = Path(row.relative_path).name
        found.append({'name': name, 'sha256': row.sha256, 'stored': True})
    return sorted(found, key=lambda item: item['name'])


def _apply_body(job):
    plain = {'desired_revision': job.desired_revision, 'settings': job.expected_settings}
    if canonical_sha256(plain) == job.payload_sha256:
        return plain
    enabled = (job.expected_settings or {}).get('recording_encryption', {}).get('enabled') is True
    password = dm.get_encryption_password(job.device_id) if enabled else None
    secret = {**plain, 'encryption_password': password} if password else None
    if secret is None or canonical_sha256(secret) != job.payload_sha256:
        raise dm.DeviceManagementError('conflict', 'payload')
    return secret


def _payload(job, device):
    if job.kind == 'read_state':
        body = {'desired_revision': job.desired_revision, 'firmware_package_id': job.firmware_package_id,
                'settings': job.expected_settings}
    elif job.kind == 'apply_settings':
        body = _apply_body(job)
    else:
        package = db.session.get(dm.ClinicFirmwarePackage, job.firmware_package_id)
        if package is None:
            raise dm.DeviceManagementError('not_found', 'firmware package')
        body = firmware_document(package, job.desired_revision, _stored_recordings(device))
    if canonical_sha256(body) != job.payload_sha256:
        raise dm.DeviceManagementError('conflict', 'payload')
    return body


def _head(job, device, station, key):
    expires = stamp(job.expires_at)
    fields = {
        'job_id': job.id, 'kind': job.kind, 'station_id': station.id, 'device_type': device.device_type,
        'serial': device.serial, 'payload_sha256': job.payload_sha256, 'expires_at': expires,
    }
    return {**fields, 'signature': dm.sign_job(key, **fields),
            'import_transfer_open': job.kind != 'read_state' and _import_open(device)}


def _visible_jobs(station, now):
    devices = dm.ClinicDevice.query.filter_by(last_station_id=station.id).all()
    present = [row.id for row in devices if timedelta(0) <= now - dm.aware(row.last_seen_at) <= _PRESENT]
    if not present:
        return []
    jobs = dm.ClinicDeviceJob.query.filter(
        dm.ClinicDeviceJob.device_id.in_(present), dm.ClinicDeviceJob.status.in_(('OPEN', 'CLAIMED'))).all()
    visible = []
    for job in jobs:
        dm._refresh_job(job, now)
        if job.status == 'OPEN' or (job.status == 'CLAIMED' and job.station_id == station.id):
            visible.append(job)
    return sorted(visible, key=lambda row: row.id)


def _copy_state(station_id, device, state, now, *, settings=None, firmware=None):
    version = state.firmware_version if firmware is None else firmware
    _, copy = dm.record_state(
        station_id, device_type=device.device_type, serial=device.serial, adapter=state.adapter,
        settings=state.settings if settings is None else settings, capabilities=state.capabilities,
        firmware_version=version, pnp_instance_id_sha256=state.pnp_instance_id_sha256, now=now)
    return copy


def _finish_state(job, device, station, outcome, before_hash, after_hash, firmware_after, now):
    backup = db.session.get(dm.ClinicDeviceState, job.before_state_id) if job.before_state_id else None
    if outcome == 'unknown':
        if after_hash != '':
            raise _Refusal(400, 'invalid')
        return None
    if outcome == 'refused':
        return None
    if job.kind != 'read_state' and backup is None:
        raise dm.DeviceManagementError('conflict', 'job backup required')
    anchor = backup or _latest_state(device.id)
    if anchor is None or _state_hash(device, anchor) != before_hash:
        raise dm.DeviceManagementError('conflict', 'before state')
    if outcome in ('unchanged', 'failed') or (outcome == 'partially_applied' and after_hash == before_hash):
        if after_hash != before_hash:
            raise dm.DeviceManagementError('conflict', 'readback')
        if outcome == 'unchanged' and job.kind != 'read_state':
            return anchor.id
        return _copy_state(station.id, device, anchor, now).id
    settings = job.expected_settings if job.kind == 'apply_settings' else anchor.settings
    version = firmware_after or anchor.firmware_version
    copy = _copy_state(station.id, device, anchor, now, settings=settings, firmware=version)
    if _state_hash(device, copy) != after_hash:
        raise dm.DeviceManagementError('conflict', 'readback')
    return copy.id


def _firmware_file(package, root):
    folder = (Path(root) / 'device-firmware').resolve()
    path = (folder / package.sha256).resolve()
    relative = str(package.storage_ref).replace('\\', '/')
    if relative not in (package.sha256, f'device-firmware/{package.sha256}'):
        raise _Refusal(404, 'not_found')
    if path.parent != folder or not path.is_file() or path.stat().st_size != package.size:
        raise _Refusal(404, 'not_found')
    if path.stat().st_size > MAX_FIRMWARE_BYTES:
        raise _Refusal(413, 'payload_too_large')
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != package.sha256:
        raise dm.DeviceManagementError('conflict', 'firmware bytes')
    return data


def _slice(data):
    header = request.headers.get('Range', '')
    if header in ('', 'bytes=0-'):
        return data, 200, None
    match = re.fullmatch(r'bytes=(\d+)-(\d*)', header)
    if match is None:
        raise _Refusal(416, 'invalid')
    start = int(match.group(1))
    end = int(match.group(2)) if match.group(2) else len(data) - 1
    if start > end or start >= len(data) or end >= len(data):
        raise _Refusal(416, 'invalid')
    return data[start:end + 1], 206, f'bytes {start}-{end}/{len(data)}'


def create_blueprint(proxy_secret, master_secret, *, firmware_root) -> Blueprint:
    """Machine routes. ``proxy_secret`` is the secret shared with the trusted ingress."""
    secret = proxy_secret.encode('utf-8') if isinstance(proxy_secret, str) else bytes(proxy_secret)
    master = master_secret.encode('utf-8') if isinstance(master_secret, str) else bytes(master_secret)
    if len(secret) < MIN_SECRET_BYTES or len(master) < MIN_SECRET_BYTES:
        raise ValueError('device service secrets must be at least 32 bytes')
    bp = Blueprint('clinic_device_service', __name__, url_prefix=PREFIX)

    @bp.before_request
    def authenticate():
        sent = request.headers.get(PROXY_SECRET_HEADER, '').encode('utf-8')
        fingerprint = _fingerprint(request.headers.get(FINGERPRINT_HEADER))
        station = dm.ClinicDeviceStation.query.filter_by(credential_fingerprint=fingerprint).one_or_none() if fingerprint else None
        if not hmac.compare_digest(sent, secret) or station is None or not station.enabled:
            return _problem(401, 'unauthorized')
        g.device_station = station
        return None

    def handled(view):
        def run(*args, **kwargs):
            try:
                response = view(*args, **kwargs)
                db.session.commit()
                return response
            except _Refusal as refusal:
                db.session.rollback()
                return _problem(refusal.status, refusal.code)
            except dm.DeviceManagementError as exc:
                db.session.rollback()
                if exc.code == 'conflict' and 'lease' in str(exc) and getattr(g, 'device_audit', None):
                    audit.record_in_tx(
                        'device.job.finished', actor_kind='system', outcome='denied', details=g.device_audit)
                    db.session.commit()
                return _problem(_STATUS.get(exc.code, 400), exc.code)
            except IntegrityError:
                db.session.rollback()
                return _problem(409, 'conflict')
            except SQLAlchemyError:
                db.session.rollback()
                return _problem(503, 'dependency_unavailable')
            except Exception as exc:  # noqa: BLE001 - never echo internals; type only, no payload
                db.session.rollback()
                bp.logger.error(
                    f'device service route {request.endpoint} failed: {type(exc).__name__}')
                return _problem(500, 'internal_error')
        run.__name__ = view.__name__
        return run

    @bp.put('/states')
    @handled
    def states():
        body = _json_body()
        if set(body) != {'devices'} or not isinstance(body['devices'], list) or len(body['devices']) > 32:
            raise _Refusal(400, 'invalid')
        now = dm.utcnow()
        seen = set()
        for item in body['devices']:
            if not isinstance(item, dict) or set(item) != _STATE_KEYS or not isinstance(item['settings'], dict):
                raise _Refusal(400, 'invalid')
            if not isinstance(item['capabilities'], dict):
                raise _Refusal(400, 'invalid')
            device, state = dm.record_state(
                g.device_station.id, device_type=item['device_type'], serial=item['serial'],
                settings=item['settings'], capabilities=item['capabilities'], adapter=item['adapter'],
                firmware_version=_text(item, 'firmware_version'),
                pnp_instance_id_sha256=_sha(item.get('pnp_instance_id_sha256')), now=now)
            if device.id in seen:
                raise _Refusal(400, 'invalid')
            seen.add(device.id)
            _auto_apply(device, state, now)
        return _ok({'accepted': len(seen)})

    @bp.get('/jobs')
    @handled
    def jobs():
        station = g.device_station
        now = dm.utcnow()
        key = dm.derive_station_key(master, station.id, station.key_version)
        listed = []
        for job in _visible_jobs(station, now):
            device = db.session.get(dm.ClinicDevice, job.device_id)
            listed.append(_head(job, device, station, key))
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
        station = g.device_station
        job, device = _locked(job_id)
        now = dm.utcnow()
        # An expired lease is not a replay: the old key stays in the claim history.
        dm._refresh_job(job, now)
        if serial != device.serial:
            raise dm.DeviceManagementError('conflict', 'claim key reused')
        if job.kind != 'read_state' and _import_open(device):
            raise dm.DeviceManagementError('conflict', 'import transfer is open')
        replay = (job.status, job.station_id, job.claim_key) == ('CLAIMED', station.id, key_id)
        if not replay:
            latest = _latest_state(device.id)
            if latest is None or _state_hash(device, latest) != observed:
                raise dm.DeviceManagementError('conflict', 'observed state')
            job = dm.claim_job(job.id, station.id, key_id, now=now)
            if job.kind != 'read_state':
                backup = _copy_state(station.id, device, latest, now)
                dm.save_job_backup(job.id, station.id, key_id, backup.id, now=now)
        payload = _payload(job, device)
        signed = _head(job, device, station, dm.derive_station_key(master, station.id, station.key_version))
        signed['lease_until'] = stamp(job.lease_until)
        signed['payload'] = payload
        return _ok(signed)

    @bp.post('/jobs/<job_id>/result')
    @handled
    def result(job_id):
        body = _json_body()
        if set(body) != _RESULT_KEYS or not isinstance(body['results'], list) or len(body['results']) > 8:
            raise _Refusal(400, 'invalid')
        for row in body['results']:
            if (not isinstance(row, dict) or set(row) != {'key', 'status'} or row['key'] not in _SETTING_KEYS
                    or row['status'] not in _RESULT_STATUS):
                raise _Refusal(400, 'invalid')
        outcome = body['outcome']
        if outcome not in dm.OUTCOMES:
            raise _Refusal(400, 'invalid')
        detail = body['detail']
        if not isinstance(detail, str) or len(detail) > 240 or re.search(r'[\x00-\x1f]', detail):
            raise _Refusal(400, 'invalid')
        firmware_after = body['firmware_version_after']
        if not isinstance(firmware_after, str) or len(firmware_after) > 64:
            raise _Refusal(400, 'invalid')
        result_key = _idempotency_key()
        station = g.device_station
        job, device = _locked(job_id)
        if (job.station_id, job.result_key) == (station.id, result_key) and (job.result or {}).get('outcome') == outcome:
            return _ok({'status': job.status})
        now = dm.utcnow()
        g.device_audit = {'device_id': device.id, 'kind': job.kind, 'outcome': outcome, 'station_id': station.id} \
            if job.status == 'CLAIMED' else None
        if outcome == 'refused' and job.status == 'OPEN':
            job = dm.claim_job(job.id, station.id, result_key, now=now)
        after_id = _finish_state(
            job, device, station, outcome, _sha(body.get('before_state_sha256')),
            _sha(body.get('after_state_sha256'), empty=True), firmware_after or None, now)
        job = dm.finish_job(
            job.id, station.id, job.claim_key, result_key, outcome, after_state_id=after_id, now=now)
        g.device_audit = None
        audit.record_in_tx(
            'device.job.finished', actor_kind='system',
            details={'device_id': device.id, 'kind': job.kind, 'outcome': outcome, 'station_id': station.id})
        if job.status == 'UNKNOWN':
            recovery = dm._jobs(device.id).filter_by(kind='read_state', status='OPEN').one_or_none()
            if recovery is not None:
                audit.record_in_tx(
                    'admin.device.job_created', actor_kind='system',
                    details={'device_id': device.id, 'kind': recovery.kind, 'desired_revision': recovery.desired_revision})
        return _ok({'status': job.status})

    @bp.get('/firmware/<package_id>')
    @handled
    def firmware(package_id):
        station = g.device_station
        package = db.session.get(dm.ClinicFirmwarePackage, _token(package_id))
        if package is None or package.status != 'approved':
            raise _Refusal(404, 'not_found')
        now = dm.utcnow()
        job = dm.ClinicDeviceJob.query.filter_by(
            firmware_package_id=package.id, kind='update_firmware', station_id=station.id, status='CLAIMED').one_or_none()
        if job is None or not station.firmware_allowed:
            raise _Refusal(403, 'forbidden')
        dm._refresh_job(job, now)
        if job.status != 'CLAIMED' or not dm.aware(job.claimed_at) <= now < dm.aware(job.lease_until):
            raise _Refusal(403, 'forbidden')
        data, status, content_range = _slice(_firmware_file(package, firmware_root))
        response = Response(data, status=status, mimetype='application/octet-stream')
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-SHA256'] = package.sha256
        response.headers['Accept-Ranges'] = 'bytes'
        if content_range:
            response.headers['Content-Range'] = content_range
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
