"""TPL-05: the local text model fills the recording-type template (PLAN-templates section 4).

Synthetic users and texts only. The model is a local fake HTTP server; no real model runs.
"""

import json
import logging
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import httpx
import pytest
from flask import Flask
from openai import OpenAI

from src.clinic import dictation_documents, document_job, revisions
from src.clinic import recording_templates as templates
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.database import db
from src.models import ProcessingJob, Recording, User
from src.services import job_queue as job_queue_module
from src.services import llm
from src.services.job_queue import DOCUMENT_JOB, DICTATION_SUMMARY_JOB, job_queue

SECRET = 'Vertrauliche synthetische Zeile 4711'
FILLED = ('## Anlass\nSynthetischer Anlass.\n\n## Verlauf\nKeine Angaben.\n\n## Befund\n- **Stabil**\n\n'
          '## Beurteilung\n*Unauffällig.*\n\n## Weiteres Vorgehen\nKeine Angaben.')


@contextmanager
def model_server():
    calls = []
    reply = {'status': 200, 'content': FILLED, 'finish_reason': 'stop'}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            calls.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            if reply['status'] != 200:
                self.send_response(reply['status'])
                if reply['status'] in (301, 302, 307, 308):
                    self.send_header('Location', 'http://127.0.0.1:1/v1/chat/completions')
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': {'message': f'Provider says: {SECRET}'}}).encode())
                return
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                'id': 'synthetic', 'object': 'chat.completion', 'created': 0, 'model': 'test',
                'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': reply['content']},
                             'finish_reason': reply['finish_reason']}],
            }).encode())

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}/v1', calls, reply
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


class Scene:
    pass


@pytest.fixture
def scene(tmp_path, monkeypatch, request):
    kind = getattr(request, 'param', 'bericht')
    app = Flask(__name__)
    app.config.update(TESTING=True, SECRET_KEY='synthetic-fixture',
                      SQLALCHEMY_DATABASE_URI='sqlite:///' + str(tmp_path / 'db'))
    db.init_app(app)
    monkeypatch.setattr(job_queue, '_app', app)
    # A provider failure is retried by the queue; one attempt keeps the test short.
    monkeypatch.setattr(job_queue_module, 'MAX_RETRIES', 1)
    with model_server() as (model_url, calls, reply), app.app_context():
        monkeypatch.setenv('TEXT_MODEL_BASE_URL', model_url)
        for key in ('CHAT_MODEL_BASE_URL', 'TRANSLATION_MODEL_BASE_URL', 'EMBEDDING_BASE_URL'):
            monkeypatch.delenv(key, raising=False)
        with OpenAI(base_url=model_url, api_key='synthetic', max_retries=0) as local:
            monkeypatch.setattr(llm, 'client', local)
            db.create_all()
            templates.seed_defaults(db.engine)
            owner = User(username='syn-owner', email='own@example.invalid', password='x')
            other = User(username='syn-other', email='other@example.invalid', password='x')
            db.session.add_all([owner, other])
            db.session.flush()
            for user in (owner, other):
                db.session.add(ClinicAccountPolicy(user_id=user.id, login_policy='local_only', status='active'))
            anchor = Recording(user_id=owner.id, title='anchor', status='COMPLETED', transcription='Stocktext.')
            db.session.add(anchor)
            db.session.flush()
            row = ClinicDictation(author_user_id=owner.id, recording_id=anchor.id, configured_recording_type=kind)
            db.session.add(row)
            db.session.flush()
            original = ClinicOriginal(dictation_id=row.id, content_hash='a' * 64, size_bytes=8, storage_key='syn',
                                      receipt='syn', origin_ref='synthetic')
            db.session.add(original)
            db.session.flush()
            first = revisions.add_asr_revision(row, original, 'Fehlerhafter neutraler Beispielsatz.', 'synthetic')
            revisions.add_human_revision(row, first, 'Korrigierter neutraler Beispielsatz.', owner.id)
            db.session.commit()
            s = Scene()
            s.calls, s.reply, s.row, s.owner, s.other = calls, reply, row, owner, other
            yield s


