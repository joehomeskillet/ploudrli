"""Report metrics derived from scoped dictations and their persisted milestones."""

from dataclasses import dataclass
from datetime import datetime, timezone
from statistics import mean, median

from src.clinic import statistics_retention
from src.clinic.acceptance_policy import SCOPE_DICTATION, ClinicAcceptanceDecision
from src.models import ProcessingJob

REPORTS = ("deadlines", "turnaround", "deletions", "app_usage")


@dataclass(frozen=True)
class Milestones:
    missed_deadline: bool | None
    processing: float | None
    acceptance: float | None
    completion: float | None


def as_utc(value) -> datetime | None:
    if not isinstance(value, datetime):
        return None
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def processing_times(session, scoped_recordings, as_of):
    """Use the latest valid completed transcription attempt per recording."""
    job = ProcessingJob
    rows = session.query(job.recording_id, job.started_at, job.completed_at).filter(
        job.recording_id.in_(scoped_recordings),
        job.job_type.in_(("transcribe", "reprocess_transcription")),
        job.status == "completed",
        job.started_at <= job.completed_at,
        job.completed_at <= as_of.replace(tzinfo=None),
    ).order_by(job.completed_at.desc(), job.id.desc())
    times = {}
    for row in rows:
        end = as_utc(row.completed_at)
        times.setdefault(row.recording_id, (end, (end - as_utc(row.started_at)).total_seconds()))
    return times


def acceptance_decisions(session, scoped_dictations, as_of):
    """A later rejection or acceptance of a different revision replaces an older decision."""
    decision = ClinicAcceptanceDecision
    rows = session.query(decision.subject_id, decision.revision_id, decision.kind, decision.decided_at).filter(
        decision.scope == SCOPE_DICTATION,
        decision.subject_id.in_(scoped_dictations),
        decision.decided_at <= as_of,
    ).order_by(decision.seq.desc())
    latest = {}
    for row in rows:
        latest.setdefault(row.subject_id, row)
    return latest


def milestones(created, deadline, final, decision, transcript_heads, processing, as_of):
    completed = as_utc(final.created_at) if final is not None else None
    if completed is not None and completed < created:
        completed = None
    accepted = None
    if decision is not None and decision.kind == "accept" and decision.revision_id in transcript_heads:
        accepted = as_utc(decision.decided_at)
    return Milestones(
        missed_deadline=None if deadline is None else deadline < (completed or as_of),
        processing=processing,
        acceptance=(accepted - created).total_seconds() if accepted is not None and accepted >= created else None,
        completion=(completed - created).total_seconds() if completed is not None else None,
    )


def bucket_metrics(report, rows):
    if report == "deadlines":
        deadlines = [row.missed_deadline for row in rows if row.missed_deadline is not None]
        return {"missed_deadlines": sum(deadlines), "known_deadline_count": len(deadlines)}
    if report == "turnaround":
        return {"turnaround": {
            name: _distribution([value for row in rows if (value := getattr(row, name)) is not None])
            for name in ("processing", "acceptance", "completion")
        }}
    return {}


def _distribution(values):
    return {
        "sample_count": len(values),
        "median_seconds": median(values) if values else None,
        "average_seconds": mean(values) if values else None,
    }


def app_usage(session, dictation_ids, start, end, as_of):
    """Measure successful review-lease reads for this cohort, within the event window."""
    start = start or datetime.min.replace(tzinfo=timezone.utc)
    end = min(end, as_of) if end is not None else as_of
    if start >= end:
        return {
            "kind": statistics_retention.USAGE, "start": start.isoformat(), "end": start.isoformat(),
            "coverage": statistics_retention.UNCOLLECTED, "count": None, "expired": 0,
            "retention_limited": False, "zero_activity": False, "measurement": "review_lease_reads",
        }
    result = statistics_retention.collected_period(
        session, statistics_retention.USAGE, start, end, as_of, dictation_ids=dictation_ids,
    )
    # Earlier samples and collection downtime cannot establish complete scoped coverage.
    if result["coverage"] == statistics_retention.COLLECTED:
        result["coverage"] = statistics_retention.PARTIAL
    return dict(result, measurement="review_lease_reads", zero_activity=False)
