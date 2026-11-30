"""FX-PHONE-FALLBACK (Q-PHONE-FALLBACK, owner 2026-11-30): phone reports fall back to the author-pool route.

Without a stored Standard-Sekretariat the recording preflight names the author-pool route, and a send with
the shown version reaches it like the desktop «Geht an: …» target. With a stored default nothing changes.
Without any route the preflight keeps the draft-only answer.
"""

import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from src.clinic import pools, recipient_defaults, workflow
from src.database import db
from test_wp_mount_correction import _env
from test_wp_v8_assignment_route import ROOT, _client, _staff_pool, _user
from test_wp_v8_send_route import _draft

API = '/api/clinic/v1'
PREFLIGHT = f'{API}/recording-takes/preflight'


def test_phone_pool_fallback(tmp_path: Path) -> None:
    env = {**_env(tmp_path, True), 'PYTHONPATH': str(ROOT), 'SPEAKR_SKIP_BACKGROUND_TASKS': 'true',
           'TRANSCRIPTION_BASE_URL': 'http://127.0.0.1:9/v1', 'LOG_LEVEL': 'WARNING'}
    result = subprocess.run([sys.executable, __file__], cwd=ROOT, env=env,
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr


def _exercise() -> None:
    from src.app import app
    from src.init_db import initialize_database

    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        admin = _user('admin', admin=True)
        author, typist = _user('author'), _user('typist')
        pool = pools.create_author_pool('Autoren', actor_id=admin).id
        pools.add_author_member(pool, author, actor_id=admin)
        unrouted, fallback, configured = (_draft(author, pool) for _ in range(3))
        db.session.commit()

    client, csrf = _client(app, author)

    def send(target: str, version: int):
        # The phone sends exactly this body: the take's version and no override.
        return client.post(f'{API}/dictations/{target}/send', json={'expected_version': version}, headers={
            **csrf, 'Idempotency-Key': str(uuid4()), 'If-Match': f'"{target}:0"',
        })

    # No route at all: draft only, no pool route promised to the phone.
    assert client.get(PREFLIGHT).json == {'routable': False, 'can_save_report': True}
    assert send(unrouted, 0).json['code'] == 'NO_STAFF_POOL'

    with app.app_context():
        staff = _staff_pool(admin, 'Schreibdienst Bern', [(typist, 'member')])
        pools.link_staff_pool(pool, staff, actor_id=admin)
        db.session.commit()

    # No stored default: the phone is told the author-pool route and sends there.
    preflight = client.get(PREFLIGHT).json
    assert preflight['routable'] is True, preflight
    assert preflight['pool_route'] == {'names': ['Schreibdienst Bern'], 'version': 0}, preflight
    assert 'default_secretariat' not in preflight, preflight
    preview = client.get(f'{API}/dictations/{fallback}/send-preview').json
    assert preview['default_version'] == 0 and preview['default_label'], preview
    assert isinstance(preview['default_audience'], list), preview
    sent = send(fallback, 0)
    assert sent.status_code == 200, sent.json
    assert sent.json['routing_target']['label'] == preview['default_label'], sent.json
    with app.app_context():
        row = db.session.get(workflow.ClinicWorkflowDictation, fallback)
        assert row.status != workflow.DRAFT
        target = workflow.read_routing_target(row)
        assert target.mode == 'all_eligible' and typist in target.recipient_user_ids

    # A stored default stays the phone target; no pool route is offered beside it.
    with app.app_context():
        recipient_defaults.set_default(author, 'staff_pool', actor_id=author, expected_version=0, target_ids=[staff])
    preflight = client.get(PREFLIGHT).json
    assert preflight['default_secretariat'] == {'names': ['Schreibdienst Bern'], 'version': 1}, preflight
    assert 'pool_route' not in preflight, preflight
    assert send(configured, 0).json['code'] == 'STALE_VERSION'
    sent = send(configured, 1)
    assert sent.status_code == 200, sent.json
    with app.app_context():
        row = db.session.get(workflow.ClinicWorkflowDictation, configured)
        assert workflow.read_routing_target(row).mode == 'staff_pool'


if __name__ == '__main__':
    _exercise()
