"""Export an explicitly selected saved version under the current user's two sets of rights."""
from datetime import datetime, timezone
from hashlib import sha256
from uuid import UUID

from flask import Blueprint, abort, jsonify, request
from flask_login import current_user
from werkzeug.exceptions import HTTPException

from src.clinic import dictation_documents, document_job, document_markdown, opencloud_operations as ops
from src.clinic import opencloud_settings, opencloud_targets, opencloud_upload
from src.clinic.docx_template import TemplateMarkError
from src.clinic.opencloud_document import CaseMetadataError, check_case_metadata
from src.clinic.opencloud_transport import CloudError
from src.clinic.routes_dictation_documents import BASE, LETTERHEAD_ERROR, _check_csrf, _visible, document_released, saved_word
from src.services import audit
from src.services.document import DOCX_MIMETYPE

blueprint = Blueprint("clinic_opencloud_export", __name__)
STATUS = "/api/clinic/v1/opencloud/operations/<uuid:operation_id>"
# 11 characters: clinic_opencloud_operation.state is String(12).
UNCONFIRMED = "unconfirmed"
UNCONFIRMED_CODE = "upload_unconfirmed"
UNCONFIRMED_MESSAGE = (
    "Das Speichern wurde nicht bestätigt. Bitte den Zielordner prüfen. "
    "Dort kann ein leerer Platzhalter liegen. "
    "Ein weiteres Speichern braucht eine neue ausdrückliche Auswahl."
)


def _response(value, status):
    response = jsonify(value)
    response.status_code = status
    response.headers["Cache-Control"] = "no-store"
    return response


def _fail(status, code, message=None):
    return _response(dict(error=code, message=message or code), status)


def _receipt(row, *, poll=False):
    result = dict(operation_id=row.operation_id, state=row.state)
    if row.state == "saved":
        return _response(dict(result, filename=row.filename, open_url=row.open_url), 200 if poll else 201)
    if row.state == "checking":
        return _response(result, 202)
    result["error"] = row.error_code
    if row.state == UNCONFIRMED:
        result["message"] = UNCONFIRMED_MESSAGE
    return _response(result, 200 if poll else row.http_status)


def _source(did):
    row = _visible(did)
    if not document_job.may_export_opencloud_document(current_user, row):
        abort(403)
    return row


def _current(did, version):
    doc = dictation_documents.current(did)
    return doc if doc and doc.id == version else None


def _parse_body(body):
    if not isinstance(body, dict) or set(body) != {"operation_id", "filename", "format", "folder_id"}:
        raise ValueError
    if not all(isinstance(value, str) for value in body.values()):
        raise ValueError
    opid = str(UUID(body["operation_id"]))
    name, fmt, folder = body["filename"], body["format"], body["folder_id"]
    if fmt not in ("md", "docx") or not name.lower().endswith("." + fmt) or len(name) <= len(fmt) + 1:
        raise ValueError
    if not 0 < len(folder) <= 65536 or len(name.encode("utf-8")) > 255:
        raise ValueError
    opencloud_upload.validate_filename(name)
    return opid, name, fmt, folder


def _aware(value):
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def _close_unconfirmed(row):
    # Releases the name. Does not PUT, overwrite, or delete the remote object.
    ops.finish(row, UNCONFIRMED, error_code=UNCONFIRMED_CODE, status=200)


def _reconcile(row):
    if row.state != "checking":
        return
    now = datetime.now(timezone.utc)
    if row.lock_until is None:
        ops.arm_lease(row, now)
        if row.state != "checking" or row.lock_until is None:
            return
    open_lease = now < _aware(row.lock_until) + ops.GRACE
    if not row.remote_id:
        # No durable LOCK identity. Nothing to read; wait out an in-flight request, then stop blocking the name.
        if not open_lease:
            _close_unconfirmed(row)
        return
    try:
        found = opencloud_upload.check_saved(row.folder_handle, row.filename, row.sha256, row.remote_id)
    except CloudError as exc:
        # A transport failure or an unavailable target cannot confirm a write.
        # Once the lease expires, report uncertainty without replaying it.
        if not open_lease and exc.code in ("CLOUD_OFFLINE", "TARGET_UNAVAILABLE"):
            _close_unconfirmed(row)
            return
        raise
    if found:
        ops.finish(row, "saved", open_url=found["open_url"])
    elif not open_lease:
        _close_unconfirmed(row)


