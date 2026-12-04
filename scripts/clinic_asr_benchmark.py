#!/usr/bin/env python3
"""Evaluate a local ASR test set against thresholds fixed in advance."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.clinic.asr_benchmark import main


if __name__ == "__main__":
    raise SystemExit(main())
