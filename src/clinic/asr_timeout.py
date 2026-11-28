"""Request timeout and SDK retries for the OpenAI-compatible ASR connector.

The OpenAI SDK defaults (600 s read timeout, 2 internal retries) abort long CPU
transcriptions and then re-send them, so the aborted requests keep loading the
ASR server. TRANSCRIPTION_TIMEOUT (seconds) and TRANSCRIPTION_MAX_RETRIES
override them. Unset: 3600 s and 0 retries.
"""

from __future__ import annotations

import os
from typing import Any

TIMEOUT_ENV = 'TRANSCRIPTION_TIMEOUT'
MAX_RETRIES_ENV = 'TRANSCRIPTION_MAX_RETRIES'
CLINIC_DEFAULT_TIMEOUT = 3600.0
CLINIC_DEFAULT_MAX_RETRIES = 0


def _read(name: str, parse, check, expect: str, default):
    raw = os.environ.get(name, '').strip()
    if not raw:
        return default
    try:
        value = parse(raw)
    except ValueError:
        value = None
    if value is None or not check(value):
        raise ValueError(f'{name}={raw!r} is invalid: expected {expect}')
    return value


def client_options() -> dict[str, Any]:
    """Keyword arguments for OpenAI(...): timeout and max_retries.

    Raises ValueError with the variable name for a value that is not a
    positive number of seconds / a non-negative integer.
    """
    timeout = _read(TIMEOUT_ENV, float, lambda v: 0 < v < float('inf'),
                    'a positive number of seconds', CLINIC_DEFAULT_TIMEOUT)
    retries = _read(MAX_RETRIES_ENV, int, lambda v: v >= 0,
                    'a non-negative integer', CLINIC_DEFAULT_MAX_RETRIES)
    return {'timeout': timeout, 'max_retries': retries}
