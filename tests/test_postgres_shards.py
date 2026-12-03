"""Exercise the actual serial pytest plugin and the stdlib-only CI comparison."""
import json
import os
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree

import pytest

from scripts.postgres_shards import junit_results, select, verify


def test_shards_are_stable_disjoint_and_keep_module_order():
    a = ["tests/a.py::test_a", "tests/a.py::test_b"]
    b = ["tests/b.py::test_a"]
    c = ["tests/c.py::test_a"]
    nodes = b + a + c
    assert select(nodes, "1") == a
    assert select(nodes, "2") == b + c
    assert select(nodes, "reference") == nodes
    assert set(select(list(reversed(nodes)), "2")) == set(b + c)
    for invalid in ([], a, a + b + b):
        with pytest.raises(ValueError):
            select(invalid, "1")


def test_actual_pytest_receipts_and_reference_comparison(tmp_path):
    # An actual pytest subprocess also checks Unicode, filtered-out IDs,
    # skip/xfail/xpass/failure/error and real JUnit node-ID properties.
    (tmp_path / "test_fast.py").write_text(
        "import pytest\n"
        "def test_works(): pass\n"
        "def test_skipped(): pytest.skip('fixture')\n"
        "@pytest.mark.xfail(reason='fixture')\n"
        "def test_xfailed(): assert False\n"
        "@pytest.mark.xfail(reason='fixture')\n"
        "def test_xpassed(): pass\n"
        "def test_excluded(): assert False\n"
    )
    (tmp_path / "test_errors.py").write_text(
        "import pytest\n"
        "def test_failed(): assert False\n"
        "@pytest.fixture\n"
        "def problem(): raise RuntimeError('fixture')\n"
        "def test_error(problem): pass\n"
        "def finalizer(): raise RuntimeError('teardown')\n"
        "@pytest.fixture\n"
        "def bad_end(request): request.addfinalizer(finalizer)\n"
        "@pytest.fixture\n"
        "def bad_start_end(bad_end): raise RuntimeError('setup')\n"
        "def test_setup_and_teardown_error(bad_start_end): pass\n"
        "def test_skip_and_teardown_error(bad_end): pytest.skip('fixture')\n"
        "def test_xfail_and_teardown_error(bad_end): pytest.xfail('fixture')\n"
        "def test_call_failure_and_teardown_error(bad_end): assert False\n"
        "@pytest.mark.parametrize('value',[1],ids=['ä-µ'])\n"
        "def test_parameter(value): assert value == 1\n"
    )
    output = tmp_path / "receipts"
    root = Path(__file__).resolve().parents[1]
    for label in ("1", "2", "reference"):
        path = output / f"postgres-shard-{label}"
        result = subprocess.run(
            [sys.executable, "-m", "pytest", ".", "-q", "-p", "no:cacheprovider",
             "-p", "scripts.pytest_postgres_shard", "-k", "not excluded",
             f"--junitxml={path}/junit.xml"],
            cwd=tmp_path, capture_output=True, text=True,
            env={"PATH": os.environ["PATH"], "PYTHONPATH": str(root),
                 "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "POSTGRES_SHARD": label,
                 "POSTGRES_SHARD_OUTPUT": str(path)}
        )
        assert result.returncode in (0, 1), result.stdout + result.stderr
        if label == "reference":
            assert result.returncode == 1

    summary = verify(output, reference=True)
    assert summary["reference"]["outcomes"] == {
        "passed": 2, "skipped": 1, "xfailed": 1, "xpassed": 1, "failed": 1, "error": 5,
    }
    assert summary["1"]["nodes"] + summary["2"]["nodes"] == summary["reference"]["nodes"] == 11
    assert all(job["seconds"] > 0 for job in summary.values())
    path = output / "postgres-shard-reference" / "outcomes.json"
    outcomes = json.loads(path.read_text())
    for phase in ("setup", "skip", "xfail", "call_failure"):
        assert outcomes[f"test_errors.py::test_{phase}_and_teardown_error"] == "error"
    outcomes["test_fast.py::test_works"] = "skipped"
    path.write_text(json.dumps(outcomes))
    with pytest.raises(ValueError, match="JUnit and pytest outcomes differ"):
        verify(output, reference=True)
    # Both JUnit and the separate genuine outcomes can agree locally yet
    # disagree with the reference, for example on a non-strict XPASS.
    outcomes["test_fast.py::test_works"] = "xpassed"
    path.write_text(json.dumps(outcomes))
    with pytest.raises(ValueError, match="Reference outcomes differ"):
        verify(output, reference=True)
    xml_path = path.with_name("junit.xml")
    tree = ElementTree.parse(xml_path)
    suite = tree.find(".//testsuite")
    case = next(c for c in suite.findall("testcase") if c.get("name") == "test_works")
    # Two contradictory outcomes in the same call are still invalid evidence.
    failure = ElementTree.SubElement(case, "failure")
    skip = ElementTree.SubElement(case, "skipped")
    tree.write(xml_path)
    with pytest.raises(ValueError, match="ambiguous JUnit"):
        junit_results(xml_path.parent)
    case.remove(failure)
    case.remove(skip)
    suite.append(case)
    tree.write(xml_path)
    with pytest.raises(ValueError, match="duplicate JUnit"):
        verify(output, reference=True)
    assert "reference" not in verify(output, reference=False)
    completed = output / "postgres-shard-1" / "completed.json"
    ids = json.loads(completed.read_text())
    completed.write_text(json.dumps(ids + ids[:1]))
    with pytest.raises(ValueError, match="duplicate"):
        verify(output, reference=False)
    completed.write_text(json.dumps(ids[1:]))
    with pytest.raises(ValueError, match="node IDs differ"):
        verify(output, reference=False)
