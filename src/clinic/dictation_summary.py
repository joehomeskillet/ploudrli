"""Revision-bound clinic summaries on Speakr's existing summary queue."""

import json
import os

import httpx

from flask import abort, jsonify, request
from flask_login import current_user
from flask_wtf.csrf import validate_csrf
from sqlalchemy.exc import IntegrityError, MultipleResultsFound
from wtforms.validators import ValidationError

from src.clinic import policy, pool_policy, presets, recording_templates, revisions, workflow
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.llm_limits import local_text_client_ready
from src.clinic.models import ClinicDictation, ClinicDictationSummary, ClinicOriginal
from src.clinic.prompts import SUMMARY_TEMPLATES, summary_agent_prompt
from src.database import db
from src.models import ProcessingJob, Recording, SystemSetting, User
from src.services import audit, job_control, llm
from src.services.job_queue import DICTATION_SUMMARY_JOB, job_queue
from src.utils.error_formatting import is_transcription_error


class SummaryUnavailable(RuntimeError):
    permanent = True


def local_model_ready():
    return local_text_client_ready(llm.client)


def _active_clinic_user(user) -> bool:
    if user is None or not getattr(user, 'is_authenticated', True) or not user.is_active:
        return False
    user_id = getattr(user, 'id', None)
    if user_id is None:
        return False
    account = db.session.get(ClinicAccountPolicy, user_id, populate_existing=True)
    return account is None or account.status == 'active'


def may_use_dictation(user, action, dictation):
    if not _active_clinic_user(user):
        return False
    return pool_policy.decide(policy.build_subject(user.id), action, dictation).allowed


def usable(text):
    return bool(text and text.strip() and not is_transcription_error(text.lstrip()) and not
                text.lstrip().startswith(('[Summary skipped', '[Summary not generated', '[Summary generation failed')))


def auto_enabled(user):
    disabled = SystemSetting.get_setting('disable_auto_summarization', False)
    return str(disabled).lower() != 'true' and user is not None and user.auto_summarization is not False


def auto_author(dictation):
    user = db.session.get(User, dictation.author_user_id)
    if (auto_enabled(user) and local_model_ready() and may_use_dictation(user, 'view', dictation)
            and may_use_dictation(user, 'edit', dictation)):
        return user
    return None


def global_template(kind: str) -> str:
    template = recording_templates.current(kind)
    if template is not None and template.summary_markdown is not None:
        return template.summary_markdown
    return SUMMARY_TEMPLATES[kind]


def personal_template_key(kind: str) -> str:
    return f'summary_template.{kind}'


def personal_template_row(user_id: int, kind: str) -> presets.ClinicPreset | None:
    return presets.ClinicPreset.query.filter_by(
        scope='user', scope_id=str(user_id), key=personal_template_key(kind),
    ).one_or_none()


def _routed_to_typists(dictation: ClinicDictation) -> bool:
    flow = db.session.get(workflow.ClinicWorkflowDictation, dictation.id, populate_existing=True)
    if flow is None:
        return False
    target = workflow.read_routing_target(flow)
    if target is not None:
        return target.mode != 'self_correction'
    # Offline imports and older sent reports may not have a routing snapshot.
    return dictation.is_report and flow.pool_id is not None and flow.status != workflow.DRAFT


def _add_job(dictation, head, user_id, **options):
    db.session.add(ProcessingJob(user_id=user_id, recording_id=dictation.recording_id,
                                 job_type=DICTATION_SUMMARY_JOB, params=json.dumps({
                                     'dictation_id': dictation.id, 'revision_id': head.id, **options,
                                 })))


def queue_routed_replacement(dictation: ClinicDictation) -> None:
    """Queue in the send transaction, while the caller holds the dictation lock."""
    saved = db.session.get(ClinicDictationSummary, dictation.id)
    if saved is None or not saved.used_personal_template:
        return
    head = revisions.current_revision(dictation)
    if head is None or not usable(head.body):
        return
    active = ProcessingJob.query.filter_by(recording_id=dictation.recording_id, job_type=DICTATION_SUMMARY_JOB
                                           ).filter(ProcessingJob.status.in_(('queued', 'processing')))
    if active.first() is not None:
        return  # The worker rechecks routing before publishing.
    try:
        with db.session.begin_nested():
            _add_job(dictation, head, dictation.author_user_id)
    except IntegrityError:
        # A manual request may have won the active-job uniqueness race.
        if active.first() is None:
            raise


