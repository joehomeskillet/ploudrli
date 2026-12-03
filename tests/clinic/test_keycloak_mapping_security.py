"""Issuer isolation, stable native ownership and a real local account binding."""

from time import time

from src.clinic import keycloak_mappings as km, opencloud_identity as identity
from src.clinic.routes_keycloak_admin import PATH
from src.database import db
from src.models import GroupMembership
from test_keycloak_mappings import _gid, _link, _put, _save, pool_db, world  # noqa: F401

# ruff: noqa: F811 -- pytest resolves the two imported fixtures by parameter name.


def member(world):
    return GroupMembership.query.filter_by(
        group_id=world["staff"].group_id, user_id=world["person"].id
    ).one_or_none()


def test_mapping_union_and_disjoint_group_switch_preserve_managed_ownership(world):
    uid, sub, pool = world["person"].id, world["person_sub"], world["staff"].id
    _save(
        world,
        [
            {"group_id": world[g], "target_id": pool}
            for g in ["role_group", "author_group"]
        ],
    )
    for group in ["role_group", "author_group"]:
        world["catalog"].members[sub] = {world["admission"], world[group]}
        assert km.reconcile(uid, sub)["reason"] == "ok"
        assert member(world).role == "member"
    world["catalog"].members[sub] = {world["admission"]}
    assert km.reconcile(uid, sub) == {"changed": True, "reason": "ok"}
    assert member(world) is None


def test_scoped_lead_adds_only_the_role_difference(world):
    uid, sub, pool = world["person"].id, world["person_sub"], world["staff"]
    original = GroupMembership(group_id=pool.group_id, user_id=uid, role="member")
    db.session.add(original)
    db.session.commit()
    original_id = original.id
    _save(world, [{"group_id": world["role_group"], "target_id": "lead:" + pool.id}])
    assert km.reconcile(uid, sub)["changed"]
    assert (member(world).role, member(world).id) == ("admin", original_id)
    assert not world["person"].is_admin
    world["catalog"].members[sub] = {world["admission"]}
    assert km.reconcile(uid, sub)["changed"]
    assert (member(world).role, member(world).id) == ("member", original_id)


def test_issuer_change_fails_closed_without_reusing_old_rules(world, monkeypatch):
    uid, sub = world["person"].id, world["person_sub"]
    client, headers, saved = _save(
        world, [{"group_id": world["role_group"], "target_id": world["staff"].id}]
    )
    assert km.reconcile(uid, sub)["changed"]
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ISSUER", "https://other.example/realms/other")
    assert client.get(PATH, headers=headers).json["mappings"] == []
    assert _put(world, client, headers, saved["revision"], []).status_code == 409
    assert km.reconcile(uid, sub)["reason"] == "identity_unverified"
    assert member(world).role == "member"


def test_new_issuer_cannot_apply_unbound_legacy_rules(world):
    _, _, saved = _save(
        world, [{"group_id": world["role_group"], "target_id": world["staff"].id}]
    )
    pin = db.session.get(km.ClinicKeycloakIssuer, 1)
    db.session.delete(pin)
    db.session.commit()
    assert (
        km.reconcile(world["person"].id, world["person_sub"])["reason"]
        == "realm_mismatch"
    )
    assert member(world) is None


def test_keycloak_admin_requires_bound_current_session_and_both_local_roles(world):
    for user in (world["plain"], world["identity_only"], world["admin"]):
        _link(user, _gid(), world["catalog"].issuer)
        client, headers = world["client"](user)
        with client.session_transaction() as s:
            s.update(
                clinic_provider="keycloak",
                keycloak_admitted_uid=str(user.id),
                keycloak_admitted_issuer=world["catalog"].issuer,
                keycloak_admitted_until=time() + 100,
            )
        expected = 200 if user.id == world["admin"].id else 403
        assert client.get(PATH, headers=headers).status_code == expected
        if expected == 200:
            with client.session_transaction() as s:
                s["clinic_security_version"] += 1
            assert client.get(PATH, headers=headers).status_code == 403
            with client.session_transaction() as s:
                s["clinic_security_version"] -= 1
                s["keycloak_admitted_until"] = time() - 1
            assert client.get(PATH, headers=headers).status_code == 403
            with client.session_transaction() as s:
                s["keycloak_admitted_until"] = time() + 100
            binding = db.session.get(identity.ClinicOpenCloudIdentity, user.id)
            binding.subject = None
            db.session.commit()
            assert client.get(PATH, headers=headers).status_code == 403


def test_changed_native_row_keeps_manual_replacement(world):
    from sqlalchemy import func

    uid, sub, pool = world["person"].id, world["person_sub"], world["staff"]
    _save(world, [{"group_id": world["role_group"], "target_id": pool.id}])
    assert km.reconcile(uid, sub)["changed"]
    existing = member(world)
    new_id = db.session.query(func.max(GroupMembership.id)).scalar() + 1
    db.session.delete(existing)
    db.session.flush()
    db.session.add(
        GroupMembership(id=new_id, user_id=uid, group_id=pool.group_id, role="member")
    )
    db.session.commit()
    world["catalog"].members[sub] = {world["admission"]}
    assert km.reconcile(uid, sub)["reason"] == "ok"
    assert (
        member(world).id == new_id
        and km.ClinicKeycloakAssignment.query.filter_by(user_id=uid).count() == 0
    )


def test_same_revision_only_one_of_two_independent_writers_commits(world):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    clients = [world["client"](world["admin"]) for _ in range(2)]
    # The no-op initial save creates the real singleton. The two writers use its same revision.
    _, _, initial = _save(world, [])
    requests = [
        [{"group_id": world[group], "target_id": world["staff"].id}]
        for group in ("role_group", "author_group")
    ]
    barrier = Barrier(2)

    def put(i):
        client, headers = clients[i]
        barrier.wait(timeout=8)
        return client.put(
            PATH,
            headers=headers,
            json={"revision": initial["revision"], "mappings": requests[i]},
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        replies = list(executor.map(put, range(2)))
    assert sorted(r.status_code for r in replies) == [200, 409]
    saved = next(i for i, r in enumerate(replies) if r.status_code == 200)
    current = clients[0][0].get(PATH, headers=clients[0][1]).json
    assert current["mappings"] == requests[saved]
    assert current["revision"] != initial["revision"]
