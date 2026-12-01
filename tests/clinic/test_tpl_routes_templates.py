"""TPL-04: recording-type template administration through the real clinic app (guard included).

Synthetic users and templates only.
"""

import io
import json
import os
import subprocess
import sys
from pathlib import Path

from docx import Document
import pytest

from test_wp_v8_assignment_route import ROOT, _client, _user

API = '/api/clinic/v1/admin/recording-templates'
SECRET = 'Synthetische Vorlagenzeile 4711'


@pytest.mark.parametrize('scenario', ['document', 'summary', 'summary_agent_prompt'])
def test_template_admin_routes_through_real_app(tmp_path, scenario):
    env = {**os.environ, 'CLINIC_MODE': '1', 'SPEAKR_SKIP_BACKGROUND_TASKS': 'true', 'PYTHONPATH': str(ROOT),
           'TRANSCRIPTION_BASE_URL': 'http://127.0.0.1:9/v1',
           'SQLALCHEMY_DATABASE_URI': f'sqlite:///{tmp_path / "templates.db"}',
           'UPLOAD_FOLDER': str(tmp_path / 'uploads')}
    result = subprocess.run([sys.executable, str(Path(__file__).resolve()), scenario], cwd=ROOT,
                            env=env, capture_output=True, text=True, timeout=120, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


def _docx():
    buffer = io.BytesIO()
    Document().save(buffer)
    return buffer.getvalue()


def _exercise():
    from src.app import app
    from src.clinic.presets import save_template
    from src.database import db
    from src.init_db import initialize_database
    from src.models import AuditEvent
    from src.services import audit

    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        admin = _user('admin', admin=True)
        user = _user('author')
        system = save_template('Klinik Briefkopf', _docx(), insertion_mark='[[INHALT]]').id
        pool_owned = save_template('Pool Briefkopf', _docx(), scope='pool', scope_id='synthetic-pool').id
        odt = save_template('Klinik ODT', b'synthetic', mime_type='application/vnd.oasis.opendocument.text').id
        db.session.commit()
    (admin_client, admin_csrf), (user_client, user_csrf) = _client(app, admin), _client(app, user)

    def put(kind, body, *, client=admin_client, headers=None):
        return client.put(f'{API}/{kind}', json=body, headers=admin_csrf if headers is None else headers)

    # List: the four types at version 1, letterhead choice only system DOCX.
    listed = admin_client.get(API)
    assert listed.status_code == 200, listed.get_data(as_text=True)
    items = {item['recording_type']: item for item in listed.json['items']}
    assert set(items) == {'bericht', 'sitzung', 'patientengespraech', 'notiz'}
    assert all(item['version'] == 1 and item['letterhead_template_id'] is None for item in items.values())
    assert items['bericht']['label'] == 'Bericht' and '## Anlass' in items['bericht']['markdown']
    assert 'Bitte keine Patientendaten' in items['notiz']['markdown']
    assert [row['id'] for row in listed.json['letterheads']] == [system]

    # Not an admin: 403 on every route, write included.
    for path in (API, f'{API}/bericht/versions', f'{API}/bericht/versions/1'):
        assert user_client.get(path).status_code == 403, path
    body = {'expected_version': 1, 'markdown': f'## Anlass\n{SECRET}\n', 'letterhead_template_id': None}
    assert put('bericht', body, client=user_client, headers=user_csrf).status_code == 403

    # CSRF: the app-wide hook refuses first (400), the handler's own check is 403.
    missing = put('bericht', body, headers={})
    assert missing.status_code == 400 and missing.json['csrf_reason']
    app.config['WTF_CSRF_CHECK_DEFAULT'] = False
    try:
        assert put('bericht', body, headers={}).status_code == 403
    finally:
        app.config['WTF_CSRF_CHECK_DEFAULT'] = True

    # Content, letterhead and type checks.
    html = put('bericht', {**body, 'markdown': '## Anlass\n<script>x</script>\n'})
    assert html.status_code == 422 and html.json['error'] == 'invalid_markdown' and html.json['line'] == 2
    for letterhead in ('00000000-0000-0000-0000-000000000000', pool_owned, odt, 7):
        refused = put('bericht', {**body, 'letterhead_template_id': letterhead})
        assert refused.status_code == 422 and refused.json['error'] == 'unknown_letterhead', letterhead
    assert put('unbekannt', body).status_code == 400
    assert put('bericht', {**body, 'actor': admin}).status_code == 400

    # Save: a new version; a stale expected version is 409; nothing is changed in place.
    saved = put('bericht', {**body, 'letterhead_template_id': system})
    assert saved.status_code == 200, saved.get_data(as_text=True)
    assert saved.json['version'] == 2 and saved.json['letterhead_name'] == 'Klinik Briefkopf'
    assert saved.json['updated_by'] == 'Admin'
    stale = put('bericht', body)
    assert stale.status_code == 409 and stale.json['error'] == 'stale_version'
    versions = admin_client.get(f'{API}/bericht/versions').json['items']
    assert [row['version'] for row in versions] == [2, 1]
    old = admin_client.get(f'{API}/bericht/versions/1')
    assert old.status_code == 200 and '## Anlass' in old.json['markdown'] and SECRET not in old.json['markdown']
    assert admin_client.get(f'{API}/bericht/versions/99').status_code == 404
    # Back to version 1 = save it as version 3.
    restored = put('bericht', {'expected_version': 2, 'markdown': old.json['markdown'],
                               'letterhead_template_id': None})
    assert restored.status_code == 200 and restored.json['version'] == 3
    assert admin_client.get(API).json['items'][0]['version'] == 3

    # Audit: the existing admin settings event with version numbers, never the text.
    with app.app_context():
        audit.flush()
        rows = AuditEvent.query.filter_by(event='admin.setting.changed').all()
        assert sorted((row.details['old'], row.details['new']) for row in rows) == [(1, 2), (2, 3)]
        assert all(row.details == {'key': 'recording_template.bericht', 'old': row.details['old'],
                                   'new': row.details['new']} and row.actor_user_id == admin for row in rows)
        assert all(SECRET not in json.dumps(row.details) for row in AuditEvent.query.all())


def _exercise_summary():
    from src.app import app
    from src.database import db
    from src.init_db import initialize_database

    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        admin = _user('admin', admin=True)
        db.session.commit()
    client, headers = _client(app, admin)
    path = f'{API}/sitzung'
    response = client.get(f'{path}/versions/1')
    assert response.status_code == 200, response.get_data(as_text=True)
    old = response.json
    assert old['summary_markdown'] is None
    assert '### Beschlüsse' in old['default_summary_markdown']
    body = {'expected_version': 1, 'markdown': old['markdown'], 'letterhead_template_id': None}
    for value, status in (([], 422), (' \n', 422), ('x\x00', 422), ('x' * 8001, 413)):
        refused = client.put(path, json={**body, 'summary_markdown': value}, headers=headers)
        assert refused.status_code == status
        assert refused.json['code'] == (
            'summary_markdown_too_large' if status == 413 else 'invalid_summary_markdown')

    saved = client.put(path, json={**body, 'summary_markdown': f'### {SECRET}\r\nText  '}, headers=headers)
    assert saved.status_code == 200, saved.get_data(as_text=True)
    assert saved.json['version'] == 2 and saved.json['markdown'] == old['markdown']
    assert saved.json['summary_markdown'] == f'### {SECRET}\nText'
    assert client.get(f'{path}/versions/1').json == old

    compatible = client.put(path, json={**body, 'expected_version': 2}, headers=headers)
    assert compatible.status_code == 200 and compatible.json['version'] == 3
    assert compatible.json['summary_markdown'] == saved.json['summary_markdown']

    restored = client.put(path, json={**body, 'expected_version': 3, 'summary_markdown': None}, headers=headers)
    assert restored.status_code == 200 and restored.json['version'] == 4
    assert restored.json['summary_markdown'] is None
    assert restored.json['default_summary_markdown'] == old['default_summary_markdown']
    assert client.get(f'{path}/versions/2').json == saved.json


def _exercise_summary_agent_prompt():
    from src.app import app
    from src.clinic.prompts import CLINIC_DEFAULT_SUMMARY_AGENT_PROMPT, SUMMARY_AGENT_PROMPT_KEY
    from src.database import db
    from src.init_db import initialize_database
    from src.models import AuditEvent

    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        admin, author = _user('admin', admin=True), _user('author')
        db.session.commit()
    client, headers = _client(app, admin)
    other, other_headers = _client(app, author)
    path = f'{API}/summary-agent-prompt'
    body = {'prompt': SECRET}

    def current():
        listed = client.get(API).json
        assert listed['default_summary_agent_prompt'] == CLINIC_DEFAULT_SUMMARY_AGENT_PROMPT
        return listed['summary_agent_prompt']

    assert current() == CLINIC_DEFAULT_SUMMARY_AGENT_PROMPT
    assert other.put(path, json=body, headers=other_headers).status_code == 403
    assert client.put(path, json=body).status_code == 400
    app.config['WTF_CSRF_CHECK_DEFAULT'] = False
    try:
        assert client.put(path, json=body).status_code == 403
    finally:
        app.config['WTF_CSRF_CHECK_DEFAULT'] = True
    for value, status in (([], 422), (' \n', 422), ('x\x00', 422), ('\ud800', 422), ('x' * 8001, 413)):
        assert client.put(path, json={'prompt': value}, headers=headers).status_code == status
    assert current() == CLINIC_DEFAULT_SUMMARY_AGENT_PROMPT
    saved = client.put(path, json=body, headers=headers)
    assert saved.status_code == 200 and saved.json['summary_agent_prompt'] == current() == SECRET
    generic = client.post('/admin/settings', json={'key': SUMMARY_AGENT_PROMPT_KEY, 'value': 'x' * 8001},
                          headers=headers)
    assert generic.status_code == 400 and generic.json['error'] == 'use_recording_templates_api'
    assert SUMMARY_AGENT_PROMPT_KEY not in {row['key'] for row in client.get('/admin/settings').json}
    restored = client.put(path, json={'prompt': None}, headers=headers)
    assert restored.status_code == 200
    assert restored.json['summary_agent_prompt'] == current() == CLINIC_DEFAULT_SUMMARY_AGENT_PROMPT
    with app.app_context():
        rows = AuditEvent.query.filter_by(event='admin.setting.changed').all()
        assert [row.details for row in rows] == [{'key': SUMMARY_AGENT_PROMPT_KEY}] * 2


if __name__ == '__main__':
    {'document': _exercise, 'summary': _exercise_summary,
     'summary_agent_prompt': _exercise_summary_agent_prompt}[sys.argv[1]]()
