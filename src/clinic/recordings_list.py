"""Chronological, policy-filtered list of dictations for V8 page P01 (Aufnahmen).

Visibility reuses the worklist: the injected loader narrows the candidates
(W12 admin full access incl. audit of foreign reads, W13 pool leads) and the
worklist's row policy (``query_worklist``) decides among the remaining candidates.
Non-report recording types are creator-only on this endpoint. The payload
carries identifiers, workflow state and staff
names only: no patient name, no patient reference, no notes. The author-entered
title is projected only on the viewer's own rows (owner decision Q-01); every
other viewer gets ``own_title: None``. Fall-ID context stays in ``case_display``.
Browser microphone takes additionally carry a fixed timestamp label
(``capture_label``).
``original_stored`` and ``shared_with_staff_pools`` are present when verified.
Staff-pool links and verified view access do not establish recipient receipt.

Sort time: the recording time (``Recording.meeting_date``, set at import from
the client or file metadata) is the best real time and gives
``time_source == "recorded"``. Only when it is missing the dictation's
``created_at`` is used and marked ``"created"``. A separate "imported" source
is part of the contract but no import time is stored yet, so it is never produced.
"""

from __future__ import annotations

import base64
import binascii
import json
from collections import defaultdict
from collections.abc import Iterable
from datetime import date, datetime, timezone
from pathlib import Path
from stat import S_ISREG
from sys import maxsize
from zoneinfo import ZoneInfo

from flask import current_app

from src.clinic import (
    policy, pool_policy, recognition_state, recording_type, routes_worklist, web_ingest, workflow,
    workflow_actions, worklist_entries,
)
from src.clinic.acceptance_policy import SCOPE_DICTATION, AcceptanceLedger, PolicyError
from src.clinic.acceptance_rules import can_decide
from src.clinic.archive_policy import ClinicArchiveEntry, archive_slot
from src.clinic.dictation_roles import project_roles
from src.clinic.ingest_recovery import ORIGINALS_DIR
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.clinic.pools import ClinicPoolRoute, ClinicStaffPool
from src.clinic.startup import originals_root
from src.clinic.worklist_filters import query_worklist
from src.database import db
from src.models import GroupMembership
from src.services.storage.locator import local_path_from_key

ZONE = ZoneInfo("Europe/Zurich")
DEFAULT_LIMIT = 50
MAX_LIMIT = 200


class RecordingsQueryError(ValueError):
    """The request parameters are invalid."""


def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def day_of(moment: datetime) -> str:
    """Calendar day of a UTC moment in Europe/Zurich (DST aware)."""
    return _aware(moment).astimezone(ZONE).date().isoformat()


def _iso(moment: datetime) -> str:
    return _aware(moment).isoformat().replace("+00:00", "Z")


def encode_cursor(moment: datetime, dictation_id: str) -> str:
    raw = json.dumps([_iso(moment), dictation_id], separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, str]:
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
        moment, dictation_id = json.loads(raw)
        if not isinstance(moment, str) or not isinstance(dictation_id, str):
            raise ValueError
        return _aware(datetime.fromisoformat(moment.replace("Z", "+00:00"))), dictation_id
    except (ValueError, TypeError, binascii.Error) as error:
        raise RecordingsQueryError("cursor") from error


def parse_day(value: str, name: str) -> date:
    try:
        if len(value) != 10:
            raise ValueError
        return date.fromisoformat(value)
    except ValueError as error:
        raise RecordingsQueryError(name) from error


def parse_limit(value: str | None) -> int:
    if value is None:
        return DEFAULT_LIMIT
    if not (value.isascii() and value.isdigit() and 1 <= int(value) <= MAX_LIMIT):
        raise RecordingsQueryError("limit")
    return int(value)


def sort_time(dictation: ClinicDictation, recording) -> tuple[datetime, str]:
    """Best real recording time and its source marker."""
    if recording.meeting_date is not None:
        return _aware(recording.meeting_date), "recorded"
    return _aware(dictation.created_at), "created"


def _viewer_review_turn(subject, dictation, status, assignee, holder) -> bool:
    if status not in (workflow.TO_ACCEPT, workflow.ACCEPTED):
        return False
    viewer = str(subject.user_id)
    if holder is not None and holder['id'] != viewer:
        return False
    if status == workflow.ACCEPTED:
        owner = holder or assignee
        return owner is not None and owner['id'] == viewer and pool_policy.decide(subject, 'release', dictation).allowed
    if not pool_policy.decide(subject, 'release', dictation).allowed:
        return False
    try:
        rule = AcceptanceLedger().current(SCOPE_DICTATION, dictation.id).as_rule()
    except PolicyError:
        return False
    return can_decide(rule, subject.user_id, pool_policy.author_pool_ids(subject.user_id))


