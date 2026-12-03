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
import hmac
import json
import logging
import re
import secrets
from datetime import datetime, timezone

from flask import current_app, has_app_context
from sqlalchemy import UniqueConstraint, event
from sqlalchemy.exc import IntegrityError

from src.database import db
from src.models import Group, GroupMembership, User
from src.services import audit

logger = logging.getLogger(__name__)

ADMISSION_GROUP = "AP-Ploudrli"
EMPTY_REVISION = hashlib.sha256(b"clinic-keycloak-map\n0").hexdigest()
_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_KINDS = ("author", "staff", "group")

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


class ClinicKeycloakGroup(db.Model):
    """Exact group ids last returned by the catalog. Names are not stored."""

    __tablename__ = "clinic_keycloak_group"
    id = db.Column(db.String(36), primary_key=True)


class ClinicKeycloakAssignment(db.Model):
    """Provenance for a membership reconcile itself created."""

    __tablename__ = "clinic_keycloak_assignment"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    group_id = db.Column(db.String(36), nullable=False)
    target_id = db.Column(db.String(64), nullable=False)
    kind = db.Column(db.String(16), nullable=False)
    __table_args__ = (
        UniqueConstraint("user_id", "group_id", "target_id", name="uq_clinic_kc_assignment"),
    )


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
    ClinicKeycloakGroup,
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
    value = value.strip().lower()
    return value if _UUID.match(value) else None


def _same(left, right) -> bool:
    if not isinstance(left, str) or not isinstance(right, str) or len(left) != len(right):
        return False
    return hmac.compare_digest(left, right)


def _text(value) -> str:
    if not isinstance(value, str) or len(value) > 255 or "\n" in value or "\x00" in value:
        return ""
    return value


def _issuer_client() -> tuple[str, str]:
    from src.clinic import opencloud_identity as identity, opencloud_identity_oidc as oidc
    return (identity.issuer() if identity.configured() else ""), oidc.client_id()


def _state(lock: bool = False):
    query = db.session.query(ClinicKeycloakMapState).filter_by(id=1)
    if lock:
        query = query.with_for_update()
    return query.one_or_none()


def _revision() -> str:
    row = _state()
    return EMPTY_REVISION if row is None else row.revision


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


def _choose_admission(groups, previous):
    ids = {group["id"] for group in groups}
    named = [group["id"] for group in groups if group["name"] == ADMISSION_GROUP]
    exact = [group["id"] for group in groups
             if group["name"] == ADMISSION_GROUP and group["path"] in ("/AP-Ploudrli", "AP-Ploudrli")]
    if len(named) == 1:
        return named[0]
    if len(exact) == 1:
        return exact[0]
    if previous in ids:
        return previous
    return None


def note_list(groups) -> None:
    """Remember exact ids from a successful catalog read. Does not touch mappings."""
    db.session.query(ClinicKeycloakGroup).delete(synchronize_session=False)
    for group in groups:
        db.session.add(ClinicKeycloakGroup(id=group["id"]))
    row = _state()
    if row is None:
        row = ClinicKeycloakMapState(id=1, revision=EMPTY_REVISION, admission_group_id=None)
        db.session.add(row)
        db.session.flush()
    row.admission_group_id = _choose_admission(groups, row.admission_group_id)
    db.session.commit()


def _targets() -> list[dict]:
    from src.clinic.pools import ClinicAuthorPool, ClinicStaffPool

    rows = [{"id": pool.id, "label": pool.name, "kind": "author"}
            for pool in db.session.query(ClinicAuthorPool).order_by(ClinicAuthorPool.name, ClinicAuthorPool.id)]
    staff_groups = set()
    for pool in db.session.query(ClinicStaffPool).order_by(ClinicStaffPool.id):
        staff_groups.add(pool.group_id)
        rows.append({"id": pool.id, "label": pool.name or "", "kind": "staff"})
    for group in db.session.query(Group).order_by(Group.name, Group.id):
        if group.id in staff_groups:
            continue
        rows.append({"id": str(group.id), "label": group.name, "kind": "group"})
    return rows


def _kind_of(target_id: str):
    from src.clinic.pools import ClinicAuthorPool, ClinicStaffPool

    if db.session.get(ClinicAuthorPool, target_id) is not None:
        return "author"
    if db.session.get(ClinicStaffPool, target_id) is not None:
        return "staff"
    if target_id.isdigit():
        group = db.session.get(Group, int(target_id))
        staff = db.session.query(ClinicStaffPool.id).filter_by(group_id=int(target_id)).first()
        if group is not None and staff is None:
            return "group"
    return None


