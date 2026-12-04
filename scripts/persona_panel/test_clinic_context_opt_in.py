"""The panel sends a clinic working context only when a file is named for it."""

from pathlib import Path

try:
    import persona_panel
except ImportError:
    from scripts.persona_panel import persona_panel


def test_no_local_default_file_is_sent(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("PERSONA_CLINIC_CONTEXT", raising=False)
    state = tmp_path / ".local/share/tinytroupe"
    state.mkdir(parents=True)
    (state / "klinik-arbeitskontext.md").write_text("Rollen", encoding="utf-8")
    monkeypatch.setattr(persona_panel, "STATE_DIR", state)

    assert persona_panel.opted_in_clinic_context() == ""


def test_a_named_file_is_sent(tmp_path: Path, monkeypatch) -> None:
    path = tmp_path / "rollen.md"
    path.write_text("Rollen und Struktur\n", encoding="utf-8")
    monkeypatch.setenv("PERSONA_CLINIC_CONTEXT", str(path))

    assert persona_panel.opted_in_clinic_context() == "Rollen und Struktur"
