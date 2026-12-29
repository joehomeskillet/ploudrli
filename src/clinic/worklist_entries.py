"""Worklist entry loading and the contract Dictation snapshot.

``load_entries`` narrows which dictations an actor may see before the worklist
applies its live view policy:

Each entry also carries the additive role fields `dictated_by`, `staff_pools` and
`lease_holder` from `dictation_roles.project_roles` (staff data only, no patient data).

* ordinary users: dictations they authored or that are assigned to them;
* typist-pool leads (W13): additionally the sent, unassigned dictations (Klärliste)
  of the author pools routed to a staff pool they lead, i.e. the group
  membership role ``admin`` of that pool's group;
* Sekretariat members (owner Q-WORKLIST-POOL): additionally the unassigned
  dictations still to write or correct of the author pools routed to an
  active staff pool they belong to, so they can take one;
* additional reviewers: a case in ``Abzunehmen`` when the current acceptance
  rule allows the actor and the actor has both view and release. A deny on
  the rule or on either action hides the row. This does not widen W13;
* a verified case view (``include_explicit_scopes``): also dictations an
  explicit ``pool`` or ``all`` view grant covers. The ordinary worklist does
  not use this. The live view policy still drops a row the grant does not allow;
* active site administrators (W12): every dictation. Foreign recordings read
  this way are audit-logged like ``admin_dictation_access`` content opens.
  A revoked administrator gets no extra access.

``dictation_snapshot`` serialises the ``Dictation`` schema of
``clinic-spec/contracts/clinic-api.openapi.json``. It carries state and
identifiers only, never patient identifiers, audio or transcript text.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from datetime import timezone

from flask import after_this_request, has_request_context, request
from sqlalchemy import and_, or_

from src.clinic import (
    policy, recognition_state, release, revisions, routes_columns, routes_history, routes_worklist, workflow,
)
from src.clinic.admin_dictation_access import _is_active_site_admin
from src.clinic.list_layout import LayoutError
from src.clinic.models import (
    ClinicContextRevision,
    ClinicDictation,
    ClinicOriginal,
)
from src.clinic.pools import ClinicGrantAuthor, ClinicPoolRoute, ClinicStaffPool, ClinicVisibilityGrant, is_routable
from src.clinic.presets import ClinicMetadataField
from src.clinic.recording_type import PRIVATE_TYPES
from src.clinic.worklist_layout import WorklistLayoutError
from src.database import db
from src.models import GroupMembership, Recording, User
from src.services import audit

LEAD_ROLE = "admin"  # GroupMembership.role of a typist-pool lead
_DEFAULT_SOURCE = ("audio", None, None)
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f-\x9f]+")


def stamp(value):
    """ISO 8601 UTC with a ``Z`` suffix, or None."""
    if value is None:
        return None
    value = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _led_author_pools(actor: int) -> list[str]:
    """Author pool ids routed to a staff pool whose group the actor leads."""
    rows = (
        db.session.query(ClinicPoolRoute.author_pool_id)
        .join(ClinicStaffPool, ClinicStaffPool.id == ClinicPoolRoute.staff_pool_id)
        .join(GroupMembership, GroupMembership.group_id == ClinicStaffPool.group_id)
        .filter(GroupMembership.user_id == actor, GroupMembership.role == LEAD_ROLE)
    )
    return [pool_id for (pool_id,) in rows]


def _member_author_pools(actor: int) -> list[str]:
    """Author pool ids routed to an active staff pool (Sekretariat) the actor belongs to."""
    rows = (
        db.session.query(ClinicPoolRoute.author_pool_id, ClinicStaffPool)
        .join(ClinicStaffPool, ClinicStaffPool.id == ClinicPoolRoute.staff_pool_id)
        .join(GroupMembership, GroupMembership.group_id == ClinicStaffPool.group_id)
        .filter(GroupMembership.user_id == actor)
    )
    return sorted({pool_id for pool_id, staff in rows if is_routable(staff)})


def _acceptance_ids(actor: int) -> list[str]:
    """Waiting cases this actor may decide: the current rule, plus view and release.

    Deny on the rule or on either action leaves the row out. W13 stays a separate clause.
    """
    from sqlalchemy import func

    from src.clinic.acceptance_policy import SCOPE_DICTATION, ClinicAcceptancePolicyVersion
    from src.clinic.acceptance_rules import AcceptanceRule, can_decide
    from src.clinic.pool_policy import author_pool_ids
    from src.clinic.pools import grants_for

    item = workflow.ClinicWorkflowDictation
    waiting = [row_id for (row_id,) in db.session.query(item.id).filter(item.status == workflow.TO_ACCEPT)]
    if not waiting:
        return []
    version = ClinicAcceptancePolicyVersion
    latest = (
        db.session.query(version.subject_id, func.max(version.version).label("version"))
        .filter(version.scope == SCOPE_DICTATION, version.subject_id.in_(waiting))
        .group_by(version.subject_id)
        .subquery()
    )
    current = (
        db.session.query(version)
        .join(latest, and_(version.subject_id == latest.c.subject_id, version.version == latest.c.version))
        .all()
    )
    actor_pools = author_pool_ids(actor)
    matched = []
    for row in current:
        rule = AcceptanceRule(
            required=bool(row.required),
            acceptor_user_ids=frozenset(json.loads(row.approver_user_ids)),
            acceptor_pool_ids=frozenset(json.loads(row.approver_pool_ids)),
            deny_user_ids=frozenset(json.loads(row.deny_user_ids)),
        )
        if can_decide(rule, actor, actor_pools):
            matched.append(row.subject_id)
    if not matched:
        return []
    rows = {d.id: d for d in db.session.query(ClinicDictation).filter(ClinicDictation.id.in_(matched))}
    visible = []
    for dictation_id in matched:
        dictation = rows.get(dictation_id)
        if dictation is None:
            continue
        allowed = grants_for(actor, dictation)["allowed"]
        if "view" in allowed and "release" in allowed:
            visible.append(dictation_id)
    return visible


def _open_mode(actor: int, dictation: ClinicDictation, status: str) -> str:
    """Per-actor open mode: author opens the case, others the player (to-write) or correction."""
    if actor == dictation.author_user_id:
        return "author_case"
    return "player" if status == workflow.TO_WRITE else "correction"


def _sources(dictation_ids: list[str]) -> dict[str, tuple[str, str | None, str | None]]:
    """Source kind, label and optional XML from each dictation's first original receipt."""
    earliest: dict[str, str] = {}
    for start in range(0, len(dictation_ids), 500):
        part = dictation_ids[start:start + 500]
        originals = (
            db.session.query(ClinicOriginal.dictation_id, ClinicOriginal.receipt)
            .filter(ClinicOriginal.dictation_id.in_(part))
            .order_by(ClinicOriginal.created_at, ClinicOriginal.id)
        )
        for dictation_id, receipt in originals:
            earliest.setdefault(dictation_id, receipt)
    sources = {}
    for dictation_id, receipt in earliest.items():
        try:
            data = json.loads(receipt)
        except ValueError:
            continue
        if not isinstance(data, dict):
            continue
        kind = "document" if data.get("kind") == "document" else "audio"
        origin = data.get("origin")
        label = routes_worklist.ORIGIN_LABELS.get(origin) if isinstance(origin, str) else None
        xml = data.get("metadata_xml")
        sources[dictation_id] = kind, label, xml if isinstance(xml, str) else None
    return sources