def queue_first_asr_summary(dictation, source_recording_id, job, attempt):
    """Publish the existing summary job with the first ASR revision, under the dictation lock."""
    if (job is None or job.recording_id != source_recording_id
            or job.job_type != 'transcribe' or job.status != 'processing'
            or job.cancel_requested_at is not None or attempt != (job.retry_count, job.started_at)):
        return
    user = auto_author(dictation)
    if user is None:
        return
    head = revisions.current_revision(dictation)
    if (head is None or head.kind != revisions.KIND_ASR or not usable(head.body)
            or len(head.body.strip()) < 10):
        return
    _add_job(dictation, head, user.id, automatic=True)


def source_recording(dictation, head):
    """Look up the trusted source receipt with the same owner and anchor checks as ASR."""
    from src.clinic.legacy_backfill import ORIGIN_REF_PREFIXES
    from src.clinic.web_ingest import dictation_for_recording

    originals = ClinicOriginal.query.filter_by(dictation_id=dictation.id)
    if head:
        originals = originals.filter_by(id=head.original_version_id)
    sources = originals.limit(2).all()
    if len(sources) != 1:
        return None
    ref = sources[0].origin_ref
    if not ref or not ref.startswith(ORIGIN_REF_PREFIXES):
        return None
    parts = ref.split(':', 3)
    if len(parts) != 4 or not parts[2].isascii() or not parts[2].isdigit() or len(parts[2]) > 19:
        return None
    rid = int(parts[2])
    if not 0 < rid < 2**63 or rid == dictation.recording_id:
        return None
    row = db.session.get(Recording, rid)
    anchor = db.session.get(Recording, dictation.recording_id)
    if not row or not anchor or row.user_id != anchor.user_id:
        return None
    try:
        return row if dictation_for_recording(rid) == dictation else None
    except MultipleResultsFound:
        # Ambiguous historical receipts cannot establish which dictation owns the summary.
        return None


def summary_state(dictation, head, may_generate):
    saved = db.session.get(ClinicDictationSummary, dictation.id)
    text = None
    status = 'empty'
    if saved:
        if not (saved.used_personal_template and _routed_to_typists(dictation)):
            text = saved.body
            status = 'ready' if head and head.id == saved.revision_id else 'stale'
    else:
        anchor = db.session.get(Recording, dictation.recording_id)
        legacy = anchor and anchor.summary
        if not usable(legacy):
            source = source_recording(dictation, head)
            if source and source.summary:
                legacy = source.summary
        if usable(legacy):
            # Historical summaries have no binding to a particular clinic revision.
            status, text = 'stale', legacy
        elif legacy:
            status = 'failed'
    latest = ProcessingJob.query.filter_by(recording_id=dictation.recording_id, job_type=DICTATION_SUMMARY_JOB
                                          ).order_by(ProcessingJob.id.desc()).first()
    if latest and latest.status in ('queued', 'processing', 'failed'):
        status = latest.status
    elif status == 'empty' and head is None and auto_author(dictation) is not None:
        from src.clinic.recognition_state import asr_outcomes
        if asr_outcomes([dictation], initial_only=True)[dictation.id] in ('queued', 'processing'):
            status = 'waiting_for_transcription'
    return dict(status=status, text=text, may_generate=may_generate)


def register_route(bp):
    @bp.route('/api/clinic/v1/dictations/<uuid:dictation_id>/summary', methods=['GET', 'POST'])
    def summary(dictation_id):
        row = db.session.get(ClinicDictation, str(dictation_id))
        if row is None or not may_use_dictation(current_user, 'view', row):
            abort(404)
        if request.method == 'POST':
            try:
                validate_csrf(request.headers.get('X-CSRFToken') or request.headers.get('X-CSRF-Token'))
            except ValidationError:
                abort(403)
        edit = may_use_dictation(current_user, 'edit', row)
        head = revisions.current_revision(row)
        valid = head is not None and usable(head.body) and len(head.body.strip()) >= 10
        ready = local_model_ready()
        if request.method != 'POST':
            audit.record('recording.content.read', recording_id=row.recording_id, actor_kind='session',
                         actor_user_id=current_user.id, details={'part': 'summary'})
            return jsonify(summary_state(row, head, bool(edit and valid and ready)))
        if not edit:
            abort(403)
        if not ready:
            abort(503)
        if not valid:
            abort(409)
        rid, uid, did, rev = row.recording_id, current_user.id, row.id, head.id
        db.session.rollback()
        job_id = job_queue.enqueue(user_id=uid, recording_id=rid, job_type=DICTATION_SUMMARY_JOB,
                                   params={'dictation_id': did, 'revision_id': rev})
        job = db.session.get(ProcessingJob, job_id)
        if json.loads(job.params).get('revision_id') != rev:
            abort(409)
        audit.record('recording.reprocessed', recording_id=rid, actor_kind='session',
                     actor_user_id=uid, details={'kind': 'summary'})
        return jsonify(summary_state(row, head, True)), 202


