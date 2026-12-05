"""Keep the local Speaches ASR model loaded (NS-11).

After a Speaches restart the first live utterance pays roughly ten seconds of
model load and live dictation can fail. This module sends a short bundled WAV
through the existing batch transcription connector (``TRANSCRIPTION_BASE_URL``)
using the live model name, once at app start and then on a configurable
interval. Failures are logged only; nothing is stored and no queue job is
created.
"""

from __future__ import annotations

import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)

WARMUP_FILENAME = 'asr_warmup_v1.wav'
WARMUP_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'assets',
    WARMUP_FILENAME,
)

DISABLE_ENV = 'DISABLE_ASR_WARMUP'
INTERVAL_ENV = 'ASR_WARMUP_INTERVAL_MINUTES'
DEFAULT_INTERVAL_MINUTES = 30
LIVE_MODEL_ENV = 'CLINIC_LIVE_ASR_MODEL'


def warmup_disabled() -> bool:
    """True when the operator turned the warmup off."""
    return os.environ.get(DISABLE_ENV, '').strip().lower() in ('1', 'true', 'yes')


def warmup_interval_minutes() -> int:
    """Minutes between warmups. ``0`` or a negative value disables the loop.

    Missing or empty env falls back to ``DEFAULT_INTERVAL_MINUTES``. Non-integer
    values also fall back so a typo never starts a tight loop.
    """
    raw = os.environ.get(INTERVAL_ENV, '').strip()
    if not raw:
        return DEFAULT_INTERVAL_MINUTES
    try:
        return int(raw)
    except ValueError:
        logger.warning(
            'Ignoring invalid %s=%r; using default %s minutes',
            INTERVAL_ENV, raw, DEFAULT_INTERVAL_MINUTES,
        )
        return DEFAULT_INTERVAL_MINUTES


def warmup_model() -> Optional[str]:
    """Model id sent with the warmup request.

    Prefer an explicit live-model pin so the same Speaches weights stay loaded
    for live dictation. Otherwise use the clinic's default transcription model;
    ``None`` lets the connector use its own configured default.
    """
    if LIVE_MODEL_ENV in os.environ:
        pinned = os.environ.get(LIVE_MODEL_ENV, '').strip()
        return pinned or None
    try:
        from src.services.transcription_defaults import resolve_transcription_model
        return resolve_transcription_model(None)
    except Exception as exc:
        logger.debug('Could not resolve default transcription model for warmup: %s', exc)
        return None


def run_warmup(app=None) -> bool:
    """Send the bundled clip once. Never raises; returns True on success."""
    log = getattr(app, 'logger', None) or logger

    if warmup_disabled():
        log.debug('ASR warmup skipped (%s is set)', DISABLE_ENV)
        return False

    if not os.path.exists(WARMUP_PATH):
        log.warning('ASR warmup skipped: bundled clip missing at %s', WARMUP_PATH)
        return False

    try:
        from src.services.transcription.base import TranscriptionRequest
        from src.services.transcription.provider_tasks import audio_task_key
        from src.services.transcription.registry import get_registry

        connector = get_registry().get_active_connector()
        model = warmup_model()
        with open(WARMUP_PATH, 'rb') as audio:
            connector.transcribe(TranscriptionRequest(
                audio_file=audio,
                filename=WARMUP_FILENAME,
                mime_type='audio/wav',
                language='de',
                diarize=False,
                model=model,
                task_key=audio_task_key('speakr-asr-warmup', WARMUP_PATH),
            ))
    except Exception as exc:
        log.warning(
            'ASR warmup failed: %s. This came from the periodic Speaches '
            'warmup with %s; no recording was affected.',
            exc, WARMUP_FILENAME,
        )
        return False

    log.info(
        'ASR warmup completed (model=%s, clip=%s)',
        model or 'connector-default', WARMUP_FILENAME,
    )
    return True
