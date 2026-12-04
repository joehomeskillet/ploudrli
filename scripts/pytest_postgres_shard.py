"""Opt-in pytest plugin for .github/workflows/test.yml's PostgreSQL matrix."""
import json
import os
from collections import defaultdict
from pathlib import Path
from time import monotonic

import pytest

from scripts.postgres_shards import select


def pytest_configure(config):
    config.pluginmanager.register(Recorder(), "postgres-shard-recorder")


class Recorder:
    def __init__(self):
        self.label = os.environ["POSTGRES_SHARD"]
        self.output = Path(os.environ["POSTGRES_SHARD_OUTPUT"])
        self.output.mkdir(parents=True, exist_ok=True)
        self.started = monotonic()
        self.completed = []
        self.outcomes = {}
        self.phases = defaultdict(dict)

    def write(self, name, value):
        (self.output / f"{name}.json").write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    @pytest.hookimpl(wrapper=True, tryfirst=True)
    def pytest_collection_modifyitems(self, config, items):
        # Run after other hooks, so -k/-m and existing collection filters occur first.
        result = yield
        inventory = [item.nodeid for item in items]
        self.write("inventory", inventory)
        selected = select(inventory, self.label)
        self.write("selected", selected)
        ids = set(selected)
        deselected = [item for item in items if item.nodeid not in ids]
        items[:] = [item for item in items if item.nodeid in ids]
        for item in items:
            item.user_properties.append(("nodeid", item.nodeid))
        if deselected:
            config.hook.pytest_deselected(items=deselected)
        return result

    def pytest_runtest_logreport(self, report):
        node = report.nodeid
        self.phases[node][report.when] = round(report.duration, 6)
        if report.failed:
            if report.when != "call":
                self.outcomes[node] = "error"
            elif self.outcomes.get(node) != "error":
                self.outcomes[node] = "failed"
        elif report.skipped and self.outcomes.get(node) not in {"failed", "error"}:
            self.outcomes[node] = "xfailed" if hasattr(report, "wasxfail") else "skipped"
        elif report.when == "call" and report.passed:
            self.outcomes[node] = "xpassed" if hasattr(report, "wasxfail") else "passed"

    def pytest_runtest_logfinish(self, nodeid):
        self.completed.append(nodeid)

    def pytest_sessionfinish(self):
        self.write("completed", self.completed)
        self.write("outcomes", self.outcomes)
        self.write("timings", {"seconds": round(monotonic() - self.started, 3), "nodes": self.phases})