def active_metadata_fields() -> list[ClinicMetadataField]:
    """Return active, projectable XML definitions in configured order."""
    field = ClinicMetadataField
    rows = (db.session.query(field)
            .filter(field.is_active.is_(True), field.xml_path != "", field.field_type.in_(routes_columns.DISPLAY_TYPES))
            .order_by(field.position, field.name))
    reserved = {*routes_worklist.COLUMNS, *routes_worklist.ROLE_COLUMNS, 'assignee', 'case_display',
                'metadata_xml', 'constructor', 'prototype'}
    return [row for row in rows
            if row.name not in reserved and routes_columns._FIELD_NAME.fullmatch(row.name)]


def project_metadata_values(
    subject: policy.Subject, recording: policy.RecordingFacts,
    fields: Sequence[ClinicMetadataField], xml: str | None,
) -> dict[str, str | None]:
    """Project only configured scalar values from the recording's own original."""
    names = [field.name for field in fields]
    values = dict.fromkeys(names)
    if xml is None:
        return values
    for start in range(0, len(names), 30):
        try:
            # Original metadata inherits the recording's view decision, which the projector rechecks.
            projected = routes_columns.project_metadata_columns(
                subject, recording, fields[start:start + 30], names[start:start + 30],
                can_read_field=lambda *_: True, load_xml=lambda: xml,
            )
        except (LayoutError, WorklistLayoutError):
            # A malformed original or a revoked grant leaves this row's XML cells empty.
            return dict.fromkeys(names)
        for cell in projected:
            value = cell['value']
            # Use sortable strings without changing any standard worklist field.
            if value:
                values[cell['key']] = _CONTROL_CHARS.sub(" ", value).strip() or None
    return values


