"""Persist one explicit save before contacting OpenCloud. Never replay a remote write."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json

from sqlalchemy.exc import IntegrityError

from src.database import db


class Operation(db.Model):
    __tablename__ = "clinic_opencloud_operation"

    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), primary_key=True)
    operation_id = db.Column(db.String(36), primary_key=True)
    request_hash = db.Column(db.String(64), nullable=False)
    # NULL releases the name once the outcome is known. An uncertain request keeps it until lock_until plus grace.
    active_target = db.Column(db.String(64), unique=True)
    dictation_id = db.Column(db.String(36), nullable=False)
    document_id = db.Column(db.String(36), nullable=False)
    folder_handle = db.Column(db.Text, nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    state = db.Column(db.String(12), nullable=False)
    sha256 = db.Column(db.String(64), nullable=False)
    remote_id = db.Column(db.Text)
    lock_until = db.Column(db.DateTime(timezone=True))
    open_url = db.Column(db.Text)
    error_code = db.Column(db.String(64))
    http_status = db.Column(db.Integer)


class Conflict(ValueError):
    pass


# Keep equal to opencloud_upload.SECONDS, the maximum WebDAV LOCK lease.
LEASE = timedelta(seconds=120)
# After lock_until the writer may still be inside PUT (connect 5s + read 25s)
# and the read-back (three reads). Status must not decide during that window.
GRACE = timedelta(seconds=5 + 25 + 3 * 25)


def _hash(*values):
    return sha256(json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def find(uid, opid):
    return db.session.get(Operation, (uid, opid), populate_existing=True)


def reserve(*, uid, operation_id, origin, folder_key, folder_handle, filename, fmt, doc_id, did, digest):
    target = _hash(uid, origin, folder_key, filename)
    fingerprint = _hash(target, fmt, doc_id, did)
    # The hold starts here, so a crash before the LOCK callback still has a deadline.
    now = datetime.now(timezone.utc)
    deadline = now + LEASE
    # A browser may lose its operation ID. An explicit new save can release an
    # expired hold for this same user and destination. DAV still enforces create-only.
    holder = Operation.query.filter_by(active_target=target, state="checking").first()
    if holder is not None and holder.operation_id != operation_id:
        if holder.lock_until is None:
            arm_lease(holder, now)
        Operation.query.filter_by(user_id=uid, operation_id=holder.operation_id,
                                  active_target=target, state="checking").filter(
            Operation.lock_until <= now - GRACE).update(
                {"active_target": None, "state": "unconfirmed", "error_code": "upload_unconfirmed",
                 "http_status": 200}, synchronize_session=False)
    insert = Operation.__table__.insert().values(user_id=uid, operation_id=operation_id, request_hash=fingerprint, active_target=target,
                    dictation_id=did, document_id=doc_id, folder_handle=folder_handle, filename=filename,
                    sha256=digest, state="checking", lock_until=deadline)
    try:
        db.session.execute(insert)
        db.session.commit()
        return find(uid, operation_id), True
    except IntegrityError as exc:
        db.session.rollback()
        existing = find(uid, operation_id)
        if existing is None:
            # The other writer may already have released its active name between our INSERT and SELECT.
            if (getattr(exc.orig, "sqlstate", None) == "23505"
                    or getattr(exc.orig, "pgcode", None) == "23505"
                    or getattr(exc.orig, "sqlite_errorname", None) == "SQLITE_CONSTRAINT_UNIQUE"):
                raise Conflict("target_busy") from None
            raise
        if existing.request_hash != fingerprint:
            raise Conflict("operation_mismatch") from None
        return existing, False


def claim_put(row, remote_id, lock_until):
    """Record the lease only while the save is still checking. Zero rows means do not PUT."""
    updated = Operation.query.filter_by(
        user_id=row.user_id, operation_id=row.operation_id, state="checking").update(
        {"remote_id": remote_id, "lock_until": lock_until}, synchronize_session=False)
    db.session.commit()
    db.session.refresh(row)
    return updated == 1


def arm_lease(row, now):
    """Rows reserved before lock_until existed get one full hold, not an immediate verdict."""
    Operation.query.filter_by(
        user_id=row.user_id, operation_id=row.operation_id, state="checking", lock_until=None).update(
        {"lock_until": now + LEASE + GRACE}, synchronize_session=False)
    db.session.commit()
    db.session.refresh(row)


def finish(row, state, *, open_url=None, error_code=None, status=None):
    # Polling and the writer can complete concurrently. A confirmed terminal result is immutable.
    Operation.query.filter_by(user_id=row.user_id, operation_id=row.operation_id, state="checking").update(
        dict(state=state, open_url=open_url, error_code=error_code, http_status=status, active_target=None),
        synchronize_session=False)
    db.session.commit()
    db.session.refresh(row)
