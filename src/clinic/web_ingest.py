"""Bridge from the web upload and the browser recorder to a clinic dictation.

Called once from the upload pipeline (``src/services/recording_ingestion.py``) in clinic
mode, after the upload was stored as a recording. It hands the stored bytes to
``IngestService.store_original`` (the only place a dictation is created), binds the
dictation to the logged-in author and the author's pool, and adds the work-list row.

* Author: the logged-in uploader (``dictated_by``).
* Pool: the author's current selection (same rule as the preference routes). Reports
  require a usable pool. Private recordings can be saved without one.
* Idempotency key: ``web:<user>:<client_upload_id>``, or the content hash when the browser
  sent no id. The same key and bytes return the existing dictation.
* Time: the recording time (form, file name, file date, embedded metadata) when the upload
  pipeline found one; otherwise the upload time. Which one was used is written into the
  receipt (``origin_ref``: ``time=recording``, ``time=file`` (file system date, marked) or ``time=upload``).
* Speech recognition: on unless the form opts out (``use_speech_recognition`` false).
  Meeting and patient conversation templates always schedule recognition.
  The opt-out is marked ``:asr=off`` in ``origin_ref``, before the time label. A missing
  or unknown value stays on, so an old upload request still queues a transcript job.
* Handover (not reached by the single hook): multi-file audio import uses
  ``routes_batch_import`` / ``batch_ingest`` (PAR-IMP-007 Audio: WAV/DSS/DS2/AMR, no documents);
  server-side recorder sessions (``/upload/session/<sid>/finalize``) and share_target create no
  dictation; a cancel after the request finished (``upload_cancel.cancel_upload``) leaves the
  bound dictation.
* Failure: the half-made upload recording is removed and a visible error is returned. The
  stored original file stays under its key, so a retry reuses it (no orphan row).

The anchor recording of the dictation is created by ``IngestService`` and is separate from
the upload recording; ``origin_ref`` carries the upload recording id as the link.
"""
from __future__ import annotations

import hashlib
from contextlib import nullcontext
import json
import logging
import os
import re
from datetime import datetime, timezone
from uuid import UUID

from flask import current_app, jsonify
from sqlalchemy import or_

from src.clinic import app_wiring, recording_type, startup
from src.clinic.ingest import IngestError, IngestService, lock_original_key, storage_key_for
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.clinic.workflow import DRAFT, ClinicWorkflowDictation
from src.database import db
from src.models import ProcessingJob, Recording

logger = logging.getLogger(__name__)

WEB_SOURCE = 'upload'  # processing_source of the browser upload and recorder finalisation
MSG_NO_POOL = ('Ihr Benutzerkonto ist keinem Autorenpool zugeordnet. '
               'Die Aufnahme wurde nicht als Diktat angelegt.')
MSG_RESELECT_POOL = ('Der gewählte Autorenpool ist nicht mehr verfügbar. '
                     'Bitte wählen Sie einen Autorenpool neu aus.')
MSG_FAILED = ('Die Aufnahme konnte nicht als Diktat angelegt werden. '
              'Bitte den Vorgang wiederholen.')
_CHUNK = 1024 * 1024
_RECORDER_TITLE = re.compile(r'Diktat [0-9]{2}\.[0-9]{2}\.[0-9]{4} [0-9]{2}:[0-9]{2}')


def generated_recorder_title(value: str | None) -> str | None:
    """Only the fixed microphone timestamp format may be shown in the recordings list."""
    return value if value and _RECORDER_TITLE.fullmatch(value) else None


def dictation_for_recording(recording_id: int, *, session=None) -> ClinicDictation | None:
    """Resolve a worker's recording, preferring the dictation's own anchor."""
    session = db.session if session is None else session
    dictations = session.query(ClinicDictation)
    anchor = dictations.filter_by(recording_id=recording_id).one_or_none()
    if anchor is not None:
        return anchor
    from src.clinic.legacy_backfill import ORIGIN_REF_PREFIXES
    source = session.get(Recording, recording_id)
    if source is None:
        return None
    refs = [ClinicOriginal.origin_ref.startswith(f'{prefix}{recording_id}:')
            for prefix in ORIGIN_REF_PREFIXES]
    return (dictations.join(ClinicOriginal).join(Recording, ClinicDictation.recording_id == Recording.id)
            .filter(Recording.user_id == source.user_id, or_(*refs)).one_or_none())