def run_one():
    claim = job_queue._claim_next_job([DOCUMENT_JOB], 'summary')
    assert claim is not None
    job_queue._process_job(claim)
    db.session.expire_all()
    return db.session.get(ProcessingJob, claim.id)


def enqueue(s, parent=None):
    row = db.session.get(ClinicDictation, s.row.id)
    return document_job.enqueue_document(row, db.session.get(User, s.owner.id), parent)


def test_job_type_reuses_the_summary_queue():
    assert DOCUMENT_JOB == 'clinic_dictation_document'
    assert DOCUMENT_JOB in job_queue_module.SUMMARY_JOBS
    assert DOCUMENT_JOB in job_queue_module.BACKGROUND_JOBS
    assert DOCUMENT_JOB not in job_queue_module.TRANSCRIPTION_JOBS
    assert job_queue_module.JOB_RUNNERS[DOCUMENT_JOB] == '_run_summarization'
    assert job_queue_module.QUEUES == {'transcription': job_queue_module.TRANSCRIPTION_JOBS,
                                       'summary': job_queue_module.SUMMARY_JOBS,
                                       'convert': job_queue_module.CONVERT_JOBS}
    # The summary job is wired as before.
    assert job_queue_module.JOB_RUNNERS[DICTATION_SUMMARY_JOB] == '_run_summarization'
    assert DICTATION_SUMMARY_JOB in job_queue_module.SUMMARY_JOBS
    assert DICTATION_SUMMARY_JOB in job_queue_module.BACKGROUND_JOBS


def test_fills_the_template_as_a_new_ai_version(scene, monkeypatch):
    monkeypatch.setenv('HTTP_PROXY', 'http://127.0.0.1:1')
    monkeypatch.setenv('HTTPS_PROXY', 'http://127.0.0.1:1')
    monkeypatch.setenv('NO_PROXY', '')
    job_id = enqueue(scene)
    queued = db.session.get(ProcessingJob, job_id)
    head = revisions.current_revision(db.session.get(ClinicDictation, scene.row.id))
    template = templates.current('bericht')
    assert queued.job_type == DOCUMENT_JOB and queued.user_id == scene.owner.id
    assert json.loads(queued.params) == {'dictation_id': scene.row.id, 'revision_id': head.id,
                                         'template_id': template.id, 'parent_document_id': None}
    assert enqueue(scene) == job_id  # one active job, no second one

    job = run_one()
    assert job.status == 'completed'
    doc = dictation_documents.current(scene.row.id)
    assert doc.kind == 'AI' and doc.model_ref and doc.author_user_id == scene.owner.id
    assert doc.transcript_revision_id == head.id and doc.template_id == template.id
    assert doc.parent_document_id is None and doc.body_markdown == FILLED + '\n'
    assert db.session.get(Recording, scene.row.recording_id).status == 'COMPLETED'
    # The transcript stays unchanged and is the source.
    assert revisions.current_revision(db.session.get(ClinicDictation, scene.row.id)).id == head.id
    assert len(scene.calls) == 1
    system, user = scene.calls[0]['messages']
    assert system['content'] == document_job.SYSTEM_PROMPT
    assert document_job.NOTE_PRIVACY_LINE not in system['content']
    assert 'Korrigierter neutraler Beispielsatz.' in user['content']
    assert 'Fehlerhafter' not in user['content'] and 'Stocktext.' not in user['content']
    assert template.body_markdown in user['content']
    assert scene.calls[0]['max_tokens'] == 4000

    second = enqueue(scene, doc.id)
    assert json.loads(db.session.get(ProcessingJob, second).params)['parent_document_id'] == doc.id
    assert run_one().status == 'completed'
    assert dictation_documents.current(scene.row.id).parent_document_id == doc.id


