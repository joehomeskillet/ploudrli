"""Live ASR transport against the Speaches 0.8.3 realtime protocol.

The loopback peer follows the session rules of Speaches 0.8.3
(speaches/realtime/session_event_router.py, types/realtime.py) and replays
event sequences recorded on 2026-12-04 from ghcr.io/speaches-ai/speaches:0.8.3-cpu
with Systran/faster-whisper-large-v3 and a synthetic speech clip
(src/assets/voice_canary_v1.wav). event_id fields are left out. It is not a
Speaches deployment.
"""

import base64
import io
import json
import socket
import threading
import time

import pytest
from wsproto import ConnectionType, WSConnection
from wsproto.events import AcceptConnection, CloseConnection, Request, TextMessage

from src.clinic import live_asr_transport as transport
from src.clinic.live_asr_adapter import LiveAsrAdapter
from src.services.transcription.base import TranscriptionRequest
from src.services.transcription.exceptions import TranscriptionError
from test_audit_live_stream_api import BEGIN, PCM, _persisted, _wire, world  # noqa: F401

MODEL = "Systran/faster-whisper-large-v3"
TURN_FIELDS = ("create_response", "prefix_padding_ms", "silence_duration_ms", "threshold")

# Recorded: session.created, without instructions and session id.
CREATED = {"type": "session.created", "session": {
    "input_audio_format": "pcm16",
    "input_audio_transcription": {"model": "Systran/faster-distil-whisper-small.en", "language": "en"},
    "max_response_output_tokens": "inf", "modalities": ["audio", "text"], "model": MODEL,
    "output_audio_format": "pcm16", "temperature": 0.8, "tool_choice": "auto", "tools": [],
    "turn_detection": {"create_response": True, "prefix_padding_ms": 0, "silence_duration_ms": 550,
                       "threshold": 0.9, "type": "server_vad"},
    "speech_model": "speaches-ai/Kokoro-82M-v1.0-ONNX", "voice": "af_heart"}}
# Recorded answer to "turn_detection": null; the whole update is dropped.
NULL_REJECTED = {"type": "error", "error": {
    "message": "2 validation errors for tagged-union[SessionUpdateEvent,...]\n"
               "`session.update`.session.turn_detection.TurnDetection\n"
               "  Input should be an object [type=model_type, input_value=None, input_type=NoneType]\n"
               "`session.update`.session.turn_detection.NotGiven\n"
               "  Input should be an object [type=model_type, input_value=None, input_type=NoneType]",
    "type": "invalid_request_error", "code": None, "event_id": None, "param": None}}


def _unsupported(field):
    return {"type": "error", "error": {
        "message": f"Specifying `{field}` is not supported. The server either does not support "
                   "this field or it is not configurable.",
        "type": "invalid_request_error", "code": None, "event_id": None, "param": None}}


# Recorded: one server VAD section of 12 s speech plus 4 s silence (threshold 0.9).
SECTION = "item_r1sa6ADTc05H8saqgAlRM"
STARTED = {"audio_start_ms": 64, "item_id": SECTION, "type": "input_audio_buffer.speech_started"}
STOPPED = {"audio_end_ms": 12600, "item_id": SECTION, "type": "input_audio_buffer.speech_stopped"}
# Recorded: the item of our own commit (threshold 1.0, no VAD event).
COMMIT = "item_dlBY39MOU10VQ3NSHzGAY"
TEXT = ("This is a speaker self-test recording. It is used only to check that voice embeddings "
        "from the transcription service are still compatible with the voice profiles already "
        "stored. Nothing...")


def _committed(item):
    return {"type": "input_audio_buffer.committed", "item_id": item, "previous_item_id": None}


def _created(item):
    return {"type": "conversation.item.created", "previous_item_id": None, "item": {
        "id": item, "object": "realtime.item", "status": "completed", "type": "message",
        "role": "user", "content": [{"type": "input_audio", "transcript": None}]}}


def _completed(item, text, seconds=12.0):
    return {"content_index": 0, "item_id": item, "transcript": text, "logprobs": None,
            "type": "conversation.item.input_audio_transcription.completed",
            "usage": {"seconds": seconds, "type": "duration"}}


