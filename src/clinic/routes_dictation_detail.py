"""Browser endpoint for the header of one dictation's detail view (V8 P03).

One read: author, pools, current takeover, recording time with its origin,
Fall-ID and the separate status axes. The author of a private take also sees
its title. The header carries no notes, patient identifier, audio or transcript
text (W16). Reading is audit-logged like the history.
"""

from collections.abc import Callable
from datetime import datetime, timezone
from uuid import UUID, uuid4

from flask import Blueprint, Response, abort, jsonify, session
from flask_login import current_user
from werkzeug.exceptions import HTTPException

from src.clinic import policy, pool_policy, recognition_state, release, revisions, workflow
from src.clinic.acceptance_policy import AcceptanceLedger, PolicyError, SCOPE_DICTATION
from src.clinic.asr_silence import NO_SPEECH
from src.clinic.config import client_profile
from src.clinic.original_audio_output import export_allowed
from src.clinic.models import ClinicContextRevision, ClinicDictation, ClinicOriginal
from src.clinic.pools import ClinicAuthorPool, ClinicPoolRoute, ClinicStaffPool
from src.clinic.routes_workflow import PERM_METADATA, PERM_SKIP_ASR, recipient_audience
from src.clinic.web_ingest import recognition_disabled, source_recording_link
from src.clinic.worklist_entries import stamp
from src.database import db
from src.models import Recording, User
from src.services import audit

PATH = '/api/clinic/v1/dictations/<uuid:dictation_id>/detail'
_PROBLEMS = {
    401: ('UNAUTHORIZED', 'Anmeldung erforderlich'),
    403: ('FORBIDDEN', 'Zugriff verweigert'),
    404: ('NOT_FOUND', 'Diktat nicht gefunden'),
    409: ('CONFLICT', 'Der aktuelle Textstand kann nicht zusammengefasst werden'),
    503: ('SUMMARY_UNAVAILABLE', 'Lokales Sprachmodell nicht verfügbar'),
}


def _problem(status: int) -> Response:
    code, title = _PROBLEMS[status]
    response = jsonify(type='about:blank', title=title, status=status, code=code,
                       correlation_id=str(uuid4()))
    response.status_code = status
    response.mimetype = 'application/problem+json'
    response.headers['Cache-Control'] = 'no-store'
    return response


# Workflow action -> (policy permission, workflow trigger); same table as workflow_actions
# and workflow_finalize, so the header offers exactly what the command endpoints accept.
_ACTIONS = {
    'submit': ('clinic.submit_for_acceptance', 'complete'),
    'accept': ('clinic.accept', 'accept'),
    'reject': ('clinic.accept', 'reject'),
    'reopen': ('clinic.reopen', 'reopen'),
    'release': ('clinic.release', 'complete'),
    'archive': ('clinic.archive', 'report_archive'),
}

# "complete" branches on acceptance: submit is the branch into acceptance, release the one to done.
_REQUIRED_TARGET = {'submit': workflow.TO_ACCEPT, 'release': workflow.DONE}


def _release_missing(head, audio_id: str | None, context_id: str | None, trusted_context) -> list[str]:
    """Codes of the versions finalize would refuse to bind (clinic-spec 6); empty means complete."""
    missing = []
    if audio_id is None:
        missing.append('audio')
    if head is None or head.kind != revisions.KIND_HUMAN:
        missing.append('reviewed_text')
    context = None if context_id is None else db.session.get(ClinicContextRevision, context_id)
    if context is None or (trusted_context is not None and trusted_context(context) is not True):
        missing.append('case_context')
    return missing


