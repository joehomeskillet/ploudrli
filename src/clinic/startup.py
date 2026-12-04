"""Clinic work done once at app start, called from ``init_db.initialize_database``."""
from __future__ import annotations

import os

from src.clinic.audit_db_guards import audit_protection, install_audit_db_guards
from src.clinic.ingest_recovery import sweep_originals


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
