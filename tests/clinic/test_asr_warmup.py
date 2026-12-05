"""NS-11: Speaches ASR model warmup on start and on an interval."""

from __future__ import annotations

import wave
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.clinic import asr_warmup
from src.config import startup

REPO_ROOT = Path(__file__).resolve().parents[2]
WARMUP_PATH = REPO_ROOT / 'src' / 'assets' / 'asr_warmup_v1.wav'


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv(asr_warmup.DISABLE_ENV, raising=False)
    monkeypatch.delenv(asr_warmup.INTERVAL_ENV, raising=False)
    monkeypatch.delenv(asr_warmup.LIVE_MODEL_ENV, raising=False)


def test_bundled_warmup_clip_is_short_mono_wav():
    assert WARMUP_PATH.is_file(), f'missing {WARMUP_PATH}'
    with wave.open(str(WARMUP_PATH), 'rb') as wav:
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == 16000
        duration = wav.getnframes() / wav.getframerate()
    assert 0.5 <= duration <= 3.0


def test_warmup_disabled_via_env(monkeypatch):
    monkeypatch.setenv(asr_warmup.DISABLE_ENV, 'true')
    assert asr_warmup.warmup_disabled() is True
    assert asr_warmup.run_warmup() is False


@pytest.mark.parametrize('raw,expected', [
    ('', 30),
    ('30', 30),
    ('15', 15),
    ('0', 0),
    ('-1', -1),
    ('nope', 30),
])
def test_warmup_interval_minutes(monkeypatch, raw, expected):
    if raw == '':
        monkeypatch.delenv(asr_warmup.INTERVAL_ENV, raising=False)
    else:
        monkeypatch.setenv(asr_warmup.INTERVAL_ENV, raw)
    assert asr_warmup.warmup_interval_minutes() == expected


def test_warmup_model_prefers_explicit_live_pin(monkeypatch):
    monkeypatch.setenv(asr_warmup.LIVE_MODEL_ENV, 'Systran/faster-whisper-large-v3')
    assert asr_warmup.warmup_model() == 'Systran/faster-whisper-large-v3'


def test_warmup_model_falls_back_when_live_unset(monkeypatch):
    monkeypatch.delenv(asr_warmup.LIVE_MODEL_ENV, raising=False)
    with patch(
        'src.services.transcription_defaults.resolve_transcription_model',
        return_value='whisper-1',
    ):
        assert asr_warmup.warmup_model() == 'whisper-1'


def test_run_warmup_calls_connector_with_bundled_clip(monkeypatch):
    monkeypatch.setenv(asr_warmup.LIVE_MODEL_ENV, 'live-model')
    connector = MagicMock()
    connector.transcribe.return_value = MagicMock()
    registry = MagicMock()
    registry.get_active_connector.return_value = connector

    with patch('src.services.transcription.registry.get_registry', return_value=registry):
        assert asr_warmup.run_warmup() is True

    connector.transcribe.assert_called_once()
    request = connector.transcribe.call_args.args[0]
    assert request.filename == asr_warmup.WARMUP_FILENAME
    assert request.mime_type == 'audio/wav'
    assert request.language == 'de'
    assert request.diarize is False
    assert request.model == 'live-model'


def test_run_warmup_logs_and_returns_false_on_failure(caplog):
    connector = MagicMock()
    connector.transcribe.side_effect = RuntimeError('speaches down')
    registry = MagicMock()
    registry.get_active_connector.return_value = connector

    with patch('src.services.transcription.registry.get_registry', return_value=registry):
        with caplog.at_level('WARNING'):
            assert asr_warmup.run_warmup() is False

    assert any('ASR warmup failed' in record.message for record in caplog.records)


def test_initialize_asr_warmup_skips_when_disabled(monkeypatch, unguarded_warmup):
    monkeypatch.setenv(asr_warmup.DISABLE_ENV, 'true')
    app = MagicMock()
    with patch('threading.Thread') as thread_cls:
        startup.initialize_asr_warmup(app)
    thread_cls.assert_not_called()
    app.logger.info.assert_any_call('ASR warmup disabled (DISABLE_ASR_WARMUP=true)')


def test_initialize_asr_warmup_skips_when_interval_zero(monkeypatch, unguarded_warmup):
    monkeypatch.setenv(asr_warmup.INTERVAL_ENV, '0')
    app = MagicMock()
    with patch('threading.Thread') as thread_cls:
        startup.initialize_asr_warmup(app)
    thread_cls.assert_not_called()
    app.logger.info.assert_any_call('ASR warmup disabled (ASR_WARMUP_INTERVAL_MINUTES <= 0)')


def test_initialize_asr_warmup_starts_daemon_thread(monkeypatch, unguarded_warmup):
    monkeypatch.setenv(asr_warmup.INTERVAL_ENV, '30')
    app = MagicMock()
    started = []

    class FakeThread:
        def __init__(self, target=None, daemon=None, name=None):
            self.target = target
            self.daemon = daemon
            self.name = name

        def start(self):
            started.append(self)

    with patch('threading.Thread', FakeThread):
        startup.initialize_asr_warmup(app)

    assert len(started) == 1
    assert started[0].name == 'AsrWarmupScheduler'
    assert started[0].daemon is True
    assert startup._asr_warmup_thread_started is True


@pytest.fixture
def unguarded_warmup():
    saved = startup._asr_warmup_thread_started
    startup._asr_warmup_thread_started = False
    yield
    startup._asr_warmup_thread_started = saved


def test_run_startup_tasks_elects_asr_warmup(unguarded_warmup, monkeypatch):
    """Warmup must go through a single-instance election like other schedulers.

    It shares the voice embedding check election: no new durable lock name.
    """
    monkeypatch.setenv('CLINIC_WEB_ONLY', '0')
    monkeypatch.setenv('SPEAKR_SKIP_BACKGROUND_TASKS', 'false')
    monkeypatch.setenv('PLOUDRLI_SKIP_BACKGROUND_TASKS', 'false')

    from src.app import app

    elected = {}

    def capture(app_, lock_name, start, description):
        elected[lock_name] = start
        return False

    with patch.object(startup, 'start_single_instance', capture), \
            patch.object(startup, 'bind_job_queue'), \
            patch.object(startup, 'initialize_asr_warmup') as warmup, \
            patch.object(startup, 'initialize_voice_embedding_check') as voice_check:
        startup.run_startup_tasks(app)
        warmup.assert_not_called()

        elected[startup.VOICE_EMBEDDING_CHECK_OWNER_LOCK]()

    warmup.assert_called_once_with(app)
    voice_check.assert_called_once_with(app)