@pytest.mark.parametrize('scene', ['notiz'], indirect=True)
def test_note_prompt_forbids_patient_data(scene):
    scene.reply['content'] = '## Gedanken\nSynthetisch.\n\n## Ideen\nKeine Angaben.\n\n## Zu erledigen\nKeine Angaben.'
    enqueue(scene)
    assert run_one().status == 'completed'
    system = scene.calls[0]['messages'][0]['content']
    assert document_job.NOTE_PRIVACY_LINE in system
    assert 'Übernimm keine Namen von Patientinnen oder Patienten und keine Patientendaten.' in system
    assert '> Nur für Sie sichtbar. Bitte keine Patientendaten.' in scene.calls[0]['messages'][1]['content']


@pytest.mark.parametrize('result', [
    {'content': FILLED.replace('## Verlauf', '## Anamnese')},
    {'content': FILLED.replace('## Befund\n', '')},
    {'content': FILLED + '\n\n## Zusatz\nMehr.'},
    {'content': FILLED.replace('Synthetischer Anlass.', '<b>Synthetischer</b> Anlass.')},
    {'content': FILLED.replace('Synthetischer Anlass.', '[Link](javascript:alert(1))')},
    {'content': FILLED, 'finish_reason': 'length'},
    {'content': ''},
], ids=['renamed', 'missing', 'extra', 'html', 'link', 'length', 'empty'])
def test_rejected_results_are_not_saved(scene, result):
    scene.reply.update(result)
    enqueue(scene)
    job = run_one()
    assert job.status == 'failed' and len(scene.calls) == 1
    assert job.error_message in ('Document result rejected', 'Document result incomplete')
    assert dictation_documents.current(scene.row.id) is None


@pytest.mark.parametrize('status', [500, 400, 307])
def test_provider_error_text_appears_nowhere(scene, caplog, status):
    scene.reply['status'] = status
    caplog.set_level(logging.DEBUG)
    enqueue(scene)
    job = run_one()
    assert job.status == 'failed' and job.error_message == 'Document provider failed'
    # Stored job error and every log line at INFO or above stay free of the provider text.
    # The full text exists only at DEBUG in src.services.llm (the project's existing rule).
    visible = [r.getMessage() for r in caplog.records if r.levelno >= logging.INFO]
    assert not [m for m in visible if SECRET in m or 'Provider says' in m]
    assert not [r for r in caplog.records if r.name == 'src.services.job_queue' and SECRET in r.getMessage()]
    if status != 500:  # the SDK itself retries a 500; a 400 or a redirect is not repeated or followed
        assert len(scene.calls) == 1
    assert dictation_documents.current(scene.row.id) is None


def test_local_client_ignores_proxy_and_redirects(scene, monkeypatch):
    seen = []

    class FakeClient(httpx.Client):
        def __init__(self, **kwargs):
            seen.append(kwargs)
            super().__init__(**kwargs)

    monkeypatch.setattr(document_job.httpx, 'Client', FakeClient)
    enqueue(scene)
    assert run_one().status == 'completed'
    assert seen == [{'trust_env': False, 'follow_redirects': False}]


def test_transcript_change_before_the_run_writes_nothing(scene):
    enqueue(scene)
    row = db.session.get(ClinicDictation, scene.row.id)
    revisions.add_human_revision(row, revisions.current_revision(row), 'Eine spätere neue Fassung.', scene.owner.id)
    db.session.commit()
    job = run_one()
    assert job.status == 'failed' and scene.calls == []
    assert dictation_documents.current(scene.row.id) is None


