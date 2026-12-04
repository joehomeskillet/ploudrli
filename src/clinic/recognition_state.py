"""Project the recognition outcome onto the dictation's preparation step."""

from datetime import datetime, timezone
import re

from sqlalchemy import BigInteger, and_, case, cast, event, func, or_
from sqlalchemy.orm import Session, load_only, object_session

from src.clinic import workflow
from src.clinic.asr_profiles import ClinicAsrProfile
from src.clinic.asr_wait_policy import WaitConfig, WaitView, config_from_options, view_state

from src.clinic.models import ClinicDictation
from src.models import ProcessingJob, Recording

_JOB_RANK = {'processing': 3, 'queued': 2, 'failed': 1}
_ASR_JOBS = ('transcribe', 'reprocess_transcription', 'convert', 'stitch', 'merge')

# Narrow ASR filler: whitespace, sentence separators and quotation marks only.
# Keep medical/math signs (including +, ?, §, -, /) and all letters/numbers.
# Explicit whitespace keeps SQLite/Python and PostgreSQL independent of locale.
_ASR_CONTENT_PATTERN = '[^' + (
    '\t\n\v\f\r\x1c\x1d\x1e\x1f \x85\xa0\u1680'
    '\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a'
    '\u2028\u2029\u202f\u205f\u3000'
    '.,!;:…。｡、､，！：；،؛۔\'"“”„«»‹›‘’‚'
) + ']'


def _job_types(*, initial_only: bool = False) -> tuple[str, ...]:
    return tuple(kind for kind in _ASR_JOBS if not initial_only or kind != 'reprocess_transcription')


def linked_recording_id(ref, dialect):
    """Parse exactly the legacy ASCII id and join the recording by primary key."""
    from src.clinic.legacy_backfill import ORIGIN_REF_PREFIXES

    prefixes = '|'.join(re.escape(prefix) for prefix in ORIGIN_REF_PREFIXES)
    pattern = rf'^(?:{prefixes})0*([1-9][0-9]{{0,18}}):'
    if dialect == 'postgresql':
        digits = func.substring(ref, pattern)
    else:  # SQLite has REGEXP but no capture-group substring function.
        tail = case(*[(func.substr(ref, 1, len(prefix)) == prefix, func.substr(ref, len(prefix) + 1))
                      for prefix in ORIGIN_REF_PREFIXES])
        digits = case((ref.regexp_match(pattern), func.ltrim(func.substr(tail, 1, func.instr(tail, ':') - 1), '0')))
    # PostgreSQL raises on an out-of-range cast; SQLite would silently clamp one.
    within_bigint = or_(func.length(digits) < 19, digits <= '9223372036854775807')
    return case((within_bigint, cast(digits, BigInteger)))


def outcome_columns(dialect, dictation=ClinicDictation, anchor=Recording, *, initial_only: bool = False):
    """Scalar SQL subqueries matching ``_asr_details`` in one statement snapshot."""
    from sqlalchemy import select
    from sqlalchemy.orm import aliased
    from src.clinic.models import ClinicOriginal, ClinicTranscriptRevision
    from src.clinic.revisions import KIND_ASR

    job_types = _job_types(initial_only=initial_only)
    rev = aliased(ClinicTranscriptRevision)
    rev_rank = (
        select(func.max(case((rev.body.regexp_match(_ASR_CONTENT_PATTERN), 2), else_=1)))
        .where(rev.dictation_id == dictation.id, rev.kind == KIND_ASR)
        .correlate(dictation)
        .scalar_subquery()
    )

    def job_rank(pj, *, rec_failed=None):
        failed = pj.status == 'failed' if rec_failed is None else or_(pj.status == 'failed', rec_failed)
        return func.max(case(
            (pj.status == 'processing', _JOB_RANK['processing']),
            (pj.status == 'queued', _JOB_RANK['queued']),
            (failed, _JOB_RANK['failed']),
            else_=0,
        ))

    pj_anchor = aliased(ProcessingJob)
    anchor_job_rank = (
        select(job_rank(pj_anchor))
        .where(pj_anchor.recording_id == dictation.recording_id, pj_anchor.job_type.in_(job_types))
        .correlate(dictation)
        .scalar_subquery()
    )
    linked_rec = aliased(Recording)
    pj_linked = aliased(ProcessingJob)
    linked_rank = (
        select(job_rank(pj_linked, rec_failed=linked_rec.status == 'FAILED'))
        .select_from(ClinicOriginal)
        .join(linked_rec, linked_rec.id == linked_recording_id(ClinicOriginal.origin_ref, dialect))
        .outerjoin(
            pj_linked,
            and_(pj_linked.recording_id == linked_rec.id, pj_linked.job_type.in_(job_types)),
        )
        .where(
            ClinicOriginal.dictation_id == dictation.id,
            linked_rec.user_id.is_not_distinct_from(anchor.user_id),
        )
        .correlate(dictation, anchor)
        .scalar_subquery()
    )
    return rev_rank, anchor_job_rank, linked_rank


