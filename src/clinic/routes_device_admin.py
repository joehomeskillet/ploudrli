"""Browser-session administration and team-lead read view for Philips dictation devices."""

from __future__ import annotations

from uuid import UUID

from flask import Blueprint, abort, current_app, jsonify, request, session
from flask_login import current_user
from flask_wtf.csrf import CSRFError, ValidationError, validate_csrf
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from src.clinic import agent_channel, firmware_catalog, worklist_entries
from src.clinic import device_admin_view as views
from src.clinic import device_management as dm
from src.clinic.admin_dictation_access import _is_active_site_admin
from src.clinic.identity import ClinicAccountPolicy
from src.database import db
from src.services import audit

PREFIX = "/api/admin/clinic/devices"
MAX_BODY_BYTES = 16 * 1024
_READ_ENDPOINTS = frozenset({
    "clinic_device_admin.list_devices",
    "clinic_device_admin.get_device",
    "clinic_device_admin.list_device_states",
})
_DEVICE_PATCH_FIELDS = frozenset({"label", "status", "profile_id", "import_root_id"})
_STATION_PATCH_FIELDS = frozenset({"display_name", "enabled", "firmware_allowed"})
_JOB_SETTINGS_FIELDS = frozenset({
    "kind", "expected_revision", "settings", "desired_revision", "derive_author_list", "default_author",
})
_ERROR_STATUS = {
    "invalid": 400, "forbidden": 403, "firmware_blocked": 403, "not_found": 404,
    "conflict": 409, "revision_conflict": 409, "credential_already_registered": 409,
    "payload_too_large": 413, "unavailable": 503, "dependency_unavailable": 503,
}
_PACKAGE_FORM_FIELDS = frozenset({"device_type", "version", "origin", "sha256"})
_PACKAGE_REQUIRED_FIELDS = frozenset({"device_type", "version", "origin"})


def _error(status: int, code: str):
    return jsonify(error=code.replace("_", " "), code=code), status


def _body(*, allow_empty: bool = False) -> dict:
    request.max_content_length = min(request.max_content_length or MAX_BODY_BYTES, MAX_BODY_BYTES)
    raw = request.get_data()
    if len(raw) > MAX_BODY_BYTES:
        abort(413)
    if allow_empty and not raw.strip():
        return {}
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise dm.DeviceManagementError("invalid", "json object expected")
    return body


def _clean_text(value: object, what: str, max_len: int = 120) -> str:
    if not isinstance(value, str):
        raise dm.DeviceManagementError("invalid", what)
    cleaned = value.strip()
    if not 1 <= len(cleaned) <= max_len or not cleaned.isprintable():
        raise dm.DeviceManagementError("invalid", what)
    return cleaned


def _clean_uuid(value: object, what: str) -> str:
    if not isinstance(value, str):
        raise dm.DeviceManagementError("invalid", what)
    try:
        return str(UUID(value))
    except ValueError:
        raise dm.DeviceManagementError("invalid", what) from None


def _audit_tx(event_name: str, *, outcome: str = "success", **details) -> None:
    event = audit.record_in_tx(
        event_name, actor_kind="session", actor_user_id=current_user.id, force=True, outcome=outcome, details=details,
    )
    if event is None:
        db.session.rollback()
        raise dm.DeviceManagementError("dependency_unavailable", "audit unavailable")


def _audit_changed(fields: list[str], **ids) -> None:
    _audit_tx('admin.device.changed', fields=sorted(fields), **ids)


def _audit_job_created(job) -> None:
    _audit_tx('admin.device.job_created', device_id=job.device_id, job_id=job.id, kind=job.kind,
              desired_revision=job.desired_revision, trigger="manual" if job.created_by else "auto")


def _audit_lost_writes(lost: list) -> None:
    for job, recovery in lost:
        _audit_changed(["job_unknown"], device_id=job.device_id, job_id=job.id)
        _audit_job_created(recovery)


def _settle_writes(device_id: str) -> bool:
    """Persist expired begun writes first, so that a later refusal cannot roll them back."""
    lost = dm.settle_writes(device_id, dm.utcnow())
    _audit_lost_writes(lost)
    db.session.commit()
    return bool(lost)