def _assignee_names(rows: Iterable[workflow.ClinicWorkflowDictation]) -> dict[int, str | None]:
    """Display names of assigned typists. An unknown account has no name."""
    from src.clinic.dictation_roles import display_name  # lazy: dictation_roles imports stamp

    ids = sorted({row.assignee_user_id for row in rows if row.assignee_user_id is not None})
    names: dict[int, str | None] = {}
    for start in range(0, len(ids), 500):
        part = ids[start:start + 500]
        names.update({user.id: display_name(user)
                      for user in db.session.query(User).filter(User.id.in_(part))})
    return names


class _ViewReach:
    """Explicit allow grants of scope pool or all that include view.

    Author rows limit a grant. A deny is not applied here; the live view policy
    still decides every loaded row, same as the detail API.
    """

    def __init__(self, sees_all: bool, all_authors: frozenset[int], pools: frozenset[str],
                 pool_authors: dict[str, frozenset[int]]):
        self.sees_all = sees_all
        self.all_authors = all_authors
        self.pools = pools
        self.pool_authors = pool_authors

    def covers(self, author_id: int, pool_id: str | None) -> bool:
        if self.sees_all or author_id in self.all_authors:
            return True
        if pool_id is None:
            return False
        if pool_id in self.pools:
            return True
        return author_id in self.pool_authors.get(pool_id, ())

    def clauses(self):
        parts = []
        if self.all_authors:
            parts.append(ClinicDictation.author_user_id.in_(tuple(self.all_authors)))
        if self.pools:
            parts.append(ClinicDictation.pool_id.in_(tuple(self.pools)))
        for pool_id, authors in self.pool_authors.items():
            parts.append(and_(ClinicDictation.pool_id == pool_id,
                              ClinicDictation.author_user_id.in_(tuple(authors))))
        return parts


def _allows_view(grant: ClinicVisibilityGrant) -> bool:
    # NULL actions on an allow means every ordinary action, including view.
    named = set(grant.actions.split(",")) if grant.actions else {"view"}
    return "view" in named


def _explicit_view_reach(actor: int) -> _ViewReach | None:
    """Pool and all view allows for this actor. None when no such grant exists."""
    grants = [
        grant for grant in ClinicVisibilityGrant.query.filter_by(user_id=actor, effect="allow")
        .filter(ClinicVisibilityGrant.scope.in_(("pool", "all")))
        if _allows_view(grant)
    ]
    if not grants:
        return None
    limits: dict[str, set[int]] = {}
    for link in ClinicGrantAuthor.query.filter(ClinicGrantAuthor.grant_id.in_([grant.id for grant in grants])):
        limits.setdefault(link.grant_id, set()).add(link.author_user_id)
    sees_all = False
    all_authors: set[int] = set()
    pools: set[str] = set()
    pool_authors: dict[str, set[int]] = {}
    for grant in grants:
        authors = limits.get(grant.id) or set()
        if grant.scope == "all":
            if authors:
                all_authors.update(authors)
            else:
                sees_all = True
            continue
        if not grant.pool_id:
            continue
        if authors:
            pool_authors.setdefault(grant.pool_id, set()).update(authors)
        else:
            pools.add(grant.pool_id)
    for pool_id in pools:
        pool_authors.pop(pool_id, None)
    if sees_all:
        all_authors.clear()
    if not sees_all and not all_authors and not pools and not pool_authors:
        return None
    return _ViewReach(sees_all, frozenset(all_authors), frozenset(pools),
                      {pool_id: frozenset(authors) for pool_id, authors in pool_authors.items()})