def outcome_from_columns(rev_rank, anchor_job_rank, linked_rank, anchor_status: str | None) -> str:
    """Resolve the detailed ASR outcome from ``outcome_columns`` and anchor status."""
    if rev_rank == 2:
        return 'completed'
    rank = max(anchor_job_rank or 0, linked_rank or 0)
    if rank >= 3:
        return 'processing'
    if rank == 2:
        return 'queued'
    if rank == 1 or anchor_status == 'FAILED':
        return 'failed'
    if rev_rank == 1:
        return 'skipped'
    return 'none'


def asr_outcomes(dictations, *, initial_only=False):
    """Detailed outcomes in batches; no per-dictation original or job scans."""
    return {key: state for key, (state, _) in _asr_details(dictations, initial_only=initial_only).items()}


def _asr_details(dictations, *, initial_only=False):
    from collections import defaultdict
    from src.clinic.legacy_backfill import ORIGIN_REF_PREFIXES
    from src.clinic.models import ClinicOriginal, ClinicTranscriptRevision
    from src.clinic.revisions import KIND_ASR

    job_types = _job_types(initial_only=initial_only)
    items = list(dictations)
    outcomes = {}
    for start in range(0, len(items), 500):
        part = items[start:start + 500]
        session = object_session(part[0])
        ids = [d.id for d in part]
        links = {d.id: {d.recording_id} for d in part}
        for did, ref in session.query(ClinicOriginal.dictation_id, ClinicOriginal.origin_ref).filter(
                ClinicOriginal.dictation_id.in_(ids)):
            if ref and ref.startswith(ORIGIN_REF_PREFIXES):
                fields = ref.split(':', 3)
                if len(fields) == 4 and fields[2].isascii() and fields[2].isdigit():
                    number = int(fields[2])
                    if 0 < number <= 2**63 - 1:
                        links[did].add(number)
        recording_ids = set().union(*links.values())
        recordings = {r.id: r for r in session.query(Recording).options(
            load_only(Recording.id, Recording.user_id, Recording.status)
        ).filter(Recording.id.in_(recording_ids))}
        states = defaultdict(set)
        active_since = {}
        for rid, state, created in session.query(
                ProcessingJob.recording_id, ProcessingJob.status, func.min(ProcessingJob.created_at)
        ).filter(ProcessingJob.recording_id.in_(recording_ids), ProcessingJob.job_type.in_(job_types)
                 ).group_by(ProcessingJob.recording_id, ProcessingJob.status):
            states[rid].add(state)
            if state in ('queued', 'processing'):
                active_since[rid] = min(active_since.get(rid, created), created)
        # A late ASR tip also counts when a human revision is the visible head.
        # Classify both incoming and historical immutable receipts in the DB.
        # Return one flag per dictation, never transcript bodies or per-row binds.
        # A prior meaningful ASR still counts after a later filler-only result.
        done = dict(session.query(ClinicTranscriptRevision.dictation_id, func.max(case(
            (ClinicTranscriptRevision.body.regexp_match(_ASR_CONTENT_PATTERN), 1), else_=0
        ))).filter(ClinicTranscriptRevision.dictation_id.in_(ids),
                   ClinicTranscriptRevision.kind == KIND_ASR
        ).group_by(ClinicTranscriptRevision.dictation_id).all())
        for d in part:
            anchor = recordings.get(d.recording_id)
            linked = [recordings[rid] for rid in links[d.id] if rid in recordings and anchor is not None
                      and recordings[rid].user_id == anchor.user_id]
            job_states = set().union(*(states[r.id] for r in linked))
            revision_rank = 2 if done.get(d.id) else int(d.id in done)
            job_rank = max((_JOB_RANK.get(state, 0) for state in job_states), default=0)
            source_failed = any(r.status == 'FAILED' for r in linked)
            outcome = outcome_from_columns(revision_rank, job_rank, int(source_failed), None)
            queued_at = min((active_since[r.id] for r in linked if r.id in active_since), default=None)
            outcomes[d.id] = (outcome, queued_at)
    return outcomes


