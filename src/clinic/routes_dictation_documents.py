"""Document of a dictation: read, save, [V1] generate and Word download (PLAN-templates section 3.1).

The document is its own artefact next to the transcript. Release, outputs, KIS
read access and the existing exports stay bound to the transcript revision and
are not touched here. Access is the pool policy (``may_use_dictation``) plus the
owner-only rule of private recording types (``document_job.may_use``). A
dictation the caller may not read answers 404; a visible dictation without
edit right answers 403 to a write. No route names a recipient, an output
target or a dispatch: a private document never leaves its owner.
"""

from datetime import datetime
from io import BytesIO

from flask import Blueprint, abort, jsonify, request, send_file
from flask_login import current_user
from flask_wtf.csrf import validate_csrf
from wtforms.validators import ValidationError

from src.clinic import dictation_documents, document_job, document_markdown, recording_templates, revisions
from src.clinic.dictation_summary import local_model_ready, usable
from src.clinic.docx_template import TemplateMarkError
from src.clinic.document_docx import RECORDING_TYPE_LABELS, render_document_docx
from src.clinic.export import DRAFT_MARK, sanitize_export_filename
from src.clinic.export_mht import MHT_MIMETYPE, render_mht_from_blocks
from src.clinic.models import ClinicDictation
from src.clinic.presets import ClinicTemplate
from src.clinic.recording_type import PRIVATE_TYPES
from src.clinic.release import active_release
from src.database import db
from src.models import ProcessingJob, Recording, User
from src.services import audit
from src.services.document import DOCX_MIMETYPE
from src.services.job_queue import DOCUMENT_JOB

blueprint = Blueprint('clinic_dictation_documents', __name__)

BASE = '/api/clinic/v1/dictations/<uuid:dictation_id>/document'
LETTERHEAD_ERROR = 'Der Briefkopf hat keine eindeutige Einfügestelle. Bitte die Administration informieren.'


def _error(status, code, **extra):
    return jsonify(error=code, **extra), status


def _visible(dictation_id):
    """The dictation when the caller may read its document, else 404."""
    row = db.session.get(ClinicDictation, str(dictation_id), populate_existing=True)
    if row is None or not document_job.may_use(current_user, 'view', row):
        abort(404)
    return row


def _check_csrf():
    try:
        validate_csrf(request.headers.get('X-CSRFToken') or request.headers.get('X-CSRF-Token'))
    except ValidationError:
        abort(403)


def _person(user_id):
    user = db.session.get(User, user_id) if user_id is not None else None
    if user is None:
        return None
    return {'id': user.id, 'name': user.name or user.username}


def _iso(moment):
    return moment.isoformat() if isinstance(moment, datetime) else None


def _usable_head(row):
    head = revisions.current_revision(row)
    if head is None or not usable(head.body) or len(head.body.strip()) < 10:
        return None
    return head


def _state(row, edit):
    head = revisions.current_revision(row)
    doc = dictation_documents.current(row.id)
    template = recording_templates.current(row.recording_type)
    status = 'empty'
    if doc is not None:
        status = 'ready' if head is not None and head.id == doc.transcript_revision_id else 'stale'
    latest = (ProcessingJob.query.filter_by(recording_id=row.recording_id, job_type=DOCUMENT_JOB)
              .order_by(ProcessingJob.id.desc()).first())
    if latest is not None and latest.status in ('queued', 'processing'):
        status = latest.status
    elif latest is not None and latest.status == 'failed' and doc is None:
        # A failed run only shows while there is no version to show instead.
        status = 'failed'
    return {
        'status': status,
        'document': None if doc is None else {
            'id': doc.id, 'markdown': doc.body_markdown, 'kind': doc.kind,
            'transcript_revision_id': doc.transcript_revision_id,
            'template_version': doc.template_version, 'created_at': _iso(doc.created_at),
            'author': _person(doc.author_user_id), 'released': document_released(row, doc),
        },
        'template': None if template is None else {
            'recording_type': template.recording_type, 'version': template.version,
            'markdown': template.body_markdown,
        },
        'transcript_revision_id': head.id if head is not None else None,
        'may_edit': bool(edit),
        'may_export': bool(document_job.may_export_opencloud_document(current_user, row, document=doc)),
        'may_generate': bool(edit and template is not None and _usable_head(row) is not None
                             and local_model_ready()),
    }


