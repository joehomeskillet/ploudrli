"""NS-01: short or silent live buffers and silence hallucinations stay out of the report."""

import pytest

from src.clinic.asr_silence import (
    LIVE_RATE,
    LIVE_SPEECH_RMS,
    MIN_LIVE_SECONDS,
    is_silence_artifact,
    live_buffer_untrusted,
    live_pcm_rms,
    live_pcm_seconds,
    reject_live_transcript,
)
from src.clinic.dictation_summary import usable


def _pcm(seconds, amplitude):
    count = int(seconds * LIVE_RATE)
    return amplitude.to_bytes(2, "little", signed=True) * count


def test_live_duration_and_rms_thresholds():
    silence = _pcm(1.0, 0)
    quiet = _pcm(1.0, 40)
    short_speech = _pcm(0.3, 3000)
    speech = _pcm(1.0, 3000)

    assert live_pcm_seconds(silence) == pytest.approx(1.0)
    assert live_pcm_seconds(short_speech) == pytest.approx(0.3)
    assert live_pcm_rms(silence) == 0.0
    assert live_pcm_rms(quiet) < LIVE_SPEECH_RMS
    assert live_pcm_rms(speech) >= LIVE_SPEECH_RMS
    assert live_buffer_untrusted(silence) is True
    assert live_buffer_untrusted(quiet) is True
    assert live_buffer_untrusted(short_speech) is True
    assert live_buffer_untrusted(speech) is False
    assert live_pcm_seconds(speech) >= MIN_LIVE_SECONDS


@pytest.mark.parametrize("text", [
    "Bis zum nächsten Mal.",
    "Nichts ist gestorben.",
    "Thank you for watching.",
    "Thanks for watching!",
    "Untertitel der Amara.org-Community",
])
def test_known_silence_artifacts(text):
    assert is_silence_artifact(text) is True
    assert usable(text) is False


def test_real_dictation_text_stays_usable():
    assert is_silence_artifact("Der Patient schläft ruhig.") is False
    assert usable("Der Patient schläft ruhig.") is True
    # A farewell that was actually spoken on a long buffer is kept by the live gate.
    farewell = "Bis zum nächsten Mal."
    assert reject_live_transcript(farewell, _pcm(2.0, 3000)) is False
    assert reject_live_transcript(farewell, _pcm(0.3, 3000)) is True
    assert reject_live_transcript("Guten Tag", _pcm(0.3, 0)) is True
    assert reject_live_transcript("Guten Tag", _pcm(1.0, 3000)) is False


def test_noise_and_silence_buffers_are_rejected():
    # Soft station noise under the speech RMS floor, and a 0.3 s speech remnant.
    soft = _pcm(1.0, 80)
    remnant = _pcm(0.3, 3000)
    assert live_pcm_rms(soft) < LIVE_SPEECH_RMS
    assert reject_live_transcript("Bis zum nächsten Mal.", soft) is True
    # Unknown text on a short or quiet, but not digitally silent, buffer is kept by the server:
    # quiet microphones and short phrases are saved as before. The browser speech gate holds them back.
    assert reject_live_transcript("Ein kurzer Satz.", remnant) is False
    assert reject_live_transcript("Ein leiser Satz.", soft) is False
    assert reject_live_transcript("Ein erfundener Satz.", _pcm(1.0, 0)) is True
    assert reject_live_transcript("Thank you for watching.", remnant) is True
    assert reject_live_transcript("Der Patient schläft ruhig.", _pcm(2.0, 3000)) is False
