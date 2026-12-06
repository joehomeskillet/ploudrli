"""Latency aggregation for the NS-10 ASR probe (stdlib only)."""

from __future__ import annotations

import statistics
from typing import Iterable, Sequence


def summarize_latencies(values: Sequence[float]) -> dict[str, float | None]:
    """Return median, min and max in seconds. Empty input yields nulls."""
    finite = [float(v) for v in values if isinstance(v, (int, float))]
    finite = [v for v in finite if v == v]  # drop NaN
    if not finite:
        return {"median": None, "min": None, "max": None, "n": 0}
    return {
        "median": float(statistics.median(finite)),
        "min": float(min(finite)),
        "max": float(max(finite)),
        "n": len(finite),
    }


def format_latency_table(
    rows: Iterable[dict],
    *,
    columns: Sequence[str] | None = None,
) -> str:
    """Markdown table for latency rows.

    Each row is a mapping with at least ``target``, ``clip``, ``median``,
    ``min``, ``max`` (seconds or None). Missing keys become «—».
    """
    cols = list(columns or ("target", "clip", "n", "median", "min", "max", "note"))
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    lines = [header, sep]
    for row in rows:
        cells = []
        for col in cols:
            value = row.get(col)
            if value is None or value == "":
                cells.append("—")
            elif isinstance(value, float):
                cells.append(f"{value:.3f}")
            else:
                cells.append(str(value).replace("\n", " ").replace("|", "/"))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)