@blueprint.route(BASE, methods=['GET'])
def read_document(dictation_id):
    row = _visible(dictation_id)
    edit = document_job.may_use(current_user, 'edit', row)
    payload = _state(row, edit)
    audit.record('recording.content.read', recording_id=row.recording_id, actor_kind='session',
                 actor_user_id=current_user.id, details={'part': 'document'})
    return jsonify(payload)


@blueprint.route(BASE, methods=['POST'])
def save_document(dictation_id):
    row = _visible(dictation_id)
    _check_csrf()
    if not document_job.may_use(current_user, 'edit', row):
        abort(403)
    body = request.get_json(silent=True)
    if (not isinstance(body, dict) or set(body) != {'parent_document_id', 'markdown'}
            or not isinstance(body['markdown'], str)
            or not (body['parent_document_id'] is None or isinstance(body['parent_document_id'], str))):
        return _error(400, 'invalid_request')
    try:
        document_markdown.validate(body['markdown'], limit=document_markdown.DOCUMENT)
    except document_markdown.MarkdownError as exc:
        if exc.code == 'markdown_too_large':
            return _error(413, exc.code)
        return _error(422, exc.code, line=exc.line)
    head = revisions.current_revision(row)
    if head is None:
        return _error(409, 'no_text')
    parent = body['parent_document_id']
    parent_row = dictation_documents.get_for_dictation(row.id, parent) if parent else None
    template = (db.session.get(recording_templates.ClinicRecordingTemplate, parent_row.template_id)
                if parent_row is not None else recording_templates.current(row.recording_type))
    if template is None:
        return _error(409, 'no_template')
    try:
        dictation_documents.append(
            row.id, parent, kind='HUMAN', body_markdown=body['markdown'],
            transcript_revision_id=head.id, template_id=template.id, author_user_id=current_user.id)
    except dictation_documents.DictationDocumentError as exc:
        db.session.rollback()
        return _error(409, 'stale_parent' if exc.code == 'stale_parent' else exc.code)
    audit.record_in_tx('recording.edited', recording_id=row.recording_id, actor_kind='session',
                       actor_user_id=current_user.id, details={'fields': ['document']})
    db.session.commit()
    return jsonify(_state(row, True)), 201


@blueprint.route(BASE + '/generate', methods=['POST'])
def generate_document(dictation_id):
    row = _visible(dictation_id)
    _check_csrf()
    if not document_job.may_use(current_user, 'edit', row):
        abort(403)
    body = request.get_json(silent=True)
    if (not isinstance(body, dict) or set(body) != {'parent_document_id'}
            or not (body['parent_document_id'] is None or isinstance(body['parent_document_id'], str))):
        return _error(400, 'invalid_request')
    if not local_model_ready():
        return _error(503, 'model_unavailable')
    did, rid, uid = row.id, row.recording_id, current_user.id
    try:
        document_job.enqueue_document(row, current_user, body['parent_document_id'])
    except document_job.DocumentRequestError as exc:
        return _error(409, exc.code)
    audit.record('recording.reprocessed', recording_id=rid, actor_kind='session',
                 actor_user_id=uid, details={'kind': 'document'})
    return jsonify(_state(db.session.get(ClinicDictation, did), True)), 202


def _letterhead(template):
    """The system DOCX letterhead of the template version, or None for a plain document."""
    if template is None or template.letterhead_template_id is None:
        return None
    letterhead = db.session.get(ClinicTemplate, template.letterhead_template_id)
    if (letterhead is None or letterhead.scope != 'system' or not letterhead.is_active
            or letterhead.mime_type != DOCX_MIMETYPE):
        return None
    return letterhead


