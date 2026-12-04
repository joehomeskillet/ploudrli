"""Import repeated multipart ``files`` with a session and an Idempotency-Key.

The optional ``author_user_id`` must match the session user. Results in
``items`` follow the upload order, with one outcome for each file.
"""

from dataclasses import asdict
from hashlib import sha256
from io import SEEK_END
from pathlib import Path
from shutil import copyfileobj
from tempfile import NamedTemporaryFile

from flask import Blueprint, abort, jsonify, request, session
from flask_login import current_user

from src.clinic import app_wiring, web_ingest, workflow
from src.clinic.batch_import_plan import BatchLimits
from src.clinic.batch_ingest import BatchFile, ingest_batch
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.ingest import ImportDefaults, IngestError, IngestService, probe_original_duration_ms, storage_key_for
from src.clinic.migration_import_intent_metadata import legacy_metadata
from src.clinic.models import ClinicOriginal
from src.database import db
from src.models import SystemSetting
from src.services.storage_quota import StorageQuotaExceeded, reserve_room


_LIMITS = BatchLimits()
_MIB = 1024 * 1024
_INVALID_AUDIO = {'audio_corrupt', 'audio_empty', 'audio_too_short'}
_MESSAGES = {
    'bad_name': 'Der Dateiname ist ungültig.',
    'unsupported': 'Nur gültige Audiodateien können importiert werden.',
    'type_mismatch': 'Die Datei entspricht dem Audioformat im Dateinamen nicht.',
    'too_large': 'Die Datei ist zu gross.',
    'batch_limit': 'Der Stapel ist zu gross.',
    'duplicate': 'Diese Aufnahme ist schon in diesem Stapel enthalten.',
}


class _BrowserImport(IngestService):
    def __init__(self, root, pool_id):
        super().__init__(root)
        self.pool_id = pool_id
        self.quota_refusals = set()

    def store_original(self, stream, *, idempotency_key, declared_sha256, declared_size, **original):
        storage_key = storage_key_for(idempotency_key)
        if not ClinicOriginal.query.filter_by(storage_key=storage_key).first():
            # The base store keeps originals even if decoding fails. Check for
            # broken audio here, before publishing a file from a manual upload.
            try:
                with NamedTemporaryFile() as candidate:
                    copyfileobj(stream, candidate)
                    candidate.flush()
                    probe_original_duration_ms(Path(candidate.name), declared_sha256)
            except IngestError as error:
                if error.code in _INVALID_AUDIO:
                    raise IngestError('invalid') from error
                if error.code not in {'audio_decoder_missing', 'audio_unsupported'}:
                    raise IngestError('storage_failed') from error
            except OSError as error:
                raise IngestError('storage_failed') from error
            stream.seek(0)
            try:
                reserve_room(current_user, declared_size)
            except StorageQuotaExceeded as error:
                # A concurrent request for this file may have used the space.
                # Check again with the account's quota lock still held.
                if not ClinicOriginal.query.filter_by(storage_key=storage_key).first():
                    self.quota_refusals.add(idempotency_key)
                    raise IngestError('storage_failed') from error

        metadata = legacy_metadata() | {'priority': {'op': 'set', 'value': workflow.PRIORITY_NORMAL}, 'asr': 'enable'}
        return super().store_original(
            stream, idempotency_key=idempotency_key, declared_sha256=declared_sha256, declared_size=declared_size,
            import_defaults=ImportDefaults(pool_id=self.pool_id), intent_metadata=metadata, **original,
        )


def create_blueprint(root):
    bp = Blueprint('clinic_batch_import', __name__, url_prefix='/api/clinic/v1/imports')

    @bp.after_request
    def no_store(response):
        response.cache_control.private = True
        response.cache_control.no_store = True
        return response

    @bp.post('/batch')
    def upload():
        if not current_user.is_active or session.get('_user_id') != current_user.get_id():
            abort(401)
        actor = current_user.id
        account = db.session.get(ClinicAccountPolicy, actor)
        if account is None or account.status != 'active':
            abort(403)
        key = request.headers.get('Idempotency-Key', '')
        if not 8 <= len(key) <= 128 or any(not 33 <= ord(char) <= 126 for char in key):
            return jsonify(code='invalid_idempotency_key', error='Starten Sie den Import erneut.'), 400

        authors = request.form.getlist('author_user_id')
        if authors and authors != [str(actor)]:
            return jsonify(code='forbidden', error='Sie dürfen nur eigene Diktate importieren.'), 403
        selection = app_wiring.active_author_pool(actor)
        if selection.pool_id is None:
            if selection.reselection_required:
                return jsonify(code='clinic_author_pool_reselection_required', error=web_ingest.MSG_RESELECT_POOL), 403
            return jsonify(code='clinic_no_author_pool', error=web_ingest.MSG_NO_POOL), 403

        uploads = request.files.getlist('files')
        if not 1 <= len(uploads) <= _LIMITS.max_files:
            return jsonify(code='invalid_file_count', error=f'Wählen Sie 1 bis {_LIMITS.max_files} Audiodateien.'), 400
        # The batch service takes byte strings. Cap the entire allocation at
        # the configured browser audio allowance and the service's file limit.
        limit = min(int(SystemSetting.get_setting('max_file_size_mb', 250)) * _MIB, _LIMITS.max_file_bytes)
        if sum(part.stream.seek(0, SEEK_END) for part in uploads) > limit:
            return jsonify(code='batch_too_large', error='Die ausgewählten Dateien sind zusammen zu gross.'), 413

        files = []
        for part in uploads:
            part.stream.seek(0)
            files.append(BatchFile(part.filename or '', part.read(), actor, selection.pool_id))
        service = _BrowserImport(root, selection.pool_id)
        outcomes = ingest_batch(
            service, batch_id=sha256(f'web:{actor}:{key}'.encode()).hexdigest(), actor_user_id=actor, files=files,
            authorize_target=lambda user, author, pool: user == author and pool == selection.pool_id,
        )
        items = []
        for outcome in outcomes:
            item = asdict(outcome)
            item.pop('import_key')
            item['message'] = _MESSAGES.get(outcome.code, outcome.message)
            if outcome.import_key in service.quota_refusals:
                item.update(code='storage_quota_exceeded', message='Ihr Speicherplatz reicht für diese Datei nicht aus.')
            items.append(item)
        return jsonify(items=items, count=len(items))

    return bp
