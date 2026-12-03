"""Local text model fills the recording-type template from the transcript (PLAN-templates section 4).

The job runs on the existing summary workers (``ProcessingJob``/``JobQueue``,
job type ``DOCUMENT_JOB``). The word-aligned transcript stays unchanged and
remains the source; the result is a new ``AI`` version in
``clinic_dictation_document``. A result is only written when the model
finished (``finish_reason == 'stop'``), the restricted Markdown rule accepts it
and its headings equal the template's headings. Under the dictation lock the
transcript head and the current document version are checked again: a human
version written meanwhile is never overtaken.
"""

import json
import os

import httpx

from src.clinic import dictation_documents, document_markdown, policy, pool_policy, revisions
from src.clinic.dictation_summary import _active_clinic_user, local_model_ready, may_use_dictation, usable
from src.clinic.models import ClinicDictation
from src.clinic.recording_templates import ClinicRecordingTemplate
from src.clinic.recording_templates import current as current_template
from src.clinic.recording_type import PRIVATE_TYPES, is_private_source
from src.database import db
from src.models import ProcessingJob, Recording, SystemSetting, User
from src.services import job_control, llm
from src.services.job_queue import DOCUMENT_JOB, job_queue

SYSTEM_PROMPT = (
    'Fülle die Vorlage ausschliesslich mit Inhalten aus dem Transkript. Erfinde nichts. '
    'Übernimm alle Überschriften der Vorlage unverändert und in derselben Reihenfolge. '
    'Füge keine Überschriften hinzu. Steht im Transkript nichts zu einem Abschnitt, '
    'schreibe darunter «Keine Angaben.» Antworte nur mit Markdown: Überschriften, Absätze, '
    'Aufzählungen, fett, kursiv. Kein HTML, keine Links, keine Tabellen.'
)
NOTE_PRIVACY_LINE = 'Übernimm keine Namen von Patientinnen oder Patienten und keine Patientendaten.'
NOTE_TYPE = 'notiz'


class DocumentUnavailable(RuntimeError):
    """The input changed or is not allowed; a retry would not help."""

    permanent = True


class DocumentRejected(RuntimeError):
    """The model result broke the output rules; nothing was written."""

    permanent = True


