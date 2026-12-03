"""Identity-admin API for Keycloak group-id mappings.

GET and PUT ``/api/clinic/v1/admin/keycloak``. The actor is the session user
and must be an active site and identity administrator. PUT requires the CSRF
token and the revision from the last read. Registration of this blueprint
belongs to the integrator.
"""

from __future__ import annotations

from flask import Blueprint, jsonify, request, session
from flask_login import current_user
from flask_wtf.csrf import CSRFError, validate_csrf
from wtforms.validators import ValidationError

from src.api.auth import clinic_session_matches
from src.clinic import keycloak_mappings as km, opencloud_identity as identity
from src.clinic.identity import ClinicAccountPolicy
from src.database import db

PATH = "/api/clinic/v1/admin/keycloak"
_WRITE_KEYS = frozenset({"revision", "mappings"})
_STATUS = {
    "unauthenticated": 401, "unauthorized": 403, "invalid_payload": 400,
    "directory_unavailable": 503, "realm_mismatch": 409, "admission_unknown": 409,
    "unknown_target": 400, "unknown_group": 400, "stale_revision": 409,
}
_TITLES = {
    400: "Ungültige Anfrage", 401: "Anmeldung erforderlich",
    403: "Zugriff verweigert", 409: "Versionskonflikt", 503: "Verzeichnis nicht erreichbar",
}

blueprint = Blueprint("clinic_keycloak_admin", __name__)


def _problem(code: str):
    status = _STATUS.get(code, 400)
    response = jsonify(type="about:blank", title=_TITLES[status], status=status, code=code)
    response.mimetype = "application/problem+json"
    return response, status


def _actor() -> ClinicAccountPolicy:
    if not (current_user.is_authenticated and current_user.is_active
            and session.get("_user_id") == current_user.get_id()):
        raise km.KeycloakMapError("unauthenticated")
    policy = db.session.get(ClinicAccountPolicy, current_user.id, populate_existing=True)
    if (not current_user.is_admin or policy is None or not policy.is_identity_admin
            or policy.status != "active" or policy.must_change_password):
        raise km.KeycloakMapError("unauthorized")
    if session.get("clinic_provider") == "keycloak":
        link = db.session.get(identity.ClinicOpenCloudIdentity, current_user.id, populate_existing=True)
        if (not identity.configured() or not link or not link.subject or link.issuer != identity.issuer()
                or session.get("clinic_security_version") != policy.security_version
                or not identity.admitted_session()):
            raise km.KeycloakMapError("unauthorized")
    elif not clinic_session_matches(policy):
        raise km.KeycloakMapError("unauthorized")
    return policy


@blueprint.before_request
def _guard():
    try:
        _actor()
    except km.KeycloakMapError as exc:
        return _problem(exc.code)
    if request.method == "GET":
        return None
    try:
        validate_csrf(request.headers.get("X-CSRF-Token") or request.headers.get("X-CSRFToken"))
    except ValidationError:
        return _problem("unauthorized")
    return None


blueprint.register_error_handler(CSRFError, lambda _error: _problem("unauthorized"))


@blueprint.get(PATH)
def read_mappings():
    return jsonify(km.view())


@blueprint.put(PATH)
def write_mappings():
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) != _WRITE_KEYS:
        return _problem("invalid_payload")
    try:
        return jsonify(km.replace_mappings(body.get("revision"), body.get("mappings"), actor_id=current_user.id))
    except km.KeycloakMapError as exc:
        db.session.rollback()
        return _problem(exc.code)