def dictations_for_recordings(recording_ids, *, session=None, ambiguous=None, fresh=False):
    """Resolve job recordings in batches, preserving anchor priority and owner checks.

    A recording linked to more than one dictation and without its own anchor is
    left out of the result; pass a set as ``ambiguous`` to collect those ids.
    ``fresh`` reloads anchor dictations already in the session from the database.
    """
    from sqlalchemy.orm import aliased

    session = db.session if session is None else session
    ids = list(set(recording_ids))
    result = {}
    source = aliased(Recording)
    for start in range(0, len(ids), 500):
        part = ids[start:start + 500]
        anchor_query = session.query(ClinicDictation).filter(ClinicDictation.recording_id.in_(part))
        if fresh:
            anchor_query = anchor_query.populate_existing()
        anchors = {d.recording_id: d for d in anchor_query}
        matches = (session.query(source.id, ClinicDictation).select_from(source)
                   .join(ClinicOriginal, source_recording_link(source.id))
                   .join(ClinicDictation, ClinicDictation.id == ClinicOriginal.dictation_id)
                   .join(Recording, Recording.id == ClinicDictation.recording_id)
                   .filter(source.id.in_(part), Recording.user_id == source.user_id))
        linked = {}
        for rid, dictation in matches:
            linked.setdefault(rid, {})[dictation.id] = dictation
        result.update({rid: next(iter(rows.values())) for rid, rows in linked.items() if len(rows) == 1})
        result.update(anchors)
        if ambiguous is not None:
            ambiguous.update(rid for rid, rows in linked.items() if len(rows) > 1 and rid not in anchors)
    return result


def source_recording_link(recording_id):
    """SQL match for the worker recording id in a server-generated original reference."""
    from sqlalchemy import String, cast
    from src.clinic.legacy_backfill import ORIGIN_REF_PREFIXES

    return or_(*(ClinicOriginal.origin_ref.startswith(prefix + cast(recording_id, String) + ':')
                 for prefix in ORIGIN_REF_PREFIXES))


def author_pool_for(user_id: int) -> str | None:
    return app_wiring.choose_author_pool(user_id)


def _utc(naive: datetime) -> datetime:
    return naive.replace(tzinfo=timezone.utc)


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(_CHUNK), b''):
            digest.update(block)
    return digest.hexdigest()


# Only an explicit opt-out turns recognition off. Unknown text stays on.
_ASR_OFF = frozenset({'0', 'false', 'no', 'nein', 'off'})
_ASR_MARK = ':asr=off:'


def speech_recognition_requested(form, kind=recording_type.REPORT, *, browser_take=False) -> bool:
    """Whether this upload wants a transcript job. Default is on."""
    if not browser_take and recording_type.requires_diarization(kind):
        return True
    raw = None if form is None else form.get('use_speech_recognition')
    if isinstance(raw, bool):
        return raw
    if raw is None:
        return True
    text = str(raw).strip().lower()
    if not text:
        return True
    return text not in _ASR_OFF


def recognition_disabled(recording_id: int, *, session=None) -> bool:
    """True when the stored upload receipt for this recording opted out of ASR."""
    session = db.session if session is None else session
    dictation = dictation_for_recording(recording_id, session=session)
    if dictation is None:
        return False
    ref = session.query(ClinicOriginal.origin_ref).filter_by(dictation_id=dictation.id).scalar()
    return isinstance(ref, str) and _ASR_MARK in ref


def skip_transcript_job(form, recording_id: int | None = None) -> bool:
    """True when job creation must not queue a transcript for this clinic upload.

    An explicit form value wins. A retry that omits the field keeps a stored opt-out.
    """
    raw = None if form is None else form.get('use_speech_recognition')
    if raw is not None and str(raw).strip() != '':
        return not speech_recognition_requested(form)
    if recording_id is None:
        return False
    return recognition_disabled(recording_id)


def _time_source(form, now: datetime, meeting_date: datetime | None) -> str:
    """Label the time: recording (form, recorder, embedded), file (file mtime) or upload."""
    if meeting_date is None or meeting_date is now:
        return 'upload'
    if form.get('meeting_date') or str(form.get('from_recorder', '')).lower() == 'true':
        return 'recording'
    try:
        mtime = datetime.fromtimestamp(int(form.get('file_last_modified')) / 1000, tz=timezone.utc)
    except (TypeError, ValueError, OSError):
        return 'recording'
    return 'file' if meeting_date == mtime.replace(tzinfo=None) else 'recording'


def _refuse(recording, storage, code: str, message: str, status: int):
    """Remove the upload recording so no stray row remains, then answer visibly."""
    from src.services.upload_cancel import discard_unannounced_recording
    db.session.rollback()
    discard_unannounced_recording(recording, storage)
    return jsonify({'error': message, 'code': code}), status


class TakeUploadError(Exception):
    def __init__(self, code: str, status: int, message: str = MSG_FAILED):
        super().__init__(code)
        self.code, self.status, self.message = code, status, message


def _take_key(author_id: int, take_id: str) -> str:
    return f'web-take:{author_id}:{take_id}'


def take_id_from(form) -> str | None:
    value = form.get('clinic_take_id')
    if value is None:
        return None
    if len(value) != 36:
        raise TakeUploadError('invalid_take_id', 400)
    try:
        return str(UUID(value))
    except ValueError as error:
        raise TakeUploadError('invalid_take_id', 400) from error