def _stored_original_ids(dictation_ids: list[str]) -> set[str]:
    if not dictation_ids:
        return set()
    rows = db.session.query(ClinicOriginal.dictation_id, ClinicOriginal.storage_key, ClinicOriginal.size_bytes).filter(
        ClinicOriginal.dictation_id.in_(dictation_ids), ClinicOriginal.size_bytes > 0,
        ClinicOriginal.storage_key.startswith(f"{ORIGINALS_DIR}/"),
    )
    stored = set()
    for dictation_id, key, size in rows:
        if dictation_id in stored:
            continue
        try:
            info = Path(local_path_from_key(originals_root(current_app), key)).stat()
        except (OSError, RuntimeError, ValueError):
            continue
        if S_ISREG(info.st_mode) and info.st_size == size:
            stored.add(dictation_id)
    return stored


def _shared_staff_pools(dictation, target, linked_pools, members_by_pool) -> list[dict]:
    if target is None or target.mode not in ("all_eligible", "staff_pool"):
        return []
    recipients = {uid for uid in target.recipient_user_ids if type(uid) is int}
    shared = []
    for pool in linked_pools:
        pool_id = pool["id"]
        if target.mode == "staff_pool" and target.target_ids != (pool_id,):
            continue
        members = members_by_pool.get(pool_id, set()) - {dictation.author_user_id}
        if members and members <= recipients and all(
            pool_policy.decide(policy.build_subject(uid), "view", dictation).allowed for uid in members
        ):
            shared.append(pool)
    return shared


