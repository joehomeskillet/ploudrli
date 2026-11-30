"""TPL-04: document routes of a dictation through the real clinic app (guard included).

Synthetic users, pools and texts only. The local text model is not called: the
generate route only queues the job, and its readiness is switched per check.
"""

import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from docx import Document

from src.clinic import pools, revisions, workflow
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.database import db
from test_wp_v8_assignment_route import ROOT, _client, _dictation, _staff_pool, _user

API = '/api/clinic/v1/dictations'
SECRET = 'Synthetischer vertraulicher Dokumentinhalt 4711'
MARK = '[[INHALT]]'


def test_document_routes_through_real_app(tmp_path):
    env = {**os.environ, 'CLINIC_MODE': '1', 'SPEAKR_SKIP_BACKGROUND_TASKS': 'true', 'PYTHONPATH': str(ROOT),
           'TRANSCRIPTION_BASE_URL': 'http://127.0.0.1:9/v1',
           'SQLALCHEMY_DATABASE_URI': f'sqlite:///{tmp_path / "documents.db"}',
           'UPLOAD_FOLDER': str(tmp_path / 'uploads')}
    result = subprocess.run([sys.executable, str(Path(__file__).resolve())], cwd=ROOT,
                            env=env, capture_output=True, text=True, timeout=120, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def _with_text(author, pool, *, kind=None, sent=True):
    target, recording_id = _dictation(author, pool, sent=sent)
    row = db.session.get(ClinicDictation, target)
    row.configured_recording_type = kind
    original = ClinicOriginal(dictation_id=target, content_hash='a' * 64, size_bytes=8, storage_key='syn',
                              receipt='syn', origin_ref='synthetic')
    db.session.add(original)
    db.session.flush()
    revisions.add_asr_revision(row, original, 'Neutraler synthetischer Diktattext.', 'synthetic')
    return target, recording_id


def _letterhead_bytes():
    document = Document()
    document.sections[0].header.paragraphs[0].text = 'Klinik Kopfzeile (synthetisch)'
    document.add_paragraph(MARK)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _seed():
    admin = _user('admin', admin=True)
    author, typist, lead, stranger = map(_user, ('author', 'typist', 'lead', 'stranger'))
    pool = pools.create_author_pool('Autoren', actor_id=admin).id
    foreign_pool = pools.create_author_pool('Fremde Autoren', actor_id=admin).id
    staff = _staff_pool(admin, 'Schreibdienst', [(lead, 'admin'), (typist, 'member')])
    pools.link_staff_pool(pool, staff, actor_id=admin)
    pools.add_author_member(pool, author, actor_id=admin)
    pools.add_author_member(foreign_pool, stranger, actor_id=admin)
    actions = ['view', 'play', 'edit', 'export', 'audio_export', 'reassign']
    for actor in (author, typist, lead, admin):
        pools.allow(actor, 'pool', pool_id=pool, actions=actions, actor_id=admin)
    pools.allow(stranger, 'pool', pool_id=foreign_pool, actions=actions, actor_id=admin)
    report, report_recording = _with_text(author, pool)
    db.session.get(workflow.ClinicWorkflowDictation, report).assignee_user_id = typist
    private, _ = _with_text(author, pool, kind='sitzung', sent=False)
    foreign, _ = _with_text(stranger, foreign_pool)
    later = [_with_text(author, pool)[0] for _ in range(2)]
    db.session.commit()
    return (admin, author, typist, lead, stranger), (report, report_recording, private, foreign, later)


def _exercise():
    from src.app import app
    from src.clinic import recording_templates, routes_dictation_documents
    from src.clinic.export import DRAFT_MARK
    from src.clinic.presets import save_template
    from src.init_db import initialize_database
    from src.models import AuditEvent, ProcessingJob
    from src.services import audit
    from src.services.job_queue import DOCUMENT_JOB

    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        (admin, author, typist, lead, stranger), (report, report_recording, private, foreign, later) = _seed()
    clients = {name: _client(app, uid) for name, uid in
               (('admin', admin), ('author', author), ('typist', typist), ('lead', lead), ('stranger', stranger))}

    def call(who, method, url, *, csrf=True, **kwargs):
        client, headers = clients[who]
        return client.open(url, method=method, headers=headers if csrf else {}, **kwargs)

    def doc(target):
        return f'{API}/{target}/document'

    # Reading: the author and the assigned typist of the report; the template skeleton comes along.
    for who in ('author', 'typist'):
        response = call(who, 'GET', doc(report))
        assert response.status_code == 200, response.get_data(as_text=True)
        state = response.json
        assert state['status'] == 'empty' and state['document'] is None and state['may_edit'] is True
        assert state['template']['recording_type'] == 'bericht' and state['template']['version'] == 1
        assert '## Anlass' in state['template']['markdown']
        assert state['transcript_revision_id']

    # Another pool: 404 both ways.
    assert call('author', 'GET', doc(foreign)).status_code == 404
    assert call('stranger', 'GET', doc(report)).status_code == 404
    assert call('stranger', 'POST', doc(report), json={'parent_document_id': None,
                                                       'markdown': '## Anlass\n'}).status_code == 404

    # Saving: CSRF, HTML, stale parent.
    body = {'parent_document_id': None, 'markdown': f'## Anlass\n{SECRET}\n'}
    # The app-wide CSRF hook refuses first (400 with the reason); the handler's own check is 403.
    missing = call('author', 'POST', doc(report), json=body, csrf=False)
    assert missing.status_code == 400 and missing.json['csrf_reason']
    app.config['WTF_CSRF_CHECK_DEFAULT'] = False
    try:
        assert call('author', 'POST', doc(report), json=body, csrf=False).status_code == 403
        assert call('author', 'POST', f'{doc(report)}/generate', json={'parent_document_id': None},
                    csrf=False).status_code == 403
    finally:
        app.config['WTF_CSRF_CHECK_DEFAULT'] = True
    assert call('author', 'GET', doc(report)).json['document'] is None
    html = call('author', 'POST', doc(report), json={'parent_document_id': None,
                                                     'markdown': '## Anlass\n<b>x</b>\n'})
    assert html.status_code == 422 and html.json['error'] == 'invalid_markdown' and html.json['line'] == 2
    assert call('author', 'POST', doc(report), json={**body, 'user_id': admin}).status_code == 400
    saved = call('author', 'POST', doc(report), json=body)
    assert saved.status_code == 201, saved.get_data(as_text=True)
    first = saved.json['document']
    assert saved.json['status'] == 'ready' and first['kind'] == 'HUMAN' and SECRET in first['markdown']
    assert first['template_version'] == 1 and first['author']['id'] == author
    stale = call('typist', 'POST', doc(report), json=body)
    assert stale.status_code == 409 and stale.json['error'] == 'stale_parent'
    by_typist = call('typist', 'POST', doc(report), json={'parent_document_id': first['id'],
                                                          'markdown': f'## Anlass\n{SECRET} (Sekretariat)\n'})
    assert by_typist.status_code == 201
    second = by_typist.json['document']
    assert call('author', 'GET', doc(report)).json['document']['id'] == second['id']

    # Word download: only with a doc_id of this dictation; attachment, no-store, nosniff, clean name.
    response = call('author', 'GET', f'{doc(report)}/{second["id"]}/docx')
    assert response.status_code == 200, response.get_data(as_text=True)
    disposition = response.headers['Content-Disposition']
    assert disposition.startswith('attachment;') and 'Bericht' in disposition and '.docx' in disposition
    assert '/' not in disposition.split('filename', 1)[1]
    assert response.headers['Cache-Control'] == 'no-store'
    assert response.headers['X-Content-Type-Options'] == 'nosniff'
    with zipfile.ZipFile(io.BytesIO(response.data)) as archive:
        xml = archive.read('word/document.xml').decode()
    assert DRAFT_MARK in xml and SECRET in xml
    assert call('typist', 'GET', f'{doc(report)}/{first["id"]}/docx').status_code == 200
    assert call('author', 'GET', f'{doc(report)}/{uuid4()}/docx').status_code == 404
    assert call('author', 'GET', f'{doc(private)}/{second["id"]}/docx').status_code == 404
    assert call('stranger', 'GET', f'{doc(report)}/{second["id"]}/docx').status_code == 404

    # A later version keeps the template version of its parent; a first version takes the current one.
    # A letterhead without an insertion mark is a 422 with a plain message; a correct one is used.
    with app.app_context():
        broken = save_template('Briefkopf kaputt', _letterhead_bytes(), insertion_mark='[[FEHLT]]').id
        recording_templates.save('bericht', 1, '## Anlass\n', broken, admin)
        db.session.commit()
    fourth = call('author', 'POST', doc(report), json={'parent_document_id': second['id'],
                                                       'markdown': f'## Anlass\n{SECRET}\n'}).json['document']
    assert fourth['template_version'] == 1
    assert call('author', 'GET', f'{doc(report)}/{fourth["id"]}/docx').status_code == 200
    body = {'parent_document_id': None, 'markdown': f'## Anlass\n{SECRET}\n'}
    first_on_v2 = call('author', 'POST', doc(later[0]), json=body).json['document']
    assert first_on_v2['template_version'] == 2
    refused = call('author', 'GET', f'{doc(later[0])}/{first_on_v2["id"]}/docx')
    assert refused.status_code == 422 and 'Einfügestelle' in refused.json['message']
    with app.app_context():
        good = save_template('Briefkopf', _letterhead_bytes(), insertion_mark=MARK).id
        recording_templates.save('bericht', 2, '## Anlass\n', good, admin)
        db.session.commit()
    first_on_v3 = call('author', 'POST', doc(later[1]), json=body).json['document']
    response = call('author', 'GET', f'{doc(later[1])}/{first_on_v3["id"]}/docx')
    assert response.status_code == 200
    with zipfile.ZipFile(io.BytesIO(response.data)) as archive:
        headers = b''.join(archive.read(n) for n in archive.namelist() if n.startswith('word/header'))
        assert b'Klinik Kopfzeile (synthetisch)' in headers
        assert MARK not in archive.read('word/document.xml').decode()

    # [V1] generate: 503 without a model, exactly one job with a model, 409 on a stale parent.
    generate = f'{doc(report)}/generate'
    with patch.object(routes_dictation_documents, 'local_model_ready', return_value=False):
        assert call('author', 'POST', generate, json={'parent_document_id': fourth['id']}).status_code == 503
        assert call('author', 'GET', doc(report)).json['may_generate'] is False
    assert call('author', 'POST', generate, json={'parent_document_id': fourth['id']},
                csrf=False).status_code == 400
    with patch.object(routes_dictation_documents, 'local_model_ready', return_value=True):
        assert call('author', 'GET', doc(report)).json['may_generate'] is True
        stale = call('author', 'POST', generate, json={'parent_document_id': first['id']})
        assert stale.status_code == 409 and stale.json['error'] == 'stale_parent'
        queued = call('author', 'POST', generate, json={'parent_document_id': fourth['id']})
        assert queued.status_code == 202, queued.get_data(as_text=True)
        assert queued.json['status'] == 'queued'
        again = call('typist', 'POST', generate, json={'parent_document_id': fourth['id']})
        assert again.status_code == 202
    with app.app_context():
        jobs = ProcessingJob.query.filter_by(recording_id=report_recording, job_type=DOCUMENT_JOB).all()
        assert len(jobs) == 1
        assert json.loads(jobs[0].params)['parent_document_id'] == fourth['id']

    # Private recording: the owner alone; everyone else 404, admin and team lead included.
    note = {'parent_document_id': None, 'markdown': f'## Teilnehmende\n{SECRET}\n'}
    assert call('author', 'GET', doc(private)).status_code == 200
    created = call('author', 'POST', doc(private), json=note)
    assert created.status_code == 201
    note_id = created.json['document']['id']
    own = call('author', 'GET', f'{doc(private)}/{note_id}/docx')
    assert own.status_code == 200 and 'Sitzung' in own.headers['Content-Disposition']
    with zipfile.ZipFile(io.BytesIO(own.data)) as archive:
        assert DRAFT_MARK not in archive.read('word/document.xml').decode()
    for who in ('typist', 'lead', 'admin', 'stranger'):
        assert call(who, 'GET', doc(private)).status_code == 404, who
        assert call(who, 'POST', doc(private), json={**note, 'parent_document_id': note_id}).status_code == 404
        assert call(who, 'POST', f'{doc(private)}/generate', json={'parent_document_id': note_id}).status_code == 404
        assert call(who, 'GET', f'{doc(private)}/{note_id}/docx').status_code == 404

    # Audit: fixed detail fields, never the document text.
    with app.app_context():
        audit.flush()
        rows = AuditEvent.query.filter_by(recording_id=report_recording).all()
        details = {(row.event, json.dumps(row.details, sort_keys=True)) for row in rows}
        assert ('recording.content.read', '{"part": "document"}') in details
        assert ('recording.edited', '{"fields": ["document"]}') in details
        assert ('recording.reprocessed', '{"kind": "document"}') in details
        assert ('recording.downloaded', '{"format": "docx", "part": "document"}') in details
        assert all(SECRET not in json.dumps(row.details) for row in AuditEvent.query.all())


if __name__ == '__main__':
    _exercise()
