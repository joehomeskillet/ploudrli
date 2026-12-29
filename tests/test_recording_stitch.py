"""Tests for the recording-stitch worker (#287 c/d).

Exercises the REAL assembly path (no mocking) on synthetic audio that
faithfully mirrors how a browser ``MediaRecorder`` emits data:

  - A continuous recording is one container whose FIRST timeslice chunk
    carries the init header and whose later chunks are headerless
    continuations. We simulate this by generating a real WebM/Opus file
    and byte-splitting it into fragments (only fragment 0 keeps the
    header) — exactly the shape real chunks have.
  - A recording that was resumed after a page reload is multiple complete
    containers (one per MediaRecorder), which we simulate with two whole
    WebM files planted as two chunks.

The earlier version of this test planted two *complete* WAV files as
chunks and fed them to ffmpeg's concat demuxer. That shape is unrealistic
(real timeslice chunks are NOT independently-valid files) and it masked a
bug where the demuxer decoded only the first headered chunk and silently
dropped the rest. These tests use realistic fixtures so that regression
cannot reappear unnoticed.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from datetime import datetime
from pathlib import Path

import pytest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.models import User, Recording, RecordingSession, ProcessingJob
from src.services import recording_stitch
from src.services.recording_stitch import (
    stitch_recording_session,
    StitchError,
    session_chunk_paths,
    _mime_to_extension,
    _chunk_starts_segment,
    _partition_into_segments,
    _WEBM_EBML_MAGIC,
)


app.config["WTF_CSRF_ENABLED"] = False


def _have_webm_encoder():
    """True if this ffmpeg build can mux WebM/Opus (it can in CI + the app
    image; guard defensively so a minimal build skips rather than fails)."""
    probe = Path(tempfile.gettempdir()) / f'_webmprobe_{uuid.uuid4().hex}.webm'
    try:
        r = subprocess.run(
            ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
             '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1',
             '-ac', '1', '-ar', '48000', '-c:a', 'libopus', '-f', 'webm',
             probe],
            capture_output=True,
        )
        return r.returncode == 0
    except FileNotFoundError:
        return False
    finally:
        probe.unlink(missing_ok=True)


_WEBM_OK = _have_webm_encoder()
_needs_webm = pytest.mark.skipif(not _WEBM_OK, reason="ffmpeg build lacks WebM/Opus encoder")


def _have_webm_video_encoder():
    """True if this ffmpeg build can mux VP8/VP9 video WebM (guards the
    video-capture stitch tests the same way _have_webm_encoder guards
    the audio ones)."""
    probe = Path(tempfile.gettempdir()) / f'_webmvprobe_{uuid.uuid4().hex}.webm'
    try:
        r = subprocess.run(
            ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
             '-f', 'lavfi', '-i', 'testsrc=duration=1:size=160x120:rate=10',
             '-c:v', 'libvpx', '-f', 'webm',
             probe],
            capture_output=True,
        )
        return r.returncode == 0
    except FileNotFoundError:
        return False
    finally:
        probe.unlink(missing_ok=True)


_WEBM_VIDEO_OK = _have_webm_video_encoder()
_needs_webm_video = pytest.mark.skipif(
    not _WEBM_VIDEO_OK, reason="ffmpeg build lacks VP8/VP9 WebM encoder")


def _generate_video_webm(path, duration_seconds=3):
    """Write a real WebM file with a video AND audio stream — a stand-in for
    one MediaRecorder run with tab/screen video capture enabled (#303)."""
    cmd = [
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
        '-f', 'lavfi', '-i', f'testsrc=duration={duration_seconds}:size=160x120:rate=10',
        '-f', 'lavfi', '-i', f'sine=frequency=440:duration={duration_seconds}',
        '-c:v', 'libvpx', '-c:a', 'libopus', '-ac', '1', '-ar', '48000',
        '-f', 'webm', path,
    ]
    subprocess.run(cmd, check=True)


def _generate_webm(path, duration_seconds=3, freq_hz=440):
    """Write a real WebM/Opus file — a stand-in for one MediaRecorder run."""
    cmd = [
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
        '-f', 'lavfi', '-i', f'sine=frequency={freq_hz}:duration={duration_seconds}',
        '-ac', '1', '-ar', '48000', '-c:a', 'libopus', '-f', 'webm',
        path,
    ]
    subprocess.run(cmd, check=True)


def _split_into_chunks(src_path, sess_dir, n_parts, start_index=1):
    """Byte-split ``src_path`` into ``n_parts`` chunk-NNNNNN.bin fragments in
    ``sess_dir`` (continuing from ``start_index``). This reproduces
    MediaRecorder timeslice output: only the first fragment of the file holds
    the container header. Returns the next free chunk index."""
    with open(src_path, 'rb') as f:
        data = f.read()
    size = len(data)
    step = size // n_parts
    idx = start_index
    for i in range(n_parts):
        lo = i * step
        hi = size if i == n_parts - 1 else (i + 1) * step
        with open(os.path.join(sess_dir, f'chunk-{idx:06d}.bin'), 'wb') as out:
            out.write(data[lo:hi])
        idx += 1
    return idx


def _probe_duration(path):
    cmd = [
        'ffprobe', '-hide_banner', '-loglevel', 'error',
        '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        path,
    ]
    out = subprocess.run(cmd, check=True, capture_output=True)
    return float(out.stdout.decode().strip())


def _make_user():
    suffix = uuid.uuid4().hex[:8]
    user = User(
        username=f"stitch_{suffix}",
        email=f"stitch_{suffix}@local.test",
        password="x",
    )
    db.session.add(user)
    db.session.commit()
    return user


def _plant_session(upload_folder, user, mime_type='audio/webm', chunk_count=1):
    """Create the placeholder Recording + RecordingSession the way
    finalize_session does, and return (recording, session, sess_dir)."""
    recording = Recording(
        user_id=user.id,
        title="Stitch test",
        status='STITCHING',
        mime_type=mime_type,
        processing_source='recording_session',
    )
    db.session.add(recording)
    db.session.flush()
    session = RecordingSession(
        user_id=user.id,
        mime_type=mime_type,
        status='finalizing',
        chunk_count=chunk_count,
        bytes_received=12345,
        finalized_recording_id=recording.id,
    )
    db.session.add(session)
    db.session.commit()
    sess_dir = os.path.join(upload_folder, "_sessions", session.id)
    os.makedirs(sess_dir, exist_ok=True)
    return recording, session, sess_dir


# --------------------------------------------------------------------------
# Pure unit tests for segment detection (codec-free, always run)
# --------------------------------------------------------------------------

def test_mime_to_extension_maps_known_types():
    assert _mime_to_extension('audio/webm') == 'webm'
    assert _mime_to_extension('audio/mp4') == 'm4a'
    assert _mime_to_extension('audio/ogg') == 'ogg'
    assert _mime_to_extension('audio/whatever') == 'webm'
    assert _mime_to_extension('') == 'webm'
    # Tab/window/screen video capture (#303)
    assert _mime_to_extension('video/webm') == 'webm'
    assert _mime_to_extension('video/mp4') == 'mp4'


def test_chunk_paths_returns_sorted_chunks():
    tmp = tempfile.mkdtemp(prefix="speakr-stitch-")
    try:
        for name in ('chunk-000003.bin', 'chunk-000001.bin', 'chunk-000002.bin'):
            with open(os.path.join(tmp, name), 'wb') as f:
                f.write(b'.')
        with open(os.path.join(tmp, 'session.json'), 'wb') as f:
            f.write(b'{}')
        with open(os.path.join(tmp, 'chunk-bad.txt'), 'wb') as f:
            f.write(b'.')
        paths = session_chunk_paths(tmp)
        assert [os.path.basename(p) for p in paths] == ['chunk-000001.bin', 'chunk-000002.bin', 'chunk-000003.bin']
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_chunk_paths_empty_dir_returns_empty_list():
    tmp = tempfile.mkdtemp(prefix="speakr-stitch-empty-")
    try:
        assert session_chunk_paths(tmp) == []
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _write(tmp, name, data):
    p = os.path.join(tmp, name)
    with open(p, 'wb') as f:
        f.write(data)
    return p


def test_chunk_starts_segment_detects_webm_and_mp4_headers():
    tmp = tempfile.mkdtemp(prefix="speakr-seg-")
    try:
        webm = _write(tmp, 'a.bin', _WEBM_EBML_MAGIC + b'\x00' * 32)
        mp4 = _write(tmp, 'b.bin', b'\x00\x00\x00\x20ftypiso5' + b'\x00' * 16)
        cont = _write(tmp, 'c.bin', b'\x6e\x79\x20\x01raw cluster continuation')
        assert _chunk_starts_segment(webm) is True
        assert _chunk_starts_segment(mp4) is True
        assert _chunk_starts_segment(cont) is False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_partition_single_segment_when_only_first_chunk_has_header():
    """The common case: one continuous recording. Only chunk 1 has a header,
    so everything collapses into a single segment (→ byte-join path)."""
    tmp = tempfile.mkdtemp(prefix="speakr-seg1-")
    try:
        c1 = _write(tmp, 'chunk-000001.bin', _WEBM_EBML_MAGIC + b'header+clusters')
        c2 = _write(tmp, 'chunk-000002.bin', b'\x99\xec\xb8\x72 continuation A')
        c3 = _write(tmp, 'chunk-000003.bin', b'\x4f\xb1\x7d\xb1 continuation B')
        segments = _partition_into_segments([c1, c2, c3])
        assert len(segments) == 1
        assert segments[0] == [c1, c2, c3]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_partition_starts_new_segment_on_each_header():
    """Resume case: a second header (a fresh MediaRecorder) opens a new
    segment, and its own continuations attach to it."""
    tmp = tempfile.mkdtemp(prefix="speakr-seg2-")
    try:
        c1 = _write(tmp, 'chunk-000001.bin', _WEBM_EBML_MAGIC + b'seg1 header')
        c2 = _write(tmp, 'chunk-000002.bin', b'\x99\xec\xb8\x72 seg1 cont')
        c3 = _write(tmp, 'chunk-000003.bin', _WEBM_EBML_MAGIC + b'seg2 header')
        c4 = _write(tmp, 'chunk-000004.bin', b'\x4f\xb1\x7d\xb1 seg2 cont')
        segments = _partition_into_segments([c1, c2, c3, c4])
        assert segments == [[c1, c2], [c3, c4]]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------
# End-to-end stitch tests on realistic WebM fixtures (skip if no encoder)
# --------------------------------------------------------------------------

@_needs_webm
def test_stitch_single_segment_preserves_full_duration_end_to_end():
    """A 6s recording delivered as 4 byte-fragments (only the first carries
    the header) must stitch to ~6s. This is the regression guard: the old
    concat-demuxer produced ~1.5s here by dropping fragments 2-4."""
    upload_folder = tempfile.mkdtemp(prefix="speakr-stitch-uploads-")
    with app.app_context():
        app.config["UPLOAD_FOLDER"] = upload_folder
        user = _make_user()
        recording, session, sess_dir = _plant_session(upload_folder, user, 'audio/webm', chunk_count=4)

        src = os.path.join(upload_folder, 'src.webm')
        _generate_webm(src, duration_seconds=6, freq_hz=440)
        _split_into_chunks(src, sess_dir, n_parts=4)
        os.remove(src)

        recording_id, audio_path, metadata = stitch_recording_session(session.id)

        assert os.path.exists(audio_path)
        duration = _probe_duration(audio_path)
        assert 5.5 <= duration <= 6.5, f"expected ~6s, got {duration} (chunks were dropped?)"

        rec = db.session.get(Recording, recording_id)
        assert rec.status == 'PENDING'
        assert rec.audio_path == audio_path
        assert rec.file_size and rec.file_size > 0
        assert rec.original_filename

        sess = db.session.get(RecordingSession, session.id)
        assert sess.status == 'finalized'
        assert sess.finalized_at is not None
        assert not os.path.isdir(sess_dir)

        os.remove(audio_path)
        db.session.delete(sess)
        db.session.delete(rec)
        db.session.delete(user)
        db.session.commit()
    shutil.rmtree(upload_folder, ignore_errors=True)


@_needs_webm
def test_stitch_multi_segment_resume_sums_durations_end_to_end():
    """A resumed recording is two complete containers (3s + 4s) planted as
    two chunks; assembly must concat across segments to ~7s."""
    upload_folder = tempfile.mkdtemp(prefix="speakr-stitch-resume-")
    with app.app_context():
        app.config["UPLOAD_FOLDER"] = upload_folder
        user = _make_user()
        recording, session, sess_dir = _plant_session(upload_folder, user, 'audio/webm', chunk_count=2)

        seg1 = os.path.join(sess_dir, 'chunk-000001.bin')
        seg2 = os.path.join(sess_dir, 'chunk-000002.bin')
        _generate_webm(seg1, duration_seconds=3, freq_hz=440)
        _generate_webm(seg2, duration_seconds=4, freq_hz=660)

        recording_id, audio_path, metadata = stitch_recording_session(session.id)

        assert os.path.exists(audio_path)
        duration = _probe_duration(audio_path)
        assert 6.3 <= duration <= 7.7, f"expected ~7s across two segments, got {duration}"

        os.remove(audio_path)
        rec = db.session.get(Recording, recording_id)
        sess = db.session.get(RecordingSession, session.id)
        db.session.delete(sess)
        db.session.delete(rec)
        db.session.delete(user)
        db.session.commit()
    shutil.rmtree(upload_folder, ignore_errors=True)


@_needs_webm
@pytest.mark.parametrize('changed', ['before_write', 'after_write', None])
def test_stitch_checks_manifest_before_and_after_writing(tmp_path, monkeypatch, changed):
    source = tmp_path / 'source.webm'
    _generate_webm(str(source))
    original = source.read_bytes()
    digest = hashlib.sha256(original).hexdigest()

    with app.app_context():
        monkeypatch.setitem(app.config, 'UPLOAD_FOLDER', str(tmp_path))
        user = _make_user()
        recording, session, sess_dir = _plant_session(str(tmp_path), user, chunk_count=2)
        _split_into_chunks(source, sess_dir, n_parts=2)
        manifest = json.dumps({'total_chunks': 2, 'total_bytes': len(original), 'sha256': digest})
        session.finalize_metadata = manifest
        db.session.commit()

        def change_last_byte(path):
            with open(path, 'r+b') as stream:
                stream.seek(-1, os.SEEK_END)
                byte = stream.read(1)
                stream.seek(-1, os.SEEK_END)
                stream.write(bytes([byte[0] ^ 1]))

        if changed == 'before_write':
            change_last_byte(Path(sess_dir) / 'chunk-000001.bin')
        elif changed == 'after_write':
            join = recording_stitch.byte_join

            def corrupt_output(paths, output):
                join(paths, output)
                change_last_byte(output)

            monkeypatch.setattr(recording_stitch, 'byte_join', corrupt_output)

        try:
            if changed:
                with pytest.raises(StitchError, match='sha256'):
                    stitch_recording_session(session.id)
                assert list(tmp_path.glob('*_recording-*')) == []
                assert recording.audio_path is None
                assert session.finalize_metadata == manifest
                assert Path(sess_dir).is_dir()
            else:
                _, path, metadata = stitch_recording_session(session.id)
                assert Path(path).read_bytes() == original
                assert metadata['sha256'] == digest
        finally:
            db.session.delete(session)
            db.session.delete(recording)
            db.session.delete(user)
            db.session.commit()


@_needs_webm
def test_stitch_with_no_user_title_sets_recognised_placeholder():
    """An in-app recording carries no user title, so the stitched recording
    must get a placeholder that is_placeholder_title recognises — otherwise
    generate_title_task would skip AI titling (the reported bug)."""
    from src.utils.titles import is_placeholder_title
    upload_folder = tempfile.mkdtemp(prefix="speakr-stitch-title-")
    with app.app_context():
        app.config["UPLOAD_FOLDER"] = upload_folder
        user = _make_user()
        recording, session, sess_dir = _plant_session(upload_folder, user, 'audio/webm', chunk_count=1)
        session.finalize_metadata = json.dumps({"notes": "n", "tags": []})  # no title
        db.session.commit()
        _generate_webm(os.path.join(sess_dir, 'chunk-000001.bin'), duration_seconds=2)

        recording_id, audio_path, metadata = stitch_recording_session(session.id)

        rec = db.session.get(Recording, recording_id)
        assert is_placeholder_title(rec.title, rec.original_filename) is True, \
            f"title {rec.title!r} would block AI titling"

        os.remove(audio_path)
        db.session.delete(db.session.get(RecordingSession, session.id))
        db.session.delete(rec)
        db.session.delete(user)
        db.session.commit()
    shutil.rmtree(upload_folder, ignore_errors=True)


@_needs_webm
def test_stitch_preserves_a_real_user_title():
    """If the user did supply a title, the shared resolver keeps it (and AI
    titling leaves it alone)."""
    from src.utils.titles import is_placeholder_title
    upload_folder = tempfile.mkdtemp(prefix="speakr-stitch-utitle-")
    with app.app_context():
        app.config["UPLOAD_FOLDER"] = upload_folder
        user = _make_user()
        recording, session, sess_dir = _plant_session(upload_folder, user, 'audio/webm', chunk_count=1)
        session.finalize_metadata = json.dumps({"title": "Q3 Planning Sync"})
        db.session.commit()
        _generate_webm(os.path.join(sess_dir, 'chunk-000001.bin'), duration_seconds=2)

        recording_id, audio_path, metadata = stitch_recording_session(session.id)

        rec = db.session.get(Recording, recording_id)
        assert rec.title == "Q3 Planning Sync"
        assert is_placeholder_title(rec.title, rec.original_filename) is False
        # The typed title is on the recording; the finalized session no longer holds it.
        db.session.refresh(session)
        assert (session.status, session.finalize_metadata) == ("finalized", None)
        assert metadata.get("title") == "Q3 Planning Sync"

        os.remove(audio_path)
        db.session.delete(db.session.get(RecordingSession, session.id))
        db.session.delete(rec)
        db.session.delete(user)
        db.session.commit()
    shutil.rmtree(upload_folder, ignore_errors=True)


@_needs_webm_video
def test_stitch_video_session_end_to_end():
    """Existing video chunks stitch into playable audio at full duration."""
    upload_folder = tempfile.mkdtemp(prefix="speakr-stitch-video-")
    with app.app_context():
        app.config["UPLOAD_FOLDER"] = upload_folder
        user = _make_user()
        recording, session, sess_dir = _plant_session(upload_folder, user, 'video/webm', chunk_count=4)

        src = os.path.join(upload_folder, 'src.webm')
        _generate_video_webm(src, duration_seconds=6)
        _split_into_chunks(src, sess_dir, n_parts=4)
        os.remove(src)

        recording_id, media_path, metadata = stitch_recording_session(session.id)

        assert os.path.exists(media_path)
        assert media_path.endswith('.opus')
        duration = _probe_duration(media_path)
        assert 5.5 <= duration <= 6.5, f"expected ~6s, got {duration}"

        rec = db.session.get(Recording, recording_id)
        assert rec.status == 'PENDING'
        assert rec.mime_type and rec.mime_type.startswith('audio/'), rec.mime_type

        os.remove(media_path)
        db.session.delete(db.session.get(RecordingSession, session.id))
        db.session.delete(rec)
        db.session.delete(user)
        db.session.commit()
    shutil.rmtree(upload_folder, ignore_errors=True)


@_needs_webm_video
def test_stitch_probe_overrides_client_claimed_mime():
    """A claimed audio MIME does not bypass extraction from video chunks."""
    upload_folder = tempfile.mkdtemp(prefix="speakr-stitch-liar-")
    with app.app_context():
        app.config["UPLOAD_FOLDER"] = upload_folder
        user = _make_user()
        recording, session, sess_dir = _plant_session(upload_folder, user, 'audio/webm', chunk_count=2)

        src = os.path.join(upload_folder, 'src.webm')
        _generate_video_webm(src, duration_seconds=3)
        _split_into_chunks(src, sess_dir, n_parts=2)
        os.remove(src)

        recording_id, media_path, metadata = stitch_recording_session(session.id)

        from src.utils.ffprobe import get_codec_info
        rec = db.session.get(Recording, recording_id)
        assert rec.mime_type and rec.mime_type.startswith('audio/'), rec.mime_type
        info = get_codec_info(media_path)
        assert info['has_audio'] and not info['has_video']

        os.remove(media_path)
        db.session.delete(db.session.get(RecordingSession, session.id))
        db.session.delete(rec)
        db.session.delete(user)
        db.session.commit()
    shutil.rmtree(upload_folder, ignore_errors=True)


@_needs_webm
def test_stitch_applies_review_pane_tags_and_tag_defaults():
    """Tags picked in the recorder's Upload Settings panel arrive in the
    finalize metadata; the stitch must create the RecordingTag associations
    and resolve the first tag's ASR defaults into the transcribe metadata
    (they were previously dropped)."""
    from src.models import Tag, RecordingTag

    upload_folder = tempfile.mkdtemp(prefix="speakr-stitch-tags-")
    with app.app_context():
        app.config["UPLOAD_FOLDER"] = upload_folder
        user = _make_user()
        tag = Tag(name=f"stitch-tag-{uuid.uuid4().hex[:6]}", user_id=user.id,
                  default_language="de", default_hotwords="Speakr, WhisperX")
        db.session.add(tag)
        db.session.commit()

        recording, session, sess_dir = _plant_session(upload_folder, user, 'audio/webm', chunk_count=2)
        session.finalize_metadata = json.dumps({
            "tags": [{"id": tag.id, "name": tag.name}],
            "language": None,
        })
        db.session.commit()

        src = os.path.join(upload_folder, 'src.webm')
        _generate_webm(src, duration_seconds=3)
        _split_into_chunks(src, sess_dir, n_parts=2)
        os.remove(src)

        recording_id, media_path, metadata = stitch_recording_session(session.id)

        assoc = RecordingTag.query.filter_by(recording_id=recording_id, tag_id=tag.id).first()
        assert assoc is not None, "review-pane tag was not attached to the recording"
        assert metadata.get('language') == 'de', "first tag's default language not resolved"
        assert metadata.get('hotwords') == 'Speakr, WhisperX'
        assert metadata.get('tag_id') == tag.id

        os.remove(media_path)
        db.session.delete(assoc)
        db.session.delete(db.session.get(RecordingSession, session.id))
        db.session.delete(db.session.get(Recording, recording_id))
        db.session.delete(tag)
        db.session.delete(user)
        db.session.commit()
    shutil.rmtree(upload_folder, ignore_errors=True)


@_needs_webm
def test_stitch_skips_foreign_tags():
    """A tag id belonging to another user in the finalize metadata must NOT
    be attached (ownership check mirrors upload_file)."""
    from src.models import Tag, RecordingTag

    upload_folder = tempfile.mkdtemp(prefix="speakr-stitch-foreigntag-")
    with app.app_context():
        app.config["UPLOAD_FOLDER"] = upload_folder
        user = _make_user()
        other = _make_user()
        foreign_tag = Tag(name=f"foreign-{uuid.uuid4().hex[:6]}", user_id=other.id)
        db.session.add(foreign_tag)
        db.session.commit()

        recording, session, sess_dir = _plant_session(upload_folder, user, 'audio/webm', chunk_count=1)
        session.finalize_metadata = json.dumps({"tags": [{"id": foreign_tag.id}]})
        db.session.commit()

        src = os.path.join(upload_folder, 'src.webm')
        _generate_webm(src, duration_seconds=3)
        _split_into_chunks(src, sess_dir, n_parts=1)
        os.remove(src)

        recording_id, media_path, metadata = stitch_recording_session(session.id)

        assert RecordingTag.query.filter_by(recording_id=recording_id).count() == 0
        assert metadata.get('tag_id') is None

        os.remove(media_path)
        db.session.delete(db.session.get(RecordingSession, session.id))
        db.session.delete(db.session.get(Recording, recording_id))
        db.session.delete(foreign_tag)
        db.session.delete(other)
        db.session.delete(user)
        db.session.commit()
    shutil.rmtree(upload_folder, ignore_errors=True)


def test_stitch_raises_when_no_chunks_on_disk():
    upload_folder = tempfile.mkdtemp(prefix="speakr-stitch-nochunks-")
    with app.app_context():
        app.config["UPLOAD_FOLDER"] = upload_folder
        user = _make_user()
        recording, session, sess_dir = _plant_session(upload_folder, user, 'audio/webm', chunk_count=0)
        shutil.rmtree(sess_dir, ignore_errors=True)  # no chunks on disk

        try:
            stitch_recording_session(session.id)
            assert False, "expected StitchError"
        except StitchError as e:
            assert 'no chunks' in str(e).lower()

        db.session.delete(session)
        db.session.delete(recording)
        db.session.delete(user)
        db.session.commit()
    shutil.rmtree(upload_folder, ignore_errors=True)


def test_stitch_retry_uses_the_finished_audio_when_follow_up_did_not_start():
    """The stitch job's retry must not look for chunks the first attempt removed.

    The first follow-up start fails after the audio is stored. The retry uses
    that file and creates exactly one follow-up job, with the language the
    session carried.
    """
    from src.services.job_queue import job_queue
    from src.services.recording_stitch import kickoff_transcription_for_stitched

    upload_folder = tempfile.mkdtemp(prefix="speakr-stitch-retry-")
    with app.app_context():
        app.config["UPLOAD_FOLDER"] = upload_folder
        user = _make_user()
        recording, session, sess_dir = _plant_session(upload_folder, user, "audio/webm", chunk_count=1)
        session.finalize_metadata = json.dumps({"language": "de"})
        db.session.commit()
        with open(os.path.join(sess_dir, "chunk-000001.bin"), "wb") as handle:
            handle.write(b"chunk")
        job = ProcessingJob(
            user_id=user.id, recording_id=recording.id, job_type="stitch",
            status="processing", params=json.dumps({"session_id": session.id}),
            started_at=datetime.utcnow(),
        )
        db.session.add(job)
        db.session.commit()
        job_id, recording_id, session_id = job.id, recording.id, session.id

        started = {"count": 0}
        real_kickoff = kickoff_transcription_for_stitched

        def fail_once(*args, **kwargs):
            started["count"] += 1
            if started["count"] == 1:
                raise RuntimeError("follow-up did not start")
            return real_kickoff(*args, **kwargs)

        def write_audio(_chunks, output_path, _mime):
            with open(output_path, "wb") as handle:
                handle.write(b"audio-bytes")

        with patch("src.services.recording_stitch._assemble_session_audio", side_effect=write_audio), \
                patch("src.utils.ffprobe.get_codec_info", return_value={"duration": 2.0, "has_video": False}), \
                patch("src.services.upload_conversion.stored_audio_mime", return_value="audio/webm"), \
                patch("src.services.job_queue.CONVERT_WORKERS", 1), \
                patch("src.services.recording_stitch.kickoff_transcription_for_stitched", side_effect=fail_once):
            with pytest.raises(RuntimeError, match="follow-up did not start"):
                job_queue._run_stitch(job, recording, {"session_id": session_id})
            db.session.rollback()
            db.session.expire_all()
            saved = db.session.get(Recording, recording_id)
            audio_path = saved.audio_path
            assert audio_path and os.path.isfile(audio_path)
            assert open(audio_path, "rb").read() == b"audio-bytes"
            assert not os.path.isdir(sess_dir)

            second_error = None
            try:
                job_queue._run_stitch(
                    db.session.get(ProcessingJob, job_id),
                    saved,
                    {"session_id": session_id},
                )
            except Exception as exc:
                second_error = exc

        assert second_error is None, second_error
        db.session.expire_all()
        saved = db.session.get(Recording, recording_id)
        assert saved.audio_path == audio_path
        assert saved.status != "FAILED"
        follow = ProcessingJob.query.filter(
            ProcessingJob.recording_id == recording_id,
            ProcessingJob.job_type != "stitch",
        ).all()
        assert len(follow) == 1
        params = json.loads(follow[0].params)
        body = params.get("transcribe", params)
        assert body.get("language") == "de"

        os.remove(audio_path)
        db.session.delete(db.session.get(RecordingSession, session_id))
        db.session.delete(saved)
        db.session.delete(user)
        db.session.commit()
    shutil.rmtree(upload_folder, ignore_errors=True)


def test_stitch_raises_when_session_missing():
    with app.app_context():
        try:
            stitch_recording_session('00000000-0000-0000-0000-000000000000')
            assert False, "expected StitchError for missing session"
        except StitchError as e:
            assert 'not found' in str(e).lower()


_ORIGINAL_UPLOAD_FOLDER = app.config.get("UPLOAD_FOLDER")


def setup_function(function):  # noqa: D401 - pytest hook
    if _ORIGINAL_UPLOAD_FOLDER is not None:
        app.config["UPLOAD_FOLDER"] = _ORIGINAL_UPLOAD_FOLDER


def teardown_function(function):
    if _ORIGINAL_UPLOAD_FOLDER is not None:
        app.config["UPLOAD_FOLDER"] = _ORIGINAL_UPLOAD_FOLDER


def teardown_module(module):
    if _ORIGINAL_UPLOAD_FOLDER is not None:
        app.config["UPLOAD_FOLDER"] = _ORIGINAL_UPLOAD_FOLDER
    with app.app_context():
        for u in User.query.filter(User.username.like("stitch_%")).all():
            for s in RecordingSession.query.filter_by(user_id=u.id).all():
                db.session.delete(s)
            for r in Recording.query.filter_by(user_id=u.id).all():
                if r.audio_path and os.path.exists(r.audio_path):
                    try:
                        os.remove(r.audio_path)
                    except OSError:
                        pass
                db.session.delete(r)
            db.session.delete(u)
        db.session.commit()


if __name__ == "__main__":
    test_mime_to_extension_maps_known_types()
    test_chunk_paths_returns_sorted_chunks()
    test_chunk_paths_empty_dir_returns_empty_list()
    test_chunk_starts_segment_detects_webm_and_mp4_headers()
    test_partition_single_segment_when_only_first_chunk_has_header()
    test_partition_starts_new_segment_on_each_header()
    if _WEBM_OK:
        test_stitch_single_segment_preserves_full_duration_end_to_end()
        test_stitch_multi_segment_resume_sums_durations_end_to_end()
    else:
        print("(skipping WebM end-to-end tests: no encoder)")
    if _WEBM_VIDEO_OK:
        test_stitch_video_session_end_to_end()
        test_stitch_probe_overrides_client_claimed_mime()
    else:
        print("(skipping WebM video end-to-end tests: no VP8/VP9 encoder)")
    test_stitch_raises_when_no_chunks_on_disk()
    test_stitch_raises_when_session_missing()
    print("All stitch tests passed.")