def verify_take_upload(form, path: str, size: int, file_hash: str | None) -> bool:
    """Check the client's byte manifest before conversion and receipt lookup."""
    from src.clinic.recorder_chunks import ChunkError, ChunkManifest, legacy_take_is_truncated

    mismatch = 'Die Aufnahme ist nicht vollständig angekommen. Bitte senden Sie sie erneut.'
    if 'total_bytes' not in form and 'sha256' not in form:
        if legacy_take_is_truncated(path, size):
            raise TakeUploadError('recording_manifest_mismatch', 409, mismatch)
        return False

    try:
        size_text = form.get('total_bytes', '')
        if (not re.fullmatch(r'[0-9]{1,20}', size_text)
                or any(len(form.getlist(key)) != 1 for key in ('total_bytes', 'sha256'))):
            raise ChunkError('bad_bytes')
        manifest = ChunkManifest.parse(1, int(size_text), form.get('sha256'))
    except ChunkError as error:
        raise TakeUploadError('invalid_recording_manifest', 400,
                              'Die Angaben zur Aufnahme fehlen oder sind ungültig.') from error

    if file_hash is None:
        raise TakeUploadError('clinic_ingest_failed', 500)
    try:
        manifest.verify(1, size, lambda: file_hash)
    except ChunkError as error:
        raise TakeUploadError('recording_manifest_mismatch', 409, mismatch) from error
    return True


def find_take(author_id: int, take_id: str, *, include_trashed: bool = False) -> ClinicOriginal | None:
    return _find_original(author_id, storage_key_for(_take_key(author_id, take_id)), include_trashed=include_trashed)


def _find_original(author_id: int, storage_key: str, *, include_trashed: bool) -> ClinicOriginal | None:
    query = (ClinicOriginal.query.join(ClinicDictation)
             .filter(ClinicOriginal.storage_key == storage_key,
                     ClinicDictation.author_user_id == author_id))
    if not include_trashed:
        query = query.filter(ClinicDictation.private_purge_at.is_(None))
    return query.one_or_none()


def take_receipt(original: ClinicOriginal, take_id: str, *, file_hash: str | None = None,
                 requested_type: str | None = None) -> dict:
    source_id = int(original.origin_ref.split(':')[2])
    dictation = db.session.get(ClinicDictation, original.dictation_id)
    if dictation.private_purge_at is not None:
        raise TakeUploadError('clinic_ingest_conflict', 409)
    source = Recording.query.filter_by(id=source_id, user_id=dictation.author_user_id).one_or_none()
    if file_hash is not None and (source is None or source.file_hash != file_hash):
        raise TakeUploadError('clinic_ingest_conflict', 409)
    if requested_type is not None and requested_type != dictation.recording_type:
        raise TakeUploadError('clinic_ingest_conflict', 409)
    recording = source or db.session.get(Recording, dictation.recording_id)
    return {'id': source_id, 'dictation_id': original.dictation_id, 'take_id': take_id, 'title': recording.title,
            'audio_duration': recording.audio_duration_seconds, 'recording_type': dictation.recording_type,
            'use_speech_recognition': _ASR_MARK not in original.origin_ref}


def lock_take(author_id: int, take_id: str) -> None:
    lock_original_key(storage_key_for(_take_key(author_id, take_id)))


def file_upload_replay(author_id: int, client_upload_id: str | None, path: str, *,
                       file_hash: str | None, filename: str, title: str | None, meeting_date: datetime | None,
                       notes: str | None, requested_type: str | None):
    """Find a stored upload's source, holding its receipt lock until job recovery commits."""
    storage_key = storage_key_for(f'web:{author_id}:{client_upload_id or _sha256(path)}')
    if _find_original(author_id, storage_key, include_trashed=True) is None:
        return None
    lock_original_key(storage_key)
    original = _find_original(author_id, storage_key, include_trashed=True)
    if original is None:
        return None
    dictation = db.session.get(ClinicDictation, original.dictation_id)
    source_id = int(original.origin_ref.split(':')[2])
    source = Recording.query.filter_by(id=source_id, user_id=author_id).one_or_none()
    if not client_upload_id:
        if source is None:
            return None
        source_title = source.title if source.title_source == 'user' else None
        if (source.original_filename != filename or source_title != title or source.notes != notes
                or (meeting_date is not None and source.meeting_date != meeting_date)):
            return None
    if (dictation.private_purge_at is not None or source is None
            or (requested_type is not None and requested_type != dictation.recording_type)):
        raise TakeUploadError('clinic_ingest_conflict', 409)
    same_bytes = (file_hash == source.file_hash if file_hash and source.file_hash
                  else _sha256(path) == original.content_hash)
    if not same_bytes:
        raise TakeUploadError('clinic_ingest_conflict', 409)
    return source, dictation, _ASR_MARK not in original.origin_ref