def _authorized_input(job, params, *, lock=False):
    row = db.session.get(ClinicDictation, params['dictation_id'], populate_existing=True, with_for_update=lock)
    user = db.session.get(User, job.user_id, populate_existing=True)
    if (row is None or row.recording_id != job.recording_id or not may_use_dictation(user, 'view', row)
            or not may_use_dictation(user, 'edit', row) or not local_model_ready()
            or (params.get('automatic') and not auto_enabled(user))):
        raise SummaryUnavailable('Summary unavailable')
    head = revisions.current_revision(row)
    if head is None or not usable(head.body):
        raise SummaryUnavailable('Summary text revision changed')
    return row, head, user


def run_summary(job, params, current_attempt):
    attempt = (job.status, job.retry_count, job.started_at, job.created_at)
    job_id = job.id
    row, head, user = _authorized_input(job, params)
    for _ in range(2):
        routed = _routed_to_typists(row)
        saved = db.session.get(ClinicDictationSummary, row.id) if routed else None
        replacing = saved is not None and saved.used_personal_template
        if head.id != params['revision_id'] and not replacing:
            raise SummaryUnavailable('Summary text revision changed')
        kind = row.recording_type
        personal = personal_template_row(row.author_user_id, kind) if kind in SUMMARY_TEMPLATES and not routed else None
        revision_id = head.id
        body = _generate(row, head, user, personal)
        job = current_attempt(job_id, attempt, lock=True)
        if job is None:
            return
        job_control.current().check_cancel()
        row, head, user = _authorized_input(job, params, lock=True)
        if not routed and _routed_to_typists(row) and (personal is not None or
                (saved := db.session.get(ClinicDictationSummary, row.id)) is not None and saved.used_personal_template):
            # A send committed during inference. Retry with the global template
            # without holding the dictation or job lock across the model call.
            db.session.rollback()
            continue
        if head.id != revision_id:
            raise SummaryUnavailable('Summary text revision changed')
        db.session.merge(ClinicDictationSummary(dictation_id=row.id, revision_id=head.id, body=body,
                                                used_personal_template=personal is not None))
        # The parent worker commits this write with its own terminal job status.
        return
    raise SummaryUnavailable('Summary routing changed')


def _generate(row, head, user, personal):
    from src.clinic.task_models import override
    from src.tasks import processing
    from src.services.llm_settings import get_temperature
    from src.transcription_prompts import build_transcript_prompt_parts, clean_llm_response

    user_id = user.id
    kind = row.recording_type
    if kind in SUMMARY_TEMPLATES:
        instructions = json.loads(personal.value_json) if personal is not None else global_template(kind)
    else:
        rec = db.session.get(Recording, row.recording_id)
        instructions, _ = processing.resolve_summary_instructions(rec, user)
    limit = SystemSetting.get_setting('transcript_length_limit', 30000)
    text = head.body if limit == -1 else head.body[:limit]
    optimized, breaks = processing.prefix_cache_flags()
    agent = summary_agent_prompt()
    suffix = f'Vorlage der Aufnahmeart:\n{instructions}'
    if user.output_language:
        suffix += f'\n\nSprache für die Zusammenfassung: {user.output_language}.'
    # Follow build_summary_prompt's shared-prefix contract with the title prompt.
    if optimized:
        suffix = f'{agent}\n\n{suffix}'
    system, content = build_transcript_prompt_parts(text, suffix, optimized, agent, breaks)
    messages = [{'role': 'system', 'content': system},
                {'role': 'user', 'content': content}]
    temperature = get_temperature('summary')
    model_name = override('summary')
    db.session.rollback()
    job_control.current().check_cancel()
    try:
        # A local URL must stay local even when the host sets a proxy or replies with a redirect.
        with httpx.Client(trust_env=False, follow_redirects=False) as transport:
            client = llm.client.with_options(http_client=transport)
            reply = llm.call_llm_completion(
                messages, temperature=temperature, max_tokens=int(os.environ.get('SUMMARY_MAX_TOKENS', '3000')),
                user_id=user_id, operation_type='summarization', model_client=client, model_name=model_name)
    except Exception:
        # Provider errors can quote the corrected transcript, which isn't in Recording.transcription.
        raise RuntimeError('Summary provider failed') from None
    choice = reply.choices[0] if reply and reply.choices else None
    body = clean_llm_response(choice.message.content or '') if choice else ''
    if not usable(body) or choice.finish_reason != 'stop':
        raise RuntimeError('Summary provider returned an incomplete result')
    return body
