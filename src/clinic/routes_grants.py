"""Read and change action grants, recipient choice and deny exceptions (PAR-ADM-004/005/006/008).

Thin HTTP layer over ``src.clinic.pools``: grants live in
``ClinicVisibilityGrant`` and every change is audited by the pool service in
the append-only ``ClinicPoolHistory``. ``pool_policy.decide`` reads grants
live, so a change applies to the next protected request.

Rules:

* The actor always comes from the session. The body never names an actor or
  role.
* Only an active site administrator may change grants. Identity admins,
  statistics accounts and every other user are refused, so none of them can
  give themselves clinical access.
* Reading a grant list needs an active site or identity admin, or the user's
  own id (identity-web contract, ``getClinicUserGrants``). Leading a team
  gives no access to another person's list: its entries name pools and
  accounts that may belong to other teams.
* ``GET /identity/grant-people`` names the people a team lead may pick on the
  team page (owner decision O-ADM-LEAD-PICKER): id and display name only, of
  the active accounts in the lead's own teams (``team_people``). An active site
  admin gets every account. Anyone else is refused. Every list that is handed
  out is audited (``clinic.team.people.read``): who, when and how many people,
  never an id or a name from the list.
* An action grant names its actions explicitly (no implicit "all actions").
  PUT sets the separate recipient_choice grant. Every change must send the
  revision it last read. A stale or replayed change gets 409.
* Optional ``author_ids`` limit that one allow (explicit authors) or deny
  (deny exception, for example pool A except Beta) to those user ids. The
  ids in the response are the stored user ids, not usernames.
* A refused request writes nothing.

All users share the pool service's stored grant revision.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any

from flask import Blueprint, jsonify, request, session
from flask_login import current_user
from flask_wtf.csrf import CSRFError, validate_csrf
from sqlalchemy import text
from wtforms.validators import ValidationError as CsrfValidationError

from src.clinic import pools, recipient_defaults as rd
from src.clinic.admin_dictation_access import _is_active_site_admin
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.parity_dispatch import CommandProblem, _problem
from src.clinic.worklist_entries import LEAD_ROLE
from src.database import db
from src.models import GroupMembership, User
from src.services import audit

logger = logging.getLogger(__name__)

PATH = "/api/clinic/v1/identity/users/<int:user_id>/grants"
PEOPLE_PATH = "/api/clinic/v1/identity/grant-people"
WRITE_KEYS = frozenset({"expected_revision", "effect", "scope", "pool_id", "actions", "author_ids"})


def _author_links(user_id: int):
    grant = pools.ClinicVisibilityGrant
    link = pools.ClinicGrantAuthor
    return (
        db.session.query(link.grant_id, link.author_user_id)
        .join(grant, grant.id == link.grant_id)
        .filter(grant.user_id == user_id)
        .order_by(link.author_user_id)
    )


def grant_list(user_id: int, *, include_ids: bool = False) -> dict[str, Any]:
    """GrantList of the identity-web contract."""
    revision = pools.grant_version()
    author_ids: dict[Any, list[int]] = defaultdict(list)
    for grant_id, author_user_id in _author_links(user_id):
        author_ids[grant_id].append(author_user_id)
    authors = defaultdict(list)
    if include_ids:
        restrictions = (db.session.query(pools.ClinicGrantAuthor.grant_id, User.username)
                        .join(User, User.id == pools.ClinicGrantAuthor.author_user_id)
                        .join(pools.ClinicVisibilityGrant,
                              pools.ClinicVisibilityGrant.id == pools.ClinicGrantAuthor.grant_id)
                        .filter(pools.ClinicVisibilityGrant.user_id == user_id)
                        .order_by(User.username))
        for grant_id, username in restrictions:
            authors[grant_id].append(username)
    rows = (
        pools.ClinicVisibilityGrant.query.filter_by(user_id=user_id)
        .order_by(pools.ClinicVisibilityGrant.created_at, pools.ClinicVisibilityGrant.id)
        .all()
    )
    items = []
    for row in rows:
        item = {"effect": row.effect, "scope": row.scope, "actions": list(pools._actions_of(row))}
        if include_ids:
            item["id"] = row.id
            if row.id in authors:
                item["author_names"] = authors[row.id]
        if row.id in author_ids:
            item["author_ids"] = author_ids[row.id]
        if row.pool_id is not None:
            item["pool_id"] = row.pool_id
        items.append(item)
    result = {"user_id": user_id, "revision": revision, "items": items}
    recipient_choice = rd.get_choice_grant(user_id)
    if recipient_choice is not None:
        result["recipient_choice"] = recipient_choice
    return result


def _is_active_identity_admin(user: User) -> bool:
    account = db.session.get(ClinicAccountPolicy, user.id)
    return account is not None and account.status == "active" and account.is_identity_admin


def team_people(actor_id: int) -> set[int]:
    """Active accounts in the actor's own teams, with the actor; empty when the actor leads no team.

    Own teams are the active staff pools (Sekretariate) whose group the actor leads and the active
    author pools routed to them, as for the team page itself (``can_manage_clinic_team``). Accounts
    whose clinic account is not active are left out.
    """
    account = db.session.get(ClinicAccountPolicy, actor_id)
    if account is None or account.status != "active":
        return set()
    led = [pool for pool in (
        db.session.query(pools.ClinicStaffPool)
        .join(GroupMembership, GroupMembership.group_id == pools.ClinicStaffPool.group_id)
        .filter(GroupMembership.user_id == actor_id, GroupMembership.role == LEAD_ROLE)
    ) if pools.is_routable(pool)]
    if not led:
        return set()
    people = {actor_id}
    people.update(user_id for (user_id,) in db.session.query(GroupMembership.user_id).filter(
        GroupMembership.group_id.in_([pool.group_id for pool in led])))
    author_pools = [pool.id for pool in (
        db.session.query(pools.ClinicAuthorPool)
        .join(pools.ClinicPoolRoute, pools.ClinicPoolRoute.author_pool_id == pools.ClinicAuthorPool.id)
        .filter(pools.ClinicPoolRoute.staff_pool_id.in_([pool.id for pool in led]))
    ) if pools.is_routable(pool)]
    if author_pools:
        people.update(user_id for (user_id,) in db.session.query(pools.ClinicAuthorPoolMember.user_id).filter(
            pools.ClinicAuthorPoolMember.pool_id.in_(author_pools)))
    inactive = {user_id for (user_id,) in db.session.query(ClinicAccountPolicy.user_id).filter(
        ClinicAccountPolicy.user_id.in_(people), ClinicAccountPolicy.status != "active")}
    return people - inactive


def _author_ids(value: Any) -> list[int]:
    if (not isinstance(value, list) or not value or any(type(item) is not int or item < 1 for item in value)
            or len(value) != len(set(value))):
        raise CommandProblem("INVALID_PAYLOAD")
    return value


def _parse_change(body: Any) -> dict[str, Any]:
    if not isinstance(body, dict) or body.keys() - WRITE_KEYS:
        raise CommandProblem("INVALID_PAYLOAD")
    expected = body.get("expected_revision")
    actions = body.get("actions")
    if (type(expected) is not int or expected < 0 or body.get("effect") not in pools.EFFECTS
            or not isinstance(body.get("scope"), str) or not isinstance(body.get("pool_id"), (str, type(None)))
            or not isinstance(actions, list) or not actions or not all(isinstance(a, str) for a in actions)):
        raise CommandProblem("INVALID_PAYLOAD")
    if body["scope"] == "pool" and body.get("pool_id") is None:
        raise CommandProblem("INVALID_PAYLOAD")
    if "author_ids" in body:
        _author_ids(body["author_ids"])
        # Own recordings have one author, the subject. A pool id belongs only to scope pool.
        if body["scope"] == "own" or (body["scope"] != "pool" and body.get("pool_id") is not None):
            raise CommandProblem("INVALID_PAYLOAD")
    return body


def _apply_change(user_id: int, body: dict[str, Any], actor_id: int) -> None:
    """One versioned allow or deny. Author ids limit that row to those users."""
    if "author_ids" not in body:
        change = pools.allow if body["effect"] == "allow" else pools.deny
        change(user_id, body.get("scope"), actor_id=actor_id,
               pool_id=body.get("pool_id"), actions=body["actions"])
        return
    limited = {"explicit_users": body["author_ids"]} if body["effect"] == "allow" else {
        "deny_user_ids": body["author_ids"]}
    pools.set_author_scope(
        user_id, actor_id=actor_id, actions=body["actions"],
        pool_id=body.get("pool_id") if body["scope"] == "pool" else None, **limited,
    )


def _apply_recipient_choice(user_id: int, choice: str, actor_id: int) -> None:
    grant = db.session.get(rd.ClinicRecipientChoiceGrant, user_id)
    if grant is None:
        grant = rd.ClinicRecipientChoiceGrant(user_id=user_id)
        db.session.add(grant)
    previous = grant.choice
    grant.choice = choice
    pools._history(actor_id, "recipient_choice", user_id, "changed", {
        "user_id": user_id, "previous_choice": previous, "choice": choice,
    })
    pools._bump_version()
    pools._commit()


class GrantsApi:
    """Mount ``blueprint`` once; registration in app.py belongs to a consumer package."""

    def __init__(self):
        self.blueprint = Blueprint("clinic_grants", __name__)
        self.blueprint.add_url_rule(PEOPLE_PATH, "people", self._people, methods=["GET"])
        self.blueprint.add_url_rule(PATH, "read", self._read, methods=["GET"])
        self.blueprint.add_url_rule(PATH, "change", self._change, methods=["POST", "PUT"])
        self.blueprint.add_url_rule(PATH + "/<uuid:grant_id>", "change", self._change, methods=["DELETE"])
        self.blueprint.register_error_handler(CSRFError, lambda _error: _problem("FORBIDDEN"))

    @staticmethod
    def _actor():
        if not (current_user.is_authenticated and current_user.is_active
                and session.get("_user_id") == current_user.get_id()):
            return None
        return current_user._get_current_object()

    def _people(self):
        actor = self._actor()
        if actor is None:
            return _problem("UNAUTHORIZED")
        query = db.session.query(User.id, User.name)
        if not _is_active_site_admin(db.session, actor):
            ids = team_people(actor.id)
            if not ids:
                return _problem("FORBIDDEN")
            query = query.filter(User.id.in_(ids))
        people = [{"id": user_id, "name": name} for user_id, name in query]
        people.sort(key=lambda person: ((person["name"] or "").casefold(), person["id"]))
        audit.record('clinic.team.people.read', actor_kind='session', actor_user_id=actor.id,
                     details={'count': len(people)})
        return jsonify(people=people)

    def _read(self, user_id: int):
        actor = self._actor()
        if actor is None:
            return _problem("UNAUTHORIZED")
        if not (actor.id == user_id or _is_active_site_admin(db.session, actor)
                or _is_active_identity_admin(actor)):
            return _problem("FORBIDDEN")
        if db.session.get(User, user_id) is None:
            return _not_found()
        edit_entries = request.args.get("entries") == "1" and _is_active_site_admin(db.session, actor)
        return jsonify(grant_list(user_id, include_ids=edit_entries))

    def _change(self, user_id: int, grant_id=None):
        actor = self._actor()
        if actor is None:
            return _problem("UNAUTHORIZED")
        try:
            validate_csrf(request.headers.get("X-CSRF-Token"))
        except CsrfValidationError:
            return _problem("FORBIDDEN")
        if not _is_active_site_admin(db.session, actor):
            logger.warning("clinic grants: change refused for actor %s on user %s", actor.id, user_id)
            return _problem("FORBIDDEN")
        try:
            body = request.get_json(silent=True)
            if request.method == "POST":
                body = _parse_change(body)
            else:
                keys = {"expected_revision"}
                if request.method == "PUT":
                    keys.add("recipient_choice")
                if (not isinstance(body, dict) or body.keys() != keys
                        or type(body["expected_revision"]) is not int or body["expected_revision"] < 0):
                    raise CommandProblem("INVALID_PAYLOAD")
                if request.method == "PUT" and body["recipient_choice"] not in rd.CHOICES:
                    raise CommandProblem("INVALID_PAYLOAD")
            if db.session.get(User, user_id) is None:
                db.session.rollback()
                return _not_found()
            # Lock the shared counter through the service commit, including the first write.
            db.session.execute(text(
                "INSERT INTO clinic_grant_version (id, version) VALUES (1, 0) "
                "ON CONFLICT (id) DO UPDATE SET version = clinic_grant_version.version"
            ))
            if pools.grant_version() != body["expected_revision"]:
                raise CommandProblem("REVISION_CONFLICT")
            if grant_id is not None:
                row = db.session.get(pools.ClinicVisibilityGrant, str(grant_id))
                if row is None or row.user_id != user_id:
                    db.session.rollback()
                    return _not_found()
                pools.revoke(row.id, actor_id=actor.id)
            elif request.method == "PUT":
                _apply_recipient_choice(user_id, body["recipient_choice"], actor.id)
            else:
                _apply_change(user_id, body, actor.id)
        except CommandProblem as error:
            db.session.rollback()
            return _problem(str(error))
        except pools.PoolError as error:
            db.session.rollback()
            return _problem("REVISION_CONFLICT" if error.code == "conflict" else "INVALID_PAYLOAD")
        except Exception:
            db.session.rollback()
            logger.exception("clinic grants: change failed for user %s", user_id)
            return _problem("DEPENDENCY_UNAVAILABLE")
        return jsonify(grant_list(user_id))


def _not_found():
    response = jsonify(type="about:blank", title="Nicht gefunden", status=404, code="NOT_FOUND")
    response.mimetype = "application/problem+json"
    return response, 404