@blueprint.post(BASE + "/<uuid:doc_id>/opencloud")
def save(dictation_id, doc_id):
    _check_csrf()
    if not opencloud_settings.enabled():
        return _fail(404, "integration_disabled")
    did, version = str(dictation_id), str(doc_id)
    row = _source(did)
    try:
        opid, name, fmt, folder = _parse_body(request.get_json(silent=True))
        folder_key = opencloud_targets.folder_key(folder)
    except CloudError as exc:
        return _fail(exc.status, exc.code, exc.message)
    except (ValueError, UnicodeError):
        return _fail(400, "invalid_request")

    doc = _current(did, version)
    if doc is None:
        return _fail(409, "stale_document", "Das Dokument wurde geändert. Bitte den aktuellen Stand öffnen.")
    mime = DOCX_MIMETYPE if fmt == "docx" else "text/markdown; charset=utf-8"
    # Saving before the release stays allowed; the audit event only records the state of this exact version.
    released = document_released(row, doc)
    try:
        check_case_metadata(doc)
        data = saved_word(row, doc)[0] if fmt == "docx" else doc.body_markdown.encode("utf-8")
    except CaseMetadataError:
        return _fail(409, "case_metadata_conflict", "Bitte die Fall-ID im gespeicherten Dokument prüfen.")
    except (TemplateMarkError, document_markdown.MarkdownError):
        return _fail(422, "letterhead_invalid", LETTERHEAD_ERROR)

    try:
        operation, fresh = ops.reserve(uid=current_user.id, operation_id=opid, origin=opencloud_settings.base_url(),
                                       folder_key=folder_key, folder_handle=folder, filename=name, fmt=fmt,
                                       doc_id=version, did=did, digest=sha256(data).hexdigest())
    except ops.Conflict as exc:
        return _fail(409, str(exc))
    if not fresh:
        return _receipt(operation)

    def reserved(remote_id, lock_until):
        # Atomic fence: a poll that already left 'checking' must not be followed by PUT.
        if not ops.claim_put(operation, remote_id, lock_until):
            raise CloudError(202, "checking", "Status offen")
        # The upstream LOCK involves a network round trip. Recheck the source immediately before PUT.
        try:
            _source(did)
        except HTTPException as exc:
            raise CloudError(exc.code, "source_forbidden", "Der Zugriff auf das Dokument wurde entzogen.") from None
        if not _current(did, version):
            raise CloudError(409, "stale_document", "Das Dokument wurde inzwischen geändert.")

    try:
        found = opencloud_upload.save(folder, name, data, mime, on_reserved=reserved)
    except CloudError as exc:
        if exc.status == 202:
            return _receipt(operation)
        ops.finish(operation, "conflict" if exc.status == 409 else "failed", error_code=exc.code, status=exc.status)
        return _fail(exc.status, exc.code, exc.message)
    ops.finish(operation, "saved", open_url=found["open_url"])
    audit.record("recording.exported", recording_id=row.recording_id, actor_kind="session",
                 actor_user_id=current_user.id, details={"count": 1, "released": released})
    return _receipt(operation)


@blueprint.get(STATUS)
def status(operation_id):
    if not opencloud_settings.enabled():
        return _fail(404, "integration_disabled")
    operation = ops.find(current_user.id, str(operation_id))
    if operation is None:
        abort(404)
    _source(operation.dictation_id)
    try:
        _reconcile(operation)
    except CloudError as exc:
        # Reconnecting may restore access. A failed read cannot decide whether the earlier PUT committed.
        return _fail(exc.status, exc.code, exc.message)
    return _receipt(operation, poll=True)