def document_released(row, doc):
    """Release state of this saved version; None for the private recording types, which have no release.

    The version counts as released only while the active release of the dictation binds its transcript revision.
    """
    if not row.is_report:
        return None
    active = active_release(row)
    return active is not None and active.transcript_revision_id == doc.transcript_revision_id


def _document_name(row, moment):
    label = RECORDING_TYPE_LABELS.get(row.recording_type, 'Dokument')
    date = moment.strftime('%d.%m.%Y') if moment is not None else ''
    return sanitize_export_filename(f'{label} {date}') or 'Dokument'


def saved_word(row, doc):
    """Render this immutable document with the same clinical letterhead and release state for both outputs."""
    template = db.session.get(recording_templates.ClinicRecordingTemplate, doc.template_id)
    recording = db.session.get(Recording, row.recording_id)
    moment = recording.created_at if recording is not None else None
    author = db.session.get(User, row.author_user_id)
    content = render_document_docx(
        doc.body_markdown, recording_type=row.recording_type, recording_time=moment,
        author_name=(author.name or author.username) if author is not None else None,
        letterhead=_letterhead(template), draft=document_released(row, doc) is False)
    return content, _document_name(row, moment)


def saved_mht(row, doc):
    """OneNote Webarchiv of the saved document markdown (escaped HTML, no letterhead)."""
    recording = db.session.get(Recording, row.recording_id)
    moment = recording.created_at if recording is not None else None
    author = db.session.get(User, row.author_user_id)
    label = RECORDING_TYPE_LABELS.get(row.recording_type, 'Dokument')
    date = moment.strftime('%d.%m.%Y') if moment is not None else ''
    author_name = (author.name or author.username) if author is not None else ''
    draft = document_released(row, doc) is False and row.recording_type not in PRIVATE_TYPES
    title = DRAFT_MARK if draft else label
    meta = [line for line in (date, author_name) if line]
    if draft:
        meta = [DRAFT_MARK, *meta]
    blocks = document_markdown.parse(doc.body_markdown)
    content = render_mht_from_blocks(title=title, meta_lines=meta, blocks=blocks)
    return content, _document_name(row, moment)


@blueprint.route(BASE + '/<uuid:doc_id>/docx', methods=['GET'])
def download_docx(dictation_id, doc_id):
    row = _visible(dictation_id)
    doc = dictation_documents.get_for_dictation(row.id, str(doc_id))
    if doc is None:
        abort(404)
    try:
        content, name = saved_word(row, doc)
    except (TemplateMarkError, document_markdown.MarkdownError):
        return _error(422, 'letterhead_invalid', message=LETTERHEAD_ERROR)
    response = send_file(BytesIO(content), mimetype=DOCX_MIMETYPE, as_attachment=True,
                         download_name=f'{name}.docx', max_age=0)
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    audit.record('recording.downloaded', recording_id=row.recording_id, actor_kind='session',
                 actor_user_id=current_user.id, details={'part': 'document', 'format': 'docx'})
    return response


@blueprint.route(BASE + '/<uuid:doc_id>/mht', methods=['GET'])
def download_mht(dictation_id, doc_id):
    row = _visible(dictation_id)
    doc = dictation_documents.get_for_dictation(row.id, str(doc_id))
    if doc is None:
        abort(404)
    try:
        content, name = saved_mht(row, doc)
    except document_markdown.MarkdownError:
        return _error(422, 'document_invalid', message='Das Dokument kann nicht als OneNote-Datei erzeugt werden.')
    response = send_file(BytesIO(content), mimetype=MHT_MIMETYPE, as_attachment=True,
                         download_name=f'{name}.mht', max_age=0)
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Content-Type'] = MHT_MIMETYPE
    audit.record('recording.downloaded', recording_id=row.recording_id, actor_kind='session',
                 actor_user_id=current_user.id, details={'part': 'document', 'format': 'mht'})
    return response
