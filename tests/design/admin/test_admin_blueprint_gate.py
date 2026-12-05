#!/usr/bin/env python3
"""Gegenbeispiele für scripts/design/admin/verify_admin_blueprints.py (AWP-02).

Herkunft: Ploudrli_Admin_Blueprints 1.0, TOOLS/test_admin_blueprint_gate.py. Im
Repository angepasst: Quelle ist der echte Checkout, Register ist
docs/design/admin/ADMIN_REGISTRY.json. Jeder Test kopiert nur templates/admin.html,
die im Register referenzierten Quelldateien und vorhandene Evidenzdateien in ein
TemporaryDirectory. Keine Produktdaten, Netzwerkaufrufe, JS-Ausführung oder
Repository-Mutation.

Ausführen: venv/bin/python -m pytest tests/design/admin -q -p no:cacheprovider
Optional ADMIN_SOURCE_ROOT=/absoluter/pfad/zum/checkout setzen. Fehlt
templates/admin.html dort, ist das ein Fehler, kein übersprungener Test.

Ein künstliches passed-Evidenzfixture prüft nur den positiven Zweig des Gates;
es wird niemals als reale Implementierungs-, Browser- oder Securityprüfung
ausgegeben.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path, PurePosixPath


REPO_ROOT = Path(__file__).resolve().parents[3]
SOURCE_ROOT = Path(os.environ.get("ADMIN_SOURCE_ROOT", REPO_ROOT))
REGISTRY_PATH = REPO_ROOT / "docs" / "design" / "admin" / "ADMIN_REGISTRY.json"
GATE_PATH = REPO_ROOT / "scripts" / "design" / "admin" / "verify_admin_blueprints.py"

_spec = importlib.util.spec_from_file_location("verify_admin_blueprints", GATE_PATH)
_gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_gate)
parse_source, validate = _gate.parse_source, _gate.validate


def _relative(path) -> PurePosixPath | None:
    """Nur unauffällige relative Pfade kopieren; alles andere meldet der Validator selbst."""
    if not isinstance(path, str) or not path.strip() or "\\" in path:
        return None
    candidate = PurePosixPath(path)
    if candidate.is_absolute() or ".." in candidate.parts:
        return None
    return candidate


def _source_files(registry) -> set[PurePosixPath]:
    files = {PurePosixPath(path) for path in (
        "templates/admin.html", "templates/group-admin.html", "static/js/app.modular.js", "src/api/admin.py",
    )}
    for page in registry.get("pages", []):
        for ref in ("componentRef", "capabilityRef"):
            path = _relative((page.get(ref) or {}).get("path"))
            if path is not None:
                files.add(path)
    return files


def _evidence_files(registry) -> set[PurePosixPath]:
    files = set()
    for page in registry.get("pages", []):
        for state in (page.get("stateCoverage") or {}).values():
            path = _relative(state.get("evidence")) if isinstance(state, dict) else None
            if path is not None:
                files.add(path)
    return files


def _copy(files, src_root: Path, dst_root: Path) -> None:
    for relative in files:
        src = src_root / relative
        if src.is_file():
            target = dst_root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)


class AdminBlueprintContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (SOURCE_ROOT / "templates/admin.html").is_file():
            raise RuntimeError(f"Quellsnapshot fehlt: {SOURCE_ROOT}; ADMIN_SOURCE_ROOT passend setzen.")
        cls.base_registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        cls.base_source = (SOURCE_ROOT / "templates/admin.html").read_text(encoding="utf-8")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ploudrli-admin-gate-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source_root = self.root / "source"
        self.source_root.mkdir()
        _copy(_source_files(self.base_registry), SOURCE_ROOT, self.source_root)
        _copy(_evidence_files(self.base_registry), REGISTRY_PATH.parent, self.root)
        self.registry_path = self.root / "ADMIN_REGISTRY.json"
        self.registry = copy.deepcopy(self.base_registry)

    def run_gate(self, phase="contract"):
        self.registry_path.write_text(json.dumps(self.registry, ensure_ascii=False), encoding="utf-8")
        return validate(self.registry_path, self.source_root, phase)

    def error_codes(self, report):
        self.assertEqual(report["outcome"], "failed", report)
        return {item["code"] for item in report["errors"]}

    def write_source(self, source):
        (self.source_root / "templates/admin.html").write_text(source, encoding="utf-8")

    def mark_implemented_with_evidence(self, evidence):
        for page in self.registry["pages"]:
            page["implementationStatus"] = "implemented"
            for state in page["stateCoverage"].values():
                state.update(status="passed", evidence=evidence)

    def test_delivered_contract_and_known_fixture_routes(self):
        result = self.run_gate()
        self.assertEqual(result["outcome"], "passed", result["errors"])
        # Aktuelles Routerinventar des Checkouts; das Gate selbst kennt keine feste Anzahl.
        # Ein neues Ziel verlangt Registereintrag und Anpassung dieser Liste.
        expected = {
            "directory", "categories", "regex", "columns", "preferences",
            "admin-pools", "authors", "users", "vocabulary", "commands-templates",
            "asr-profiles", "import", "devices", "jobs", "activity", "acceptance", "stats",
            "settings", "models", "recording-templates", "services", "audit",
        }
        self.assertEqual({p["id"] for p in result["sourceInventory"]["pages"]}, expected)
        declared = sum(p.get("implementationStatus") == "implemented" for p in self.base_registry["pages"])
        self.assertEqual(result["counts"]["implementedPages"], declared)
        self.assertEqual(result["productAcceptance"], "not_assessed")

    def test_new_clinic_route_without_registry_fails(self):
        changed = self.base_source.replace(
            "const defs = [", "const defs = [\n { id: 'new-admin', label: 'Neue Seite', probe: null, comp: DirectoryHost, props: {} },", 1
        ).replace("const SLUG_BY_ID = {", "const SLUG_BY_ID = { 'new-admin': 'neue-seite',", 1)
        self.write_source(changed)
        result = self.run_gate()
        self.assertEqual(result["counts"]["sourcePages"], 23)
        self.assertIn("unregistered-route", self.error_codes(result))

    def test_new_jinja_route_without_registry_fails(self):
        changed = self.base_source.replace(
            "{% set clinic_system_sections = {",
            "{% set clinic_system_sections = { '#/system/neue-seite': {'tab': 'new-system', 'label': 'Neu'},", 1
        )
        self.write_source(changed)
        result = self.run_gate()
        self.assertEqual(result["counts"]["sourcePages"], 23)
        self.assertIn("unregistered-route", self.error_codes(result))

    def test_orphan_registry_entry_fails(self):
        page = copy.deepcopy(self.registry["pages"][0])
        page.update(id="orphan", route="/admin#/orphan", order=999)
        self.registry["pages"].append(page)
        self.assertIn("orphan-page", self.error_codes(self.run_gate()))

    def test_duplicate_registry_route_fails(self):
        self.registry["pages"][1]["route"] = self.registry["pages"][0]["route"]
        self.assertIn("duplicate-route", self.error_codes(self.run_gate()))

    def test_unknown_blueprint_fails(self):
        self.registry["pages"][0]["blueprintId"] = "ABP-99"
        self.assertIn("blueprint", self.error_codes(self.run_gate()))

    def test_missing_required_state_fails(self):
        del self.registry["pages"][0]["stateCoverage"]["loading"]
        self.assertIn("missing-state", self.error_codes(self.run_gate()))

    def test_missing_source_file_does_not_pass_empty_inventory(self):
        (self.source_root / "templates/admin.html").unlink()
        self.assertIn("source-inventory", self.error_codes(self.run_gate()))

    def test_unknown_parser_structure_fails(self):
        self.write_source(self.base_source.replace("const defs = [", "const defs = buildDefinitions([", 1))
        self.assertIn("source-inventory", self.error_codes(self.run_gate()))

    def test_unknown_all_defs_input_fails(self):
        self.write_source(self.base_source.replace("defs.concat(v8defs, policyDefs)", "defs.concat(v8defs, policyDefs, extraDefs)", 1))
        self.assertIn("source-inventory", self.error_codes(self.run_gate()))

    def test_dynamic_spread_in_definitions_fails(self):
        self.write_source(self.base_source.replace("const defs = [", "const defs = [...extraDefs,", 1))
        self.assertIn("source-inventory", self.error_codes(self.run_gate()))

    def test_missing_reference_anchor_fails(self):
        self.registry["pages"][0]["capabilityRef"]["anchor"] = "not_an_existing_capability_anchor"
        self.assertIn("source-ref", self.error_codes(self.run_gate()))

    def test_source_alias_cannot_disappear(self):
        self.registry["aliases"] = []
        self.assertIn("missing-source-alias", self.error_codes(self.run_gate()))

    def test_declared_planned_implementation_cannot_pass(self):
        # Unabhängig vom Migrationsstand des Registers: eine geplante Seite mit offenem Zustand.
        page = self.registry["pages"][0]
        page["implementationStatus"] = "planned"
        next(iter(page["stateCoverage"].values())).update(status="not_run", evidence=None)
        codes = self.error_codes(self.run_gate("implementation"))
        self.assertIn("implementation-pending", codes)
        self.assertIn("state-not-passed", codes)

    def test_implemented_with_not_run_states_cannot_pass(self):
        for page in self.registry["pages"]:
            page["implementationStatus"] = "implemented"
        next(iter(self.registry["pages"][0]["stateCoverage"].values())).update(status="not_run", evidence=None)
        self.assertIn("state-not-passed", self.error_codes(self.run_gate("implementation")))

    def test_passed_without_evidence_cannot_pass_even_contract(self):
        self.mark_implemented_with_evidence(None)
        self.assertIn("missing-evidence", self.error_codes(self.run_gate()))

    def test_passed_with_nonexistent_evidence_cannot_pass(self):
        self.mark_implemented_with_evidence("EVIDENZ/does-not-exist.log")
        self.assertIn("missing-evidence", self.error_codes(self.run_gate("implementation")))

    def test_evidence_cannot_traverse_outside_package(self):
        self.mark_implemented_with_evidence("../outside.log")
        self.assertIn("missing-evidence", self.error_codes(self.run_gate("implementation")))

    def test_empty_evidence_is_not_evidence(self):
        (self.root / "empty.log").write_text("", encoding="utf-8")
        self.mark_implemented_with_evidence("empty.log")
        self.assertIn("missing-evidence", self.error_codes(self.run_gate("implementation")))

    def test_additional_declared_domain_state_cannot_remain_not_run(self):
        (self.root / "fixture.log").write_text("SYNTHETISCHES TESTFIXTURE: keine Produktabnahme.\n", encoding="utf-8")
        self.mark_implemented_with_evidence("fixture.log")
        self.registry["pages"][0]["stateCoverage"]["additional-domain-mutation"] = {
            "status": "not_run", "evidence": None
        }
        result = self.run_gate("implementation")
        self.assertIn("state-not-passed", self.error_codes(result))
        self.assertTrue(any(error["location"].endswith("additional-domain-mutation") for error in result["errors"]))

    def test_synthetic_complete_declarations_only_pass_contract_scope(self):
        (self.root / "fixture.log").write_text("SYNTHETISCHES TESTFIXTURE: keine echte Produktabnahme.\n", encoding="utf-8")
        self.mark_implemented_with_evidence("fixture.log")
        result = self.run_gate("implementation")
        self.assertEqual(result["outcome"], "passed", result["errors"])
        self.assertEqual(result["productAcceptance"], "not_assessed")
        self.assertIn("Evidenzdateien werden nur", " ".join(result["limitations"]))

    def test_duplicate_json_keys_fail_closed(self):
        self.registry_path.write_text('{"schemaVersion":"1.0","schemaVersion":"wrong"}', encoding="utf-8")
        self.assertIn("registry-unreadable", self.error_codes(validate(self.registry_path, self.source_root, "contract")))

    def test_malformed_metadata_produces_failed_report(self):
        page = self.registry["pages"][0]
        page["blueprintId"] = ["ABP-01"]
        page["groupId"] = {"id": "people"}
        page["implementationStatus"] = {"status": "implemented"}
        page["stateCoverage"]["loading"]["status"] = ["passed"]
        codes = self.error_codes(self.run_gate())
        self.assertIn("schema", codes)
        self.assertIn("state-evidence", codes)

    def test_source_inventory_is_not_derived_from_registry(self):
        inventory = parse_source(self.base_source)
        self.registry["pages"] = []
        result = self.run_gate()
        for key in ("pages", "aliases"):
            self.assertEqual(result["sourceInventory"][key], inventory[key])
        self.assertIn("unregistered-route", self.error_codes(result))

    def test_additional_mounts_detect_source_and_registry_drift(self):
        for mount in ("clinic-shell", "team"):
            with self.subTest(mount=mount):
                self.registry = copy.deepcopy(self.base_registry)
                entry = next(item for item in self.registry["additionalMounts"] if item["id"] == mount)
                entry["views" if mount == "clinic-shell" else "targets"].pop()
                self.assertIn("additional-mount", self.error_codes(self.run_gate()))


if __name__ == "__main__":
    unittest.main()