def count_open_entries(actor: int) -> int:
    """Count only the actor's authored or assigned reports that are still open and visible."""
    item = workflow.ClinicWorkflowDictation
    candidates = (
        db.session.query(Recording.id, Recording.user_id)
        .join(ClinicDictation, ClinicDictation.recording_id == Recording.id)
        .join(item, item.id == ClinicDictation.id)
        .filter(
            ClinicDictation.is_report,
            ClinicDictation.private_purge_at.is_(None),
            or_(ClinicDictation.author_user_id == actor, item.assignee_user_id == actor),
            item.status.not_in((workflow.DONE, workflow.TO_ARCHIVE, workflow.TO_DELETE)),
        )
    )
    subject = policy.build_subject(actor)
    return sum(policy.decide(subject, 'view', policy.build_facts(rid, owner)).allowed
               for rid, owner in candidates)


def load_entries(actor: int, *, include_own_private: bool = False,
                 include_unassigned_pool: bool = True,
                 include_explicit_scopes: bool = False) -> list[routes_worklist.WorklistEntry]:
    """Entries the actor may see (W12/W13); the live view policy still decides every row.

    ``include_explicit_scopes`` adds dictations an explicit pool or all view grant
    covers. Only the verified case view sets it, so the same grant does not fill
    the ordinary worklist.
    """
    item = workflow.ClinicWorkflowDictation
    rev_rank_col, anchor_job_rank_col, linked_rank_col = recognition_state.outcome_columns(db.session.get_bind().dialect.name)
    query = (
        db.session.query(
            ClinicDictation, item, Recording, item.status, item.resume_status, Recording.status,
            rev_rank_col, anchor_job_rank_col, linked_rank_col,
        )
        .join(Recording, Recording.id == ClinicDictation.recording_id)
    )
    types = ClinicDictation.is_report
    if include_own_private:
        # A private capture without an author pool has no workflow row.
        query = query.outerjoin(item, item.id == ClinicDictation.id)
        types = or_(and_(types, item.id.is_not(None)),
                    and_(ClinicDictation.author_user_id == actor,
                         or_(item.id.is_not(None), ClinicDictation.recording_type.in_(PRIVATE_TYPES))))
    else:
        query = query.join(item, item.id == ClinicDictation.id)
    query = query.filter(types, ClinicDictation.private_purge_at.is_(None))
    admin = _is_active_site_admin(db.session, db.session.get(User, actor))
    review: set[str] = set()
    reach = _explicit_view_reach(actor) if include_explicit_scopes and not admin else None
    if not admin:
        conditions = [ClinicDictation.author_user_id == actor, item.assignee_user_id == actor]
        led = _led_author_pools(actor)
        if led:
            conditions.append(and_(item.assignee_user_id.is_(None), item.status != workflow.DRAFT,
                                   ClinicDictation.pool_id.in_(led)))
        pool = _member_author_pools(actor) if include_unassigned_pool else []
        if pool:
            conditions.append(and_(item.assignee_user_id.is_(None),
                                   item.status.in_((workflow.TO_WRITE, workflow.TO_CORRECT)),
                                   ClinicDictation.pool_id.in_(pool)))
        review = set(_acceptance_ids(actor))
        if review:
            conditions.append(ClinicDictation.id.in_(review))
        if reach is not None and reach.sees_all:
            conditions = None
        elif reach is not None:
            conditions.extend(reach.clauses())
        if conditions is not None:
            query = query.filter(or_(*conditions))
    from src.clinic.dictation_roles import project_roles  # lazy: dictation_roles imports stamp from here
    from src.clinic.routes_dictation_properties import content_unlocked, preloaded_protection

    found = []
    outcomes, states = {}, {}
    # Scalars describe the actual statement, including when an ORM object is already cached.
    for dictation, row, recording, status, resume, anchor, rev_rank, anchor_job_rank, linked_rank in query:
        if (row is not None and not admin
                and not (reach is not None and reach.covers(dictation.author_user_id, dictation.pool_id))
                and actor not in (dictation.author_user_id, row.assignee_user_id)
                and dictation.id not in review):
            target = workflow.read_routing_target(row)
            if target is not None and target.mode == 'self_correction':
                continue
        found.append((dictation, row, recording))
        outcomes[dictation.id] = recognition_state.outcome_from_columns(
            rev_rank, anchor_job_rank, linked_rank, anchor,
        )
        states[dictation.id] = status or workflow.DRAFT, resume, anchor
    roles = project_roles(dictation for dictation, _row, _rec in found)
    sources = _sources([dictation.id for dictation, _row, _rec in found])
    names = _assignee_names(row for _dictation, row, _rec in found if row is not None)
    with preloaded_protection([dictation.id for dictation, _row, _rec in found]):
        unlocked = {dictation.id for dictation, _row, _rec in found if content_unlocked(actor, dictation.id)}
    entries = []
    for dictation, row, rec in found:
        status, resume, anchor_status = states[dictation.id]
        queue_status = resume if status == workflow.IN_PROGRESS else status
        source_kind, source_label, metadata_xml = sources.get(dictation.id, _DEFAULT_SOURCE)
        assignee = row.assignee_user_id if row is not None else None
        snapshot = routes_worklist.EntrySnapshot(outcomes[dictation.id], anchor_status)
        entries.append(routes_worklist.WorklistEntry(rec, dict(
            dictation_id=dictation.id, title=rec.title or "", status=status,
            author_user_id=dictation.author_user_id, priority=row.priority if row is not None else workflow.PRIORITY_NORMAL,
            deadline_at=stamp(row.deadline_at) if row is not None else None, assignee_user_id=assignee,
            assigned_at=stamp(row.assigned_at) if assignee is not None else None,
            notes=(rec.notes or "") if dictation.id in unlocked else "",
            created_at=stamp(row.created_at if row is not None else dictation.created_at),
            duration_seconds=row.audio_seconds if row is not None else int(rec.audio_duration_seconds or 0),
            recipient=names.get(assignee),
            source_kind=source_kind,
            open_mode=_open_mode(actor, dictation, queue_status), revision=dictation.version_counter,
            source_label=source_label, asr_state=_asr_state(dictation, queue_status, outcomes),
            **roles[dictation.id]), dictation.pool_id, metadata_xml=metadata_xml,
            worklist_eligible=dictation.is_report and row is not None, snapshot=snapshot))
    if admin:
        foreign = {d.id: (rec.id, rec.user_id) for d, _, rec in found
                   if actor not in (d.author_user_id, rec.user_id)}
        if foreign:
            _audit_foreign_reads(actor, foreign)
    return entries


