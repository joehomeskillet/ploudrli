"""Admin switch for offering OpenCloud inside Ploudrli.

GET and PATCH ``/api/clinic/v1/admin/opencloud``. An active site administrator
only. PATCH needs CSRF and a JSON object ``{"enabled": true}`` or
``{"enabled": false}`` — a real boolean, nothing else. Enabling needs the
operator origin from ``opencloud_settings``. The response shows that origin
and the Keycloak issuer and client reference. It never returns a token, a
client secret or a CA path, and GET does not open a connection.

The integrator registers ``blueprint`` and classifies the endpoints in
``ENDPOINTS`` as ADMIN. This module does not edit ``app.py``.
"""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request, session
from flask_login import current_user
from flask_wtf.csrf import CSRFError, ValidationError, validate_csrf
from sqlalchemy.exc import SQLAlchemyError

from src.clinic.admin_dictation_access import _is_active_site_admin
from src.clinic.opencloud_settings import admin_view, can_enable, persist_enabled
from src.database import db

PREFIX = "/api/clinic/v1/admin/opencloud"
MAX_BODY_BYTES = 1024

blueprint = Blueprint("clinic_opencloud_admin", __name__)

ENDPOINTS = (
    "clinic_opencloud_admin.read_settings",
    "clinic_opencloud_admin.update_settings",
)


def _reply(payload: dict, status: int = 200):
    response = jsonify(payload)
    response.status_code = status
    response.headers["Cache-Control"] = "no-store"
    return response


def _error(status: int, code: str):
    return _reply({"error": code.replace("_", " "), "code": code}, status)


@blueprint.before_request
def _guard():
    if not (current_user.is_authenticated and current_user.is_active
            and session.get("_user_id") == current_user.get_id()):
        return _error(401, "unauthenticated")
    if not _is_active_site_admin(db.session, current_user):
        return _error(403, "forbidden")
    if request.method != "GET" and current_app.config.get("WTF_CSRF_ENABLED", True):
        try:
            validate_csrf(request.headers.get("X-CSRFToken") or request.headers.get("X-CSRF-Token"))
        except ValidationError:
            return _error(403, "csrf_failed")
    return None


@blueprint.errorhandler(CSRFError)
def _csrf_failed(_exc):
    return _error(403, "csrf_failed")


@blueprint.after_request
def _no_store(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@blueprint.get(PREFIX)
def read_settings():
    return _reply(admin_view())


@blueprint.patch(PREFIX)
def update_settings():
    raw = request.get_data(cache=True) or b""
    if len(raw) > MAX_BODY_BYTES:
        return _error(413, "payload_too_large")
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) != {"enabled"} or type(body["enabled"]) is not bool:
        return _error(400, "invalid")
    wanted = body["enabled"]
    if wanted and not can_enable():
        view = admin_view()
        code = "ca_missing" if view["status"] == "ca_missing" else "origin_required"
        return _error(409, code)
    try:
        persist_enabled(wanted)
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.error("OpenCloud setting: database error")
        return _error(503, "dependency_unavailable")
    return _reply(admin_view())
