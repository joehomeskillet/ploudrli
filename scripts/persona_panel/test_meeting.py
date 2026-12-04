"""Unit tests for meeting and skill-tree helpers (no model, no tinytroupe)."""

import json
from pathlib import Path
from threading import Lock
from time import sleep

import pytest

try:
    from meeting import (
        PersonaSpec,
        format_skill_tree,
        group_skills,
        load_clinic_context,
        load_population,
        meeting_brief,
        run_ids,
    )
except ImportError:
    from scripts.persona_panel.meeting import (
        PersonaSpec,
        format_skill_tree,
        group_skills,
        load_clinic_context,
        load_population,
        meeting_brief,
        run_ids,
    )


def _write_agent(path: Path, name: str | None = None, title: str | None = None, skills=None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    persona = {"skills": skills if skills is not None else ["Fachliche Doku"]}
    if name is not None:
        persona["name"] = name
    if title is not None:
        persona["occupation"] = {"title": title}
    path.write_text(json.dumps({"type": "TinyPerson", "persona": persona}), encoding="utf-8")


def test_group_skills_assigns_fach_and_werkzeug() -> None:
    grouped = group_skills(["Professional documentation", "Werkzeug: Stations-PC"])

    assert grouped == {
        "Fach": ["Professional documentation"],
        "Werkzeug": ["Stations-PC"],
    }


def test_load_clinic_context_strips_whitespace(tmp_path: Path) -> None:
    path = tmp_path / "context.txt"
    path.write_text(" \nOrganigramm\n\t", encoding="utf-8")

    assert load_clinic_context(path) == "Organigramm"


def test_load_clinic_context_returns_empty_for_missing_file(tmp_path: Path) -> None:
    assert load_clinic_context(tmp_path / "missing.txt") == ""


def test_meeting_brief_contains_topic_skill_and_prior_statement() -> None:
    brief = meeting_brief(
        "Uebergabe Ambulatorium",
        ["Anwendungseinführung", "Werkzeug: Diktiergerät"],
        prior=[("Dr. Wyss", "Status muss sofort sichtbar sein.")],
    )

    assert "Uebergabe Ambulatorium" in brief
    assert "Anwendungseinführung" in brief
    assert "Dr. Wyss: Status muss sofort sichtbar sein." in brief
    assert "TALK einmal, dann DONE" in brief


def test_format_skill_tree_contains_group_id_and_fach() -> None:
    tree = format_skill_tree([
        PersonaSpec(
            id="arzt_ambulant",
            group="Klinik",
            path=Path("Klinik/arzt_ambulant.agent.json"),
            name="Dr. Wyss",
            title="Arzt im Ambulatorium",
            skills=("Outpatient addiction medicine", "Werkzeug: Klinik-Laptop"),
        )
    ])

    assert "Klinik\n" in tree
    assert "  arzt_ambulant — Dr. Wyss (Arzt im Ambulatorium)" in tree
    assert "    Fach\n      - Outpatient addiction medicine" in tree
    assert "    Werkzeug\n      - Klinik-Laptop" in tree


def test_load_population_handles_nested_fallback_and_duplicate_stems(tmp_path: Path) -> None:
    panel_dir = tmp_path / "panel"
    pop_dir = tmp_path / "population"
    _write_agent(panel_dir / "flat_one.agent.json", name="Flat One", title="Tester")

    fallback = load_population(panel_dir, population_dir=tmp_path / "missing")
    assert list(fallback) == ["flat_one"]
    assert fallback["flat_one"].group == "Panel"

    _write_agent(pop_dir / "IT" / "app_mgr.agent.json", skills=["Sitzung: Release-Board"])
    _write_agent(pop_dir / "Klinik" / "pflege.agent.json", name="Pflege", title="Dipl. Pflege")
    loaded = load_population(panel_dir, population_dir=pop_dir)
    assert list(loaded) == ["app_mgr", "pflege"]
    assert loaded["app_mgr"].group == "IT"
    assert loaded["app_mgr"].name == "app_mgr"
    assert loaded["app_mgr"].title == "app_mgr"
    assert loaded["pflege"].group == "Klinik"

    _write_agent(pop_dir / "SAHAG" / "pflege.agent.json", name="Dup", title="Dup")
    with pytest.raises(ValueError, match="pflege"):
        load_population(panel_dir, population_dir=pop_dir)


def test_run_ids_sequential_preserves_order() -> None:
    calls = []

    run_ids(["a", "b", "c"], calls.append, parallel=False)

    assert calls == ["a", "b", "c"]


def test_run_ids_parallel_overlaps_workers() -> None:
    lock = Lock()
    active = 0
    peak = 0
    calls = []

    def worker(pid: str) -> None:
        nonlocal active, peak
        with lock:
            calls.append(pid)
            active += 1
            peak = max(peak, active)
        sleep(0.2)
        with lock:
            active -= 1

    run_ids(["a", "b", "c"], worker, parallel=True, workers=3)

    assert sorted(calls) == ["a", "b", "c"]
    assert peak >= 2


def test_run_ids_parallel_propagates_worker_error() -> None:
    def worker(pid: str) -> None:
        if pid == "b":
            raise RuntimeError("worker b failed")

    with pytest.raises(RuntimeError, match="worker b failed"):
        run_ids(["a", "b", "c"], worker, parallel=True, workers=3)
