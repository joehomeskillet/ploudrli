"""X4-024: a ``.sdict`` round trip keeps the audio anchors of the matching audio version.

Real Flask app, throwaway SQLite, synthetic users and audio, real Chromium. Three audio
passages are told apart by their constant sample value, so a wrong anchor is audible here.
"""

from __future__ import annotations

import io
import struct
import unicodedata
import uuid
import wave
import zipfile

import pytest
from playwright.sync_api import sync_playwright

import test_wp_mount_correction as mount

AUTHOR = "author213@local.test"
# The first line is stored decomposed in the rich text snapshot: raw and NFC offsets differ.
LINES = (unicodedata.normalize("NFD", "😀🩺 Ärztin prüft."), "Plan bleibt über Nacht.", "Befund 👩‍⚕️ Ödem links.")
LEVELS = (3000, 6000, 9000)

SEED = r'''
    from src.clinic.correction import link_asr_segments
    author = User.query.filter_by(email='author213@local.test').one()
    lines = __LINES__
    media = b''.join(struct.pack('<h', level) * 32000 for level in (3000, 6000, 9000))
    recording = Recording(user_id=author.id, title='Unicode Anker', status='COMPLETED', original_filename='u.wav')
    own = ClinicAuthorPool(name='Unicode Autoren', created_by=admin.id)
    db.session.add_all([recording, own])
    db.session.flush()
    db.session.add(ClinicAuthorPoolMember(pool_id=own.id, user_id=author.id, created_by=admin.id))
    draft = ClinicDictation(recording_id=recording.id, author_user_id=author.id, pool_id=own.id, version_counter=0)
    db.session.add(draft)
    db.session.flush()
    key = 'orig/' + uuid.uuid4().hex
    file = Path(originals_root(app), key)
    file.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(file), 'wb') as wav:
        wav.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
        wav.writeframes(media)
    data = file.read_bytes()
    source = ClinicOriginal(dictation_id=draft.id, content_hash=hashlib.sha256(data).hexdigest(),
                            size_bytes=len(data), storage_key=key, receipt='stored', origin_ref='device:synthetic')
    db.session.add(source)
    db.session.flush()
    asr = add_asr_revision(draft, source, '\n'.join(lines), 'model:synthetic')
    init_audio_revision(draft, source, 6000)
    link_asr_segments(draft, asr, [dict(text=line, start=2 * i, end=2 * i + 2) for i, line in enumerate(lines)])
    db.session.add(workflow.ClinicWorkflowDictation(
        id=draft.id, author_user_id=author.id, pool_id=own.id, status=workflow.DRAFT, audio_seconds=6))
    db.session.commit()
    pools.allow(author.id, 'own', actor_id=admin.id, actions=('play', 'edit', 'export'))
    dictation_id = draft.id
'''.replace("__LINES__", ascii(LINES))

# Same-origin requests from the logged-in page, with its CSRF token.
API = """async ({path, body, headers}) => {
    const token = document.querySelector('meta[name="csrf-token"]').content;
    const sent = {'X-CSRFToken': token, ...headers};
    if (body !== null) sent['Content-Type'] = 'application/json';
    const response = await fetch(path, {method: body === null ? 'GET' : 'POST', headers: sent, cache: 'no-store',
        body: body === null ? undefined : JSON.stringify(body)});
    return {status: response.status, json: await response.json()};
}"""

ROUND_TRIP = """async ({path, version, key}) => {
    const token = document.querySelector('meta[name="csrf-token"]').content;
    const file = await (await fetch(path + '/export?format=sdict')).blob();
    const response = await fetch(path + '/import?format=sdict', {method: 'POST', body: file,
        headers: {'X-CSRFToken': token, 'If-Match': '"' + version + '"', 'Idempotency-Key': key}});
    return {status: response.status, json: await response.json()};
}"""


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as playwright:
        instance = playwright.chromium.launch(args=["--no-sandbox"])
        try:
            yield instance
        finally:
            instance.close()


@pytest.fixture
def anchor_app(tmp_path, monkeypatch):
    monkeypatch.setenv("CLINIC_ORIGINALS_ROOT", str(tmp_path / "originals"))
    monkeypatch.setenv("SPEAKR_SKIP_BACKGROUND_TASKS", "true")
    source = mount.SERVER.replace("\nserver = make_server", SEED + "\nserver = make_server")
    with mount._live_correction_server(tmp_path, source) as server:
        yield server


