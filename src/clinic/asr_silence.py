"""Keep uncorroborated ASR text out of the clinical transcript."""

import io
import math
import re
import subprocess
import wave

import numpy as np


NO_SPEECH = 'no_speech'
_LOCAL_PROVIDERS = frozenset({'openai_whisper', 'asr_endpoint'})
_ARTIFACT_PHRASES = frozenset({'bis zum nächsten mal'})
_RATE = 16000
_FRAME = _RATE // 20  # 50 ms
_MAX_PROBE_SECONDS = 15


def _known_phrase(text):
    # Match the whole utterance, even when the endpoint includes a speaker prefix.
    text = re.sub(r'^\[[^\]\n]+\]:\s*', '', text.strip())
    return ' '.join(re.findall(r'\w+', text.casefold())) in _ARTIFACT_PHRASES


def _finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def _weak_segment(segment):
    probability, logprob = segment.no_speech_prob, segment.avg_logprob
    if not (_finite(probability) and _finite(logprob) and 0 <= probability <= 1 and logprob <= 0):
        return False
    return probability >= 0.8 and logprob <= -1.0


def _matches_stationary_sound(channel):
    # Check level AND zero crossings on the same signal. Skip digital silence
    # around a tone, while retaining evidence of any quieter, nonzero audio.
    count = len(channel) // _FRAME
    if count < 10 or channel[count * _FRAME:].any():
        return False
    frames = channel[:count * _FRAME].astype(np.float32).reshape(count, _FRAME)
    frames = frames[np.any(frames, axis=1)]
    if len(frames) < 10:
        return False
    levels = np.sqrt(np.mean(frames ** 2, axis=1))
    if levels.min() < 16 or levels.max() > levels.min() * 1.25:
        return False
    changes = np.count_nonzero(np.diff(frames >= 0, axis=1), axis=1)
    low, median, high = np.percentile(changes, [10, 50, 90])
    return median > 0 and high - low <= max(2, median * 0.18)


def _acoustic_no_speech(path, known_phrase):
    # Decode at most one second beyond the probe limit, so longer recordings
    # cannot be classified based on a silent lead-in. Keep channels separate.
    try:
        result = subprocess.run(
            ['ffmpeg', '-nostdin', '-v', 'error', '-i', str(path), '-map', '0:a:0',
             '-t', str(_MAX_PROBE_SECONDS + 1), '-ar', str(_RATE), '-c:a', 'pcm_s16le',
             '-f', 'wav', 'pipe:1'], capture_output=True, check=True, timeout=10,
        )
        with wave.open(io.BytesIO(result.stdout), 'rb') as pcm:
            samples = np.frombuffer(pcm.readframes(_RATE * _MAX_PROBE_SECONDS + 1), dtype='<i2')
            channels = samples.reshape(-1, pcm.getnchannels())
    except (OSError, subprocess.SubprocessError, EOFError, wave.Error, ValueError):
        return False  # Fall back to the segment evidence if decoding is inconclusive.
    if not len(channels):
        return False
    if len(channels) > _RATE * _MAX_PROBE_SECONDS:
        return not channels.any() and _confirm_long_silence(path)
    # A phrase is supporting evidence for steady noise or a tone. Speech at
    # ordinary low levels is never discarded based on an absolute RMS cutoff.
    return all(not channel.any() or (known_phrase and _matches_stationary_sound(channel))
               for channel in channels.T)


def _confirm_long_silence(path):
    # Measure the full audio stream with constant output size after a silent
    # lead-in. A timeout leaves the transcript to the segment checks.
    try:
        result = subprocess.run(
            ['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-v', 'info', '-i', str(path),
             '-map', '0:a:0', '-af', 'astats=measure_perchannel=none:measure_overall=Peak_level',
             '-f', 'null', '-'], capture_output=True, check=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return re.search(rb'^\[Parsed_astats[^\n]+\] Peak level dB: -inf\r?$', result.stderr, re.MULTILINE) is not None


def discard_non_speech(response, path):
    """Filter the local result before storage or chunk merge, keeping accepted timings."""
    if getattr(response, 'provider', None) not in _LOCAL_PROVIDERS:
        return
    segments = getattr(response, 'segments', None)
    if type(segments) is not list:
        response.segments = None
        segments = []
    speech = [segment for segment in segments if not _weak_segment(segment)]
    raw_text = ' '.join(segment.text for segment in segments if segment.text.strip()) or response.text or ''
    # A partly filtered response must never fall back to the backend's aggregate
    # text, as it still contains the rejected spans.
    removed = len(speech) != len(segments)
    all_weak = removed and not any(segment.text.strip() for segment in speech)
    no_speech = all_weak or _acoustic_no_speech(path, _known_phrase(raw_text))
    if no_speech:
        response.no_speech = True
        speech = []
    if removed or no_speech:
        response.segments = speech
        response.text = ' '.join(segment.text.strip() for segment in speech if segment.text.strip())
        speakers = {segment.speaker for segment in speech if segment.speaker}
        response.speakers = [speaker for speaker in response.speakers or [] if speaker in speakers]
        if response.speaker_embeddings:
            response.speaker_embeddings = {speaker: vector for speaker, vector in response.speaker_embeddings.items()
                                           if speaker in speakers}