def test_transcript_change_during_inference_discards_the_result(scene, monkeypatch):
    enqueue(scene)
    original_call = llm.call_llm_completion

    def advance(*args, **kwargs):
        result = original_call(*args, **kwargs)
        row = db.session.get(ClinicDictation, scene.row.id)
        revisions.add_human_revision(row, revisions.current_revision(row), 'Späte echte Korrektur.', scene.owner.id)
        db.session.commit()
        return result

    monkeypatch.setattr(llm, 'call_llm_completion', advance)
    job = run_one()
    assert job.status == 'failed' and len(scene.calls) == 1
    assert dictation_documents.current(scene.row.id) is None


def test_human_version_during_inference_is_never_overtaken(scene, monkeypatch):
    enqueue(scene)
    original_call = llm.call_llm_completion
    head = revisions.current_revision(db.session.get(ClinicDictation, scene.row.id))
    template = templates.current('bericht')

    def human_saves(*args, **kwargs):
        result = original_call(*args, **kwargs)
        dictation_documents.append(scene.row.id, None, kind='HUMAN', body_markdown='## Anlass\nVon Hand.\n',
                                   transcript_revision_id=head.id, template_id=template.id,
                                   author_user_id=scene.owner.id)
        db.session.commit()
        return result

    monkeypatch.setattr(llm, 'call_llm_completion', human_saves)
    job = run_one()
    assert job.status == 'failed' and job.error_message == 'document_changed'
    doc = dictation_documents.current(scene.row.id)
    assert doc.kind == 'HUMAN' and doc.body_markdown == '## Anlass\nVon Hand.\n'
    assert len(dictation_documents.history(scene.row.id)) == 1


def test_enqueue_refuses_stale_parent_missing_text_and_busy(scene):
    with pytest.raises(document_job.DocumentRequestError) as stale:
        enqueue(scene, 'not-the-current-version')
    assert stale.value.code == 'stale_parent'
    enqueue(scene)
    row = db.session.get(ClinicDictation, scene.row.id)
    revisions.add_human_revision(row, revisions.current_revision(row), 'Wieder eine neue Fassung.', scene.owner.id)
    db.session.commit()
    with pytest.raises(document_job.DocumentRequestError) as busy:
        enqueue(scene)
    assert busy.value.code == 'busy'
    assert ProcessingJob.query.filter_by(job_type=DOCUMENT_JOB).count() == 1

    empty_anchor = Recording(user_id=scene.owner.id, title='leer')
    db.session.add(empty_anchor)
    db.session.flush()
    empty = ClinicDictation(author_user_id=scene.owner.id, recording_id=empty_anchor.id)
    db.session.add(empty)
    db.session.commit()
    with pytest.raises(document_job.DocumentRequestError) as no_text:
        document_job.enqueue_document(empty, db.session.get(User, scene.owner.id), None)
    assert no_text.value.code == 'no_text'


@pytest.mark.parametrize('scene', ['sitzung'], indirect=True)
def test_private_type_is_owner_only(scene, monkeypatch):
    monkeypatch.setattr(document_job, 'may_use_dictation', lambda *_: True)
    row = db.session.get(ClinicDictation, scene.row.id)
    assert document_job.may_use(db.session.get(User, scene.owner.id), 'view', row)
    assert not document_job.may_use(db.session.get(User, scene.other.id), 'view', row)
    # A job started for another user than the owner is refused before the model runs.
    job_queue.enqueue(user_id=scene.other.id, recording_id=row.recording_id, job_type=DOCUMENT_JOB, params={
        'dictation_id': row.id, 'revision_id': revisions.current_revision(row).id,
        'template_id': templates.current('sitzung').id, 'parent_document_id': None})
    job = run_one()
    assert job.status == 'failed' and scene.calls == []
    assert dictation_documents.current(scene.row.id) is None


def test_model_not_ready_refuses_before_the_call(scene, monkeypatch):
    enqueue(scene)
    monkeypatch.setenv('TEXT_MODEL_BASE_URL', 'https://example.invalid/v1')
    job = run_one()
    assert job.status == 'failed' and scene.calls == []
    assert dictation_documents.current(scene.row.id) is None