def _expire_imports() -> None:
    """N1: release import reservations past their time limit, audited and committed on their own."""
    for job, recovery in dm.expire_import_reservations(dm.utcnow()):
        _audit_changed(["job_import_expired"], device_id=job.device_id, job_id=job.id)
        if recovery is not None:
            _audit_lost_writes([(job, recovery)])
    db.session.commit()


def _rotate_station_key(station, secret: bytes) -> str:
    """New signing key under the station row lock: withdraw its claims, audit, return the new key."""
    station.key_version += 1
    claimed = dm.ClinicDeviceJob.query.filter_by(station_id=station.id, status="CLAIMED").all()
    lost = dm.release_station_claims(station.id, dm.utcnow())
    key_hex = dm.derive_station_key(secret, station.id, station.key_version).hex()
    _audit_changed(["station_signing_key"], station_id=station.id)
    for job in claimed:
        field = {"OPEN": "job_reopened", "EXPIRED": "job_expired"}.get(job.status)
        if field:
            _audit_changed([field], station_id=station.id, device_id=job.device_id, job_id=job.id)
    _audit_lost_writes(lost)
    return key_hex


def _require_visible_device(device_id: str) -> tuple[dm.ClinicDevice, set[int] | None]:
    """The device and, for a team lead, the authors whose data may be shown (None: administration)."""
    device = db.session.get(dm.ClinicDevice, device_id)
    if device is None:
        raise dm.DeviceManagementError("not_found", "device")
    if _is_active_site_admin(db.session, current_user):
        return device, None
    visible_authors = views.visible_author_ids(current_user.id)
    if not any(row.user_id in visible_authors for row in dm._assignments(device_id)):
        raise dm.DeviceManagementError("forbidden", "device outside led pools")
    return device, visible_authors


