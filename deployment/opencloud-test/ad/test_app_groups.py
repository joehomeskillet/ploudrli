"""Validate the input contract before the Samba process receives any request."""
import json
from pathlib import Path
import string
import sys
import uuid

import pytest

from app_groups import operator_guid, roster


def sources():
    persons = [f"persona_{letter}" for letter in string.ascii_lowercase] + ["persona_last"]
    rows = [{"persona_id": name, "objectGUID": str(uuid.UUID(int=n+1)), "sAMAccountName": f"p-{n}"}
            for n, name in enumerate(persons)]
    text = ["## Klinik – Versorgung und Patientendokumentation (15 Personas)"]
    text.extend(f"| {name} | Name |" for name in persons[:15])
    text.append("## Klinik Services (12 Personas)")
    text.extend(f"| {name} | Name |" for name in persons[15:])
    return {"rows": rows}, "\n".join(text)


def test_scopes_and_names():
    accounts, categories = sources()
    req = roster(accounts, categories)
    assert set(req["targets"]["AP-Ploudrli"]) == {r["persona_id"] for r in accounts["rows"][:15]}
    assert set(req["targets"]["AP-OpenCloud"]) == set(req["guids"]) == set(req["sams"])
    assert req["sams"] == {r["persona_id"]: r["sAMAccountName"] for r in accounts["rows"]}


def test_new_seed_matrix_uses_this_directorys_persona_guids():
    receipt, categories = sources()
    rows = receipt["rows"]
    matrix = {"personas": {r["persona_id"]: r["sAMAccountName"] for r in rows},
              "objects": {r["sAMAccountName"]: {"objectGUID": r["objectGUID"]} for r in rows}}
    matrix["objects"]["oc-test-admin"] = {"objectGUID": str(uuid.uuid4())}
    assert roster(matrix, categories) == roster(receipt, categories)


@pytest.mark.parametrize("key", ["persona_id", "objectGUID", "sAMAccountName"])
def test_duplicate_source_identity_is_rejected(key):
    accounts, categories = sources()
    accounts["rows"][1][key] = accounts["rows"][0][key]
    with pytest.raises(ValueError):
        roster(accounts, categories)


def test_role_overlap_is_rejected():
    accounts, categories = sources()
    first, last = (accounts["rows"][index]["persona_id"] for index in (0, -1))
    with pytest.raises(ValueError):
        roster(accounts, categories.replace(last, first))


def test_new_clinic_roles_join_both_apps_and_service_and_sahag_only_opencloud():
    accounts, categories = sources()
    extra = ["sporttherapie", "kunsttherapie", "buchhaltung", "sahag_arbeitsintegration"]
    clinic, services = categories.split("## Klinik Services (12 Personas)")
    categories = (clinic + "| sporttherapie | Lars |\n| kunsttherapie | Mirjam |\n"
                  + "## Klinik Services (13 Personas)" + services + "\n| buchhaltung | Yvonne |\n"
                  + "## SAHAG (1 Persona)\n| sahag_arbeitsintegration | Pascal |")
    for index, persona in enumerate(extra, 28):
        accounts["rows"].append({"persona_id":persona, "objectGUID":str(uuid.UUID(int=index)),
                                 "sAMAccountName":f"p-{index}"})
    targets = roster(accounts, categories)["targets"]
    assert len(targets["AP-Ploudrli"]) == 17 and len(targets["AP-OpenCloud"]) == 31
    assert set(extra) & set(targets["AP-Ploudrli"]) == {"sporttherapie", "kunsttherapie"}
    assert set(extra) <= set(targets["AP-OpenCloud"])
    for index, persona in enumerate(("patientenadministration", "kueche"), 32):
        accounts["rows"].append({"persona_id": persona, "objectGUID": str(uuid.UUID(int=index)),
                                 "sAMAccountName": f"p-{index}"})
        categories = categories.replace("## SAHAG", f"| {persona} | Klinik Services |\n## SAHAG")
    expanded = roster(accounts, categories)["targets"]
    assert expanded["AP-Ploudrli"] == targets["AP-Ploudrli"]
    assert set(expanded["AP-OpenCloud"]) == set(targets["AP-OpenCloud"]) | {"patientenadministration", "kueche"}