def _audit_foreign_reads(actor: int, foreign: dict[str, tuple[int, int]]) -> None:
    """An HTTP read covers only the rows returned after policy, filters and paging."""
    def record(recording_id, owner_id):
        audit.record("recording.content.read", recording_id=recording_id,
                     recording_owner_id=owner_id, details={"part": "worklist"},
                     actor_kind="session", actor_user_id=actor)

    if not has_request_context():
        # The direct loader returns the active administrator's complete list.
        for recording_id, owner_id in foreign.values():
            record(recording_id, owner_id)
        return

    @after_this_request
    def audit_page(response):
        if request.method == "GET" and response.status_code == 200 and response.is_json:
            for row in response.get_json()["items"]:
                rec = foreign.get(row["dictation_id"])
                if rec is not None:
                    record(*rec)
        return response


def _single_head(model, dictation_id: str):
    heads = release._heads(model, dictation_id)
    return db.session.get(model, next(iter(heads))) if len(heads) == 1 else None


def _asr_state(dictation, status: str, outcomes=None) -> str:
    outcome = recognition_state.asr_outcome(dictation, outcomes=outcomes, detailed=True)
    return {'completed': 'SUCCEEDED', 'processing': 'RUNNING', 'queued': 'PENDING',
            'failed': 'FAILED', 'skipped': 'SKIPPED'}.get(
                outcome, 'SKIPPED' if not dictation.is_report or status == workflow.TO_WRITE else 'PENDING')


