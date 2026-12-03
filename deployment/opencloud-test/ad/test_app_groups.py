"""Validate the input contract before the Samba process receives any request."""
import string
import uuid

import pytest

from app_groups import roster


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