def _mappings() -> list[dict]:
    rows = db.session.query(ClinicKeycloakMapping).order_by(
        ClinicKeycloakMapping.group_id, ClinicKeycloakMapping.target_id).all()
    return [{"group_id": row.group_id, "target_id": row.target_id} for row in rows]


def view() -> dict:
    listed = listed_groups()
    if listed is None:
        status, groups = "unavailable", []
    else:
        note_list(listed)
        status, groups = "ok", sorted(listed, key=lambda group: group["id"])
    issuer, client_id = _issuer_client()
    return {
        "issuer": issuer,
        "client_id": client_id,
        "admission_group": ADMISSION_GROUP,
        "directory_status": status,
        "groups": groups,
        "targets": _targets(),
        "mappings": _mappings(),
        "revision": _revision(),
    }


def _parse_pairs(pairs) -> list[tuple[str, str, str]]:
    if not isinstance(pairs, list):
        raise KeycloakMapError("invalid_payload")
    parsed = []
    seen = set()
    for item in pairs:
        if not isinstance(item, dict) or set(item) != {"group_id", "target_id"}:
            raise KeycloakMapError("invalid_payload")
        group_id = _uuid(item.get("group_id"))
        target_id = item.get("target_id")
        if group_id is None or not isinstance(target_id, str) or target_id != target_id.strip() or not target_id:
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


def _trusted_ids(listed) -> set[str]:
    if listed is not None:
        return {group["id"] for group in listed}
    return {row.id for row in db.session.query(ClinicKeycloakGroup.id)}


def replace_mappings(revision, pairs, *, actor_id: int) -> dict:
    if type(actor_id) is not int or not isinstance(revision, str) or not _HEX64.match(revision):
        raise KeycloakMapError("invalid_payload")
    parsed = _parse_pairs(pairs)
    listed = listed_groups()
    if listed is not None:
        note_list(listed)
    trusted = _trusted_ids(listed if listed is not None else None)
    if any(group_id not in trusted for group_id, _target, _kind in parsed):
        raise KeycloakMapError("unknown_group")
    row = _state(lock=True)
    current = EMPTY_REVISION if row is None else row.revision
    if current != revision:
        raise KeycloakMapError("stale_revision")
    if row is None:
        row = ClinicKeycloakMapState(id=1, revision=current, admission_group_id=None)
        db.session.add(row)
        db.session.flush()
    previous = row.revision
    db.session.query(ClinicKeycloakMapping).delete(synchronize_session=False)
    for group_id, target_id, kind in parsed:
        db.session.add(ClinicKeycloakMapping(group_id=group_id, target_id=target_id, kind=kind))
    row.revision = secrets.token_hex(32)
    digest = hashlib.sha256(json.dumps(parsed, sort_keys=True).encode()).hexdigest()
    _write_audit("map_replaced", actor_id=actor_id, target_user_id=None,
                 detail={"count": len(parsed), "sha256": digest})
    audit.record_in_tx(
        "admin.setting.changed", actor_user_id=actor_id,
        details={"key": "keycloak_group_map", "old": previous, "new": row.revision},
    )
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise KeycloakMapError("stale_revision") from None
    return view()


def _write_audit(action, *, actor_id, target_user_id, detail) -> None:
    db.session.add(ClinicKeycloakAudit(
        happened_at=datetime.now(timezone.utc), actor_user_id=actor_id,
        target_user_id=target_user_id, action=action,
        detail=json.dumps(detail, sort_keys=True),
    ))


def _verified(user_id, subject) -> bool:
    from src.clinic import opencloud_identity as identity
    if type(user_id) is not int or not isinstance(subject, str) or not identity.configured():
        return False
    link = db.session.get(identity.ClinicOpenCloudIdentity, user_id)
    return bool(link and link.issuer == identity.issuer() and link.subject == subject)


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
        if group_id is not None:
            found.add(group_id)
    return found


def _local_group(kind, target_id):
    from src.clinic.pools import ClinicStaffPool

    if kind == "staff":
        pool = db.session.get(ClinicStaffPool, target_id)
        return None if pool is None else pool.group_id
    if kind == "group" and target_id.isdigit():
        return int(target_id)
    return None


def _right_exists(user_id, kind, target_id) -> bool:
    from src.clinic.pools import ClinicAuthorPoolMember

    if kind == "author":
        return ClinicAuthorPoolMember.query.filter_by(pool_id=target_id, user_id=user_id).first() is not None
    group_id = _local_group(kind, target_id)
    if group_id is None:
        return False
    return GroupMembership.query.filter_by(group_id=group_id, user_id=user_id).first() is not None


