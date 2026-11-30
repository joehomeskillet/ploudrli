"""Synthetic checks against the production clinic route registrations and shell."""

import hashlib
import io
import os
import subprocess
import sys
import wave
from datetime import datetime
from pathlib import Path

import pytest

from test_wp_v8_shell_nav import _launch, _login, live_server  # noqa: F401 (fixture)


ROOT = Path(__file__).resolve().parents[2]
PREFIX = "/api/clinic/v1"
CAPABILITY = PREFIX + "/offline-web/capability"
TEST_SCRIPT = (
    'import runpy, sys; runpy.run_path(sys.argv[1])[sys.argv[2]](sys.argv[3])'
)


def _run(tmp_path, check, *, clinic=True):
    env = {
        **os.environ,
        "CLINIC_MODE": "1" if clinic else "0",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'app.db'}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "CLINIC_ORIGINALS_ROOT": str(tmp_path / "originals"),
        "DISABLE_VOICE_EMBEDDING_CHECK": "true",
        "ENABLE_AUTO_PROCESSING": "false",
        "RATELIMIT_ENABLED": "false",
        "SPEAKR_SKIP_BACKGROUND_TASKS": "true",
        "PYTHONPATH": str(ROOT / "tests/clinic"),
    }
    result = subprocess.run(
        [sys.executable, "-c", TEST_SCRIPT, __file__, check, str(tmp_path)],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stderr[-6000:]


def _scene(tmp, media=None):
    from src.app import app, db
    from src.clinic import audio_revisions, workflow
    from src.clinic.models import ClinicDictation, ClinicOriginal
    from src.clinic.pools import ClinicAuthorPool
    from src.init_db import initialize_database
    from src.models import Recording, User

    storage_key = "clinic/originals/v1/synthetic"
    original_path = Path(tmp, "originals", storage_key)
    original_path.parent.mkdir(parents=True)
    if media is None:
        with wave.open(str(original_path), "wb") as writer:
            writer.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            writer.writeframes(b"\x01\x00\x02\x00" * 8000)
    else:
        original_path.write_bytes(media.read_bytes())
    audio = original_path.read_bytes()

    with app.app_context():
        initialize_database(app)
        owner = User(username="v8152_owner", email="v8152_owner@example.invalid", password="x")
        stranger = User(username="v8152_other", email="v8152_other@example.invalid", password="x")
        db.session.add_all([owner, stranger])
        db.session.flush()
        pool = ClinicAuthorPool(name="Synthetic pool", created_by=owner.id)
        db.session.add(pool)
        db.session.flush()
        ids = []
        for day, status in enumerate((workflow.DRAFT, workflow.TO_ARCHIVE), start=1):
            rec = Recording(user_id=owner.id, title="Synthetic", status="COMPLETED",
                            original_filename="synthetic.wav", meeting_date=datetime(2026, 11, day),
                            is_archived=True)
            db.session.add(rec)
            db.session.flush()
            item = ClinicDictation(recording_id=rec.id, author_user_id=owner.id, pool_id=pool.id)
            db.session.add(item)
            db.session.flush()
            db.session.add(workflow.ClinicWorkflowDictation(
                id=item.id, author_user_id=owner.id, pool_id=pool.id, status=status))
            ids.append(item.id)
        original = ClinicOriginal(dictation_id=ids[0], content_hash=hashlib.sha256(audio).hexdigest(),
                                  size_bytes=len(audio), storage_key=storage_key, receipt="{}",
                                  origin_ref="synthetic")
        db.session.add(original)
        db.session.flush()
        audio_revisions.init_audio_revision(db.session.get(ClinicDictation, ids[0]), original, 1000)
        db.session.commit()
        clients = []
        for user in (owner, stranger):
            client = app.test_client()
            with client.session_transaction() as session:
                session.update(_user_id=user.get_id(), _fresh=True)
            clients.append(client)
    return (*clients, *ids)


def _check_audio(tmp):
    owner, stranger, active, _archived = _scene(tmp)
    url = f"{PREFIX}/dictations/{active}/audio/derived"
    full = owner.get(url)
    assert full.status_code == 200
    assert full.mimetype == "audio/wav"
    assert full.headers.get("Accept-Ranges") == "bytes"
    length = len(full.data)
    for spec, start, end in (("bytes=2-7", 2, 7), ("bytes=44-", 44, length - 1),
                             ("bytes=-8", length - 8, length - 1)):
        partial = owner.get(url, headers={"Range": spec, "If-Range": full.headers["ETag"]})
        assert partial.status_code == 206, partial.status_code
        assert partial.data == full.data[start:end + 1]
        assert partial.content_length == end - start + 1
        assert partial.headers["Content-Range"] == f"bytes {start}-{end}/{length}"
        for header in ("ETag", "X-Audio-Revision", "Content-Type", "Cache-Control"):
            assert partial.headers[header] == full.headers[header]
    assert "no-store" in full.headers["Cache-Control"]
    fallback = owner.get(url, headers={"Range": "bytes=2-7", "If-Range": '"old"'})
    assert (fallback.status_code, fallback.data) == (200, full.data)
    invalid = owner.get(url, headers={"Range": f"bytes={length}-"})
    assert invalid.status_code == 416
    assert invalid.headers["Content-Range"] == f"bytes */{length}"
    denied = stranger.get(url, headers={"Range": "bytes=2-7"})
    assert denied.status_code == 404
    assert "Content-Range" not in denied.headers


def _check_legacy_container(tmp):
    from src.app import app, db
    from src.clinic.audio_revisions import current_audio_revision
    from src.clinic.models import ClinicDictation, ClinicOriginal

    media, = Path(tmp).glob('legacy.*')
    owner, stranger, active, _archived = _scene(tmp, media)
    with app.app_context():
        revision_id = current_audio_revision(db.session.get(ClinicDictation, active)).id
        original = ClinicOriginal.query.filter_by(dictation_id=active).one()
        stored = Path(tmp, 'originals', original.storage_key)
        original_hash = original.content_hash

    url = f'{PREFIX}/dictations/{active}/audio/derived?audio_revision_id={revision_id}'
    full = owner.get(url)
    assert full.status_code == 200
    assert full.mimetype == 'audio/wav'
    assert full.headers['X-Audio-Revision'] == revision_id
    with wave.open(io.BytesIO(full.data), 'rb') as audio:
        assert (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) == (1, 2, 16000)
        assert audio.getnframes() == 16000
        assert any(audio.readframes(16000))

    partial = owner.get(url, headers={'Range': 'bytes=44-87', 'If-Range': full.headers['ETag']})
    assert partial.status_code == 206
    assert partial.data == full.data[44:88]
    assert partial.headers['X-Audio-Revision'] == revision_id
    denied = stranger.get(url, headers={'Range': 'bytes=44-87'})
    assert denied.status_code == 404
    assert 'Content-Range' not in denied.headers
    assert hashlib.sha256(stored.read_bytes()).hexdigest() == original_hash


def _check_archive(tmp):
    owner, stranger, active, archived = _scene(tmp)
    recordings = PREFIX + "/recordings"
    archive = recordings + "?status=zu_archivieren"
    worklist = PREFIX + "/worklist/rows?page_size=1"

    def read(client, url):
        response = client.get(url)
        assert response.status_code == 200
        return response.json

    listing = read(owner, recordings + "?limit=1")
    assert [item["dictation_id"] for item in listing["items"]] == [active], listing
    assert listing["next_cursor"] is None
    work = read(owner, worklist)
    assert work["total"] == 1
    assert [item["dictation_id"] for item in work["items"]] == [active]
    assert [item["dictation_id"] for item in read(owner, archive)["items"]] == [archived]
    assert read(stranger, archive)["items"] == []


def _check_offline(tmp):
    from src.app import app
    from src.clinic.config import dev_defaults

    owner, *_ = _scene(tmp)
    assert app.test_client().get(CAPABILITY).status_code == 401
    response = owner.get(CAPABILITY)
    assert response.status_code == 200
    assert response.json["available"] is False
    assert "nicht freigegeben" in response.json["message"]
    assert set(response.json) == {"available", "message"}
    assert response.headers["Cache-Control"] == "no-store"
    assert owner.get(CAPABILITY, headers={"X-Offline-Previous-Version": "1"}).status_code == 400
    dev_defaults()["web_client"]["managed_offline_enabled"] = True
    hinted = owner.get(CAPABILITY + "?profile=managed_web_offline", headers={
        "X-Clinic-Channel": "managed_web_offline",
        "X-Offline-Previous-Version": "1",
        "X-Offline-Previous-Browser-Id": "synthetic-browser",
        "X-Offline-Previous-Account-Version": "synthetic-account-version",
    })
    assert hinted.status_code == 200 and hinted.json == response.json


def _check_without_flag(_tmp):
    from src.app import app

    # SA-29: the offline capability mounts at every start; anonymous callers are refused.
    assert any(rule.rule == CAPABILITY for rule in app.url_map.iter_rules())
    assert app.test_client().get(CAPABILITY).status_code in (302, 401, 403)


def test_derived_audio_byte_ranges(tmp_path):
    _run(tmp_path, "_check_audio")


@pytest.mark.parametrize(('ext', 'video_codec', 'audio_codec'), [
    ('mp4', 'mpeg4', 'aac'), ('webm', 'libvpx', 'libopus'),
])
def test_legacy_video_container_plays_as_revision_audio(tmp_path, ext, video_codec, audio_codec):
    subprocess.run([
        'ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i', 'color=s=32x32:d=1.2',
        '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=48000:duration=1.2',
        '-map', '0:v:0', '-map', '1:a:0', '-c:v', video_codec, '-c:a', audio_codec,
        str(tmp_path / f'legacy.{ext}'),
    ], check=True, timeout=30)
    _run(tmp_path, '_check_legacy_container')


def test_archive_is_excluded_before_active_list_pagination(tmp_path):
    _run(tmp_path, "_check_archive")


def test_offline_capability_is_session_bound_and_denied(tmp_path):
    _run(tmp_path, "_check_offline")


def test_offline_capability_is_registered_without_the_legacy_flag(tmp_path):
    _run(tmp_path, "_check_without_flag", clinic=False)


@pytest.mark.parametrize("width,height", [(1280, 720)])
def test_shell_limits_aufnahmen_and_explains_offline_denial(live_server, width, height):
    from playwright.sync_api import expect, sync_playwright

    base, _ = live_server
    with sync_playwright() as playwright:
        browser = _launch(playwright)
        try:
            page = _login(browser, base, width, height)
            page.goto(base + "/#/aufnahmen")
            page.locator(".app-loading-overlay").first.wait_for(state="detached", timeout=30000)
            status = page.get_by_test_id("filter-status")
            expect(status.locator('option[value="neu_angelegt"]')).to_have_count(1)
            expect(status.locator('option[value="zu_archivieren"]')).to_have_count(0)
            page.locator("[data-user-menu-toggle]").first.click()
            page.get_by_test_id("nav-clinic-offline").click()
            offline = page.locator(".clinic-offline")
            expect(offline.get_by_test_id("notice")).to_have_text(
                "Für dieses Gerät sind lokale Entwürfe gesperrt. Gespeicherte Diktate finden Sie in der Arbeitsliste."
            )
            drafts = offline.get_by_role("region", name="Lokale Entwürfe", exact=True)
            expect(drafts.get_by_test_id("drafts-unavailable")).to_be_visible()
            expect(drafts.get_by_role("table")).to_have_count(0)
            expect(offline.get_by_test_id("unlock")).to_have_count(0)
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()


def test_rendered_pages_show_ploudrli(live_server):
    """SA-34: the sign-in footer, the app title and the account tab footer say Ploudrli."""
    from playwright.sync_api import expect, sync_playwright

    base, _ = live_server
    with sync_playwright() as playwright:
        browser = _launch(playwright)
        try:
            anonymous = browser.new_page()
            anonymous.goto(base + "/login")
            expect(anonymous.locator("footer.footerline")).to_contain_text("Ploudrli ©")
            assert "Speakr" not in anonymous.locator("footer.footerline").inner_text()
            page = _login(browser, base, 1280, 720)
            assert page.title() == "Ploudrli"
            page.goto(base + "/account")
            page.wait_for_function(
                "getComputedStyle(document.documentElement).getPropertyValue('--footer-version-text')"
                ".includes('Ploudrli')", timeout=20000)
            footer = page.evaluate(
                "getComputedStyle(document.documentElement).getPropertyValue('--footer-version-text')")
            assert "Speakr" not in footer, footer
            assert not page.js_errors, page.js_errors
        finally:
            browser.close()


def _check_oversized_suffix(tmp):
    owner, _stranger, active, _archived = _scene(tmp)
    url = f"{PREFIX}/dictations/{active}/audio/derived"
    full = owner.get(url)
    assert full.status_code == 200
    size = len(full.data)
    headers = {"Range": f"bytes=-{size + 1}", "If-Range": full.headers["ETag"]}
    partial = owner.get(url, headers=headers)
    assert partial.status_code == 206
    assert partial.headers["Content-Range"] == f"bytes 0-{size - 1}/{size}"
    assert partial.data == full.data
    headers["If-Range"] = '"old"'
    assert owner.get(url, headers=headers).status_code == 200


def test_derived_audio_suffix_longer_than_wav(tmp_path):
    _run(tmp_path, "_check_oversized_suffix")