class Speaches083:
    """One-shot loopback peer.

    mode: commit (one final for our commit), sections (a VAD section, finals
    out of order), open (VAD section still open at the commit: the recorded
    session crash), no_loopback (staging without LOOPBACK_HOST_URL), refuse
    (another unsupported field during the handshake), ignore_threshold (keeps
    threshold 0.9).
    """

    def __init__(self, mode="commit"):
        self.mode = mode
        self.updates, self.audio, self.commits = [], bytearray(), 0
        self.appends = []
        self.session = json.loads(json.dumps(CREATED["session"]))
        self._listen = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._listen.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._listen.bind(("127.0.0.1", 0))
        self._listen.listen(1)
        self._listen.settimeout(5)
        self.base_url = f"http://127.0.0.1:{self._listen.getsockname()[1]}/live/asr"
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def close(self):
        try:
            self._listen.close()
        except OSError:
            pass
        self._thread.join(timeout=2)

    def _run(self):
        try:
            conn, _ = self._listen.accept()
        except OSError:
            return
        with conn:
            conn.settimeout(5)
            ws, parts = WSConnection(ConnectionType.SERVER), []

            def say(*events):
                conn.sendall(b"".join(ws.send(TextMessage(data=json.dumps(e))) for e in events))

            try:
                while data := conn.recv(65536):
                    ws.receive_data(data)
                    for event in list(ws.events()):
                        if isinstance(event, Request):
                            conn.sendall(ws.send(AcceptConnection()))
                            say(CREATED)
                        elif isinstance(event, CloseConnection):
                            conn.sendall(ws.send(event.response()))
                            return
                        elif isinstance(event, TextMessage):
                            parts.append(event.data)
                            if event.message_finished:
                                payload = json.loads("".join(parts))
                                parts.clear()
                                if self._handle(payload, say) is False:
                                    return
            except OSError:
                return

    def _handle(self, payload, say):
        kind = payload["type"]
        if kind == "session.update":
            self.updates.append(payload)
            return self._update(payload["session"], say)
        if kind == "input_audio_buffer.append":
            first = not self.audio
            chunk = base64.b64decode(payload["audio"])
            self.appends.append(len(chunk))
            self.audio.extend(chunk)
            if first and self.mode == "sections" and self.session["turn_detection"]["threshold"] < 1:
                say(STARTED, STOPPED, _committed(SECTION), _created(SECTION))
            if first and self.mode == "open":
                say(STARTED)
            return None
        if kind == "input_audio_buffer.commit":
            self.commits += 1
            if self.mode == "open":
                say(_committed(SECTION), _created(SECTION))
                return False  # AssertionError in Speaches ends the session without a close frame
            say(_committed(COMMIT), _created(COMMIT))
            if self.mode == "no_loopback":
                say({"type": "error", "error": {"message": "Not Found", "type": "invalid_request_error",
                                                "code": None, "event_id": None, "param": None}})
                return False
            if self.mode == "sections":
                say(_completed(COMMIT, "Zweiter Abschnitt.", 3.4), _completed(SECTION, TEXT, 12.6))
            else:
                say(_completed(COMMIT, TEXT))
        return None

    def _update(self, session, say):
        if "input_audio_format" in session:
            say(_unsupported("session.input_audio_format"))
        if self.mode == "refuse":
            say(_unsupported("session.instructions"))
        if "turn_detection" in session and session["turn_detection"] is None:
            say(NULL_REJECTED)
            return None
        turn = session.get("turn_detection")
        if isinstance(turn, dict) and all(name in turn for name in TURN_FIELDS):
            say(_unsupported("session.turn_detection.prefix_padding_ms"))
            applied = {name: turn[name] for name in TURN_FIELDS if name != "prefix_padding_ms"}
            if self.mode == "ignore_threshold":
                applied["threshold"] = 0.9
            self.session["turn_detection"].update(applied)
        transcription = session.get("input_audio_transcription")
        if isinstance(transcription, dict):
            self.session["input_audio_transcription"] = {
                "model": transcription["model"], "language": transcription.get("language")}
        if "modalities" in session:
            self.session["modalities"] = session["modalities"]
        say({"type": "session.updated", "session": self.session})
        return None


@pytest.fixture
def peer():
    peers = []

    def start(mode="commit"):
        peers.append(Speaches083(mode))
        return peers[-1]

    yield start
    for item in peers:
        item.close()


def _events(fake, audio, manual_turn):
    return list(transport.iter_speaches_events(
        base_url=fake.base_url, api_key="", model=MODEL, language="de", audio=audio,
        timeout=3, hotwords=[], should_cancel=None, manual_turn=manual_turn))


