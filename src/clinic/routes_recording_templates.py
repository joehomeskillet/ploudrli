"""Recording-type templates for active site administrators (PLAN-templates section 3.2).

Every save appends a new version; nothing is changed in place. «Back to
version n» is reading version n and saving it as a new version. A letterhead
must be an active system DOCX template (``ClinicTemplate``); letterheads are
still uploaded in the existing template administration only. The audit
records the existing admin settings event with the version numbers, never
the template text.
"""

from flask import Blueprint, jsonify, request, session
from flask_login import current_user
from flask_wtf.csrf import validate_csrf
from wtforms.validators import ValidationError

from src.clinic import document_markdown, recording_templates
from src.clinic.admin_dictation_access import _is_active_site_admin
from src.clinic.document_docx import RECORDING_TYPE_LABELS
from src.clinic.presets import ClinicTemplate
from src.database import db
from src.models import User
from src.services import audit
from src.services.document import DOCX_MIMETYPE

blueprint = Blueprint('clinic_recording_templates', __name__)

BASE = '/api/clinic/v1/admin/recording-templates'


def _error(status, code, **extra):
    return jsonify(error=code, **extra), status


def _refusal():
    """None for an active site admin, else the refusal."""
    if not current_user.is_authenticated or session.get('_user_id') != current_user.get_id():
        return _error(401, 'unauthorized')
    if not _is_active_site_admin(db.session, current_user):
        return _error(403, 'forbidden')
    return None


def _letterheads():
    return (ClinicTemplate.query
            .filter(ClinicTemplate.scope == 'system', ClinicTemplate.is_active.is_(True),
                    ClinicTemplate.mime_type == DOCX_MIMETYPE)
            .order_by(ClinicTemplate.name, ClinicTemplate.version)
            .all())


def _person(user_id):
    user = db.session.get(User, user_id) if user_id is not None else None
    return None if user is None else (user.name or user.username)


def _version(row):
    letterhead = (db.session.get(ClinicTemplate, row.letterhead_template_id)
                  if row.letterhead_template_id else None)
    return {
        'recording_type': row.recording_type,
        'label': RECORDING_TYPE_LABELS.get(row.recording_type, row.recording_type),
        'version': row.version,
        'markdown': row.body_markdown,
        'letterhead_template_id': row.letterhead_template_id,
        'letterhead_name': letterhead.name if letterhead is not None else None,
        'updated_at': row.created_at.isoformat() if row.created_at else None,
        'updated_by': _person(row.created_by_user_id),
    }


@blueprint.route(BASE, methods=['GET'])
def list_templates():
    refused = _refusal()
    if refused:
        return refused
    items = []
    for kind in recording_templates.RECORDING_TYPES:
        row = recording_templates.current(kind)
        items.append(_version(row) if row is not None else {
            'recording_type': kind, 'label': RECORDING_TYPE_LABELS.get(kind, kind), 'version': 0,
            'markdown': '', 'letterhead_template_id': None, 'letterhead_name': None,
            'updated_at': None, 'updated_by': None,
        })
    letterheads = [{'id': row.id, 'name': row.name, 'version': row.version} for row in _letterheads()]
    return jsonify(items=items, letterheads=letterheads)


@blueprint.route(BASE + '/<recording_type>/versions', methods=['GET'])
def list_versions(recording_type):
    refused = _refusal()
    if refused:
        return refused
    if recording_type not in recording_templates.RECORDING_TYPES:
        return _error(400, 'unknown_recording_type')
    rows = recording_templates.versions(recording_type)
    return jsonify(items=[{
        'version': row.version,
        'created_at': row.created_at.isoformat() if row.created_at else None,
        'created_by': _person(row.created_by_user_id),
    } for row in rows])


@blueprint.route(BASE + '/<recording_type>/versions/<int:version>', methods=['GET'])
def get_version(recording_type, version):
    refused = _refusal()
    if refused:
        return refused
    if recording_type not in recording_templates.RECORDING_TYPES:
        return _error(400, 'unknown_recording_type')
    row = recording_templates.get_version(recording_type, version)
    if row is None:
        return _error(404, 'not_found')
    return jsonify(_version(row))


@blueprint.route(BASE + '/<recording_type>', methods=['PUT'])
def save_template(recording_type):
    refused = _refusal()
    if refused:
        return refused
    try:
        validate_csrf(request.headers.get('X-CSRF-Token') or request.headers.get('X-CSRFToken'))
    except ValidationError:
        return _error(403, 'forbidden')
    if recording_type not in recording_templates.RECORDING_TYPES:
        return _error(400, 'unknown_recording_type')
    body = request.get_json(silent=True)
    if (not isinstance(body, dict) or set(body) != {'expected_version', 'markdown', 'letterhead_template_id'}
            or type(body['expected_version']) is not int or not isinstance(body['markdown'], str)):
        return _error(400, 'invalid_request')
    try:
        document_markdown.validate(body['markdown'], limit=document_markdown.TEMPLATE)
    except document_markdown.MarkdownError as exc:
        if exc.code == 'markdown_too_large':
            return _error(413, exc.code)
        return _error(422, exc.code, line=exc.line)
    letterhead_id = body['letterhead_template_id']
    if letterhead_id is not None:
        letterhead = db.session.get(ClinicTemplate, letterhead_id) if isinstance(letterhead_id, str) else None
        if (letterhead is None or letterhead.scope != 'system' or not letterhead.is_active
                or letterhead.mime_type != DOCX_MIMETYPE):
            return _error(422, 'unknown_letterhead')
    try:
        row = recording_templates.save(recording_type, body['expected_version'], body['markdown'],
                                       letterhead_id, current_user.id)
    except recording_templates.RecordingTemplateError as exc:
        db.session.rollback()
        if exc.code == 'stale_version':
            return _error(409, exc.code)
        return _error(422, exc.code)
    audit.record_in_tx('admin.setting.changed', actor_kind='session', actor_user_id=current_user.id,
                       details={'key': f'recording_template.{recording_type}',
                                'old': body['expected_version'], 'new': row.version})
    db.session.commit()
    return jsonify(_version(row))
