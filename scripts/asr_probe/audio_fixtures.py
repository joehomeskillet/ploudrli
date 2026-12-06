"""Synthetic German WAV fixtures for NS-10 (no patient audio)."""

from __future__ import annotations

import json
import wave
from pathlib import Path

import httpx

# Documented Speaches TTS model already installed on staging (see /v1/models).
DEFAULT_TTS_MODEL = "speaches-ai/piper-de_DE-thorsten-medium"
DEFAULT_TTS_VOICE = "thorsten"

# Approximate spoken lengths; TTS rate varies. Texts are synthetic clinic phrases.
CLIP_TEXTS: dict[str, str] = {
    "approx_3s": (
        "Testdaten. Keine echten Patientendaten. Kurzer Befund: Zustand stabil."
    ),
    "approx_10s": (
        "Testdaten. Keine echten Patientendaten. Der synthetische Bericht nennt "
        "eine stabile Atmung, normalen Puls und keine neuen Beschwerden seit "
        "gestern Abend. Die Person trinkt ausreichend und schläft durch. "
        "Weiteres Vorgehen bleibt unverändert bis zur nächsten Besprechung."
    ),
    "approx_25s": (
        "Testdaten. Keine echten Patientendaten. Dies ist ein längerer "
        "synthetischer Diktatsatz für die Tempo-Messung der Spracherkennung. "
        "Der imaginäre Verlauf beschreibt ruhigen Schlaf, ausreichende Flüssigkeit "
        "und eine geplante Besprechung am nächsten Werktag. Es gibt keine "
        "Notfallzeichen und keine Dosisänderung. Zusätzlich wird festgehalten, "
        "dass die Stimmung ausgeglichen wirkt, die Orientierung erhalten ist "
        "und keine neuen Schmerzen genannt wurden. Der Text dient nur der "
        "Messung von Erkennungszeit und Fähigkeiten und enthält keine echten "
        "Personendaten und keine echten klinischen Angaben."
    ),
}


def wav_duration_seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / float(handle.getframerate())


def synthesize_wav(
    text: str,
    dest: Path,
    *,
    tts_base_url: str,
    model: str = DEFAULT_TTS_MODEL,
    voice: str = DEFAULT_TTS_VOICE,
    timeout: float = 120.0,
) -> float:
    """POST Speaches /v1/audio/speech and write a WAV. Returns duration seconds."""
    url = tts_base_url.rstrip("/") + "/audio/speech"
    if not url.endswith("/v1/audio/speech"):
        # Accept either http://host:8000/v1 or http://host:8000
        base = tts_base_url.rstrip("/")
        if base.endswith("/v1"):
            url = f"{base}/audio/speech"
        else:
            url = f"{base}/v1/audio/speech"
    payload = {
        "model": model,
        "input": text,
        "voice": voice,
        "response_format": "wav",
    }
    with httpx.Client(timeout=timeout, trust_env=False, follow_redirects=False) as client:
        response = client.post(url, json=payload)
    if response.status_code >= 300:
        raise RuntimeError(
            f"TTS HTTP {response.status_code}: {response.text[:200]}"
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(response.content)
    return wav_duration_seconds(dest)


def ensure_fixtures(
    out_dir: Path,
    *,
    tts_base_url: str,
    force: bool = False,
) -> dict[str, dict]:
    """Create or reuse the three synthetic clips. Returns metadata per clip id."""
    out_dir.mkdir(parents=True, exist_ok=True)
    meta: dict[str, dict] = {}
    for clip_id, text in CLIP_TEXTS.items():
        path = out_dir / f"{clip_id}.wav"
        if force or not path.is_file():
            duration = synthesize_wav(text, path, tts_base_url=tts_base_url)
        else:
            duration = wav_duration_seconds(path)
        meta[clip_id] = {
            "path": str(path),
            "duration_s": round(duration, 3),
            "text_chars": len(text),
            "synthetic": True,
            "contains_patient_data": False,
        }
    (out_dir / "manifest.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return meta