def queue_take(recording: Recording, params: dict, *, conversion_deferred: bool,
               extracted_audio_limit_mb: float) -> None:
    """Add the first stock queue row to the caller's upload transaction."""
    job_type = 'convert' if conversion_deferred else 'transcribe'
    if conversion_deferred:
        params = {'transcribe': params, 'extracted_audio_limit_mb': extracted_audio_limit_mb}
    recording.status = 'QUEUED'
    db.session.add(ProcessingJob(user_id=recording.user_id, recording_id=recording.id, job_type=job_type,
                                 params=json.dumps(params) if params else None, is_new_upload=True))


def register_upload(*, owner, recording, storage, form, now: datetime,
                    meeting_date: datetime | None, processing_source: str,
                    requested_type: str | None = None, take_id: str | None = None,
                    original_path: str | None = None):
    """Create the clinic dictation for a stored web upload.

    Returns the dictation on success, None for another upload source, or
    a ``(response, status)`` pair when the upload is refused.
    ``meeting_date is now`` marks the upload-time fallback of the pipeline.
    ``original_path`` is the unchanged file when the stored recording is a derivative.
    """
    if processing_source != WEB_SOURCE:
        return None
    from src.services.upload_cancel import client_upload_id_from
    owner_id = owner.id
    kind = requested_type or recording_type.REPORT
    time_source = _time_source(form, now, meeting_date)
    moment = _utc(now if time_source == 'upload' else meeting_date)
    origin = 'web-recorder' if str(form.get('from_recorder', '')).lower() == 'true' else 'web-upload'
    # Keep the default ref unchanged. The mark sits before ``time=`` so existing
    # parsers that split off the recording id still match.
    asr_mark = '' if speech_recognition_requested(form, kind, browser_take=bool(take_id)) else ':asr=off'
    try:
        selection = app_wiring.active_author_pool(owner_id)
        pool_id = selection.pool_id
        if kind == recording_type.REPORT and pool_id is None:
            if selection.reselection_required:
                code, message = 'clinic_author_pool_reselection_required', MSG_RESELECT_POOL
            else:
                code, message = 'clinic_no_author_pool', MSG_NO_POOL
            if take_id:
                raise TakeUploadError(code, 403, message)
            return _refuse(recording, storage, code, message, 403)
        materialized = storage.materialize(recording.audio_path) if original_path is None else nullcontext()
        with materialized as stored:
            path = stored.local_path if original_path is None else original_path
            size = os.path.getsize(path)
            digest = _sha256(path)
            key = (_take_key(owner_id, take_id) if take_id
                   else f'web:{owner_id}:{client_upload_id_from(form) or digest}')
            service = IngestService(startup.originals_root(current_app))
            with open(path, 'rb') as stream:
                receipt = service.store_original(
                    stream, declared_sha256=digest, declared_size=size, origin=origin,
                    origin_ref=f'upload:recording:{recording.id}{asr_mark}:time={time_source}',
                    author_user_id=owner_id, idempotency_key=key, now=moment, commit=False)
        dictation = db.session.get(ClinicDictation, receipt.dictation_id)
        if dictation.private_purge_at is not None:
            raise IngestError('conflict', 'recording is in the trash')
        if (dictation.configured_recording_type is None
                and db.session.get(ClinicWorkflowDictation, dictation.id) is None):
            if dictation.pool_id is None:
                dictation.pool_id = pool_id
            dictation.configured_recording_type = kind
            if origin == 'web-recorder' and (title := generated_recorder_title(recording.title)):
                anchor = db.session.get(Recording, dictation.recording_id)
                anchor.title = title
                anchor.title_source = recording.title_source
            if dictation.pool_id is not None:
                db.session.add(ClinicWorkflowDictation(
                    id=dictation.id, author_user_id=owner_id, pool_id=dictation.pool_id,
                    status=DRAFT, created_at=moment, audio_seconds=int(recording.audio_duration_seconds or 0)))
        elif requested_type is not None and requested_type != dictation.recording_type:
            raise IngestError('conflict', 'recording type differs from the original upload')
        if not take_id:
            db.session.commit()
    except IngestError as error:
        logger.warning('web ingest refused for user %s: %s', owner_id, error.code)
        code, status = f'clinic_ingest_{error.code}', 409 if error.code == 'conflict' else 500
        if take_id:
            raise TakeUploadError(code, status) from error
        return _refuse(recording, storage, code, MSG_FAILED, status)
    except Exception:
        if take_id:
            raise
        logger.error('web ingest failed for user %s', owner_id, exc_info=True)
        return _refuse(recording, storage, 'clinic_ingest_failed', MSG_FAILED, 500)
    return dictation
