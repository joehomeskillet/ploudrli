"""Normal author entry, real editor lease, registered reprocess route and persisted queue.

Synthetic audio and isolated SQLite only; queue workers and all background tasks
stay disabled. This proves queue acceptance, not ASR execution.

The Speakr reprocess-modal overlay was removed as unreachable ballast; clinic
repeat uses clinic-dialog (repeat-open / repeat-confirm).
"""
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import test_wp_mount_correction as mount


@pytest.fixture(scope="module")
def repeat_server(tmp_path_factory):
    yield from _repeat_server(tmp_path_factory)


def _repeat_server(tmp_path_factory, clinic=True):
    seed = '''
from io import BytesIO
from hashlib import sha256
from pathlib import Path
import os, wave
audio_buffer = BytesIO()
with wave.open(audio_buffer, 'wb') as wav:
    wav.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
    wav.writeframes(b'\\x01\\x00' * 64000)
audio_bytes = audio_buffer.getvalue()
'''
    server = mount.SERVER.replace('with app.app_context():', seed + '\nwith app.app_context():', 1)
    if not clinic:
        # Normal upstream login uses bcrypt; the clinic fixture uses Argon2.
        server = server.replace('from src.app import app, db', 'from src.app import app, db\nfrom flask_bcrypt import generate_password_hash')
        server = server.replace('identity.hash_password(password)', "generate_password_hash(password).decode('utf-8')")
    server = server.replace('content_hash="o" * 64, size_bytes=1000',
                            'content_hash=sha256(audio_bytes).hexdigest(), size_bytes=len(audio_bytes)')
    server = server.replace('    dictation_id = dic.id', '''
    source = Path(app.config['UPLOAD_FOLDER']) / 'repeat.wav'
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(audio_bytes)
    rec.audio_path = str(source)
    rec.transcription = 'Anamnese Husten seit drei Tagen.'
    media = Path(os.environ['CLINIC_ORIGINALS_ROOT']) / original.storage_key
    media.parent.mkdir(parents=True, exist_ok=True)
    media.write_bytes(audio_bytes)
    db.session.commit()
    dictation_id = dic.id''')
    original_env = mount._env
    scene = {}

    def env(path, _clinic):
        result = original_env(path, clinic)
        scene['url'] = result['SQLALCHEMY_DATABASE_URI']
        return {**result, 'SPEAKR_SKIP_BACKGROUND_TASKS': 'true',
                'CLINIC_ORIGINALS_ROOT': str(path / 'originals'),
                'CLINIC_MODE': '1' if clinic else '0', 'CLINIC_ASR_PROMPTS_ENABLED': '1',
                'TRANSCRIPTION_CONNECTOR': 'asr_endpoint', 'ASR_BASE_URL': 'http://127.0.0.1:9'}

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(mount, 'SERVER', server)
        patch.setattr(mount, '_env', env)
        for base, did in mount.live_server.__wrapped__(tmp_path_factory):
            engine = create_engine(scene['url'])
            try:
                yield base, did, engine
            finally:
                engine.dispose()


def test_author_normal_entry_repeat_uses_established_generation_and_rejection_is_truthful(repeat_server, tmp_path):
    from src.models import ProcessingJob

    base, did, engine = repeat_server
    artifacts = Path(os.environ.get('REPEAT_UI_ARTIFACT_DIR', tmp_path))
    artifacts.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = mount._launch(playwright)
        try:
            page = mount._login(browser, base, 'author213@local.test')
            with Session(engine) as session:
                assert session.query(ProcessingJob).filter_by(job_type='reprocess_transcription').count() == 0
            page.get_by_test_id('open-link').first.click()
            expect(page.get_by_test_id('clinic-correction-view')).to_be_visible()
            page.locator('[data-context-toggle=options]').click()
            expect(page.get_by_test_id('text')).to_be_editable()
            page.locator('[data-action=release]').click()
            expect(page.get_by_test_id('repeat-open')).to_be_disabled()
            mount._dismiss_session_review(page, page.locator('[data-action=acquire]:enabled'))
            # Establish two real generations through the existing edit controls.
            page.locator('[data-action=acquire]').click()
            expect(page.get_by_test_id('text')).to_be_editable()
            page.locator('[data-action=release]').click()
            expect(page.get_by_test_id('text')).not_to_be_editable()
            mount._dismiss_session_review(page, page.locator('[data-action=acquire]:enabled'))
            with page.expect_response(lambda r: r.url.endswith('/leases') and r.request.method == 'POST') as held:
                page.locator('[data-action=acquire]').click()
            generation = held.value.json()['generation']
            assert generation > 1
            expect(page.get_by_test_id('repeat-open')).to_be_enabled()
            page.get_by_test_id('repeat-open').click()
            for width, height in [(1440, 900)]:
                page.set_viewport_size({'width': width, 'height': height})
                expect(page.get_by_test_id('repeat-confirm')).to_be_visible()
                page.screenshot(path=str(artifacts / f'repeat-confirm-{width}.png'), full_page=True)
            page.set_viewport_size({'width': 1440, 'height': 900})
            page.get_by_role('button', name='Abbrechen', exact=True).click()
            with Session(engine) as session:
                assert session.query(ProcessingJob).filter_by(job_type='reprocess_transcription').count() == 0
            page.get_by_test_id('repeat-open').click()
            with page.expect_response(lambda r: r.url.endswith('/reprocess_transcription')) as queued:
                page.get_by_test_id('repeat-confirm').click()
            assert queued.value.status == 200, queued.value.text()
            assert queued.value.request.post_data_json == {'lease_generation': generation}
            assert queued.value.json()['success'] is True
            expect(page.get_by_test_id('repeat-result')).to_have_attribute('data-state', 'queued')
            expect(page.get_by_test_id('repeat-open')).to_be_disabled()
            with Session(engine) as session:
                job = session.query(ProcessingJob).filter_by(job_type='reprocess_transcription').one()
                assert job.status == 'queued'
                assert queued.value.request.url.endswith(f'/recording/{job.recording_id}/reprocess_transcription')
            # Re-enter normally: an already queued recording is rejected by the registered route.
            page.get_by_test_id('drawer-close').click()
            page.get_by_test_id('clinic-correction-back').click()
            mount._dismiss_session_review(page, page.get_by_test_id('open-link').first)
            page.get_by_test_id('open-link').first.click()
            expect(page.get_by_test_id('text')).to_be_editable()
            page.locator('[data-context-toggle=options]').click()
            page.get_by_test_id('repeat-open').click()
            with page.expect_response(lambda r: r.url.endswith('/reprocess_transcription')) as rejected:
                page.get_by_test_id('repeat-confirm').click()
            assert rejected.value.status == 400, rejected.value.text()
            expect(page.get_by_test_id('repeat-result')).to_have_attribute('data-state', 'error')
            expect(page.get_by_test_id('repeat-result')).not_to_contain_text('Warteschlange hinzugefügt')
            with Session(engine) as session:
                assert session.query(ProcessingJob).filter_by(job_type='reprocess_transcription').count() == 1
            page.screenshot(path=str(artifacts / 'repeat-rejected.png'), full_page=True)
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()