def create_blueprint(master_secret: bytes) -> Blueprint:
    bp = Blueprint("clinic_device_admin", __name__, url_prefix=PREFIX)

    @bp.url_value_preprocessor
    def cap_json_body(endpoint, _values):
        # Runs before every before_request hook, so the cap holds before the global CSRF hook reads a form.
        if (request.method in {"POST", "PUT", "PATCH", "DELETE"}
                and not (endpoint or "").endswith(".upload_firmware_package")):
            request.max_content_length = min(request.max_content_length or MAX_BODY_BYTES, MAX_BODY_BYTES)

    def _require_master_secret() -> bytes:
        if not isinstance(master_secret, bytes) or len(master_secret) < 32:
            raise dm.DeviceManagementError("dependency_unavailable", "master secret unavailable")
        return master_secret

    @bp.before_request
    def require_access():
        if not (current_user.is_authenticated and current_user.is_active
                and session.get("_user_id") == current_user.get_id()):
            return _error(401, "unauthenticated")
        account = db.session.get(ClinicAccountPolicy, current_user.id)
        if account is None or account.status != "active":
            return _error(403, "forbidden")
        if not _is_active_site_admin(db.session, current_user):
            if request.endpoint not in _READ_ENDPOINTS or not worklist_entries._led_author_pools(current_user.id):
                return _error(403, "forbidden")
        if request.method in {"POST", "PUT", "PATCH", "DELETE"} and current_app.config.get("WTF_CSRF_ENABLED", True):
            try:
                validate_csrf(request.headers.get("X-CSRFToken") or request.headers.get("X-CSRF-Token"))
            except ValidationError:
                return _error(403, "csrf_failed")
        return None

    @bp.after_request
    def prevent_caching(response):
        response.cache_control.no_store = True
        return response

    @bp.errorhandler(413)
    def too_large(_exc):
        return _error(413, "payload_too_large")

    @bp.errorhandler(CSRFError)
    def csrf_failed(_exc):
        return _error(403, "csrf_failed")

    @bp.errorhandler(dm.DeviceManagementError)
    def domain_error(exc):
        return _error(_ERROR_STATUS.get(exc.code, 400), exc.code)

    @bp.errorhandler(agent_channel.AgentChannelError)
    def channel_error(exc):
        return _error(_ERROR_STATUS.get(exc.code, 400), exc.code)

    @bp.errorhandler(SQLAlchemyError)
    def database_error(_exc):
        db.session.rollback()
        current_app.logger.error("Device administration: database error")
        return _error(503, "dependency_unavailable")

    @bp.get("")
    def list_devices():
        is_admin = _is_active_site_admin(db.session, current_user)
        query = dm.ClinicDevice.query.order_by(dm.ClinicDevice.last_seen_at.desc(), dm.ClinicDevice.id)
        authors = None
        if is_admin:
            devices = query.all()
        else:
            authors = views.visible_author_ids(current_user.id)
            visible_ids = {
                did for (did,) in db.session.query(dm.ClinicDeviceAssignment.device_id).filter(
                    dm.ClinicDeviceAssignment.valid_to.is_(None), dm.ClinicDeviceAssignment.user_id.in_(authors),
                ).all()
            } if authors else set()
            devices = query.filter(dm.ClinicDevice.id.in_(visible_ids)).all() if visible_ids else []
        items = views.build_device_items(devices, visible=authors)
        return jsonify(items=items, count=len(items), read_only=not is_admin)

    @bp.get("/<uuid:device_id>")
    def get_device(device_id):
        device, visible = _require_visible_device(str(device_id))
        return jsonify(views.build_device_detail(device, visible=visible))

    @bp.get("/<uuid:device_id>/states")
    def list_device_states(device_id):
        device_id = str(device_id)
        _, visible = _require_visible_device(device_id)
        try:
            limit = int(request.args.get("limit", 20))
        except ValueError:
            raise dm.DeviceManagementError("invalid", "limit") from None
        if not 1 <= limit <= 100:
            raise dm.DeviceManagementError("invalid", "limit")
        rows = dm.ClinicDeviceState.query.filter_by(device_id=device_id).order_by(
            dm.ClinicDeviceState.reported_at.desc(), dm.ClinicDeviceState.id.desc()).limit(limit).all()
        items = views.serialize_states(rows, visible)
        return jsonify(items=items, count=len(items))

    @bp.patch("/<uuid:device_id>")
    def update_device(device_id):
        device_id = str(device_id)
        body = _body()
        if not body or body.keys() - _DEVICE_PATCH_FIELDS:
            return _error(400, "invalid")
        device = dm._lock_device(device_id)
        changed: list[str] = []
        if "label" in body:
            label = None if body["label"] is None else _clean_text(body["label"], "label")
            if device.label != label:
                device.label = label
                changed.append("label")
        if "status" in body:
            if body["status"] not in ("active", "retired", "lost"):
                return _error(400, "invalid")
            if device.status != body["status"]:
                device.status = body["status"]
                changed.append("status")
        if "profile_id" in body:
            pid = None if body["profile_id"] is None else _clean_uuid(body["profile_id"], "profile_id")
            if pid is not None:
                profile = db.session.get(dm.ClinicDeviceProfile, pid)
                if profile is None:
                    return _error(404, "not_found")
                if profile.device_type != device.device_type:
                    return _error(400, "invalid")
            if device.profile_id != pid:
                device.profile_id = pid
                changed.append("profile_id")
        if "import_root_id" in body:
            rid = None if body["import_root_id"] is None else agent_channel.clean_id(body["import_root_id"], "import_root_id")
            if rid is not None and len(rid) > 128:
                return _error(400, "invalid")
            if device.import_root_id != rid:
                device.import_root_id = rid
                changed.append("import_root_id")
        if changed:
            _audit_changed(changed, device_id=device_id)
        db.session.commit()
        return jsonify(views.build_device_items([device])[0])

    @bp.put("/<uuid:device_id>/assignments")
    def set_assignments(device_id):
        device_id = str(device_id)
        body = _body()
        if body.keys() != {"kind", "user_ids"} or not isinstance(body["user_ids"], list):
            return _error(400, "invalid")
        kind, user_ids = body["kind"], body["user_ids"]
        if (len(user_ids) > 128 or any(type(uid) is not int or not 0 < uid < 2**31 for uid in user_ids)
                or len(set(user_ids)) != len(user_ids)):
            return _error(400, "invalid")
        if ClinicAccountPolicy.query.filter(
            ClinicAccountPolicy.user_id.in_(user_ids), ClinicAccountPolicy.status == "active",
        ).count() != len(user_ids):
            return _error(400, "invalid")
        device = dm._lock_device(device_id)
        old_ids = sorted(row.user_id for row in dm._assignments(device_id))
        new_ids = sorted(user_ids)
        rows = dm.replace_assignments(device_id, user_ids, kind, current_user.id)
        synced = dm.sync_import_author(device, user_ids, kind, current_user.id)
        _audit_tx(
            'admin.device.assigned', device_id=device_id, kind=kind,
            old=old_ids if len(old_ids) <= 20 else len(old_ids),
            new=new_ids if len(new_ids) <= 20 else len(new_ids),
        )
        if synced is not None:
            previous, author_id, source_id = synced
            _audit_tx(
                'admin.setting.changed',
                key=f'clinic_import_routing:{source_id}',
                old=previous,
                new=author_id,
            )
        db.session.commit()
        names = views.user_names({row.user_id for row in rows})
        return jsonify(device_id=device_id, kind=kind, assignments=views.serialize_assignments(rows, names))

    @bp.put("/<uuid:device_id>/secret")
    def set_secret(device_id):
        device_id = str(device_id)
        body = _body()
        if body.keys() - {"kind", "password", "expected_revision"} or {"kind", "password"} - body.keys():
            return _error(400, "invalid")
        if body["kind"] != "encryption":
            return _error(400, "invalid")
        dm._lock_device(device_id)
        if "expected_revision" in body:
            expected = body["expected_revision"]
            if type(expected) is not int or expected < 0:
                return _error(400, "invalid")
        _audit_tx('admin.device.secret_set', outcome="denied", device_id=device_id, kind="encryption")
        db.session.commit()
        return _error(403, "recording_encryption_disabled")

    @bp.get("/profiles")
    def list_profiles():
        rows = dm.ClinicDeviceProfile.query.order_by(
            dm.ClinicDeviceProfile.device_type, dm.ClinicDeviceProfile.name, dm.ClinicDeviceProfile.id).all()
        items = [views.serialize_profile(row) for row in rows]
        return jsonify(items=items, count=len(items))

    @bp.post("/profiles")
    def create_profile():
        body = _body()
        if body.keys() != {"name", "device_type", "settings"}:
            return _error(400, "invalid")
        device_type = firmware_catalog.normalize_device_type(body["device_type"])
        if device_type is None:
            return _error(400, "invalid")
        profile = dm.ClinicDeviceProfile(
            name=_clean_text(body["name"], "profile name"), device_type=device_type,
            settings=dm.validate_settings(body["settings"]), revision=1, updated_by=current_user.id,
        )
        db.session.add(profile)
        db.session.flush()
        _audit_changed(["profile_created"], profile_id=profile.id)
        db.session.commit()
        return jsonify(views.serialize_profile(profile)), 201

    @bp.put("/profiles/<uuid:profile_id>")
    def update_profile(profile_id):
        profile_id = str(profile_id)
        body = _body()
        if body.keys() - {"expected_revision", "name", "settings"} or "expected_revision" not in body or not (
            body.keys() & {"name", "settings"}
        ):
            return _error(400, "invalid")
        expected_revision = body["expected_revision"]
        if type(expected_revision) is not int or expected_revision < 1:
            return _error(400, "invalid")
        if db.session.get(dm.ClinicDeviceProfile, profile_id) is None:
            return _error(404, "not_found")
        updates: dict = {
            dm.ClinicDeviceProfile.revision: dm.ClinicDeviceProfile.revision + 1,
            dm.ClinicDeviceProfile.updated_by: current_user.id,
            dm.ClinicDeviceProfile.updated_at: dm.utcnow(),
        }
        changed: list[str] = []
        if "name" in body:
            updates[dm.ClinicDeviceProfile.name] = _clean_text(body["name"], "profile name")
            changed.append("profile_name")
        if "settings" in body:
            updates[dm.ClinicDeviceProfile.settings] = dm.validate_settings(body["settings"])
            changed.append("profile_settings")
        if dm.ClinicDeviceProfile.query.filter_by(id=profile_id, revision=expected_revision).update(
            updates, synchronize_session=False,
        ) != 1:
            db.session.rollback()
            return _error(409, "revision_conflict")
        _audit_changed(changed, profile_id=profile_id)
        db.session.commit()
        return jsonify(views.serialize_profile(db.session.get(dm.ClinicDeviceProfile, profile_id, populate_existing=True)))

    @bp.post("/<uuid:device_id>/jobs")
    def create_job(device_id):
        device_id = str(device_id)
        body = _body()
        kind = body.get("kind")
        if kind == "update_firmware":
            return _error(403, "firmware_blocked")
        if kind not in ("read_state", "apply_settings"):
            return _error(400, "invalid")
        _expire_imports()
        _settle_writes(device_id)
        device = dm._lock_device(device_id)
        existing_live = dm._jobs(device_id).filter_by(kind=kind).filter(dm._LIVE).one_or_none()
        existing_id = existing_live.id if existing_live else None
        if kind == "read_state":
            if body.keys() != {"kind"}:
                return _error(400, "invalid")
            job = dm.enqueue_job(device_id, "read_state", created_by=current_user.id)
        else:
            if body.keys() - _JOB_SETTINGS_FIELDS:
                return _error(400, "invalid")
            profile = db.session.get(dm.ClinicDeviceProfile, device.profile_id) if device.profile_id else None
            if "expected_revision" in body:
                expected_rev = body["expected_revision"]
                if type(expected_rev) is not int or expected_rev < 1:
                    return _error(400, "invalid")
                if profile is None or profile.revision != expected_rev:
                    return _error(409, "revision_conflict")
            settings = body["settings"] if "settings" in body else (dict(profile.settings) if profile else None)
            desired = body["desired_revision"] if "desired_revision" in body else (profile.revision if profile else None)
            if not isinstance(settings, dict) or type(desired) is not int or desired <= 0:
                return _error(400, "invalid")
            if body.get("derive_author_list") is True:
                default_author = body.get("default_author")
                if default_author is not None and not isinstance(default_author, str):
                    return _error(400, "invalid")
                settings = {**settings, "author_list": dm.derive_author_list(device_id, default=default_author)}
            elif "derive_author_list" in body and type(body["derive_author_list"]) is not bool:
                return _error(400, "invalid")
            dm.validate_settings(settings)
            job = dm.enqueue_job(device_id, "apply_settings", desired_revision=desired,
                                 expected_settings=settings, created_by=current_user.id)
        created_new = job.id != existing_id
        if created_new:
            if existing_live is not None and existing_live.status == "CANCELLED":
                _audit_changed(["job_cancelled"], device_id=device_id, job_id=existing_id)
            _audit_job_created(job)
        db.session.commit()
        return jsonify(views.serialize_job(job)), (201 if created_new else 200)

    @bp.post("/<uuid:device_id>/jobs/<uuid:job_id>/cancel")
    def cancel_job(device_id, job_id):
        device_id, job_id = str(device_id), str(job_id)
        _body(allow_empty=True)
        job, _ = dm._locked_job(job_id)
        if job.device_id != device_id:
            return _error(404, "not_found")
        _settle_writes(device_id)
        now = dm.utcnow()
        job, _ = dm._locked_job(job_id)
        dm._refresh_job(job, now)
        if job.status not in ("OPEN", "CLAIMED"):
            db.session.rollback()
            return _error(409, "conflict")
        if dm.write_begun(job):
            db.session.rollback()
            return _error(409, "write_started")
        job.status, job.finished_at = "CANCELLED", now
        _audit_changed(["job_cancelled"], device_id=device_id, job_id=job_id)
        db.session.commit()
        return jsonify(views.serialize_job(job))

    @bp.post("/<uuid:device_id>/jobs/<uuid:job_id>/release-import")
    def release_import(device_id, job_id):
        """N1: administration ends the import reservation of a write whose lease is over."""
        device_id, job_id = str(device_id), str(job_id)
        if _body(allow_empty=True):
            return _error(400, "invalid")
        job, _ = dm._locked_job(job_id)
        if job.device_id != device_id:
            return _error(404, "not_found")
        _expire_imports()
        _settle_writes(device_id)
        job, _ = dm._locked_job(job_id)
        if job.status == "CLAIMED":
            db.session.rollback()
            return _error(409, "write_in_progress")
        if job.import_guard_root_id is None:
            db.session.rollback()
            return _error(409, "no_import_reservation")
        dm.release_import(job)
        _audit_changed(["job_import_released"], device_id=device_id, job_id=job_id)
        db.session.commit()
        return jsonify(views.serialize_job(job))

    @bp.get("/stations")
    def list_stations():
        rows = dm.ClinicDeviceStation.query.order_by(
            dm.ClinicDeviceStation.display_name, dm.ClinicDeviceStation.id).all()
        items = [views.serialize_station(row) for row in rows]
        return jsonify(items=items, count=len(items))

    @bp.post("/stations")
    def register_station():
        secret = _require_master_secret()
        body = _body()
        if body.keys() - {"display_name", "credential_fingerprint", "firmware_allowed"} or {
            "display_name", "credential_fingerprint",
        } - body.keys():
            return _error(400, "invalid")
        firmware_allowed = body.get("firmware_allowed", False)
        if type(firmware_allowed) is not bool:
            return _error(400, "invalid")
        station = dm.ClinicDeviceStation(
            display_name=_clean_text(body["display_name"], "display_name"),
            credential_fingerprint=agent_channel._fingerprint(body["credential_fingerprint"]),
            firmware_allowed=firmware_allowed,
        )
        db.session.add(station)
        try:
            db.session.flush()
        except IntegrityError:
            db.session.rollback()
            return _error(409, "credential_already_registered")
        key_hex = dm.derive_station_key(secret, station.id, station.key_version).hex()
        _audit_changed(["station_registered"], station_id=station.id)
        db.session.commit()
        return jsonify({**views.serialize_station(station), "signing_key_hex": key_hex}), 201

    @bp.patch("/stations/<uuid:station_id>")
    def update_station(station_id):
        body = _body()
        if not body or body.keys() - _STATION_PATCH_FIELDS:
            return _error(400, "invalid")
        station = db.session.get(dm.ClinicDeviceStation, str(station_id), with_for_update=True, populate_existing=True)
        if station is None:
            return _error(404, "not_found")
        changed: list[str] = []
        if "display_name" in body:
            name = _clean_text(body["display_name"], "display_name")
            if station.display_name != name:
                station.display_name = name
                changed.append("station_display_name")
        for field in ("enabled", "firmware_allowed"):
            if field in body:
                if type(body[field]) is not bool:
                    return _error(400, "invalid")
                if getattr(station, field) != body[field]:
                    setattr(station, field, body[field])
                    changed.append(f"station_{field}")
        if changed:
            _audit_changed(changed, station_id=station.id)
        db.session.commit()
        return jsonify(views.serialize_station(station))

    @bp.post("/stations/<uuid:station_id>/rotate-key")
    def rotate_station_key(station_id):
        secret = _require_master_secret()
        _body(allow_empty=True)
        station = db.session.get(dm.ClinicDeviceStation, str(station_id), with_for_update=True, populate_existing=True)
        if station is None:
            return _error(404, "not_found")
        key_hex = _rotate_station_key(station, secret)
        db.session.commit()
        return jsonify(station_id=station.id, key_version=station.key_version, signing_key_hex=key_hex)

    @bp.post("/stations/<uuid:station_id>/replace-certificate")
    def replace_station_certificate(station_id):
        """M3: swap the client certificate and the signing key in one step. There is no overlap period."""
        secret = _require_master_secret()
        body = _body()
        if body.keys() != {"credential_fingerprint"}:
            return _error(400, "invalid")
        fingerprint = agent_channel._fingerprint(body["credential_fingerprint"])
        station = db.session.get(dm.ClinicDeviceStation, str(station_id), with_for_update=True, populate_existing=True)
        if station is None:
            return _error(404, "not_found")
        if station.credential_fingerprint == fingerprint:
            db.session.rollback()
            return _error(409, "credential_unchanged")
        station.credential_fingerprint = fingerprint
        try:
            db.session.flush()
        except IntegrityError:
            db.session.rollback()
            return _error(409, "credential_already_registered")
        _audit_changed(["station_certificate"], station_id=station.id)
        key_hex = _rotate_station_key(station, secret)
        db.session.commit()
        return jsonify({**views.serialize_station(station), "signing_key_hex": key_hex})

    @bp.get("/firmware-packages")
    def list_firmware_packages():
        if request.args.keys() - {"device_type", "status"} or any(
            len(request.args.getlist(key)) > 1 for key in request.args
        ):
            return _error(400, "invalid")
        rows = firmware_catalog.list_packages(
            device_type=request.args.get("device_type"),
            status=request.args.get("status"),
        )
        items = [firmware_catalog.serialize_package(row) for row in rows]
        return jsonify(items=items, count=len(items))

    @bp.get("/firmware-packages/<uuid:package_id>")
    def get_firmware_package(package_id):
        pkg = firmware_catalog.get_package(str(package_id))
        if pkg is None:
            return _error(404, "not_found")
        return jsonify(firmware_catalog.serialize_package(pkg))

    @bp.post("/firmware-packages")
    def upload_firmware_package():
        limit = firmware_catalog.MAX_PACKAGE_BYTES + 64 * 1024
        request.max_content_length = min(request.max_content_length or limit, limit)
        if request.content_length is not None and request.content_length > limit:
            abort(413)
        if (request.mimetype != "multipart/form-data"
                or set(request.files) != {"file"} or len(request.files.getlist("file")) != 1
                or request.form.keys() - _PACKAGE_FORM_FIELDS
                or _PACKAGE_REQUIRED_FIELDS - request.form.keys()
                or any(len(request.form.getlist(key)) != 1 for key in request.form)):
            return _error(400, "invalid")
        pkg = firmware_catalog.register_package(
            request.files["file"].stream,
            device_type=request.form["device_type"],
            version=request.form["version"],
            origin=request.form["origin"],
            expected_sha256=request.form.get("sha256"),
            actor_user_id=current_user.id,
        )
        storage_ref = pkg.storage_ref
        try:
            _audit_tx(
                'admin.firmware.package_changed',
                device_type=pkg.device_type,
                version=pkg.version,
                status=pkg.status,
            )
            db.session.commit()
        except Exception:
            db.session.rollback()
            firmware_catalog.cleanup_unreferenced_storage(storage_ref)
            raise
        return jsonify(firmware_catalog.serialize_package(pkg)), 201

    @bp.post("/firmware-packages/<uuid:package_id>/approve")
    def approve_firmware_package(package_id):
        if _body(allow_empty=True):
            return _error(400, "invalid")
        pkg = firmware_catalog.approve_package(str(package_id), actor_user_id=current_user.id)
        _audit_tx(
            'admin.firmware.package_changed',
            device_type=pkg.device_type,
            version=pkg.version,
            status=pkg.status,
        )
        db.session.commit()
        return jsonify(firmware_catalog.serialize_package(pkg))

    @bp.post("/firmware-packages/<uuid:package_id>/withdraw")
    def withdraw_firmware_package(package_id):
        if _body(allow_empty=True):
            return _error(400, "invalid")
        pkg = firmware_catalog.withdraw_package(str(package_id))
        _audit_tx(
            'admin.firmware.package_changed',
            device_type=pkg.device_type,
            version=pkg.version,
            status=pkg.status,
        )
        db.session.commit()
        return jsonify(firmware_catalog.serialize_package(pkg))

    return bp
