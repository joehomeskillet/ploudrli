"""T-057: the production profile starts only with resolved pins."""

import json

import pytest

from src.clinic.startup import require_resolved_pins


def _lock(tmp_path, monkeypatch, text, profile="production"):
    path = tmp_path / "lock.json"
    if text is not None:
        path.write_text(text, encoding="utf-8")
    monkeypatch.setenv("CLINIC_UPSTREAM_LOCK", str(path))
    monkeypatch.setenv("CLINIC_PROFILE", profile)
    monkeypatch.setenv("TRANSCRIPTION_CONNECTOR", "openai_whisper")


@pytest.mark.parametrize("text", [
    json.dumps({"status": "image_and_asr_hashes_unresolved_production_blocked"}),
    json.dumps({"status": ""}),
    json.dumps({}),
    "not json",
    None,
])
def test_production_refuses_an_open_or_unreadable_lock(tmp_path, monkeypatch, text):
    _lock(tmp_path, monkeypatch, text)
    with pytest.raises(RuntimeError, match="unresolved image and ASR model pins"):
        require_resolved_pins()


def test_production_starts_with_a_resolved_lock(tmp_path, monkeypatch):
    _lock(tmp_path, monkeypatch, json.dumps({"status": "all_pins_recorded"}))
    require_resolved_pins()


@pytest.mark.parametrize("profile", ["staging", "dev-mock", ""])
def test_other_profiles_ignore_the_lock(tmp_path, monkeypatch, profile):
    _lock(tmp_path, monkeypatch, None, profile)
    require_resolved_pins()
