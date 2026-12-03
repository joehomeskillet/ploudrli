"""Apply the union of approved mappings to native pool or group memberships."""
from src.clinic import pools
from src.clinic.keycloak_mappings import ClinicKeycloakAssignment, _write_audit
from src.clinic.worklist_entries import LEAD_ROLE
from src.database import db
from src.models import Group, GroupMembership
from src.services import audit


def _desired(rules):
    rights = {}
    for rule in rules:
        if rule.kind == "author":
            if db.session.get(pools.ClinicAuthorPool, rule.target_id):
                rights["author:" + rule.target_id] = "author"
            continue
        if rule.kind == "group":
            group = rule.target_id
            if (db.session.get(Group, int(group)) is None
                    or pools.ClinicStaffPool.query.filter_by(group_id=int(group)).first()):
                continue
        else:
            pool = db.session.get(pools.ClinicStaffPool, rule.target_id.removeprefix("lead:"))
            if pool is None:
                continue
            group = str(pool.group_id)
        key = "group:" + group
        if rule.kind == "lead":
            rights[key] = LEAD_ROLE
        else:
            rights.setdefault(key, "member")
    return rights


def _native(uid, key):
    kind, target = key.split(":", 1)
    if kind == "author":
        query = pools.ClinicAuthorPoolMember.query.filter_by(user_id=uid, pool_id=target)
    else:
        query = GroupMembership.query.filter_by(user_id=uid, group_id=int(target))
    return query.populate_existing().with_for_update().one_or_none()


def _change(uid, key, row, old, new):
    kind, target = key.split(":", 1)
    if kind == "author":
        if new:
            row = pools.ClinicAuthorPoolMember(pool_id=target, user_id=uid, created_by=uid)
            db.session.add(row)
        else:
            db.session.delete(row)
        audit.record_in_tx("admin.user.changed", actor_kind="system", target_user_id=uid,
                           details={"fields": ["author_pool"]})
    else:
        group_id = int(target)
        event = dict(actor_kind="system", target_user_id=uid, group_id=group_id)
        if row is None:
            row = GroupMembership(group_id=group_id, user_id=uid, role=new)
            db.session.add(row)
            audit.record_in_tx("group.member.added", **event, details={"role": new})
        elif new:
            row.role = new
            audit.record_in_tx("group.member.role_changed", **event, details={"old_role": old, "role": new})
        else:
            db.session.delete(row)
            audit.record_in_tx("group.member.removed", **event)
    _write_audit("granted" if new else "revoked", actor_id=None, target_user_id=uid,
                 detail={"target_id": key, "old_role": old, "new_role": new})
    db.session.flush()
    return row


def sync_rights(uid, rules):
    wanted = _desired(rules)
    existing = {r.target_id: r for r in ClinicKeycloakAssignment.query.filter_by(user_id=uid).with_for_update()}
    changed = False
    for key in sorted(wanted.keys() | existing.keys()):
        proof, requested = existing.get(key), wanted.get(key)
        row = _native(uid, key)
        current = None if row is None else getattr(row, "role", "author")
        if proof and (row is None or proof.native_id != str(row.id) or proof.applied_role != current):
            # A manual edit or replacement transferred ownership to the local administrator.
            db.session.delete(proof)
            db.session.flush()
            proof = None
            changed = True
        original = proof.previous_role if proof else current
        desired = requested or original
        if original and requested:
            # The only additive elevation of a pre-existing membership is member -> scoped lead.
            desired = LEAD_ROLE if (original == "member" and requested == LEAD_ROLE) else original
        if desired != current:
            row = _change(uid, key, row, current, desired)
            changed = True
        if proof:
            if desired == original:
                db.session.delete(proof)
            else:
                proof.applied_role = desired
        elif desired != original:
            db.session.add(ClinicKeycloakAssignment(user_id=uid, target_id=key, native_id=str(row.id),
                                                    previous_role=original, applied_role=desired))
    return changed