def test_manual_turn_falls_back_to_vad_off_and_returns_the_commit_final(peer):
    fake = peer("commit")
    adapter = LiveAsrAdapter({"base_url": fake.base_url, "model": MODEL, "timeout": 3})
    partials, finals = [], []
    result = adapter.stream_transcription(
        TranscriptionRequest(io.BytesIO(PCM * 3), "phrase.pcm", language="de",
                             extra_options={"manual_turn": True}),
        on_partial=partials.append, on_final=finals.append, timeout=3)
    assert result.text == TEXT
    assert [item.text for item in finals] == [TEXT] and partials == []
    first, second = (update["session"] for update in fake.updates)
    assert first["turn_detection"] is None
    assert second["turn_detection"] == {"type": "server_vad", "threshold": 1.0, "prefix_padding_ms": 0,
                                        "silence_duration_ms": 550, "create_response": False}
    for session in (first, second):
        assert "input_audio_format" not in session and "type" not in session
        assert session["input_audio_transcription"] == {"model": MODEL, "language": "de"}
    assert bytes(fake.audio) == PCM * 3 and fake.commits == 1


def test_server_vad_sections_are_finals_in_audio_order(peer):
    fake = peer("sections")
    events = _events(fake, io.BytesIO(PCM * 3), manual_turn=False)
    assert [(e["event"], e["text"]) for e in events] == [("final", TEXT), ("final", "Zweiter Abschnitt.")]
    assert [e["seq"] for e in events] == [0, 1]
    assert len(fake.updates) == 1
    assert fake.updates[0]["session"]["turn_detection"] == transport._SERVER_VAD
    assert fake.commits == 1


@pytest.mark.parametrize("mode,match", [
    ("open", "connection closed"),
    ("no_loopback", "CAPABILITY_UNAVAILABLE: Not Found"),
])
def test_speaches_failures_after_the_commit_fail_visibly(peer, mode, match):
    fake = peer(mode)
    with pytest.raises(TranscriptionError, match=match):
        _events(fake, io.BytesIO(PCM * 3), manual_turn=mode == "no_loopback")
    assert fake.commits == 1


@pytest.mark.parametrize("mode,match", [
    ("refuse", "session.instructions"),
    ("ignore_threshold", "not transcription-only"),
])
def test_other_handshake_answers_still_refuse_audio(peer, mode, match):
    fake = peer(mode)
    audio = io.BytesIO(PCM)
    with pytest.raises(TranscriptionError, match="CAPABILITY_UNAVAILABLE") as caught:
        _events(fake, audio, manual_turn=True)
    assert match in str(caught.value)
    assert audio.tell() == 0 and not fake.audio


def test_health_check_asks_the_host_health_endpoint(monkeypatch):
    seen = []

    class Client:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def get(self, url):
            seen.append(url)
            return type("Response", (), {"status_code": 200})()

    monkeypatch.setattr("src.clinic.live_asr_adapter.httpx.Client", Client)
    assert LiveAsrAdapter({"base_url": "http://speaches:8000/v1/realtime", "model": MODEL}).health_check()
    assert LiveAsrAdapter({"base_url": "ws://speaches:8000/v1/realtime", "model": MODEL}).health_check()
    assert seen == ["http://speaches:8000/health", "http://speaches:8000/health"]


def test_browser_turn_is_saved_without_partial_text(world):  # noqa: F811
    w = world
    w.peer = Speaches083("commit")
    with _wire(w) as wire:
        assert wire.receive()["status"] == "ready"
        wire.send(PCM)
        wire.send(PCM)
        wire.send("finish")
        saved = wire.receive()
        assert saved["status"] == "server_saved", saved
        assert saved["text"] == TEXT
    assert _persisted(w)[2] == [TEXT]
    assert [u["session"]["turn_detection"] for u in w.peer.updates][0] is None
    assert w.peer.updates[1]["session"]["turn_detection"]["threshold"] == 1.0


def test_browser_backlog_reaches_speaches_faster_than_real_time(world):  # noqa: F811
    # Staging 2026-12-05: 10 s of 20 ms frames took 25.8 s to reach Speaches (one frame per 50 ms).
    w = world
    w.peer = Speaches083("commit")
    frame = b"\x01\x00" * 480
    with _wire(w) as wire:
        assert wire.receive()["status"] == "ready"
        started = time.monotonic()
        for _ in range(500):
            wire.send(frame)
        wire.send("finish")
        saved = wire.receive()
        elapsed = time.monotonic() - started
    assert saved["status"] == "server_saved", saved
    assert elapsed < 10, elapsed
    assert bytes(w.peer.audio) == frame * 500 and w.peer.commits == 1
    assert max(w.peer.appends) <= transport._CHUNK_BYTES
