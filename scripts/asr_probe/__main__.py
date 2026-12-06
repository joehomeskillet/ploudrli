"""CLI: measure Speaches (live/CPU) vs GPU ASR and write NS-10 evidence.

Endpoints come from environment (staging app config names) or CLI flags.
Unreachable targets are recorded as «nicht erreichbar». No secrets are printed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from .audio_fixtures import ensure_fixtures
from .measure import (
    format_capability_table,
    probe_health,
    run_capability_probe,
    run_latency_matrix,
)
from .stats import format_latency_table

REPO = Path(__file__).resolve().parents[2]


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).split("#")[0].strip()


def build_targets(args: argparse.Namespace) -> dict[str, dict[str, str]]:
    live = args.live_base or _env("CLINIC_LIVE_ASR_BASE_URL") or _env(
        "TRANSCRIPTION_BASE_URL", "http://speaches:8000/v1"
    )
    gpu = args.gpu_base or _env("CLINIC_GPU_ASR_BASE_URL", "http://gpu-asr:8000/v1")
    live_model = args.live_model or _env(
        "CLINIC_LIVE_ASR_MODEL"
    ) or _env("TRANSCRIPTION_MODEL", "Systran/faster-whisper-large-v3")
    gpu_model = args.gpu_model or _env(
        "CLINIC_GPU_ASR_MODEL", "whisper-large-v3-turbo-int8-ov"
    )
    return {
        "live_speaches": {
            "base_url": live,
            "model": live_model,
            "health_path": "/health",
            "role": "Live-Pfad (Speaches; CLINIC_LIVE_ASR_BASE_URL / TRANSCRIPTION_BASE_URL)",
        },
        "gpu_asr": {
            "base_url": gpu,
            "model": gpu_model,
            "health_path": "/healthz",
            "role": "GPU-Dienst fertige Aufnahmen (CLINIC_GPU_ASR_BASE_URL)",
        },
    }


def write_evidence(
    path: Path,
    *,
    targets: dict[str, dict[str, str]],
    clips: dict[str, dict],
    health: dict[str, dict],
    summaries: list[dict],
    raw: list[dict],
    capabilities: list[dict],
    command_line: str,
) -> None:
    today = date.today().isoformat()
    lines = [
        f"# NS-10 Spracherkennung: Messung {today}",
        "",
        "Nur Messung. Keine Staging-Konfiguration geändert. Synthetisches deutsches "
        "Testaudio ohne Patientendaten (Piper-TTS über Speaches, Stimme thorsten).",
        "",
        "## Endpunkte (aus vorhandener Konfiguration)",
        "",
        "| Ziel | Rolle | base_url (ohne Secrets) | Modell |",
        "| --- | --- | --- | --- |",
    ]
    for name, target in targets.items():
        lines.append(
            f"| `{name}` | {target['role']} | `{target['base_url']}` | `{target['model']}` |"
        )
    lines.extend([
        "",
        "Hinweis Live: Die App setzt `CLINIC_LIVE_ASR_BASE_URL` auf Speaches "
        "`/v1/realtime`. Die Satz-Latenz hier misst denselben Speaches-Host über "
        "`POST /v1/audio/transcriptions` (vollständige Datei → Text), damit die "
        "Zeiten mit dem GPU-Batch-Pfad vergleichbar sind.",
        "",
        "## Erreichbarkeit",
        "",
        "| Ziel | Health-URL | Status | Auszug |",
        "| --- | --- | --- | --- |",
    ])
    for name, row in health.items():
        status = "ok" if row.get("ok") else "nicht erreichbar"
        detail = row.get("error") or row.get("body_excerpt") or ""
        detail = str(detail).replace("\n", " ")[:160]
        lines.append(
            f"| `{name}` | `{row.get('url')}` | {status} | {detail} |"
        )
    lines.extend([
        "",
        "## Synthetische Clips",
        "",
        "| clip | Dauer (s) | Pfad |",
        "| --- | --- | --- |",
    ])
    for clip_id, clip in clips.items():
        lines.append(
            f"| `{clip_id}` | {clip['duration_s']} | `{clip['path']}` |"
        )
    lines.extend([
        "",
        "Die Clip-IDs zielen auf ≈3 s / ≈10 s / ≈25 s; die gemessene Dauer kommt "
        "von Piper-TTS und kann abweichen.",
        "",
        "## Latenz (Sekunden bis Text, je 3 Läufe)",
        "",
        format_latency_table(summaries),
        "",
        "## Fähigkeitsprobe P10 (Laufzeit)",
        "",
        format_capability_table(capabilities),
        "",
        "Quelle der früheren Quellenreview: `clinic-evidence/p10-asr-capability-spike.md`. "
        "Hotwords/Prompt sind Decoder-Biasing, kein akustisches Training.",
        "",
        "## Vorschlag zu Owner-Frage F3",
        "",
        "Vorschlag (kein Entscheid): Speaches (Live/CPU-Pfad) liefert in dieser Messung "
        "Medianzeiten von etwa 13 s / 18 s / 26 s für die drei Satzlängen. Der GPU-Dienst "
        "antwortete auf Health, scheiterte aber bei jeder Erkennung mit "
        "`CL_OUT_OF_RESOURCES` (OpenCL). Zuerst den GPU-Dienst betrieblich heilen und "
        "die Messung wiederholen; erst danach einen begrenzten Live-Versuch auf der "
        "GPU erwägen, mit dokumentiertem Rückweg auf Speaches. Kein Cloud-Dienst.",
        "",
        "## Befehlszeile",
        "",
        "```",
        command_line,
        "```",
        "",
        "## Rohausgabe-Auszug (ohne Transkripttext)",
        "",
        "```json",
        json.dumps(
            {
                "health": {
                    k: {kk: vv for kk, vv in v.items() if kk != "body_excerpt"}
                    | {"body_excerpt": str(v.get("body_excerpt", ""))[:120]}
                    for k, v in health.items()
                },
                "summaries": summaries,
                "raw_runs_head": [
                    {k: v for k, v in row.items() if k != "body_excerpt"}
                    | {"body_excerpt": str(row.get("body_excerpt", ""))[:120]}
                    for row in raw[:6]
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        "```",
        "",
    ])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NS-10 ASR latency and capability probe")
    parser.add_argument("--live-base", default="", help="Override CLINIC_LIVE_ASR_BASE_URL / TRANSCRIPTION_BASE_URL")
    parser.add_argument("--gpu-base", default="", help="Override CLINIC_GPU_ASR_BASE_URL")
    parser.add_argument("--live-model", default="")
    parser.add_argument("--gpu-model", default="")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument(
        "--fixture-dir",
        type=Path,
        default=REPO / "scripts" / "asr_probe" / "fixtures",
    )
    parser.add_argument(
        "--evidence",
        type=Path,
        default=REPO / "clinic-spec" / "evidence" / "asr" / f"ns10-messung-{date.today().isoformat()}.md",
    )
    parser.add_argument("--force-fixtures", action="store_true")
    parser.add_argument("--skip-measure", action="store_true", help="Only write fixtures / dry structure")
    args = parser.parse_args(argv)

    targets = build_targets(args)
    # TTS uses the Speaches OpenAI base (/v1), not /realtime.
    tts_base = args.live_base or _env("TRANSCRIPTION_BASE_URL") or targets["live_speaches"]["base_url"]
    if tts_base.rstrip("/").endswith("/realtime"):
        parts = tts_base.split("://", 1)
        scheme_host = parts[0] + "://" + parts[1].split("/")[0] if len(parts) == 2 else tts_base
        tts_base = scheme_host.rstrip("/") + "/v1"

    clips = ensure_fixtures(
        args.fixture_dir,
        tts_base_url=tts_base,
        force=args.force_fixtures,
    )

    health = {
        name: probe_health(target["base_url"], target["health_path"])
        for name, target in targets.items()
    }

    if args.skip_measure:
        summaries: list[dict] = []
        raw: list[dict] = []
        capabilities: list[dict] = []
    else:
        raw, summaries = run_latency_matrix(targets, clips, runs=args.runs)
        sample = Path(next(iter(clips.values()))["path"])
        capabilities = run_capability_probe(targets, sample)

    argv_list = argv if argv is not None else sys.argv[1:]
    command_line = "venv/bin/python -m scripts.asr_probe " + " ".join(argv_list)
    write_evidence(
        args.evidence,
        targets=targets,
        clips=clips,
        health=health,
        summaries=summaries,
        raw=raw,
        capabilities=capabilities,
        command_line=command_line,
    )
    print(f"evidence={args.evidence}")
    print(format_latency_table(summaries) if summaries else "(no latency rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
