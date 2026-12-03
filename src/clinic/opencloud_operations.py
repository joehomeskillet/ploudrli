"""Persist one explicit save before contacting OpenCloud. Never replay a remote write."""
from hashlib import sha256
import json

from sqlalchemy.exc import IntegrityError

from src.database import db


class Operation(db.Model):
    __tablename__ = "clinic_opencloud_operation"

    user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), primary_key=True)
    operation_id = db.Column(db.String(36), primary_key=True)
    request_hash = db.Column(db.String(64), nullable=False)
    # NULL releases the name once the outcome is known. Orphaned uncertain requests keep it reserved.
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


def _hash(*values):
    return sha256(json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def find(uid, opid):
    return db.session.get(Operation, (uid, opid), populate_existing=True)


def reserve(*, uid, operation_id, origin, folder_key, folder_handle, filename, fmt, doc_id, did, digest):
    target = _hash(uid, origin, folder_key, filename)
    fingerprint = _hash(target, fmt, doc_id, did)
    insert = Operation.__table__.insert().values(user_id=uid, operation_id=operation_id, request_hash=fingerprint, active_target=target,
                    dictation_id=did, document_id=doc_id, folder_handle=folder_handle, filename=filename,
                    sha256=digest, state="checking")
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


def finish(row, state, *, open_url=None, error_code=None, status=None):
    # Polling and the writer can complete concurrently. A confirmed terminal result is immutable.
    Operation.query.filter_by(user_id=row.user_id, operation_id=row.operation_id, state="checking").update(
        dict(state=state, open_url=open_url, error_code=error_code, http_status=status, active_target=None),
        synchronize_session=False)
    db.session.commit()
    db.session.refresh(row)