def case_displays(dictation_ids, *, trusted_case=None):
    """Unique context heads without loading full snapshots for each list row."""
    if trusted_case is not None:
        from flask import current_app
        from .finalize_gates import trusted_context
        from .routes_output import configured_adapter

        adapter = configured_adapter(current_app)
    result = {}
    for start in range(0, len(dictation_ids), 500):
        rows = db.session.query(ClinicContextRevision).filter(
            ClinicContextRevision.dictation_id.in_(dictation_ids[start:start + 500])).all()
        parents = {r.parent_revision_id for r in rows if r.parent_revision_id}
        heads = {}
        for row in rows:
            if row.id not in parents:
                heads.setdefault(row.dictation_id, []).append(row)
        for did, values in heads.items():
            head = values[0] if len(values) == 1 else None
            if trusted_case is None:
                result[did] = head.case_ref if head else None
            elif head and head.case_ref == trusted_case and trusted_context(head, adapter):
                result[did] = head.case_ref
    return result


def _review_state(status: str, head) -> str:
    if status == workflow.TO_ACCEPT:
        return "APPROVAL_REQUIRED"
    if status in (workflow.ACCEPTED, workflow.DONE):
        return "APPROVED"
    if status == workflow.IN_PROGRESS:
        return "IN_REVIEW"
    if head is not None and head.kind == revisions.KIND_HUMAN:
        return "CORRECTED"
    return "QUEUED"


def dictation_snapshot(dictation: ClinicDictation) -> dict:
    """The contract ``Dictation`` object (all 14 required fields) for one dictation.

    ``ingest_state`` is always STORED because a dictation row exists only after
    its original was stored. States the data model cannot distinguish yet
    (WITHDRAWN, COMPLETION_UNKNOWN) are never reported.
    """
    flow = db.session.get(workflow.ClinicWorkflowDictation, dictation.id)
    status = flow.status if flow is not None else workflow.DRAFT
    queue_status = flow.resume_status if status == workflow.IN_PROGRESS else status
    head = revisions.current_revision(dictation)
    context = _single_head(ClinicContextRevision, dictation.id)
    original = (
        db.session.query(ClinicOriginal.id)
        .filter(ClinicOriginal.dictation_id == dictation.id)
        .order_by(ClinicOriginal.created_at.desc(), ClinicOriginal.id)
        .first()
    )
    active = release.active_release(dictation)
    verified = context is not None and bool(context.case_ref)
    return {
        "dictation_id": dictation.id,
        "author_user_id": str(dictation.author_user_id),
        "pool_id": dictation.pool_id,
        "ingest_state": "STORED",
        "submission_state": "DRAFT" if status == workflow.DRAFT else "SUBMITTED",
        "context_state": "VERIFIED" if verified else "CASE_UNRESOLVED",
        "case_display": context.case_ref if verified else None,
        "asr_state": _asr_state(dictation, queue_status),
        "review_state": _review_state(status, head),
        "current_original_version_id": None if original is None else original[0],
        "current_transcript_revision_id": None if head is None else head.id,
        "current_context_revision_id": None if context is None else context.id,
        "active_release_id": None if active is None else active.id,
        "created_at": stamp(dictation.created_at),
        "etag": routes_history.dictation_etag(dictation),
    }