def operator_source():
    members = {"pflege": "p-pflege", "kueche": "p-kueche", "sahag_arbeitsintegration": "p-sahag-arbeit"}
    operator = {"dn": "CN=oc-test-admin,OU=People,OU=Ploudrli-OpenCloud-Test,DC=int,DC=suedhang,DC=ch",
                "objectGUID": str(uuid.UUID(int=500))}
    objects = {sam: {"objectGUID": str(uuid.UUID(int=n))} for n, sam in enumerate(members.values(), 1)}
    return {"personas": members, "objects": {**objects, "oc-test-admin": operator}}


@pytest.mark.parametrize("problem", ["wrong_ou", "duplicate_guid", "persona_alias", "missing_account", "bad_guid"])
def test_operator_seed_rejects_changed_identity(problem):
    matrix = operator_source()
    entry = matrix["objects"]["oc-test-admin"]
    assert operator_guid(matrix) == entry["objectGUID"]
    if problem == "wrong_ou":
        entry["dn"] = entry["dn"].replace("OU=People", "OU=Services")
    elif problem == "duplicate_guid":
        matrix["objects"]["p-kueche"]["objectGUID"] = entry["objectGUID"]
    elif problem == "persona_alias":
        matrix["personas"]["pflege"] = "oc-test-admin"
    elif problem == "missing_account":
        matrix["objects"]["oc-kc-reader"] = matrix["objects"].pop("oc-test-admin")
    else:
        entry["objectGUID"] = "invalid-id"
    with pytest.raises((KeyError, ValueError)):
        operator_guid(matrix)


@pytest.fixture
def population_inputs(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "identity"))
    import verify_client_access as verifier
    monkeypatch.setattr(verifier, "STATE", tmp_path)
    matrix = operator_source()
    people = matrix["personas"]
    (tmp_path / "ad-matrix.json").write_text(json.dumps(matrix))
    operator = {"sAMAccountName": "oc-test-admin", **matrix["objects"]["oc-test-admin"]}
    receipt = {"technical_operator": operator, "accounts": people,
               "groups": {"AP-Ploudrli": {"sAMAccountNames": ["p-pflege", "oc-test-admin"],
                                          "technical_sAMAccountNames": ["oc-test-admin"], "persona_ids": ["pflege"]},
                          "AP-OpenCloud": {"sAMAccountNames": list(people.values()),
                                           "technical_sAMAccountNames": [], "persona_ids": list(people)}}}
    return verifier, receipt


def test_operator_access_and_separate_persona_counts(population_inputs):
    verifier, receipt = population_inputs
    _, login, cloud = verifier.population(receipt, expected_cloud=3, expected_ploudrli=1)
    assert login == {"oc-test-admin", "p-pflege"}
    assert cloud == {"p-pflege", "p-kueche", "p-sahag-arbeit"}
    with pytest.raises(RuntimeError, match="counts"):
        verifier.population(receipt, expected_cloud=3, expected_ploudrli=2)


@pytest.mark.parametrize(("group", "field", "value"), [
    ("AP-OpenCloud", "technical_sAMAccountNames", ["oc-test-admin"]),
    ("AP-Ploudrli", "technical_sAMAccountNames", ["oc-kc-reader"]),
    ("AP-Ploudrli", "technical_sAMAccountNames", ["oc-test-admin", "oc-test-admin"]),
    ("AP-Ploudrli", "sAMAccountNames", ["p-pflege"]),
    ("AP-Ploudrli", "sAMAccountNames", ["p-pflege", "p-kueche", "oc-test-admin"]),
    ("AP-Ploudrli", "sAMAccountNames", ["p-pflege", "oc-test-admin", "oc-test-admin"]),
    ("AP-Ploudrli", "persona_ids", ["pflege", "pflege"]),
    (None, "dn", "CN=oc-test-admin,OU=People,DC=other,DC=invalid"),
    (None, "sAMAccountName", "oc-ldap-reader"),
    (None, "objectGUID", str(uuid.UUID(int=501))),
])
def test_operator_receipt_rejected(population_inputs, group, field, value):
    verifier, receipt = population_inputs
    entry = receipt["groups"][group] if group else receipt["technical_operator"]
    entry[field] = value
    with pytest.raises(RuntimeError):
        verifier.population(receipt)


