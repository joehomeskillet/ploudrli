"""Short LLM call limits and the title/summary hand-off.

On staging a local LLM stopped answering; the upstream client waits 600 s per
attempt and retries, so both transcription workers sat in title/summary calls
for over 15 minutes and no new recording was picked up. Here a call times out
fast with few retries, and a transcription job never calls the LLM itself: it
enqueues a follow-up job on the summary queue.

Qwen4 (TEXT_MODEL) may answer busy requests with HTTP 503 and Retry-After.
Title and summary send ``X-Qwen4-Priority: background`` and retry that case
with a bounded backoff inside CLINIC_LLM_TIMEOUT_SECONDS. Other errors keep
CLINIC_LLM_MAX_RETRIES (often 0). Connection refused fails the call once; the
job queue retries later.
"""
from __future__ import annotations

import email.utils
import os
import time
from datetime import datetime, timezone
from typing import Mapping, Optional

DEFAULT_TIMEOUT_SECONDS = 120
DEFAULT_MAX_RETRIES = 2

# Qwen4 parallel gateway: background work yields to interactive chat.
PRIORITY_HEADER = 'X-Qwen4-Priority'
PRIORITY_BACKGROUND = 'background'
BACKGROUND_OPERATIONS = frozenset({
    'summarization',
    'title_generation',
    'title',
})

# Busy (503 + Retry-After) retries are separate from CLINIC_LLM_MAX_RETRIES.
DEFAULT_BUSY_ATTEMPTS = 3
DEFAULT_BUSY_WAIT_CAP_SECONDS = 120.0


def _number(name: str, default, cast):
    try:
        return cast(os.environ.get(name, '').strip() or default)
    except ValueError:
        return default


def call_options() -> dict:
    """Per-call ``with_options`` arguments of the OpenAI client (retries back off in the SDK)."""
    return {
        'timeout': _number('CLINIC_LLM_TIMEOUT_SECONDS', DEFAULT_TIMEOUT_SECONDS, float),
        'max_retries': _number('CLINIC_LLM_MAX_RETRIES', DEFAULT_MAX_RETRIES, int),
    }


def limited(client):
    """Apply the clinic limits to this call."""
    return client.with_options(**call_options())


def local_text_client_ready(client):
    from src.clinic.config import is_local_model_url, text_model_is_local

    return (client is not None and text_model_is_local()
            and is_local_model_url(str(client.base_url)))


def is_background_operation(operation_type: Optional[str]) -> bool:
    """True when the call is title or summary and should yield to interactive chat."""
    return operation_type in BACKGROUND_OPERATIONS


def priority_headers(operation_type: Optional[str]) -> dict:
    """HTTP headers for Qwen4 priority; empty for chat and other interactive work."""
    if is_background_operation(operation_type):
        return {PRIORITY_HEADER: PRIORITY_BACKGROUND}
    return {}


def busy_attempts() -> int:
    """Maximum create attempts when the model answers 503 with Retry-After."""
    return max(1, int(_number('CLINIC_LLM_BUSY_ATTEMPTS', DEFAULT_BUSY_ATTEMPTS, int)))


def busy_wait_cap_seconds() -> float:
    """Upper bound for a single Retry-After wait."""
    return max(1.0, float(_number('CLINIC_LLM_BUSY_WAIT_CAP_SECONDS',
                                  DEFAULT_BUSY_WAIT_CAP_SECONDS, float)))


def _as_seconds(raw) -> Optional[float]:
    if raw is None:
        return None
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return float(raw)
    text = str(raw).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        pass
    try:
        when = email.utils.parsedate_to_datetime(text)
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        return (when - datetime.now(timezone.utc)).total_seconds()
    except (TypeError, ValueError, IndexError, OverflowError):
        return None


def retry_after_seconds(headers: Optional[Mapping], *, cap: Optional[float] = None) -> Optional[float]:
    """Seconds to wait from a Retry-After header, clamped to the busy wait cap."""
    if headers is None:
        return None
    # httpx.Headers is case-insensitive; plain dicts may not be.
    raw = None
    if hasattr(headers, 'get'):
        raw = headers.get('Retry-After')
        if raw is None and not hasattr(headers, 'getlist'):
            for key, value in headers.items():
                if str(key).lower() == 'retry-after':
                    raw = value
                    break
    seconds = _as_seconds(raw)
    if seconds is None:
        return None
    limit = busy_wait_cap_seconds() if cap is None else float(cap)
    return max(1.0, min(float(seconds), limit))


def busy_deadline(started_at: float) -> float:
    """Monotonic deadline for the whole busy-retry cycle (within clinic timeout)."""
    return started_at + float(call_options()['timeout'])


def sleep_for_busy(wait: float, deadline: float, sleeper=None) -> bool:
    """Sleep ``wait`` seconds if it still fits before ``deadline``. False = give up."""
    remaining = deadline - time.monotonic()
    if wait > remaining:
        return False
    (sleeper or time.sleep)(wait)
    return True
