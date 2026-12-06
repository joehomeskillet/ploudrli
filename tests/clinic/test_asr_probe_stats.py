"""Unit tests for scripts.asr_probe.stats (median / markdown table)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scripts.asr_probe.stats import format_latency_table, summarize_latencies


def test_summarize_latencies_median_min_max() -> None:
    summary = summarize_latencies([10.0, 14.0, 18.0])
    assert summary == {"median": 14.0, "min": 10.0, "max": 18.0, "n": 3}


def test_summarize_latencies_even_count_median() -> None:
    summary = summarize_latencies([1.0, 2.0, 3.0, 4.0])
    assert summary["median"] == 2.5
    assert summary["min"] == 1.0
    assert summary["max"] == 4.0
    assert summary["n"] == 4


def test_summarize_latencies_empty() -> None:
    assert summarize_latencies([]) == {"median": None, "min": None, "max": None, "n": 0}


def test_format_latency_table_markdown() -> None:
    table = format_latency_table(
        [
            {
                "target": "live_speaches",
                "clip": "approx_3s",
                "n": 3,
                "median": 1.2345,
                "min": 1.0,
                "max": 2.0,
                "note": "ok",
            },
            {
                "target": "gpu_asr",
                "clip": "approx_3s",
                "n": 0,
                "median": None,
                "min": None,
                "max": None,
                "note": "nicht erreichbar",
            },
        ]
    )
    assert table.startswith("| target | clip | n | median | min | max | note |")
    assert "| live_speaches | approx_3s | 3 | 1.234 | 1.000 | 2.000 | ok |" in table
    assert "| gpu_asr | approx_3s | 0 | — | — | — | nicht erreichbar |" in table


@pytest.mark.parametrize(
    "values,expected_median",
    [
        ([5.0], 5.0),
        ([5.0, 7.0], 6.0),
        ([9.0, 1.0, 5.0], 5.0),
    ],
)
def test_summarize_latencies_parametrized(values: list[float], expected_median: float) -> None:
    assert summarize_latencies(values)["median"] == expected_median