def test_directory_accepts_only_the_versioned_clinical_roster(monkeypatch):
    import directory
    categories = Path(__file__).resolve().parents[3] / "clinic-spec/planning/Ploudrli-Personagruppen.md"
    rows = [{"persona_id": role, "sAMAccountName": sam, "objectGUID": str(uuid.UUID(int=n))}
            for n, (role, sam) in enumerate(directory.PERSONAS.items(), 1)]
    request = roster({"rows": rows}, categories.read_text())
    assert set(request["targets"]["AP-Ploudrli"]) == directory.CLINICAL_PERSONAS
    assert len(directory.CLINICAL_PERSONAS) == 17
    assert len(request["targets"]["AP-OpenCloud"]) == 33
    monkeypatch.setattr(directory, "checked_directory", lambda: None)
    for excluded in ("kueche", "sahag_arbeitsintegration", "oc-ldap-reader"):
        request["targets"]["AP-Ploudrli"] = sorted(directory.CLINICAL_PERSONAS - {"pflege"} | {excluded})
        with pytest.raises(ValueError, match="Unexpected persona roster"):
            directory.app_groups({**request, "mode": "dry-run"})


@pytest.mark.parametrize("pending", [False, True])
def test_read_only_receipt_requires_convergence(monkeypatch, tmp_path, pending):
    import app_groups
    legacy, categories = sources()
    people = {row["persona_id"]: row["sAMAccountName"] for row in legacy["rows"]}
    matrix = {"personas": people, "objects": {row["sAMAccountName"]: {"objectGUID": row["objectGUID"]}
                                              for row in legacy["rows"]}}
    operator = operator_source()["objects"]["oc-test-admin"]
    matrix["objects"]["oc-test-admin"] = operator
    matrix_path, roster_path = tmp_path / "matrix.json", tmp_path / "roles.md"
    matrix_path.write_text(json.dumps(matrix))
    roster_path.write_text(categories)
    output = tmp_path / "receipt"
    monkeypatch.setattr(sys, "argv", ["app_groups.py", "dry-run", "--accounts", str(matrix_path),
                                     "--categories", str(roster_path), "--evidence-dir", str(output)])
    def read_only(mode, request):
        assert mode == "dry-run" and request["operator_guid"] == operator["objectGUID"]
        groups = {}
        for name, ids in request["targets"].items():
            extra = ["oc-test-admin"] if name == "AP-Ploudrli" else []
            groups[name] = {"persona_ids": ids, "technical_sAMAccountNames": extra,
                            "sAMAccountNames": sorted([people[p] for p in ids] + extra),
                            "objectGUID": str(uuid.uuid4()), "groupType": -2147483646}
        return {"groups": groups, "technical_operator": {"sAMAccountName": "oc-test-admin", **operator},
                "excluded_bind_account": {"sAMAccountName": "oc-ldap-reader", "objectGUID": str(uuid.uuid4())},
                "changes": [{"add_to": "AP-Ploudrli"}] if pending else []}
    monkeypatch.setattr(app_groups, "execute", read_only)
    if pending:
        with pytest.raises(SystemExit, match="pending"):
            app_groups.main()
        assert not output.exists()
    else:
        app_groups.main()
        receipt = json.loads((output / "Ploudrli-AD-Appgruppen.json").read_text())
        assert receipt["mode"] == "dry-run" and "applied" not in receipt
        assert receipt["groups"]["AP-Ploudrli"]["technical_sAMAccountNames"] == ["oc-test-admin"]