def _capabilities(user: User, dictation: ClinicDictation, flow, snap: dict,
                  authorize: Callable[[User, str, ClinicDictation], bool], acceptance_policy=None,
                  *, include_delete_request: bool = False, trusted_context=None) -> dict:
    """Allowed workflow actions, their target status and the revision binding for the caller."""
    if flow is None:
        return dict(allowed_actions=[], transitions={}, binding={})
    allowed, transitions = [], {}
    if (dictation.is_report and flow.status == workflow.DRAFT
            and user.id == dictation.author_user_id
            and authorize(user, 'clinic.dictate', dictation) is True):
        allowed.append('send')
        transitions['send'] = workflow.PREP_ONLINE
    for name, (permission, trigger) in _ACTIONS.items():
        target = workflow._destination(flow.status, trigger, flow.acceptance_required, flow.resume_status)
        if target is None or target[0] != _REQUIRED_TARGET.get(name, target[0]):
            continue
        if authorize(user, permission, dictation) is True:
            allowed.append(name)
            transitions[name] = target[0]
    if include_delete_request and flow.status != workflow.TO_DELETE and authorize(user, 'clinic.delete', dictation) is True:
        allowed.append('request_delete')
    head = revisions.current_revision(dictation)
    binding = dict(textRevisionId=None if head is None else head.id,
                   contextRevisionId=snap['current_context_revision_id'])
    try:
        rule = (acceptance_policy(dictation) if acceptance_policy else
                AcceptanceLedger().current(SCOPE_DICTATION, dictation.id))
        binding['acceptanceRuleId'] = rule.rule_id
    except PolicyError:
        binding['acceptanceRuleId'] = None
    audio_id = release.current_audio_id(dictation.id)
    binding['audioRevisionId'] = audio_id
    if 'release' in allowed and head is not None and audio_id is not None:
        binding['release'] = dict(
            original_version_id=audio_id,
            transcript_revision_id=head.id, context_revision_id=snap['current_context_revision_id'],
            document_type='report', mode='PLATFORM_REVIEWED_KIS_DRAFT', text_sha256=head.normalised_text_hash)
    extra = {}
    if 'release' in allowed:
        extra['release_missing'] = _release_missing(head, audio_id, snap['current_context_revision_id'],
                                                    trusted_context)
        # Same rights as POST .../context (routes_context).
        extra['can_capture_context'] = (authorize(user, 'history', dictation) is True
                                        and authorize(user, PERM_METADATA, dictation) is True)
    return dict(allowed_actions=allowed, transitions=transitions, binding=binding, **extra)


def _person(user_id: int | None) -> dict | None:
    """Stable id plus display name; the username stands in for an unset name."""
    if user_id is None:
        return None
    user = db.session.get(User, user_id)
    if user is None:
        return dict(user_id=user_id, display_name=None)
    return dict(user_id=user_id, display_name=user.name or user.username)


def _staff_pools(author_pool_id: str | None) -> list[dict]:
    rows = (
        db.session.query(ClinicStaffPool)
        .join(ClinicPoolRoute, ClinicPoolRoute.staff_pool_id == ClinicStaffPool.id)
        .filter(ClinicPoolRoute.author_pool_id == author_pool_id)
    )
    return sorted((dict(id=row.id, name=row.name) for row in rows), key=lambda p: (p['name'] or '', p['id']))


