"""Partition the serial PostgreSQL test collection and compare CI run receipts."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree


def unique(values, label):
    counts = Counter(values)
    duplicates = [name for name, count in counts.items() if count > 1]
    if not counts or duplicates:
        raise ValueError(f"{label}: empty list or duplicate node IDs: {duplicates[:3]}")
    return set(counts)


def select(nodes, shard):
    """Keep modules intact, balancing by collected item count with stable tie breaks."""
    unique(nodes, "collection")
    counts = Counter(node.split("::", 1)[0] for node in nodes)
    owners = {}
    loads = [0, 0]
    for module, size in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])):
        index = 0 if loads[0] <= loads[1] else 1
        owners[module] = str(index + 1)
        loads[index] += size
    if not all(loads) or shard not in ("1", "2", "reference"):
        raise ValueError(f"Cannot make two nonempty shards for {shard!r}: {loads}")
    if shard == "reference":
        return list(nodes)
    return [node for node in nodes if owners[node.split("::", 1)[0]] == shard]


def read_json(directory, filename):
    return json.loads((directory / filename).read_text(encoding="utf-8"))


def junit_results(directory):
    root = ElementTree.parse(directory / "junit.xml").getroot()
    results = defaultdict(list)
    for case in root.iter("testcase"):
        props = case.findall("./properties/property[@name='nodeid']")
        if len(props) != 1 or not props[0].get("value"):
            raise ValueError(f"{directory.name}: JUnit case without a unique node ID")
        statuses = []
        for child in case:
            if child.tag in {"failure", "error", "skipped"}:
                statuses.append("xfail" if child.get("type") == "pytest.xfail" else child.tag)
        if len(statuses) <= 1:
            status = statuses[0] if statuses else "pass"
        elif statuses in (["skipped", "error"], ["xfail", "error"], ["error", "error"]):
            # pytest appends a failing teardown to a skipped call or a setup error.
            status = "error"
        else:
            raise ValueError(f"{directory.name}: ambiguous JUnit testcase status")
        results[props[0].get("value")].append(status)

    resolved = {}
    for node, rows in results.items():
        if len(rows) == 1:
            resolved[node] = rows[0]
        elif sorted(rows) == ["error", "failure"]:
            # pytest's xUnit emits separate cases for a failing call and failing teardown.
            resolved[node] = "error"
        else:
            raise ValueError(f"{directory.name}: duplicate JUnit result for {node!r}")
    return resolved


def verify(directory, reference):
    labels = ["1", "2"] + (["reference"] if reference else [])
    inventory = unique(read_json(directory / "postgres-shard-1", "inventory.json"), "inventory")
    combined = {}
    summary = {}
    for label in labels:
        path = directory / f"postgres-shard-{label}"
        full = read_json(path, "inventory.json")
        expected = set(select(full, label))
        selected = unique(read_json(path, "selected.json"), "selected")
        finished = unique(read_json(path, "completed.json"), "completed")
        outcomes = read_json(path, "outcomes.json")
        timings = read_json(path, "timings.json")
        if set(full) != inventory or not all(
            group == expected for group in (selected, finished, set(outcomes), set(timings["nodes"]))
        ):
            raise ValueError(f"{label}: collection, selection, completion, timings or JUnit node IDs differ")
        # xUnit represents a non-strict XPASS as a successful testcase.
        junit_status = {"passed": "pass", "xpassed": "pass", "failed": "failure",
                        "error": "error", "skipped": "skipped", "xfailed": "xfail"}
        if junit_results(path) != {node: junit_status[value] for node, value in outcomes.items()}:
            raise ValueError(f"{label}: JUnit and pytest outcomes differ")
        if label != "reference":
            if combined.keys() & outcomes.keys():
                raise ValueError("Shard node IDs overlap")
            combined.update(outcomes)
        elif outcomes != combined:
            different = sorted(node for node in inventory if outcomes.get(node) != combined.get(node))
            raise ValueError(f"Reference outcomes differ for {len(different)} node(s): {different[:5]}")
        summary[label] = {"nodes": len(selected), "seconds": timings["seconds"], "outcomes": dict(Counter(outcomes.values()))}
    if set(combined) != inventory:
        raise ValueError("The two shards do not cover the whole collection")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--reference", action="store_true")
    args = parser.parse_args()
    print(json.dumps(verify(args.directory, args.reference), indent=2, sort_keys=True))
