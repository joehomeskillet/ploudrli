"""HTTP layer of the device-service channel (machine principal only, no browser session)."""

from __future__ import annotations

import hmac
import logging
import sys
import uuid

from flask import Blueprint, g, jsonify, request, send_file
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from src.clinic import agent_channel, firmware_catalog
from src.clinic import device_management as dm
from src.database import db

logger = logging.getLogger(__name__)

PREFIX = "/api/clinic/v1/device-service"
PROXY_SECRET_HEADER = "X-Clinic-Proxy-Secret"
FINGERPRINT_HEADER = "X-Clinic-Client-Cert-Sha256"
MIN_PROXY_SECRET_BYTES = 32

_STATUS = {
    "invalid": 400,
    "forbidden": 403,
    "not_found": 404,
    "conflict": 409,
    "unavailable": 503,
}
_TITLES = {
    400: "Ungültige Anfrage",
    401: "Anmeldung des Gerätedienstes erforderlich",
    403: "Zugriff verweigert",
    404: "Nicht gefunden",
    409: "Konflikt",
    500: "Interner Fehler",
    503: "Dienst nicht verfügbar",
}


def _problem(status: int, code: str):
    response = jsonify(
        type="about:blank",
        title=_TITLES.get(status, "Fehler"),
        status=status,
        code=code,
        correlation_id=str(uuid.uuid4()),
    )
    response.status_code = status
    response.mimetype = "application/problem+json"
    response.headers["Cache-Control"] = "no-store"
    return response


def create_blueprint(proxy_secret: str | bytes) -> Blueprint:
    """Blueprint for the Windows device-service machine channel."""
    secret = proxy_secret.encode("utf-8") if isinstance(proxy_secret, str) else bytes(proxy_secret)
    if len(secret) < MIN_PROXY_SECRET_BYTES:
        raise ValueError(f"proxy secret must be at least {MIN_PROXY_SECRET_BYTES} bytes")
    bp = Blueprint("clinic_device_service", __name__, url_prefix=PREFIX)

    @bp.before_request
    def authenticate():
        sent = request.headers.get(PROXY_SECRET_HEADER, "").encode("utf-8")
        if not hmac.compare_digest(sent, secret):
            return _problem(401, "unauthorized")
        try:
            fingerprint = agent_channel._fingerprint(request.headers.get(FINGERPRINT_HEADER))
        except agent_channel.AgentChannelError:
            return _problem(401, "unauthorized")
        station = dm.ClinicDeviceStation.query.filter_by(credential_fingerprint=fingerprint).first()
        if station is None or not station.enabled:
            return _problem(401, "unauthorized")
        g.clinic_device_station = station
        return None

    @bp.after_request
    def prevent_caching(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @bp.get("/firmware/<uuid:package_id>")
    def download_firmware(package_id):
        try:
            pkg, cm, materialized = firmware_catalog.prepare_package_download(
                g.clinic_device_station.id, str(package_id),
            )
            db.session.commit()
        except dm.DeviceManagementError as exc:
            try:
                db.session.commit()
            except SQLAlchemyError:
                db.session.rollback()
            return _problem(_STATUS.get(exc.code, 400), exc.code)
        except SQLAlchemyError:
            db.session.rollback()
            logger.error("device-service firmware download: database error")
            return _problem(503, "dependency_unavailable")

        try:
            response = send_file(
                materialized.local_path,
                mimetype="application/octet-stream",
                conditional=True,
                download_name=f"{pkg.sha256}.bin",
            )
            response.headers["X-Content-SHA256"] = pkg.sha256
            response.headers["Accept-Ranges"] = "bytes"
            response.headers["Cache-Control"] = "no-store"
            closed = False

            def _cleanup():
                nonlocal closed
                if not closed:
                    closed = True
                    cm.__exit__(None, None, None)

            if response.response is not None and materialized.cleanup_required:
                body = response.response

                def _stream_and_cleanup():
                    try:
                        yield from body
                    finally:
                        if hasattr(body, "close"):
                            body.close()
                        _cleanup()

                response.direct_passthrough = False
                response.response = _stream_and_cleanup()
            response.call_on_close(_cleanup)
            return response
        except HTTPException:
            cm.__exit__(*sys.exc_info())
            raise
        except Exception as exc:  # noqa: BLE001
            cm.__exit__(*sys.exc_info())
            logger.error("device-service firmware download failed: %s", type(exc).__name__)
            return _problem(500, "internal_error")

    return bp