def create_blueprint(
    *, authorize: Callable[[User, str, ClinicDictation], bool],
    dictation_snapshot: Callable[[ClinicDictation], dict],
    acceptance_policy=None,
    include_delete_request: bool = False,
    trusted_context: Callable[[ClinicContextRevision], bool] | None = None,
) -> Blueprint:
    """Mount with the trusted session channel and the current object policy.

    The `history` action (view scope) gates the read; the same `authorize` callback
    decides each workflow action offered in `allowed_actions`, so a reader sees the
    header exactly when the history is readable. A dictation the caller may not
    see answers 404 like an unknown one.
    """
    from src.clinic.routes_dictation_properties import content_unlocked

    bp = Blueprint('clinic_dictation_detail', __name__)

    @bp.before_request
    def authenticate() -> None:
        if not (current_user.is_authenticated and current_user.is_active
                and session.get('_user_id') == current_user.get_id()):
            abort(401)

    @bp.errorhandler(HTTPException)
    def http_problem(error: HTTPException) -> Response | HTTPException:
        return _problem(error.code) if error.code in _PROBLEMS else error

    @bp.after_request
    def no_store(response: Response) -> Response:
        response.headers['Cache-Control'] = 'no-store'
        return response

    @bp.get(PATH)
    @bp.get(f'{PATH}/metadata', defaults={'metadata': True})
    def get_detail(dictation_id: UUID, metadata: bool = False) -> Response:
        dictation = db.session.get(ClinicDictation, str(dictation_id))
        if dictation is None or not authorize(current_user, 'history', dictation):
            abort(404)
        own_private = not dictation.is_report and current_user.id == dictation.author_user_id
        snap = dictation_snapshot(dictation)
        flow = db.session.get(workflow.ClinicWorkflowDictation, dictation.id)
        if not content_unlocked(current_user.id, dictation.id):
            if metadata or not authorize(current_user, 'listen', dictation):
                abort(404)
            private_identity = (dict(recording_type=dictation.recording_type, author=dict(user_id=current_user.id))
                                if own_private else {})
            return jsonify(dictation_id=dictation.id, etag=snap['etag'], protection_required=True, **private_identity)
        wait = None
        if (flow is not None and flow.status in (workflow.PREP_ONLINE, workflow.PREP_OFFLINE)
                and authorize(current_user, PERM_SKIP_ASR, dictation) is True):
            running = recognition_state.running_wait(db.session(), dictation, datetime.now(timezone.utc))
            if running is not None:
                _, wait = running
        recording = db.session.get(Recording, dictation.recording_id)
        may_rename = flow is not None and recording is not None and authorize(current_user, 'rename', dictation) is True
        may_prioritize = flow is not None and recording is not None and authorize(current_user, 'priority', dictation) is True
        # View hint only. The original-byte route still decides the right and the profile.
        can_download_original = (
            authorize(current_user, 'audio_export', dictation) is True
            or pool_policy.decide(policy.build_subject(current_user.id), 'audio_export', dictation).allowed
        ) and export_allowed(client_profile())
        can_edit_metadata = may_rename or may_prioritize
        if metadata and not can_edit_metadata:
            abort(404)
        audit.record('recording.content.read', recording_id=dictation.recording_id,
                     actor_kind='session', actor_user_id=current_user.id, details={'part': 'detail'})
        if metadata:
            fields = {}
            if may_rename:
                fields.update(title=recording.title or '', notes=recording.notes or '')
            if may_prioritize:
                fields.update(priority=flow.priority,
                              deadline_date=flow.deadline_date.isoformat() if flow.deadline_date else None,
                              deadline_time=flow.deadline_time.isoformat() if flow.deadline_time else None)
            return jsonify(dictation_id=dictation.id, etag=snap['etag'], fields=fields)
        recorded = None if recording is None else recording.meeting_date
        fallback = recorded is None
        at = stamp(recorded if recorded is not None else (recording.created_at if recording else dictation.created_at))
        pool = None if dictation.pool_id is None else db.session.get(ClinicAuthorPool, dictation.pool_id)
        private_fields = {}
        if own_private:
            title = recording.title if recording else None
            if not title:
                # An upload without ASR may still have its title on the source only.
                source = (db.session.query(Recording.title).join(ClinicOriginal, source_recording_link(Recording.id))
                          .filter(ClinicOriginal.dictation_id == dictation.id, Recording.user_id == current_user.id)
                          .order_by(ClinicOriginal.created_at.desc(), ClinicOriginal.id.desc()).first())
                title = source.title if source else None
            private_fields['private_title'] = title
        draft_fields = {}
        audience_fields = (dict(audience=recipient_audience(dictation, flow))
                           if current_user.id == dictation.author_user_id else {})
        if (recording is not None and flow is not None and flow.status == workflow.DRAFT
                and current_user.id == dictation.author_user_id and authorize(current_user, 'review', dictation)):
            draft_fields = dict(
                use_speech_recognition=not recognition_disabled(dictation.recording_id),
                draft_metadata=dict(
                    title=recording.title, notes=recording.notes or '', priority=flow.priority,
                    deadline_date=flow.deadline_date.isoformat() if flow.deadline_date else '',
                ),
                draft_edit_actions=[action for action in ('rename', 'priority')
                                    if authorize(current_user, action, dictation) is True],
            )
        deletion_extra = {}
        if include_delete_request:
            from src.clinic.archive_policy import ClinicDeletionRequest

            deletion_req = (
                ClinicDeletionRequest.query.filter_by(dictation_id=dictation.id)
                .order_by(ClinicDeletionRequest.created_at.desc())
                .first()
            )
            deletion_extra = dict(
                deletion_requested=deletion_req is not None,
                deletion_requested_at=None if deletion_req is None else stamp(deletion_req.created_at),
            )
        asr_no_speech = False
        if recording and snap['asr_state'] == 'FAILED' and not snap['current_transcript_revision_id']:
            linked = db.session.query(ClinicOriginal.id).filter(
                ClinicOriginal.dictation_id == dictation.id, source_recording_link(Recording.id)).exists()
            last_failure = (db.session.query(Recording.error_message)
                            .filter(Recording.user_id == recording.user_id, Recording.status == 'FAILED',
                                    (Recording.id == recording.id) | linked)
                            .order_by(Recording.id.desc()).first())
            asr_no_speech = last_failure is not None and last_failure.error_message == NO_SPEECH
        return jsonify(
            dictation_id=dictation.id,
            recording_type=dictation.recording_type,
            etag=snap['etag'],
            can_edit_metadata=can_edit_metadata,
            can_download_original=can_download_original,
            revision=dictation.version_counter,
            author=_person(dictation.author_user_id),
            author_pool=None if pool is None else dict(id=pool.id, name=pool.name),
            staff_pools=_staff_pools(dictation.pool_id),
            takeover=_person(None if flow is None else flow.assignee_user_id),
            routing_target=workflow.routing_public(flow, named=dictation.author_user_id == current_user.id),
            recording_time=dict(at=at, source='fallback' if fallback else 'recorded'),
            duration_seconds=None if flow is None else flow.audio_seconds,
            priority=None if flow is None else flow.priority,
            deadline_at=None if flow is None else stamp(flow.deadline_at),
            case_display=snap['case_display'],
            can_start_manual=wait is not None and wait.can_start_manual,
            asr_wait_message=None if wait is None else wait.message,
            asr_no_speech=asr_no_speech,
            status_axes=dict(
                processing=snap['asr_state'],
                workflow=None if flow is None else flow.status,
                acceptance=snap['review_state'],
                output='RELEASED' if snap['active_release_id'] else 'NOT_RELEASED',
            ),
            **private_fields,
            **audience_fields,
            **draft_fields,
            **deletion_extra,
            **_capabilities(current_user, dictation, flow, snap, authorize, acceptance_policy,
                            include_delete_request=include_delete_request, trusted_context=trusted_context),
        )

    @bp.get('/api/clinic/v1/dictations/<uuid:dictation_id>/review')
    def get_review(dictation_id: UUID) -> Response:
        dictation = db.session.get(ClinicDictation, str(dictation_id))
        if dictation is None or not authorize(current_user, 'history', dictation):
            abort(404)
        flow = db.session.get(workflow.ClinicWorkflowDictation, dictation.id)
        head = revisions.current_revision(dictation)
        if flow is None or flow.status in (workflow.DRAFT, workflow.TO_ARCHIVE) or head is None:
            abort(404)
        snap = dictation_snapshot(dictation)
        capabilities = _capabilities(current_user, dictation, flow, snap, authorize, acceptance_policy,
                                     include_delete_request=include_delete_request, trusted_context=trusted_context)
        binding = capabilities.pop('binding')
        audit.record('recording.content.read', recording_id=dictation.recording_id,
                     actor_kind='session', actor_user_id=current_user.id, details={'part': 'review'})
        return jsonify(
            dictation_id=dictation.id, etag=snap['etag'], revision=dictation.version_counter,
            asr_status=snap['asr_state'], status=flow.status,
            binding=dict(text_revision_id=binding['textRevisionId'],
                         audio_revision_id=binding['audioRevisionId'],
                         context_revision_id=binding['contextRevisionId'],
                         acceptance_rule_id=binding['acceptanceRuleId'], release=binding.get('release', {})),
            **capabilities,
        )

    from src.clinic.dictation_summary import register_route
    register_route(bp)
    return bp