def asr_outcome(dictation, *, outcomes=None, detailed=False):
    """Preserve workflow semantics; list consumers may request detailed states."""
    state = (asr_outcomes([dictation]) if outcomes is None else outcomes)[dictation.id]
    if detailed:
        return state
    return {'completed': 'done', 'queued': 'running', 'processing': 'running',
            'skipped': 'none'}.get(state, state)


def running_wait(session: Session, dictation: ClinicDictation, now: datetime) -> tuple[WaitConfig, WaitView] | None:
    """Read the author's wait policy for the oldest active recognition job."""
    outcome, queued_at = _asr_details([dictation])[dictation.id]
    if outcome not in ('queued', 'processing') or queued_at is None:
        return None
    profile = session.query(ClinicAsrProfile).filter_by(user_id=dictation.author_user_id).one_or_none()
    config = config_from_options(profile.options if profile else None)
    elapsed = max(0, int((now - queued_at.replace(tzinfo=timezone.utc)).total_seconds()))
    return config, view_state('running', elapsed, manual_started=False, config=config)


def skip_wait(session: Session, dictation: ClinicDictation, now: datetime) -> workflow.ClinicWorkflowDictation:
    """Leave preparation after the ASR wait, without cancelling the background job."""
    row = session.get(workflow.ClinicWorkflowDictation, dictation.id,
                      populate_existing=True, with_for_update=True)
    if row is None or row.status not in (workflow.PREP_ONLINE, workflow.PREP_OFFLINE):
        raise workflow.WorkflowError('not_preparing')
    running = running_wait(session, dictation, now)
    if running is None:
        raise workflow.WorkflowError('asr_not_running')
    config, wait = running
    if not wait.can_start_manual:
        raise workflow.WorkflowError('asr_wait_disabled' if config.wait_disabled else 'asr_wait_not_elapsed')
    return workflow.transition(session, dictation.id, 'skip_recognition')


def settle(session, dictation_id):
    """Advance a prepared dictation in the caller's transaction."""
    row = session.get(workflow.ClinicWorkflowDictation, dictation_id,
                      populate_existing=True, with_for_update=True)
    if row is None or row.status not in (workflow.PREP_ONLINE, workflow.PREP_OFFLINE):
        return row
    outcome = asr_outcome(session.get(ClinicDictation, dictation_id))
    if outcome == 'running':
        return row
    trigger = 'recognition_done' if outcome == 'done' else 'skip_recognition'
    return workflow.transition(session, dictation_id, trigger)


@event.listens_for(ProcessingJob.status, 'set')
def _on_job_status(job, status, old_status, initiator):
    """Settle in the queue's transaction, once it has decided against retry."""
    if status not in ('completed', 'failed') or job.job_type not in _ASR_JOBS:
        return
    if status == 'completed' and job.job_type not in ('transcribe', 'reprocess_transcription'):
        return
    session = object_session(job)
    if session is None:
        return

    @event.listens_for(session, 'before_commit', once=True)
    def settle_terminal(session):
        from src.clinic.web_ingest import dictation_for_recording

        if job not in session or job in session.deleted or job.status != status:
            return
        session.flush()
        recording = session.get(Recording, job.recording_id)
        if recording is None or recording.user_id != job.user_id or recording.created_at > job.created_at:
            return
        dictation = dictation_for_recording(job.recording_id, session=session)
        if dictation is not None:
            settle(session, dictation.id)


def mirror_recording(dictation, recording):
    """Keep the list's separate anchor current without replacing an edited title."""
    if dictation.recording_id != recording.id:
        anchor = object_session(dictation).get(Recording, dictation.recording_id,
                                               populate_existing=True, with_for_update=True)
        anchor.status = recording.status
        anchor.audio_duration_seconds = recording.audio_duration_seconds
        anchor.meeting_date = recording.meeting_date
        if not anchor.title:
            anchor.title = recording.title
