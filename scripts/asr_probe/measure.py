"""HTTP latency and capability probes against Speaches and GPU ASR."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from .stats import format_latency_table, summarize_latencies

HEALTH_TIMEOUT = 5.0
TRANSCRIBE_TIMEOUT = 600.0


def _transcriptions_url(base_url: str) -> str:
    base = base_url.rstrip("/")
    if base.endswith("/audio/transcriptions"):
        return base
    if base.endswith("/v1"):
        return f"{base}/audio/transcriptions"
    if base.endswith("/realtime"):
        # Live URL points at /v1/realtime; same host serves /v1/audio/transcriptions.
        parts = urlsplit(base if "://" in base else f"http://{base}")
        return f"{parts.scheme}://{parts.netloc}/v1/audio/transcriptions"
    return f"{base}/v1/audio/transcriptions"


def _root(base_url: str) -> str:
    parts = urlsplit(base_url if "://" in base_url else f"http://{base_url}")
    return f"{parts.scheme}://{parts.netloc}"


def probe_health(base_url: str, path: str) -> dict[str, Any]:
    url = f"{_root(base_url)}{path}"
    started = time.perf_counter()
    try:
        with httpx.Client(timeout=HEALTH_TIMEOUT, trust_env=False, follow_redirects=False) as client:
            response = client.get(url)
        body = response.text[:500]
        return {
            "url": url,
            "ok": response.status_code < 300,
            "status_code": response.status_code,
            "latency_s": round(time.perf_counter() - started, 3),
            "body_excerpt": body,
        }
    except httpx.HTTPError as exc:
        return {
            "url": url,
            "ok": False,
            "status_code": None,
            "latency_s": round(time.perf_counter() - started, 3),
            "error": f"{type(exc).__name__}: {exc}",
        }


def transcribe_file(
    base_url: str,
    wav_path: Path,
    *,
    model: str,
    language: str = "de",
    response_format: str = "json",
    prompt: str | None = None,
    hotwords: str | None = None,
    word_timestamps: bool = False,
    timeout: float = TRANSCRIBE_TIMEOUT,
) -> dict[str, Any]:
    """POST multipart transcription. Never logs API keys or full transcripts."""
    url = _transcriptions_url(base_url)
    data: dict[str, Any] = {
        "model": model,
        "language": language,
        "response_format": response_format,
    }
    if prompt:
        data["prompt"] = prompt
    if hotwords:
        data["hotwords"] = hotwords
    files: list[tuple[str, Any]] = [
        ("file", (wav_path.name, wav_path.read_bytes(), "audio/wav")),
    ]
    if word_timestamps:
        files.append(("timestamp_granularities[]", (None, "word")))
    started = time.perf_counter()
    try:
        with httpx.Client(timeout=timeout, trust_env=False, follow_redirects=False) as client:
            response = client.post(url, data=data, files=files)
        elapsed = time.perf_counter() - started
    except httpx.HTTPError as exc:
        return {
            "ok": False,
            "url": url,
            "latency_s": round(time.perf_counter() - started, 3),
            "error": f"{type(exc).__name__}: {exc}",
        }
    excerpt = response.text[:400]
    parsed: Any = None
    text_len = None
    has_words = False
    has_confidence = False
    try:
        parsed = response.json()
        if isinstance(parsed, dict):
            text = parsed.get("text")
            if isinstance(text, str):
                text_len = len(text)
            words = parsed.get("words")
            has_words = isinstance(words, list) and len(words) > 0
            has_confidence = _has_confidence(parsed)
    except (ValueError, json.JSONDecodeError):
        parsed = None
    return {
        "ok": response.status_code < 300,
        "url": url,
        "status_code": response.status_code,
        "latency_s": round(elapsed, 3),
        "text_len": text_len,
        "has_words": has_words,
        "has_confidence": has_confidence,
        "body_excerpt": excerpt if response.status_code >= 300 else _safe_excerpt(parsed),
        "parsed_keys": sorted(parsed.keys()) if isinstance(parsed, dict) else None,
    }


def _has_confidence(payload: dict) -> bool:
    """True only for explicit confidence/probability fields (not VAD helpers)."""
    keys = ("confidence", "avg_logprob", "probability", "score")
    if any(k in payload for k in keys):
        return True
    for word in payload.get("words") or []:
        if isinstance(word, dict) and any(k in word for k in keys):
            return True
    for seg in payload.get("segments") or []:
        if isinstance(seg, dict) and any(k in seg for k in ("avg_logprob", "confidence", "probability")):
            return True
    return False


def _failure_note(result: dict[str, Any]) -> str:
    """Compact failure label; prefer engine error code over a long body dump."""
    excerpt = str(result.get("body_excerpt") or result.get("error") or "")
    code = result.get("status_code")
    marker = "CL_OUT_OF_RESOURCES"
    if marker in excerpt:
        label = f"engine_error {marker}"
    elif "engine_error" in excerpt:
        label = "engine_error"
    else:
        label = excerpt.replace("\n", " ")[:120]
    return f"HTTP {code}: {label}" if code else label


def _safe_excerpt(parsed: Any) -> str:
    """Short structural summary without transcript text."""
    if not isinstance(parsed, dict):
        return "(non-json)"
    summary = {
        "keys": sorted(parsed.keys()),
        "text_len": len(parsed["text"]) if isinstance(parsed.get("text"), str) else None,
        "words": len(parsed["words"]) if isinstance(parsed.get("words"), list) else None,
        "segments": len(parsed["segments"]) if isinstance(parsed.get("segments"), list) else None,
        "language": parsed.get("language"),
    }
    return json.dumps(summary, ensure_ascii=False)


def run_latency_matrix(
    targets: dict[str, dict[str, str]],
    clips: dict[str, dict],
    *,
    runs: int = 3,
) -> tuple[list[dict], list[dict]]:
    """Measure each target × clip × runs. Returns (raw_runs, summary_rows)."""
    raw: list[dict] = []
    summaries: list[dict] = []
    for target_name, target in targets.items():
        base = target["base_url"]
        model = target["model"]
        for clip_id, clip in clips.items():
            path = Path(clip["path"])
            latencies: list[float] = []
            note = ""
            for run_idx in range(1, runs + 1):
                result = transcribe_file(base, path, model=model, language="de")
                row = {
                    "target": target_name,
                    "clip": clip_id,
                    "run": run_idx,
                    **result,
                }
                raw.append(row)
                if result.get("ok"):
                    latencies.append(float(result["latency_s"]))
                else:
                    note = _failure_note(result)
            stats = summarize_latencies(latencies)
            summaries.append({
                "target": target_name,
                "clip": clip_id,
                "clip_duration_s": clip.get("duration_s"),
                "n": stats["n"],
                "median": stats["median"],
                "min": stats["min"],
                "max": stats["max"],
                "note": note or ("ok" if stats["n"] else "keine erfolgreichen Läufe"),
            })
    return raw, summaries


def run_capability_probe(
    targets: dict[str, dict[str, str]],
    sample_wav: Path,
) -> list[dict]:
    """P10-style feature table against each reachable engine."""
    rows: list[dict] = []
    for name, target in targets.items():
        base = target["base_url"]
        model = target["model"]
        health_path = target.get("health_path", "/health")
        health = probe_health(base, health_path)
        if not health.get("ok"):
            rows.append({
                "target": name,
                "feature": "(Erreichbarkeit)",
                "result": "nicht erreichbar",
                "detail": health.get("error") or f"HTTP {health.get('status_code')}",
            })
            continue

        # language=de
        lang = transcribe_file(base, sample_wav, model=model, language="de")
        rows.append({
            "target": name,
            "feature": "Sprache fest de",
            "result": "ja" if lang.get("ok") else "nein / Fehler",
            "detail": lang.get("body_excerpt") if lang.get("ok") else (
                lang.get("error") or f"HTTP {lang.get('status_code')}"
            ),
        })

        # word timestamps via verbose_json
        words = transcribe_file(
            base,
            sample_wav,
            model=model,
            language="de",
            response_format="verbose_json",
            word_timestamps=True,
        )
        rows.append({
            "target": name,
            "feature": "Wort-Zeitstempel",
            "result": "ja" if words.get("ok") and words.get("has_words") else (
                "teilweise" if words.get("ok") else "nein / Fehler"
            ),
            "detail": words.get("body_excerpt") if words.get("ok") else (
                words.get("error") or f"HTTP {words.get('status_code')}: {words.get('body_excerpt')}"
            ),
        })

        # confidence fields
        conf_ok = bool(words.get("ok") and words.get("has_confidence"))
        rows.append({
            "target": name,
            "feature": "Konfidenz",
            "result": "ja" if conf_ok else ("nicht im Antwortkörper" if words.get("ok") else "nein / Fehler"),
            "detail": f"keys={words.get('parsed_keys')}" if words.get("ok") else (
                words.get("error") or str(words.get("status_code"))
            ),
        })

        # prompt + hotwords acceptance (biasing, not training)
        bias = transcribe_file(
            base,
            sample_wav,
            model=model,
            language="de",
            prompt="Testdaten Kliniksyntax",
            hotwords="Testdaten,Befund",
        )
        rows.append({
            "target": name,
            "feature": "Hotwords/Prompt",
            "result": "angenommen" if bias.get("ok") else "abgelehnt / Fehler",
            "detail": bias.get("body_excerpt") if bias.get("ok") else (
                bias.get("error") or f"HTTP {bias.get('status_code')}: {bias.get('body_excerpt')}"
            ),
        })
    return rows


def format_capability_table(rows: list[dict]) -> str:
    return format_latency_table(
        rows,
        columns=("target", "feature", "result", "detail"),
    )
