"""Map stable Keycloak group ids onto existing Ploudrli roles and pools.

The directory catalog is injected (``set_directory`` or ``app.keycloak_directory``).
It exposes ``list_groups() -> [{id, name, path}]`` and
``groups_for_subject(signed_sub) -> set[id]``. Rights follow stored rules that
name those ids. A group name, an e-mail address or a claim supplied by the
caller never selects a rule.

``reconcile`` changes one already linked user. It grants nothing unless the
active identity link matches the subject and the subject is in the fixed
admission group ``AP-Ploudrli`` (matched by the id the catalog reported).
A directory failure grants nothing and revokes nothing. Memberships that
reconcile did not create stay in place. Nothing here sets ``is_admin`` or
``is_identity_admin``, and nothing walks every user.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import secrets
from datetime import datetime, timezone

from flask import current_app, has_app_context
from sqlalchemy import UniqueConstraint, event, inspect, text
from sqlalchemy.exc import IntegrityError

from src.database import db
from src.models import Group
from src.services import audit

logger = logging.getLogger(__name__)

ADMISSION_GROUP = "AP-Ploudrli"
EMPTY_REVISION = hashlib.sha256(b"clinic-keycloak-map\n0").hexdigest()
_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")

_directory = None


class KeycloakMapError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def set_directory(catalog) -> None:
    """Install the catalog. ``None`` clears it. An app attribute is the fallback."""
    global _directory
    _directory = catalog


def directory():
    if _directory is not None:
        return _directory
    if not has_app_context():
        return None
    found = current_app.extensions.get("keycloak_directory")
    if found is not None:
        return found
    return getattr(current_app, "keycloak_directory", None)


class ClinicKeycloakMapState(db.Model):
    __tablename__ = "clinic_keycloak_map_state"
    id = db.Column(db.Integer, primary_key=True)
    revision = db.Column(db.String(64), nullable=False)
    admission_group_id = db.Column(db.String(36), nullable=True)


class ClinicKeycloakMapping(db.Model):
    __tablename__ = "clinic_keycloak_mapping"
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.String(36), nullable=False)
    target_id = db.Column(db.String(64), nullable=False)
    kind = db.Column(db.String(16), nullable=False)
    __table_args__ = (
        UniqueConstraint("group_id", "target_id", name="uq_clinic_kc_map_pair"),
    )


class ClinicKeycloakIssuer(db.Model):
    """One explicitly pinned realm for this installation."""
    __tablename__ = "clinic_keycloak_issuer"
    id = db.Column(db.Integer, primary_key=True)
    issuer = db.Column(db.String(512), nullable=False)


class ClinicKeycloakAssignment(db.Model):
    """Only changes we applied to this exact native membership may be reversed."""
    __tablename__ = "clinic_keycloak_owned_right"
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), primary_key=True)
    target_id = db.Column(db.String(64), primary_key=True)
    native_id = db.Column(db.String(64), nullable=False)
    previous_role = db.Column(db.String(16))
    applied_role = db.Column(db.String(16), nullable=False)


class ClinicKeycloakAudit(db.Model):
    __tablename__ = "clinic_keycloak_audit"
    id = db.Column(db.Integer, primary_key=True)
    happened_at = db.Column(db.DateTime(timezone=True), nullable=False)
    actor_user_id = db.Column(db.Integer, nullable=True)
    target_user_id = db.Column(db.Integer, nullable=True)
    action = db.Column(db.String(32), nullable=False)
    detail = db.Column(db.Text, nullable=False)


@event.listens_for(ClinicKeycloakAudit, "before_update")
@event.listens_for(ClinicKeycloakAudit, "before_delete")
def _freeze_audit(_mapper, _connection, _target):
    raise KeycloakMapError("audit_immutable")


TABLES = (
    ClinicKeycloakMapState,
    ClinicKeycloakMapping,
    ClinicKeycloakIssuer,
    ClinicKeycloakAssignment,
    ClinicKeycloakAudit,
)


def create_tables(bind=None) -> None:
    db.metadata.create_all(
        bind=bind or db.engine,
        tables=[model.__table__ for model in TABLES],
        checkfirst=True,
    )


def _uuid(value):
    if not isinstance(value, str):
        return None
    value = value.lower()
    return value if _UUID.fullmatch(value) else None


def _issuer_client() -> tuple[str, str]:
    from src.clinic import opencloud_identity as identity, opencloud_identity_oidc as oidc
    return (identity.issuer() if identity.configured() else ""), oidc.client_id()


def _state(lock=False, *, shared=False):
    query = db.session.query(ClinicKeycloakMapState).filter_by(id=1)
    if lock:
        query = query.populate_existing().with_for_update(read=shared)
    return query.one_or_none()


def listed_groups():
    """Catalog groups, or None when the catalog is missing or fails."""
    catalog = directory()
    if catalog is None:
        return None
    try:
        raw = catalog.list_groups()
    except Exception as exc:
        logger.warning("keycloak directory list failed: %s", type(exc).__name__)
        return None
    if not isinstance(raw, list):
        return None
    cleaned, seen = [], set()
    for item in raw:
        if not isinstance(item, dict) or not {"id", "name", "path"} <= item.keys():
            return None
        group_id = _uuid(item.get("id"))
        name, path = item.get("name"), item.get("path")
        if (group_id is None or group_id in seen or not isinstance(name, str) or not isinstance(path, str)
                or len(name) > 255 or len(path) > 512):
            return None
        seen.add(group_id)
        cleaned.append({"id": group_id, "name": name, "path": path})
    return cleaned


def _choose_admission(groups):
    exact = [g["id"] for g in groups
             if g["name"] == ADMISSION_GROUP and g["path"] == "/" + ADMISSION_GROUP]
    return exact[0] if len(exact) == 1 else None


def _realm_ok(issuer, state):
    pin = db.session.get(ClinicKeycloakIssuer, 1, populate_existing=True)
    if pin:
        return pin.issuer == issuer
    if ClinicKeycloakMapping.query.first() or ClinicKeycloakAssignment.query.first():
        return False
    if state is None:
        return True
    # An early test build stored rules without a realm. Never adopt such grants implicitly.
    table = "clinic_keycloak_assignment"
    if inspect(db.session.connection()).has_table(table):
        return db.session.execute(text("SELECT 1 FROM clinic_keycloak_assignment LIMIT 1")).first() is None
    return True


def _targets() -> list[dict]:
    from src.clinic.pools import ClinicAuthorPool, ClinicStaffPool

    rows = [{"id": pool.id, "label": pool.name, "kind": "author"}
            for pool in db.session.query(ClinicAuthorPool).order_by(ClinicAuthorPool.name, ClinicAuthorPool.id)]
    staff_groups = set()
    for pool in db.session.query(ClinicStaffPool).order_by(ClinicStaffPool.id):
        staff_groups.add(pool.group_id)
        rows.append({"id": pool.id, "label": pool.name or "", "kind": "staff"})
        rows.append({"id": "lead:" + pool.id, "label": pool.name or "", "kind": "lead"})
    for group in db.session.query(Group).order_by(Group.name, Group.id):
        if group.id in staff_groups:
            continue
        rows.append({"id": str(group.id), "label": group.name, "kind": "group"})
    return rows


def _kind_of(target_id: str):
    from src.clinic.pools import ClinicAuthorPool, ClinicStaffPool

    if target_id.startswith("lead:") and _uuid(target_id[5:]):
        return "lead" if db.session.get(ClinicStaffPool, target_id[5:]) is not None else None
    if db.session.get(ClinicAuthorPool, target_id) is not None:
        return "author"
    if db.session.get(ClinicStaffPool, target_id) is not None:
        return "staff"
    if target_id.isascii() and target_id.isdigit() and len(target_id) <= 10 and int(target_id) <= 2147483647:
        group = db.session.get(Group, int(target_id))
        staff = db.session.query(ClinicStaffPool.id).filter_by(group_id=int(target_id)).first()
        if group is not None and staff is None:
            return "group"
    return None


def _mappings() -> list[dict]:
    rows = db.session.query(ClinicKeycloakMapping).order_by(
        ClinicKeycloakMapping.group_id, ClinicKeycloakMapping.target_id).all()
    return [{"group_id": row.group_id, "target_id": row.target_id} for row in rows]


def _view(issuer, client_id, state, listed):
    same_realm = _realm_ok(issuer, state)
    return {
        "issuer": issuer, "client_id": client_id, "admission_group": ADMISSION_GROUP,
        "directory_status": "ok" if listed is not None and same_realm else "unavailable",
        "groups": sorted(listed or [], key=lambda g: g["id"]) if same_realm else [],
        "targets": _targets(), "mappings": _mappings() if same_realm else [],
        "revision": state.revision if state and same_realm else EMPTY_REVISION,
    }


def view() -> dict:
    issuer, client = _issuer_client()
    return _view(issuer, client, _state(), listed_groups() if issuer else None)


def _parse_pairs(pairs) -> list[tuple[str, str, str]]:
    if not isinstance(pairs, list) or len(pairs) > 1024:
        raise KeycloakMapError("invalid_payload")
    parsed = []
    seen = set()
    for item in pairs:
        if not isinstance(item, dict) or set(item) != {"group_id", "target_id"}:
            raise KeycloakMapError("invalid_payload")
        group_id = _uuid(item.get("group_id"))
        target_id = item.get("target_id")
        if group_id is None or not isinstance(target_id, str) or target_id != target_id.strip() or not 0 < len(target_id) <= 64:
            raise KeycloakMapError("invalid_payload")
        target_id = target_id.lower() if _uuid(target_id) else target_id
        kind = _kind_of(target_id)
        if kind is None:
            raise KeycloakMapError("unknown_target")
        key = (group_id, target_id)
        if key in seen:
            raise KeycloakMapError("invalid_payload")
        seen.add(key)
        parsed.append((group_id, target_id, kind))
    return parsed


def replace_mappings(revision, pairs, *, actor_id: int) -> dict:
    if type(actor_id) is not int or not isinstance(revision, str) or not _HEX64.fullmatch(revision):
        raise KeycloakMapError("invalid_payload")
    issuer, client = _issuer_client()
    listed = listed_groups() if issuer else None
    if listed is None:
        raise KeycloakMapError("directory_unavailable")
    parsed = _parse_pairs(pairs)
    trusted = {group["id"] for group in listed}
    if any(group_id not in trusted for group_id, _target, _kind in parsed):
        raise KeycloakMapError("unknown_group")
    admission = _choose_admission(listed)
    if not admission:
        raise KeycloakMapError("admission_unknown")
    row = _state(lock=True)
    if not _realm_ok(issuer, row):
        raise KeycloakMapError("realm_mismatch")
    current = EMPTY_REVISION if row is None else row.revision
    if current != revision:
        raise KeycloakMapError("stale_revision")
    pin = db.session.get(ClinicKeycloakIssuer, 1)
    if pin and (row is None or admission != row.admission_group_id):
        raise KeycloakMapError("admission_unknown")
    if not pin:
        db.session.add(ClinicKeycloakIssuer(id=1, issuer=issuer))
    if row is None:
        row = ClinicKeycloakMapState(id=1, revision=current)
        db.session.add(row)
    row.admission_group_id = admission
    try:
        db.session.flush()
    except IntegrityError:
        db.session.rollback()
        raise KeycloakMapError("stale_revision") from None
    next_revision = secrets.token_hex(32)
    count = ClinicKeycloakMapState.query.filter_by(id=1, revision=current).update(
        {"revision": next_revision}, synchronize_session=False)
    if count != 1:
        raise KeycloakMapError("stale_revision")
    db.session.query(ClinicKeycloakMapping).delete(synchronize_session=False)
    for group_id, target_id, kind in parsed:
        db.session.add(ClinicKeycloakMapping(group_id=group_id, target_id=target_id, kind=kind))
    digest = hashlib.sha256(json.dumps(parsed, sort_keys=True).encode()).hexdigest()
    _write_audit("map_replaced", actor_id=actor_id, target_user_id=None,
                 detail={"count": len(parsed), "sha256": digest})
    audit.record_in_tx(
        "admin.setting.changed", actor_user_id=actor_id,
        details={"key": "keycloak_group_map", "old": current, "new": next_revision},
    )
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise KeycloakMapError("stale_revision") from None
    return _view(issuer, client, row, listed)


def _write_audit(action, *, actor_id, target_user_id, detail) -> None:
    db.session.add(ClinicKeycloakAudit(
        happened_at=datetime.now(timezone.utc), actor_user_id=actor_id,
        target_user_id=target_user_id, action=action,
        detail=json.dumps(detail, sort_keys=True),
    ))


def _subject_groups(subject):
    catalog = directory()
    if catalog is None:
        return None
    try:
        raw = catalog.groups_for_subject(subject)
    except Exception as exc:
        logger.warning("keycloak directory subject lookup failed: %s", type(exc).__name__)
        return None
    if isinstance(raw, (str, bytes)) or not isinstance(raw, (set, list, tuple, frozenset)):
        return None
    found = set()
    for item in raw:
        if not isinstance(item, str):
            return None
        group_id = _uuid(item)
        if group_id is None:
            return None
        found.add(group_id)
    return found


def reconcile(user_id, subject) -> dict:
    """Refresh native rights for the exact bound user before opening a session."""
    from src.clinic import opencloud_identity as identity
    from src.clinic.keycloak_rights import sync_rights

    def decision(reason, changed=False):
        return {"reason": reason, "changed": changed}

    if type(user_id) is not int or not isinstance(subject, str) or not subject or not identity.configured():
        return decision("identity_unverified")
    issuer = identity.issuer()
    link = (identity.ClinicOpenCloudIdentity.query.filter_by(user_id=user_id, issuer=issuer, subject=subject)
            .populate_existing().with_for_update().one_or_none())
    if link is None:
        return decision("identity_unverified")
    state = _state(lock=True, shared=True)
    if not _realm_ok(issuer, state):
        return decision("realm_mismatch")
    if not ClinicKeycloakMapping.query.first() and not ClinicKeycloakAssignment.query.filter_by(user_id=user_id).first():
        return decision("ok")
    if not state or not state.admission_group_id:
        return decision("admission_unknown")
    group_ids = _subject_groups(subject)
    if group_ids is None:
        return decision("directory_unavailable")
    admitted = state.admission_group_id in group_ids
    rules = (ClinicKeycloakMapping.query.filter(ClinicKeycloakMapping.group_id.in_(group_ids)).all()
             if admitted else [])
    changed = sync_rights(user_id, rules)
    db.session.commit()
    return decision("ok" if admitted else "not_admitted", changed)
