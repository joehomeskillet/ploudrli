"""Unicode anchors of WP-ACC-14: a synthetic draft whose three audio passages are told apart by level."""
from __future__ import annotations

import io
import struct
import uuid
import wave

import test_wp_mount_correction as mount
from acc14_browser_support import api

AUTHOR = "author213@local.test"
LINES = ("😀🩺 Ärztin prüft.", "Plan bleibt über Nacht.", "Befund 👩‍⚕️ Ödem links.")
LEVELS = (3000, 6000, 9000)  # constant sample value of each two second passage: the audio oracle
INSERTED = 15000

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


def source() -> str:
    return mount.SERVER.replace("\nserver = make_server", SEED + "\nserver = make_server")


def utf16(text, start, end):
    return text.encode("utf-16-le")[2 * start:2 * end].decode("utf-16-le")


def u16len(text):
    return len(text.encode("utf-16-le")) // 2


def tone(level, seconds=1):
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(struct.pack("<h", level) * 16000 * seconds)
    return out.getvalue()


def level(wav_bytes, start_ms, end_ms):
    """Distinct sample values of a range, ignoring 20 ms at both edges."""
    with wave.open(io.BytesIO(wav_bytes), "rb") as wav:
        rate = wav.getframerate()
        wav.setpos((start_ms + 20) * rate // 1000)
        raw = wav.readframes((end_ms - start_ms - 40) * rate // 1000)
    return {value for (value,) in struct.iter_unpack("<h", raw)}


def derived(page, base, did):
    response = page.request.get(f"{base}/api/clinic/v1/dictations/{did}/audio/derived")
    assert response.ok, response.text()
    return response.body()


def move_last_paragraph_first(page, did):
    """Anchor the three paragraphs in a rich text snapshot, then move the last one to the top.

    Move offsets are code points over the unnormalised text, so they differ from NFC and UTF-16 offsets.
    """
    path = f"/api/clinic/v1/dictations/{did}/correction"

    def save(opened, order, version, anchor, **extra):
        nodes = [{"id": f"p{i}", "kind": "paragraph", "level": 0, "runs": [{
            "id": f"r{i}", "text": LINES[i], "bold": i == 0, "italic": False, "underline": False,
            "audio_anchor_id": anchor[i]}]} for i in order]
        body = dict(text="\n".join(LINES[i] for i in order), audio_position_ms=0,
                    lease_generation=int(opened["etag"].rstrip('"').rsplit(".g", 1)[1]),
                    expected_text_revision_id=opened["text_revision_id"], expected_document_version=version,
                    document={"schema_version": 1, "nodes": nodes}, **extra)
        if opened["state"]:
            body["expected_state_version"] = opened["state"]["version"]
        answer = api(page, path + "/save", method="POST", body=body,
                     headers={"If-Match": opened["etag"], "Idempotency-Key": str(uuid.uuid4())})
        assert answer["status"] == 200, answer

    opened = api(page, path)["json"]
    anchor = [link["id"] for link in sorted(opened["links"], key=lambda link: link["text_start"])]
    save(opened, (0, 1, 2), 0, anchor)
    opened = api(page, path)["json"]
    order, old, new, position = (2, 0, 1), {}, {}, 0
    for index, line in enumerate(LINES):
        old[index] = sum(len(text) + 1 for text in LINES[:index])
    for index in order:
        new[index], position = position, position + len(LINES[index]) + 1
    moves = [dict(segment_id=f"r{i}", old_start=old[i], old_end=old[i] + len(LINES[i]),
                  new_start=new[i], new_end=new[i] + len(LINES[i])) for i in order]
    save(opened, order, opened["document_version"], anchor, move_map=moves)


def anchors(page, base, did, expected_audio):
    """Every offered link names exactly one whole paragraph and plays that paragraph's own audio."""
    data = api(page, f"/api/clinic/v1/dictations/{did}/correction")["json"]
    audio = derived(page, base, did)
    seen = {}
    for link in data["links"]:
        text = utf16(data["text"], link["text_start"], link["text_end"])
        assert text in expected_audio, (text, link)
        assert level(audio, link["audio_start_ms"], link["audio_end_ms"]) == {expected_audio[text]}, (text, link)
        seen[text] = (link["audio_start_ms"], link["audio_end_ms"])
    return data, seen
