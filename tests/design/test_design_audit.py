"""Gegenbeispiele und saubere Fixtures für scripts/design/design_audit.py (CC-04).

Jede Prüfung läuft im echten Chromium über statische Fixtures; ein nicht startender Browser ist ein
Fehler (Exit 2), nie ein Skip oder PASS.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "scripts" / "design" / "design_audit.py"
FIXTURE_CONFIG = ROOT / "tests" / "design" / "fixtures" / "audit.config.json"

# Ansicht -> (Viewport -> erwartete Befundtypen). None: die Kombination muss bestehen.
EXPECTED = {
    "clean": {"desktop": None, "touch": None},
    "size44-desktop": {"desktop": None},
    "size44-touch": {"touch": {"TARGET_SIZE"}},
    "bad-small-button": {"desktop": {"TARGET_SIZE"}, "touch": {"TARGET_SIZE"}},
    "bad-tab-box": {"desktop": {"NAVIGATION_WITH_BUTTON_CHROME"}, "touch": {"NAVIGATION_WITH_BUTTON_CHROME"}},
    "bad-no-focus": {"desktop": {"FOCUS_NOT_VISIBLE"}, "touch": {"FOCUS_NOT_VISIBLE"}},
    "bad-flat-action": {"desktop": {"ACTION_WITHOUT_VISIBLE_BUTTON"}, "touch": {"ACTION_WITHOUT_VISIBLE_BUTTON"}},
    "bad-small-text": {"desktop": {"TEXT_TOO_SMALL"}, "touch": {"TEXT_TOO_SMALL"}},
    "bad-contrast": {"desktop": {"CONTRAST"}, "touch": {"CONTRAST"}},
    "bad-unclassified": {"desktop": {"UNCLASSIFIED_TARGET"}, "touch": {"UNCLASSIFIED_TARGET"}},
    "bad-brand-box": {"desktop": {"BRAND_WITH_BOX"}, "touch": {"BRAND_WITH_BOX"}},
    "bad-account-box": {"desktop": {"ACCOUNT_WITH_EXTRA_BOX"}, "touch": {"ACCOUNT_WITH_EXTRA_BOX"}},
    "record-link-row": {"desktop": None, "touch": None},
    "bad-record-link-minibutton": {"desktop": {"NAVIGATION_WITH_BUTTON_CHROME"}, "touch": {"NAVIGATION_WITH_BUTTON_CHROME"}},
    "bad-tab-grey-underline": {"desktop": {"ACTIVE_TAB_WITHOUT_ACCENT_UNDERLINE", "INACTIVE_TAB_WITH_UNDERLINE"},
                               "touch": {"ACTIVE_TAB_WITHOUT_ACCENT_UNDERLINE", "INACTIVE_TAB_WITH_UNDERLINE"}},
    "select-arrow": {"desktop": None, "touch": None},
    "bad-select-arrow-no-color": {"desktop": {"CONTRAST_UNDETERMINED"}, "touch": {"CONTRAST_UNDETERMINED"}},
}


def audit(*args: str, env: dict | None = None, config: Path | None = FIXTURE_CONFIG) -> subprocess.CompletedProcess:
    cmd = [sys.executable, str(AUDIT)]
    if config is not None:
        cmd.append(f"--config={config}")
    import os

    return subprocess.run([*cmd, *args], capture_output=True, text=True, timeout=240, cwd=ROOT,
                          env={**os.environ, **(env or {})})


def blocked_detail(proc: subprocess.CompletedProcess) -> str:
    return json.loads(proc.stderr.strip().splitlines()[-1])["detail"]


@pytest.fixture(scope="module")
def full_run(tmp_path_factory):
    out = tmp_path_factory.mktemp("audit-out")
    proc = audit("--views=all", f"--out={out}")
    report = json.loads((out / "audit-report.json").read_text(encoding="utf-8"))
    return proc, report


def results_by_id(report: dict) -> dict:
    return {r["id"]: r for r in report["results"]}


def test_full_run_executes_every_combination_and_fails_on_counterexamples(full_run):
    proc, report = full_run
    expected = sum(len(v) for v in EXPECTED.values())
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert report["expectedCombinations"] == report["executedCombinations"] == expected
    assert report["status"] == "failed"
    assert report["counts"]["blocked"] == 0


@pytest.mark.parametrize("view,viewport,issue_types", [
    (view, viewport, types) for view, per in EXPECTED.items() for viewport, types in per.items()])
def test_combination_result(full_run, view, viewport, issue_types):
    _, report = full_run
    result = results_by_id(report)[f"{view}@{viewport}/light"]
    found = {i["type"] for i in result["issues"] if i["level"] == "error"}
    if issue_types is None:
        assert result["status"] == "passed", result["issues"]
        assert found == set()
        assert len(result["targets"]) >= 8, "saubere Fixture muss Prüfziele wirklich messen"
        assert result.get("screenshot") or result.get("screenshotError")
    else:
        assert result["status"] == "failed", result
        assert issue_types <= found, found


def test_clean_fixture_alone_exits_zero(tmp_path):
    proc = audit("--views=clean", f"--out={tmp_path}")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout.strip().splitlines()[-1])["status"] == "passed"


def test_flat_tab_with_underline_passes_and_boxed_tab_fails(full_run):
    _, report = full_run
    by_id = results_by_id(report)
    clean_tabs = [t for t in by_id["clean@desktop/light"]["targets"] if t["appearance"] == "tab"]
    assert len(clean_tabs) == 2
    assert all(t["kind"] == "navigation" for t in clean_tabs)


def test_row_surface_without_contrast_and_separator_pass_but_minibutton_title_fails(full_run):
    _, report = full_run
    by_id = results_by_id(report)
    row_links = [t for t in by_id["record-link-row@desktop/light"]["targets"] if t["appearance"] == "record-link"]
    assert len(row_links) == 2
    assert by_id["record-link-row@desktop/light"]["status"] == "passed"
    assert by_id["bad-record-link-minibutton@desktop/light"]["status"] == "failed"


def test_only_active_tab_carries_the_accent_underline(full_run):
    _, report = full_run
    by_id = results_by_id(report)
    tabs = [t for t in by_id["clean@desktop/light"]["targets"] if t["appearance"] == "tab"]
    assert sorted(t["active"] for t in tabs) == [False, True]
    grey = {i["type"] for i in by_id["bad-tab-grey-underline@desktop/light"]["issues"]}
    assert {"ACTIVE_TAB_WITHOUT_ACCENT_UNDERLINE", "INACTIVE_TAB_WITH_UNDERLINE"} <= grey


def test_menu_item_is_an_operation_not_navigation(tmp_path):
    cfg = json.loads(FIXTURE_CONFIG.read_text(encoding="utf-8"))
    cfg["views"]["clean"]["inventory"][1]["appearance"] = "menu-item"  # Navigation als menu-item ist widersprüchlich
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    proc = audit("--views=clean", config=path)
    assert proc.returncode == 2
    assert "widerspricht" in blocked_detail(proc)


def test_44_px_passes_desktop_but_not_touch(full_run):
    _, report = full_run
    by_id = results_by_id(report)
    assert by_id["size44-desktop@desktop/light"]["status"] == "passed"
    assert by_id["size44-touch@touch/light"]["status"] == "failed"


@pytest.mark.parametrize("args,needle", [
    (["--views=gibt-es-nicht"], "Unbekannte Auswahl"),
    (["--views="], "Leere Auswahl"),
    (["--views=clean,"], "Leere Auswahl"),
    (["--views=clean", "--viewports=tablet"], "Unbekannte Auswahl"),
    (["--views=clean", "--themes=sepia"], "Unbekannte Auswahl"),
    (["--views=clean", "--viewports="], "Leere Auswahl"),
    ([], "--views ist Pflicht"),
    (["--views=clean", "--nonsense=1"], "Unbekannte Optionen"),
])
def test_invalid_selection_is_blocked_never_pass(args, needle):
    proc = audit(*args)
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert needle in blocked_detail(proc)
    assert '"status": "passed"' not in proc.stdout


def test_missing_configuration_is_blocked(tmp_path):
    proc = audit("--views=clean", config=tmp_path / "nix.json")
    assert proc.returncode == 2
    assert "Konfiguration fehlt" in blocked_detail(proc)


def test_unready_configuration_is_blocked(tmp_path):
    cfg = json.loads(FIXTURE_CONFIG.read_text(encoding="utf-8"))
    cfg["readyForExecution"] = False
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    proc = audit("--views=clean", config=path)
    assert proc.returncode == 2
    assert "nicht bereit" in blocked_detail(proc)


def test_role_inventory_contradicting_appearance_is_blocked(tmp_path):
    cfg = json.loads(FIXTURE_CONFIG.read_text(encoding="utf-8"))
    cfg["views"]["clean"]["inventory"][0]["appearance"] = "button"  # Marke als Button ist widersprüchlich
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    proc = audit("--views=clean", config=path)
    assert proc.returncode == 2
    assert "widerspricht" in blocked_detail(proc)


def test_browser_that_does_not_start_is_blocked(tmp_path):
    proc = audit("--views=clean", f"--out={tmp_path}", env={"PLAYWRIGHT_CHROMIUM_EXECUTABLE": str(tmp_path / "kein-chromium")})
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "Browser nicht gestartet" in blocked_detail(proc)
    assert not (tmp_path / "audit-report.json").exists()


def test_unknown_app_page_is_blocked(tmp_path):
    cfg = json.loads(FIXTURE_CONFIG.read_text(encoding="utf-8"))
    cfg["views"] = {"x": {"type": "app", "page": "P99", "role": "author", "scope": "body", "readySelector": "body",
                          "inventory": cfg["views"]["clean"]["inventory"]}}
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    proc = audit("--views=x", config=path)
    assert proc.returncode == 2
    assert "Unbekannte Ansicht P99" in blocked_detail(proc)


def test_view_with_scope_matching_nothing_fails_not_passes(tmp_path):
    cfg = json.loads(FIXTURE_CONFIG.read_text(encoding="utf-8"))
    cfg["views"]["clean"]["scope"] = "#gibt-es-nicht"
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    proc = audit("--views=clean", "--viewports=desktop", f"--out={tmp_path}", config=path)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "SCOPE_COUNT" in proc.stdout or "NO_TARGETS_MEASURED" in proc.stdout


def test_inventory_selector_without_match_fails(tmp_path):
    cfg = json.loads(FIXTURE_CONFIG.read_text(encoding="utf-8"))
    cfg["views"]["clean"]["inventory"].append({"selector": "button.gibt-es-nicht", "kind": "operation",
                                               "appearance": "button", "evidence": "Test"})
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    proc = audit("--views=clean", "--viewports=desktop", f"--out={tmp_path}", config=path)
    assert proc.returncode == 1
    assert "INVENTORY_NO_MATCH" in proc.stdout


def test_explicit_exclusion_with_reason_is_reported_and_lets_view_pass(tmp_path):
    cfg = json.loads(FIXTURE_CONFIG.read_text(encoding="utf-8"))
    cfg["views"]["bad-unclassified"]["excluded"] = [{"selector": "button.stray", "reason": "Test: bewusst ausgenommen"}]
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    proc = audit("--views=bad-unclassified", "--viewports=desktop", f"--out={tmp_path}", config=path)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = json.loads((tmp_path / "audit-report.json").read_text(encoding="utf-8"))
    excluded = report["results"][0]["excluded"]
    assert excluded["count"] == 1 and excluded["entries"][0]["reason"]


def test_exclusion_without_reason_is_blocked(tmp_path):
    cfg = json.loads(FIXTURE_CONFIG.read_text(encoding="utf-8"))
    cfg["views"]["bad-unclassified"]["excluded"] = [{"selector": "button.stray"}]
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    proc = audit("--views=bad-unclassified", config=path)
    assert proc.returncode == 2
    assert "Begründung" in blocked_detail(proc)
