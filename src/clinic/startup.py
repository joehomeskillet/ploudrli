"""Clinic work done once at app start, called from ``init_db.initialize_database``."""
from __future__ import annotations

import json
import os
from pathlib import Path

from src.clinic.audit_db_guards import audit_protection, install_audit_db_guards
from src.clinic.ingest_recovery import sweep_originals


UPSTREAM_LOCK = Path(__file__).resolve().parents[2] / 'clinic-evidence' / 'upstream-lock.resolved.json'
# The only lock statuses that release the production profile. Every other value counts as open.
RELEASED_LOCK_STATUSES = frozenset({'all_pins_recorded'})


def require_resolved_pins() -> None:
    """Refuse the production profile unless the upstream lock carries a released status.

    Only the fixed lock file in the checkout is read; no setting names another
    one. A lock that cannot be read counts as open.
    """
    if os.environ.get('CLINIC_PROFILE', '').strip().lower() != 'production':
        return
    if os.environ.get('TRANSCRIPTION_CONNECTOR', '').strip().lower() == 'clinic_stub':
        return  # the synthetic connector refuses this profile itself, with its own message
    path = UPSTREAM_LOCK
    try:
        status = str(json.loads(path.read_text(encoding='utf-8'))['status']).strip()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        status = f'unreadable ({type(exc).__name__})'
    if status not in RELEASED_LOCK_STATUSES:
        raise RuntimeError(
            'CLINIC_PROFILE=production refuses to start: unresolved image and ASR model pins in '
            f'{path.name} (status: {status or "empty"}). Record the container image digests and ASR '
            'model hashes in that lock and set a resolved status.'
        )


def originals_root(app) -> str:
    """Root of the durable original store: CLINIC_ORIGINALS_ROOT or the upload folder."""
    return os.environ.get('CLINIC_ORIGINALS_ROOT', '').strip() or app.config['UPLOAD_FOLDER']


def protect_audit_log(app, engine):
    """Install the audit triggers and warn when the protection is incomplete."""
    install_audit_db_guards(engine)
    level = audit_protection(engine)
    if level == 'missing':
        app.logger.warning('Audit log is NOT protected: the database triggers on audit_event are missing.')
    elif level == 'basic':
        app.logger.warning(
            'Audit log is only partly protected: triggers are active, but the application database '
            'login could remove them. See docs/admin-guide/audit-log.md (separate audit owner).')


def run_startup_sweep(app):
    """Sweep the original store and log the counts as one line.

    A failure is logged and never stops the app start. Returns the report, or
    None when the sweep failed.
    """
    try:
        report = sweep_originals(originals_root(app))
    except Exception as exc:  # noqa: BLE001 - a start-up check must not block the start
        app.logger.error('Clinic original sweep failed: %s', exc)
        return None
    counts = report.counts
    app.logger.info(
        'Clinic original sweep: scanned=%d removed_leftovers=%d incomplete=%d awaiting_row=%d errors=%d',
        counts['scanned'], counts['removed_leftovers'], counts['incomplete'],
        counts['awaiting_row'], counts['errors'],
    )
    return report