def _api(page, path, body=None, headers=None):
    return page.evaluate(API, {"path": path, "body": body, "headers": headers or {}})


def _reorder(page, path):
    """Anchor the three paragraphs in a rich text snapshot, then move the last one to the top."""

    def save(order, anchor, version, **extra):
        opened = _api(page, path)["json"]
        nodes = [{"id": f"p{i}", "kind": "paragraph", "level": 0, "runs": [{
            "id": f"r{i}", "text": LINES[i], "bold": i == 0, "italic": False, "underline": False,
            "audio_anchor_id": anchor[i]}]} for i in order]
        body = dict(text="\n".join(LINES[i] for i in order), audio_position_ms=0,
                    lease_generation=int(opened["etag"].rstrip('"').rsplit(".g", 1)[1]),
                    expected_text_revision_id=opened["text_revision_id"], expected_document_version=version,
                    document={"schema_version": 1, "nodes": nodes}, **extra)
        if opened["state"]:
            body["expected_state_version"] = opened["state"]["version"]
        answer = _api(page, path + "/save", body, {"If-Match": opened["etag"], "Idempotency-Key": str(uuid.uuid4())})
        assert answer["status"] == 200, answer
        return answer["json"]

    anchor = [link["id"] for link in sorted(_api(page, path)["json"]["links"], key=lambda link: link["text_start"])]
    first = save((0, 1, 2), anchor, 0)

    def starts(order):
        found, position = {}, 0
        for index in order:
            found[index], position = position, position + len(LINES[index]) + 1
        return found

    order = (2, 0, 1)
    old, new = starts((0, 1, 2)), starts(order)
    save(order, anchor, first["document_version"], move_map=[dict(
        segment_id=f"r{i}", old_start=old[i], old_end=old[i] + len(LINES[i]),
        new_start=new[i], new_end=new[i] + len(LINES[i])) for i in order])


def _anchors(page, base, did):
    """Every offered link names one whole paragraph and plays that paragraph's own audio."""
    data = _api(page, f"/api/clinic/v1/dictations/{did}/correction")["json"]
    response = page.request.get(f"{base}/api/clinic/v1/dictations/{did}/audio/derived")
    assert response.ok, response.text()
    audio = response.body()
    expected = {unicodedata.normalize("NFC", line): level for line, level in zip(LINES, LEVELS)}
    text = data["text"].encode("utf-16-le")
    seen = {}
    for link in data["links"]:
        passage = text[2 * link["text_start"]:2 * link["text_end"]].decode("utf-16-le")
        with wave.open(io.BytesIO(audio), "rb") as wav:
            rate = wav.getframerate()
            wav.setpos((link["audio_start_ms"] + 20) * rate // 1000)
            raw = wav.readframes((link["audio_end_ms"] - link["audio_start_ms"] - 40) * rate // 1000)
        assert {value for (value,) in struct.iter_unpack("<h", raw)} == {expected[passage]}, (passage, link)
        seen[passage] = (link["audio_start_ms"], link["audio_end_ms"])
    return data, seen


def test_x4_024_sdict_reload_keeps_audio_anchors(browser, anchor_app):
    base, did = anchor_app
    page = mount._login(browser, base, AUTHOR)
    try:
        page.goto(f"{base}/#/diktat/{did}")
        page.get_by_test_id("text").wait_for()
        correction = f"/api/clinic/v1/dictations/{did}/correction"
        _reorder(page, correction)
        _, before = _anchors(page, base, did)
        assert len(before) == 3
        bundles = f"/api/clinic/v1/bundles/{did}"
        # Twice: the imported revision must export its anchors again.
        for _ in range(2):
            version = _api(page, correction)["json"]["bundle_version"]
            imported = page.evaluate(ROUND_TRIP, {"path": bundles, "version": version, "key": str(uuid.uuid4())})
            assert imported["status"] == 200, imported
            data, after = _anchors(page, base, did)
            assert after == before, f"anchors before export {before}, after import {after}"
            assert data["audio_synced"] is True
        exported = page.request.get(f"{base}{bundles}/export?format=sdict")
        assert exported.headers["x-audio-synced"] == "true"
        archive = zipfile.ZipFile(io.BytesIO(exported.body()))
        body = archive.read("text/body.txt").decode("utf-8")
        assert body == unicodedata.normalize("NFC", body)
    finally:
        page.context.close()
