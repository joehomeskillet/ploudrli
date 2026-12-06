"""Policy-bound output of the exact original audio (PAR-EXP-009).

The caller claims the frozen attempt with ``begin_output`` first. This module
then re-checks authorisation, the revision binding and the client profile's
document-export capability, and returns only bytes whose hash equals the stored
original receipt. ``receipt_matches`` is the shared check used by the download
route. WG-EXP-009 tracks the open mail handoff clause; no EML is built here.
"""

from __future__ import annotations

import hashlib
import hmac
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from .config import client_capabilities
from .models import ClinicOriginal
from .output_attempts import UNKNOWN, OutputAttempt, OutputAttemptError, OutputSource

CHANNEL_AUDIO = "AUDIO"
FORMAT_ORIGINAL = "original"
EXPORT_PERMITTED = "permission_controlled"
_EXTENSION = re.compile(r"[A-Za-z0-9]{1,8}")
_MIME = {"wav": "audio/wav", "mp3": "audio/mpeg", "m4a": "audio/mp4", "ds2": "application/octet-stream",
         "dss": "application/octet-stream", "ogg": "audio/ogg", "webm": "audio/webm"}


class AudioOutputRefused(OutputAttemptError):
    """The original-audio output was refused; nothing was released."""


@dataclass(frozen=True)
class AudioArtifact:
    idempotency_key: str
    filename: str
    mimetype: str
    data: bytes
    sha256: str
    size: int


def export_allowed(profile: str, capabilities: Mapping[str, Any] | None = None) -> bool:
    """True only for a profile whose contract expressly grants permission-controlled export."""
    profiles = (capabilities if capabilities is not None else client_capabilities()).get("profiles") or {}
    entry = profiles.get(profile)
    return isinstance(entry, Mapping) and entry.get("document_export") == EXPORT_PERMITTED


def _checked(
    attempt: OutputAttempt, current: OutputSource, original: ClinicOriginal, *,
    allowed: bool, profile: str, capabilities: Mapping[str, Any] | None,
) -> None:
    if allowed is not True:
        raise AudioOutputRefused("output not authorised")
    if not export_allowed(profile, capabilities):
        raise AudioOutputRefused("client profile may not download audio")
    if attempt.source != current:
        raise AudioOutputRefused("stale output revision")
    if attempt.channel != CHANNEL_AUDIO or dict(attempt.format_settings).get("format") != FORMAT_ORIGINAL:
        raise AudioOutputRefused("attempt is not a frozen original-audio target")
    if attempt.status != UNKNOWN:
        raise AudioOutputRefused("claim the attempt before delivery")
    if original.dictation_id != attempt.source.dictation_id:
        raise AudioOutputRefused("original belongs to another dictation")


def receipt_matches(original: ClinicOriginal, digest: str, size: int) -> bool:
    """True when digest and size equal the immutable original receipt."""
    return (
        isinstance(digest, str)
        and hmac.compare_digest(digest, original.content_hash)
        and size == original.size_bytes
    )


def _read_verified(original: ClinicOriginal, read_bytes: Callable[[str], bytes]) -> tuple[bytes, str]:
    data = read_bytes(original.storage_key)
    digest = hashlib.sha256(data).hexdigest()
    if not receipt_matches(original, digest, len(data)):
        raise AudioOutputRefused("stored original does not match its receipt")
    return data, digest


def _extension(extension: str) -> str:
    ext = extension.lower().lstrip(".")
    if not _EXTENSION.fullmatch(ext):
        raise AudioOutputRefused("invalid audio extension")
    return ext


def export_original_audio(
    attempt: OutputAttempt, current: OutputSource, original: ClinicOriginal,
    read_bytes: Callable[[str], bytes], *, allowed: bool, profile: str, extension: str,
    capabilities: Mapping[str, Any] | None = None,
) -> AudioArtifact:
    """Return the exact original bytes and hash for a claimed ``original`` audio attempt."""
    _checked(attempt, current, original, allowed=allowed, profile=profile, capabilities=capabilities)
    ext = _extension(extension)
    data, digest = _read_verified(original, read_bytes)
    return AudioArtifact(attempt.idempotency_key, f"diktat-{original.id[:8]}.{ext}",
                         _MIME.get(ext, "application/octet-stream"), data, digest, len(data))