class DocumentRequestError(ValueError):
    """Refused ``enqueue_document`` call; ``code`` maps to the route answer."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


_UNSET = object()


def may_use(user, action, dictation):
    """Pool policy plus the owner-only rule of private recording types."""
    if not may_use_dictation(user, action, dictation):
        return False
    return dictation.recording_type not in PRIVATE_TYPES or dictation.author_user_id == user.id


def may_export_opencloud_document(user, dictation, *, document=_UNSET):
    """Voluntary OpenCloud export of the current saved document across all 4 recording types."""
    if dictation is None or dictation.private_purge_at is not None:
        return False
    if not _active_clinic_user(user):
        return False
    current_doc = dictation_documents.current(dictation.id) if document is _UNSET else document
    if current_doc is None:
        return False
    recording = db.session.get(Recording, dictation.recording_id, populate_existing=True)
    if recording is not None and is_private_source(recording) and dictation.is_report:
        return False
    if not may_use(user, 'view', dictation):
        return False
    if dictation.is_report:
        return may_use(user, 'export', dictation)
    if dictation.recording_type not in PRIVATE_TYPES or dictation.author_user_id != user.id:
        return False
    return pool_policy.decide_opencloud_document_export(policy.build_subject(user.id), dictation).allowed


def build_messages(template_markdown, transcript, recording_type):
    """Fixed German prompt; the notes type adds the no-patient-data sentence."""
    system = SYSTEM_PROMPT
    if recording_type == NOTE_TYPE:
        system = f'{system} {NOTE_PRIVACY_LINE}'
    user = f'Vorlage:\n{template_markdown}\n\nTranskript:\n{transcript}'
    return [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]


def check_result(body, template_markdown):
    """Raise ``DocumentRejected`` unless ``body`` is allowed Markdown with the template headings."""
    try:
        document_markdown.validate(body, limit=document_markdown.DOCUMENT)
        same = document_markdown.headings(body) == document_markdown.headings(template_markdown)
    except document_markdown.MarkdownError:
        raise DocumentRejected('Document result rejected') from None
    if not same:
        raise DocumentRejected('Document result rejected')


def _usable_head(dictation):
    head = revisions.current_revision(dictation)
    if head is None or not usable(head.body) or len(head.body.strip()) < 10:
        return None
    return head


def enqueue_document(dictation, user, parent_document_id):
    """Queue one document job for the route; authorization belongs to the caller.

    Raises ``DocumentRequestError`` with ``no_text``, ``no_template``,
    ``stale_parent`` or ``busy`` (another active document job with other input).
    Returns the job id.
    """
    head = _usable_head(dictation)
    if head is None:
        raise DocumentRequestError('no_text')
    template = current_template(dictation.recording_type)
    if template is None:
        raise DocumentRequestError('no_template')
    latest = dictation_documents.current(dictation.id)
    if (latest.id if latest is not None else None) != parent_document_id:
        raise DocumentRequestError('stale_parent')
    params = {'dictation_id': dictation.id, 'revision_id': head.id,
              'template_id': template.id, 'parent_document_id': parent_document_id}
    uid, rid = user.id, dictation.recording_id
    db.session.rollback()
    job_id = job_queue.enqueue(user_id=uid, recording_id=rid, job_type=DOCUMENT_JOB, params=params)
    job = db.session.get(ProcessingJob, job_id)
    if json.loads(job.params) != params:
        raise DocumentRequestError('busy')
    return job_id


def _authorized_input(job, params, *, lock=False):
    row = db.session.get(ClinicDictation, params['dictation_id'], populate_existing=True, with_for_update=lock)
    user = db.session.get(User, job.user_id, populate_existing=True)
    if (row is None or row.recording_id != job.recording_id or not may_use(user, 'view', row)
            or not may_use(user, 'edit', row) or not local_model_ready()):
        raise DocumentUnavailable('Document unavailable')
    head = revisions.current_revision(row)
    if head is None or head.id != params['revision_id'] or not usable(head.body):
        raise DocumentUnavailable('Document text revision changed')
    template = db.session.get(ClinicRecordingTemplate, params['template_id'])
    if template is None or template.recording_type != row.recording_type:
        raise DocumentUnavailable('Document unavailable')
    latest = dictation_documents.current(row.id)
    if (latest.id if latest is not None else None) != params.get('parent_document_id'):
        raise DocumentUnavailable('document_changed')
    return row, head, template


def run_document(job, params, current_attempt):
    from src.clinic.task_models import override
    from src.services.llm_settings import get_temperature
    from src.transcription_prompts import clean_llm_response

    attempt = (job.status, job.retry_count, job.started_at, job.created_at)
    job_id, user_id = job.id, job.user_id
    row, head, template = _authorized_input(job, params)
    limit = SystemSetting.get_setting('transcript_length_limit', 30000)
    text = head.body if limit == -1 else head.body[:limit]
    template_markdown = template.body_markdown
    messages = build_messages(template_markdown, text, row.recording_type)
    temperature = get_temperature('summary')
    model_name = override('summary')
    model_ref = model_name or llm.TEXT_MODEL_NAME or 'local'
    db.session.rollback()
    job_control.current().check_cancel()
    try:
        # A local URL must stay local even when the host sets a proxy or replies with a redirect.
        with httpx.Client(trust_env=False, follow_redirects=False) as transport:
            client = llm.client.with_options(http_client=transport)
            reply = llm.call_llm_completion(
                messages, temperature=temperature,
                max_tokens=int(os.environ.get('DOCUMENT_MAX_TOKENS', '4000')),
                user_id=user_id, operation_type='summarization', model_client=client, model_name=model_name)
    except Exception:
        # Provider errors can quote the transcript; their text is never passed on.
        raise RuntimeError('Document provider failed') from None
    choice = reply.choices[0] if reply and reply.choices else None
    if choice is None or choice.finish_reason != 'stop':
        raise DocumentRejected('Document result incomplete')
    body = clean_llm_response(choice.message.content or '').strip()
    if not body:
        raise DocumentRejected('Document result incomplete')
    check_result(body, template_markdown)
    job = current_attempt(job_id, attempt, lock=True)
    if job is None:
        return
    job_control.current().check_cancel()
    row, head, template = _authorized_input(job, params, lock=True)
    try:
        dictation_documents.append(
            row.id, params.get('parent_document_id'), kind='AI', body_markdown=body + '\n',
            transcript_revision_id=head.id, template_id=template.id, author_user_id=user_id,
            model_ref=model_ref[:255])
    except dictation_documents.DictationDocumentError:
        raise DocumentUnavailable('document_changed') from None
    # The parent worker commits this write with its own terminal job status.