def _add_right(user_id, kind, target_id) -> bool:
    from src.clinic.pools import ClinicAuthorPoolMember

    if kind == "author":
        db.session.add(ClinicAuthorPoolMember(pool_id=target_id, user_id=user_id, created_by=user_id))
    else:
        group_id = _local_group(kind, target_id)
        if group_id is None:
            return False
        db.session.add(GroupMembership(group_id=group_id, user_id=user_id, role="member"))
        audit.record_in_tx(
            "group.member.added", actor_kind="system", target_user_id=user_id,
            group_id=group_id, details={"role": "member"},
        )
    if kind == "author":
        audit.record_in_tx(
            "admin.user.changed", actor_kind="system", target_user_id=user_id,
            details={"fields": ["author_pool"]},
        )
    db.session.flush()
    return True


def _remove_right(user_id, kind, target_id) -> str:
    from src.clinic.pools import ClinicAuthorPoolMember

    if kind == "author":
        row = ClinicAuthorPoolMember.query.filter_by(pool_id=target_id, user_id=user_id).first()
        if row is None:
            return "absent"
        db.session.delete(row)
        audit.record_in_tx(
            "admin.user.changed", actor_kind="system", target_user_id=user_id,
            details={"fields": ["author_pool"]},
        )
        return "removed"
    group_id = _local_group(kind, target_id)
    if group_id is None:
        return "absent"
    row = GroupMembership.query.filter_by(group_id=group_id, user_id=user_id).first()
    if row is None:
        return "absent"
    if row.role != "member":
        return "kept"
    db.session.delete(row)
    audit.record_in_tx(
        "group.member.removed", actor_kind="system", target_user_id=user_id, group_id=group_id,
    )
    return "removed"


def _sync(user_id, group_ids) -> bool:
    desired = {
        (row.group_id, row.target_id, row.kind)
        for row in ClinicKeycloakMapping.query.all() if row.group_id in group_ids
    }
    existing = {
        (row.group_id, row.target_id, row.kind): row
        for row in ClinicKeycloakAssignment.query.filter_by(user_id=user_id)
    }
    final_targets = {(target_id, kind) for _group, target_id, kind in desired}
    owned = {(row.target_id, row.kind) for key, row in existing.items() if key in desired}
    changed = False
    for key, row in existing.items():
        if key in desired:
            continue
        if (row.target_id, row.kind) not in final_targets:
            outcome = _remove_right(user_id, row.kind, row.target_id)
            if outcome == "removed":
                _write_audit("revoked", actor_id=None, target_user_id=user_id, detail={
                    "group_id": row.group_id, "target_id": row.target_id, "kind": row.kind})
            elif outcome == "kept":
                _write_audit("kept_local", actor_id=None, target_user_id=user_id, detail={
                    "group_id": row.group_id, "target_id": row.target_id, "kind": row.kind})
        db.session.delete(row)
        changed = True
    added = set()
    for group_id, target_id, kind in sorted(desired):
        if (group_id, target_id, kind) in existing:
            continue
        target = (target_id, kind)
        if target in owned or target in added:
            db.session.add(ClinicKeycloakAssignment(
                user_id=user_id, group_id=group_id, target_id=target_id, kind=kind))
            changed = True
            continue
        if _right_exists(user_id, kind, target_id):
            continue
        if not _add_right(user_id, kind, target_id):
            continue
        db.session.add(ClinicKeycloakAssignment(
            user_id=user_id, group_id=group_id, target_id=target_id, kind=kind))
        added.add(target)
        _write_audit("granted", actor_id=None, target_user_id=user_id, detail={
            "group_id": group_id, "target_id": target_id, "kind": kind})
        changed = True
    if changed:
        db.session.commit()
    return changed


def reconcile(user_id, subject) -> dict:
    """Apply approved rules for one linked user who is in ``AP-Ploudrli``.

    The caller is expected to invoke this only after the token was verified.
    The link and the admission id are checked again here. Other users are not
    read for update.
    """
    if not _verified(user_id, subject):
        return {"changed": False, "reason": "identity_unverified"}
    listed = listed_groups()
    if listed is not None:
        note_list(listed)
    group_ids = _subject_groups(subject)
    if group_ids is None:
        return {"changed": False, "reason": "directory_unavailable"}
    state = _state()
    admission = None if state is None else state.admission_group_id
    if not admission:
        return {"changed": False, "reason": "admission_unknown"}
    if admission not in group_ids:
        changed = _sync(user_id, set())
        return {"changed": changed, "reason": "not_admitted"}
    changed = _sync(user_id, group_ids)
    return {"changed": changed, "reason": "ok"}
