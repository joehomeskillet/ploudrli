"""Clinic follow-up job handlers for the real app (CLINIC_MODE only).

``register_clinic_job_handlers`` registers one handler per ``CLINIC_JOBS`` type, so queued
follow-ups are claimed instead of waiting forever. Every handler fails closed with a permanent
``ClinicJobRefused`` (reason in the job error, no retry loop) when its binding is missing.
KIS delivery is not a job type: persisted ``clinic_output`` rows are refused by the queue
before any handler runs, and no flag can register a writer.

- ``clinic_finalize``: re-reads the durable release the job names and checks its binding.
  No external effect; the release itself was committed before the job was enqueued.
- ``clinic_notify``: in-app notice through ``clinic_notify_handler`` with the real
  visibility check (an active site admin sees everything, W12, decided like the admin gate in
  ``admin_dictation_access``; everyone else goes through the central pool policy).
"""

from __future__ import annotations

from src.clinic import pool_policy, policy
from src.clinic.models import ClinicDictation, ClinicRelease
from src.database import db
from src.services import job_queue as jq

_BOUND = (
    ("audio_revision_id", "audio_revision_id"),
    ("transcript_revision_id", "transcript_revision_id"),
    ("context_revision_id", "context_revision_id"),
    ("text_hash", "text_hash"),
)


def _release_of(params: dict, correlation_id: str) -> ClinicRelease:
    release_id = params.get(jq.CLINIC_OPERATION_PARAMS[0])
    release = db.session.get(ClinicRelease, release_id) if isinstance(release_id, str) and release_id else None
    if release is None:
        raise jq.ClinicJobRefused(f"[{correlation_id}] release not found")
    for param, column in _BOUND:
        if param in params and params[param] != getattr(release, column):
            raise jq.ClinicJobRefused(f"[{correlation_id}] release binding differs from the job ({param})")
    return release


def finalize_handler():
    def handle(params, correlation_id):
        _release_of(params, correlation_id)
    return handle


def can_see(user_id: int, item) -> bool:
    """Whether the user may see the dictation of a workflow row (active site admin sees all; else pool policy)."""
    from src.clinic.admin_dictation_access import can_open_content
    from src.models import User

    dictation = db.session.get(ClinicDictation, item.id)
    user = db.session.get(User, user_id)
    if dictation is None or user is None:
        return False
    if can_open_content(db.session, user, dictation.recording_id, "audio").reason == "admin_full":
        return True
    return pool_policy.decide(policy.build_subject(user_id), "view", dictation).allowed


def register_clinic_job_handlers(flask_app) -> None:
    from src.clinic import alignment_job

    del flask_app  # The mount call stays; KIS adapters are no longer resolved here.
    handlers = {
        "clinic_finalize": finalize_handler(),
        "clinic_notify": jq.clinic_notify_handler(can_see),
        "clinic_alignment": alignment_job.handle,  # v8-84 job type; v8-86 also registers it at mount
    }
    if set(handlers) != set(jq.CLINIC_JOBS):
        raise RuntimeError("every CLINIC_JOBS type needs a handler")
    for job_type, handler in handlers.items():
        jq.register_clinic_handler(job_type, handler)