def list_recordings(
    entries: Iterable[routes_worklist.WorklistEntry],
    subject: policy.Subject,
    *,
    limit: int = DEFAULT_LIMIT,
    cursor: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    author_id: str | None = None,
    pool_id: str | None = None,
    status: str | None = None,
    kind: str | None = None,
    pending_first: bool = False,
    archive_month: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Page visible dictations by time, optionally prioritizing the viewer's own pending sends."""
    if kind is not None and kind not in recording_type.SPEAKER_RANGES:
        raise RecordingsQueryError("recording_type")
    if status is not None and status not in workflow.STATUS_ORDER:
        raise RecordingsQueryError("status")
    if archive_month is not None:
        if status != workflow.TO_ARCHIVE or pending_first:
            raise RecordingsQueryError("archive_month")
        if archive_month != "all":
            parse_day(f"{archive_month}-01", "archive_month")
    pending_cursor = bool(pending_first and cursor and cursor.startswith("p."))
    after = None if cursor is None else (pending_cursor, *decode_cursor(cursor[2:] if pending_cursor else cursor))

    by_id = {entry.row["dictation_id"]: entry for entry in entries}
    entry_ids = list(by_id)
    dictations = {}
    own_unknown_ids = set()
    for start in range(0, len(entry_ids), 500):
        part = entry_ids[start:start + 500]
        for dictation in db.session.query(ClinicDictation).filter(ClinicDictation.id.in_(part)):
            stored_kind = dictation.recording_type
            if not stored_kind or (kind is not None and stored_kind != kind):
                continue
            # RT-02 owns the broader access rules; keep this list creator-only for known private types.
            if stored_kind != recording_type.REPORT and dictation.author_user_id != subject.user_id:
                continue
            if stored_kind not in recording_type.SPEAKER_RANGES:
                if dictation.private_purge_at is not None:
                    continue
                # List metadata for the author even when the content policy rejects the type.
                own_unknown_ids.add(dictation.id)
            dictations[dictation.id] = dictation

    visible = query_worklist((routes_worklist._query_row(entry) for did, entry in by_id.items()
                              if did in dictations and did not in own_unknown_ids), subject, page_size=maxsize).items
    ids = [row["dictation_id"] for row in visible]
    ids.extend(own_unknown_ids)
    confirmed = set()
    archive_times = {}
    for start in range(0, len(ids), 500):
        part = ids[start:start + 500]
        candidates = [did for did in part if pending_first and by_id[did].row["status"] == workflow.PREP_OFFLINE
                      and dictations[did].recording_type == recording_type.REPORT
                      and dictations[did].author_user_id == subject.user_id]
        if candidates:
            item = workflow.ClinicWorkflowDictation
            # Sending stores the routing target in the same transaction as the workflow transition.
            confirmed.update(did for (did,) in db.session.query(item.id).filter(
                item.id.in_(candidates), item.routing_target_json.is_not(None)))
        if archive_month is not None:
            archive_times.update(db.session.query(ClinicArchiveEntry.dictation_id, ClinicArchiveEntry.archived_at)
                                 .filter(ClinicArchiveEntry.dictation_id.in_(part)))

    pools = None
    if pool_id is not None:  # a staff pool id matches the author pools routed to it
        pools = {pool_id} | {row for (row,) in db.session.query(ClinicPoolRoute.author_pool_id)
                             .filter(ClinicPoolRoute.staff_pool_id == pool_id)}

    ranked = []
    pending_count = unsent_count = 0
    for dictation_id in ids:
        dictation = dictations[dictation_id]
        entry = by_id[dictation_id]
        moment, source = sort_time(dictation, entry.recording)
        row_status = entry.row["status"]
        attention = None
        if pending_first and dictation.is_report and dictation.author_user_id == subject.user_id:
            if row_status == workflow.DRAFT:
                attention = "unsent"
                unsent_count += 1
            # Offline intake can hold a stored take before its handover. Online preparation
            # on its own provides no evidence that a send is still open.
            elif row_status == workflow.PREP_OFFLINE and dictation_id not in confirmed:
                attention = "unconfirmed"
        order_time = moment
        month = None
        if archive_month is not None:
            archived = archive_times.get(dictation_id) or entry.recording.retention_archived_at
            if archived is not None:
                month = archive_slot(dictation.author_user_id, _aware(archived)).split("/")[1]
            if archive_month != "all" and archive_month != month:
                continue
            order_time = _aware(archived) if archived is not None else datetime.min.replace(tzinfo=timezone.utc)
        key = (attention is not None, order_time, dictation_id)
        if attention:
            pending_count += 1
        if after is not None and key >= after:
            continue
        if attention:
            ranked.append((key, source, dictation, entry, attention, moment, month))
            continue
        day = day_of(moment)
        if status is not None and row_status != status:
            continue
        if author_id is not None and str(dictation.author_user_id) != author_id:
            continue
        if pools is not None and (not dictation.is_report or dictation.pool_id not in pools):
            continue
        if (date_from is not None and day < date_from.isoformat()) or (
                date_to is not None and day > date_to.isoformat()):
            continue
        ranked.append((key, source, dictation, entry, attention, moment, month))
    ranked.sort(key=lambda item: item[0], reverse=True)

    page, more = ranked[:limit], len(ranked) > limit
    page_ids = [item[2].id for item in page]
    roles = project_roles([item[2] for item in page], now)
    assignees = {row["dictation_id"]: row.get("assignee")
                 for row in routes_worklist._with_names([item[3].row for item in page])}
    # The runtime loader read both axes together; injected entries can supply just workflow metadata.
    outcomes = {d.id: entry.snapshot.asr_outcome for _, _, d, entry, *_ in page if entry.snapshot}
    missing = [d for _, _, d, entry, *_ in page if entry.snapshot is None]
    if missing:
        outcomes.update(recognition_state.asr_outcomes(missing))
    contexts = worklist_entries.case_displays(page_ids)
    if archive_month is None and page_ids:
        archive_times = dict(db.session.query(ClinicArchiveEntry.dictation_id, ClinicArchiveEntry.archived_at)
                             .filter(ClinicArchiveEntry.dictation_id.in_(page_ids)))
    stored = _stored_original_ids(page_ids)
    flow = workflow.ClinicWorkflowDictation
    in_progress = [item[2].id for item in page if item[3].row['status'] == workflow.IN_PROGRESS]
    resuming_correction = {did for (did,) in db.session.query(flow.id).filter(
        flow.id.in_(in_progress), flow.resume_status == workflow.TO_CORRECT)} if in_progress else set()
    routed = {row.id: row for row in db.session.query(flow).filter(
        flow.id.in_(page_ids), flow.routing_target_json.is_not(None),
    )} if page else {}
    staff_ids = {pool["id"] for did in routed for pool in roles[did]["staff_pools"]}
    members_by_pool = defaultdict(set)
    if staff_ids:
        for pool_id, uid in db.session.query(ClinicStaffPool.id, GroupMembership.user_id).join(
            GroupMembership, GroupMembership.group_id == ClinicStaffPool.group_id,
        ).filter(ClinicStaffPool.id.in_(staff_ids)):
            members_by_pool[pool_id].add(uid)
    items = []
    for (_, _, dictation_id), source, dictation, entry, attention, moment, month in page:
        recording = entry.recording
        seconds = recording.audio_duration_seconds
        if seconds is None:
            seconds = entry.row["duration_seconds"] or None
        recorded = recording.meeting_date
        # Keep the retention archive date when present; normal manual archiving
        # writes only ClinicArchiveEntry, without changing the retention axis.
        if archive_month is None:
            archived = recording.retention_archived_at or archive_times.get(dictation_id)
        else:
            archived = archive_times.get(dictation_id) or recording.retention_archived_at
        anchor_status = entry.snapshot.recording_status if entry.snapshot else recording.status
        items.append({
            "dictation_id": dictation_id,
            "recording_id": recording.id,
            "recording_type": dictation.recording_type,
            "recorded_at": None if recorded is None else _iso(recorded),
            "time_source": source,
            "sort_time": _iso(moment),
            "day": day_of(moment),
            **roles[dictation_id],
            "processing_status": (recognition_state.asr_outcome(
                dictation, outcomes=outcomes, detailed=True).upper()
                if outcomes[dictation_id] != "none" else anchor_status),
            "workflow_status": entry.row["status"],
            "in_worklist": routes_worklist.is_worklist_candidate(entry),
            "archived_at": None if archived is None else _iso(archived),
            "duration_ms": None if seconds is None else round(seconds * 1000),
            "case_display": contexts.get(dictation_id),
            "own_title": (recording.title or None) if dictation.author_user_id == subject.user_id else None,
        })
        if dictation_id in stored:
            items[-1]["original_stored"] = True
        target = None
        routed_flow = routed.get(dictation_id)
        if dictation.is_report and routed_flow is not None and routed_flow.status != workflow.DRAFT:
            try:
                target = workflow.read_routing_target(routed_flow)
            except (ValueError, AttributeError, workflow.WorkflowError):
                pass  # As before, invalid routing does not prevent the list from opening.
        shared = _shared_staff_pools(dictation, target, roles[dictation_id]["staff_pools"], members_by_pool)
        if shared:
            items[-1]["shared_with_staff_pools"] = shared
        if attention:
            items[-1]["send_attention"] = attention
        if (target is not None and target.mode != "self_correction"
                and dictation.author_user_id == subject.user_id):
            items[-1]["sent_to_staff"] = True
        if assignees[dictation_id] is not None:
            items[-1]["assignee"] = assignees[dictation_id]
        if outcomes[dictation_id] == "completed":
            items[-1]["text_created"] = True
        if ((entry.row['status'] == workflow.TO_CORRECT or dictation_id in resuming_correction)
                and pool_policy.decide(subject, 'view', dictation).allowed
                and pool_policy.decide(subject, 'edit', dictation).allowed):
            items[-1]['viewer_can_correct'] = True
        if _viewer_review_turn(subject, dictation, entry.row['status'], assignees[dictation_id],
                               roles[dictation_id]['lease_holder']):
            items[-1]['viewer_review_turn'] = True
        if archive_month is not None:
            items[-1].update(archive_author_id=str(dictation.author_user_id), archive_month=month)
            if (pool_policy.decide(subject, 'reopen', dictation).allowed
                    and pool_policy.decide(subject, 'view', dictation).allowed
                    and workflow_actions.archived_reopen_available(dictation, archived)):
                version = dictation.version_counter
                items[-1]['archive_reopen'] = {'revision': version, 'etag': f'"{dictation_id}:{version}"'}
        if (entry.row.get("source_label") == routes_worklist.ORIGIN_LABELS["web-recorder"]
                and (label := web_ingest.generated_recorder_title(recording.title))):
            items[-1]["capture_label"] = label
    next_cursor = None
    if more:
        pending, moment, dictation_id = page[-1][0]
        next_cursor = ("p." if pending else "") + encode_cursor(moment, dictation_id)
    body = {"items": items, "next_cursor": next_cursor}
    if pending_first:
        body.update(pending_count=pending_count, unsent_count=unsent_count)
    return body
