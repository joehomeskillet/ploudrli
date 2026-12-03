"""Keycloak group-id mapping. Synthetic catalog only; no live directory calls."""

import uuid

import pytest
from flask import Flask, g, jsonify, session
from flask_login import LoginManager, login_user
from flask_wtf.csrf import CSRFProtect, generate_csrf

from src.app import app as real_app
from src.clinic import opencloud_identity, identity, keycloak_mappings as km, pools
from src.clinic.models import ClinicDictation
from src.clinic.pool_policy import author_pool_ids
from src.clinic.routes_keycloak_admin import PATH, blueprint
from src.database import db
from src.models import AuditEvent, Group, GroupMembership, Recording, User

from test_pools import pool_db as pool_db


def _suffix():
    return uuid.uuid4().hex[:8]


def _gid():
    return str(uuid.uuid4())


class Catalog:
    def __init__(self):
        self.issuer = "https://keycloak.example.invalid/realms/suedhang"
        self.client_id = "ploudrli"
        self.client_secret = "must-not-leak"
        self.groups = []
        self.members = {}
        self.fail_list = False
        self.fail_subject = False
        self.subject_calls = []

    def list_groups(self):
        if self.fail_list:
            raise RuntimeError("down")
        return [dict(group) for group in self.groups]

    def groups_for_subject(self, signed_sub):
        self.subject_calls.append(signed_sub)
        if self.fail_subject:
            raise RuntimeError("down")
        return set(self.members.get(signed_sub, ()))


def _account(name, *, admin=False, identity_admin=False):
    suffix = _suffix()
    user = User(username="k" + suffix, email=suffix + "@example.invalid", password="x",
                is_admin=admin, name=name)
    db.session.add(user)
    db.session.flush()
    db.session.add(identity.ClinicAccountPolicy(
        user_id=user.id, status="active", is_identity_admin=identity_admin))
    db.session.commit()
    return user


def _link(user, subject, issuer):
    db.session.add(opencloud_identity.ClinicOpenCloudIdentity(
        user_id=user.id, issuer=issuer, object_guid=_gid(), subject=subject))
    db.session.commit()


@pytest.fixture
def world(pool_db, monkeypatch):
    identity.create_tables()
    opencloud_identity.create_tables()
    km.create_tables()
    tag = _suffix()
    admin = _account("Admin " + tag, admin=True, identity_admin=True)
    plain = _account("Plain " + tag, admin=True)
    identity_only = _account("Ident " + tag, identity_admin=True)
    person = _account("Person " + tag)
    other = _account("Other " + tag)
    author = _account("Author " + tag)
    catalog = Catalog()
    monkeypatch.setenv("PLOUDRLI_KEYCLOAK_ISSUER",catalog.issuer)
    admission, role_group, author_group, decoy = _gid(), _gid(), _gid(), _gid()
    catalog.groups = [
        {"id": admission, "name": "AP-Ploudrli", "path": "/AP-Ploudrli"},
        {"id": role_group, "name": "Schreiber", "path": "/Schreiber"},
        {"id": author_group, "name": "Autoren", "path": "/Autoren"},
        {"id": decoy, "name": "Schreiber", "path": "/andere/Schreiber"},
    ]
    person_sub, other_sub = "sub-person-" + tag, "sub-other-" + tag
    catalog.members[person_sub] = {admission, role_group, author_group}
    catalog.members[other_sub] = {admission, role_group, author_group}
    _link(person, person_sub, catalog.issuer)
    _link(other, other_sub, catalog.issuer)
    pool = pools.create_author_pool("A-" + tag, actor_id=admin.id)
    staff = pools.create_staff_pool("S-" + tag, actor_id=admin.id)
    pools.link_staff_pool(pool.id, staff.id, actor_id=admin.id)
    manual = Group(name="M-" + tag, created_by=admin.id)
    db.session.add(manual)
    db.session.commit()
    km.set_directory(catalog)
    flask = Flask(__name__)
    flask.config.update(TESTING=True, SECRET_KEY="synthetic",
                        SQLALCHEMY_DATABASE_URI=real_app.config["SQLALCHEMY_DATABASE_URI"])
    flask.keycloak_directory = catalog
    db.init_app(flask)
    login = LoginManager(flask)
    CSRFProtect(flask)
    login.user_loader(lambda uid: db.session.get(User, int(uid)))

    @flask.get("/login/<int:uid>")
    def _login(uid):
        login_user(db.session.get(User, uid))
        session.update(clinic_provider="local", clinic_security_version=0)
        return jsonify(csrf=generate_csrf())

    flask.register_blueprint(blueprint)

    def client(user):
        tool = flask.test_client()
        g.pop("csrf_token", None)
        token = tool.get(f"/login/{user.id}").json["csrf"]
        return tool, {"X-CSRF-Token": token}

    ids = [admin.id, plain.id, identity_only.id, person.id, other.id, author.id]
    with flask.app_context():
        yield dict(client=client, flask=flask, catalog=catalog, admin=admin, plain=plain,
                   identity_only=identity_only, person=person, other=other, author=author,
                   pool=pool, staff=staff, manual=manual, person_sub=person_sub, other_sub=other_sub,
                   admission=admission, role_group=role_group, author_group=author_group, decoy=decoy)
        km.set_directory(None)
        db.session.rollback()
        db.session.query(km.ClinicKeycloakAssignment).filter(
            km.ClinicKeycloakAssignment.user_id.in_(ids)).delete(synchronize_session=False)
        db.session.query(km.ClinicKeycloakMapping).delete(synchronize_session=False)
        db.session.query(km.ClinicKeycloakIssuer).delete(synchronize_session=False)
        db.session.query(km.ClinicKeycloakMapState).delete(synchronize_session=False)
        db.session.query(pools.ClinicAuthorPoolMember).filter(
            pools.ClinicAuthorPoolMember.user_id.in_(ids)).delete(synchronize_session=False)
        db.session.query(GroupMembership).filter(GroupMembership.user_id.in_(ids)).delete(
            synchronize_session=False)
        db.session.query(opencloud_identity.ClinicOpenCloudIdentity).filter(
            opencloud_identity.ClinicOpenCloudIdentity.user_id.in_(ids)).delete(synchronize_session=False)
        db.session.query(identity.ClinicAccountPolicy).filter(
            identity.ClinicAccountPolicy.user_id.in_(ids)).delete(synchronize_session=False)
        db.session.commit()


def _put(world, client, headers, revision, mappings):
    return client.put(PATH, headers=headers, json={"revision": revision, "mappings": mappings})


def _save(world, pairs):
    client, headers = world["client"](world["admin"])
    current = client.get(PATH, headers=headers).json["revision"]
    saved = _put(world, client, headers, current, pairs)
    assert saved.status_code == 200, saved.json
    return client, headers, saved.json


def test_blueprint_name():
    assert blueprint.name == "clinic_keycloak_admin"


def test_get_lists_catalog_targets_and_hides_secrets(world):
    client, headers = world["client"](world["admin"])
    response = client.get(PATH, headers=headers)
    body = response.json
    assert response.status_code == 200
    assert set(body) == {
        "issuer", "client_id", "admission_group", "directory_status",
        "groups", "targets", "mappings", "revision",
    }
    assert body["issuer"] == world["catalog"].issuer
    assert body["client_id"] == "ploudrli"
    assert body["admission_group"] == "AP-Ploudrli"
    assert body["directory_status"] == "ok"
    assert body["mappings"] == []
    assert {group["id"] for group in body["groups"]} == {
        world["admission"], world["role_group"], world["author_group"], world["decoy"]}
    assert all(set(group) == {"id", "name", "path"} for group in body["groups"])
    kinds = {row["kind"] for row in body["targets"]}
    assert kinds <= {"author", "staff", "lead", "group"}
    by_id = {row["id"]: row["kind"] for row in body["targets"]}
    assert by_id[world["pool"].id] == "author"
    assert by_id[world["staff"].id] == "staff"
    assert by_id[str(world["manual"].id)] == "group"
    assert str(world["staff"].group_id) not in by_id
    assert "must-not-leak" not in response.get_data(as_text=True)
    assert world["person"].email not in response.get_data(as_text=True)


def test_only_identity_admin_with_csrf_may_write(world):
    anonymous = world["flask"].test_client()
    assert anonymous.get(PATH).status_code == 401
    plain, plain_headers = world["client"](world["plain"])
    assert plain.get(PATH, headers=plain_headers).status_code == 403
    weaker, weaker_headers = world["client"](world["identity_only"])
    assert weaker.get(PATH, headers=weaker_headers).status_code == 403
    client, headers = world["client"](world["admin"])
    revision = client.get(PATH, headers=headers).json["revision"]
    missing = client.put(PATH, json={"revision": revision, "mappings": []})
    assert missing.status_code == 403
    assert km.ClinicKeycloakMapping.query.count() == 0


def test_put_rejects_foreign_fields_unknown_targets_and_names(world):
    client, headers = world["client"](world["admin"])
    revision = client.get(PATH, headers=headers).json["revision"]
    foreign = client.put(PATH, headers=headers, json={
        "revision": revision, "mappings": [], "is_admin": True})
    assert foreign.status_code == 400
    assert world["person"].is_admin is False
    named = _put(world, client, headers, revision, [{
        "group_id": "Schreiber", "target_id": world["staff"].id}])
    assert named.status_code == 400
    extra = _put(world, client, headers, revision, [{
        "group_id": world["role_group"], "target_id": world["staff"].id, "name": "Schreiber"}])
    assert extra.status_code == 400
    unknown = _put(world, client, headers, revision, [{
        "group_id": world["role_group"], "target_id": str(uuid.uuid4())}])
    assert unknown.status_code == 400 and unknown.json["code"] == "unknown_target"
    admin_target = _put(world, client, headers, revision, [{
        "group_id": world["role_group"], "target_id": "admin"}])
    assert admin_target.status_code == 400
    assert km.ClinicKeycloakMapping.query.count() == 0
    assert db.session.get(User, world["person"].id).is_admin is False


def test_put_is_locked_audited_and_does_not_sync_users(world):
    client, headers, saved = _save(world, [
        {"group_id": world["role_group"], "target_id": world["staff"].id},
        {"group_id": world["author_group"], "target_id": world["pool"].id},
    ])
    assert saved["mappings"] == sorted([
        {"group_id": world["author_group"], "target_id": world["pool"].id},
        {"group_id": world["role_group"], "target_id": world["staff"].id},
    ], key=lambda row: (row["group_id"], row["target_id"]))
    assert saved["revision"] != km.EMPTY_REVISION
    stale = _put(world, client, headers, km.EMPTY_REVISION, [])
    assert stale.status_code == 409 and stale.json["code"] == "stale_revision"
    assert len(km._mappings()) == 2
    audit_row = km.ClinicKeycloakAudit.query.filter_by(
        action="map_replaced", actor_user_id=world["admin"].id).order_by(km.ClinicKeycloakAudit.id.desc()).first()
    assert audit_row is not None
    event = AuditEvent.query.filter_by(
        event="admin.setting.changed", actor_user_id=world["admin"].id).order_by(AuditEvent.id.desc()).first()
    assert event is not None and event.details["key"] == "keycloak_group_map"
    assert "must-not-leak" not in audit_row.detail
    audit_row.action = "tamper"
    with pytest.raises(km.KeycloakMapError):
        db.session.flush()
    db.session.rollback()
    assert pools.ClinicAuthorPoolMember.query.filter_by(user_id=world["person"].id).count() == 0
    assert GroupMembership.query.filter_by(user_id=world["other"].id).count() == 0


def test_get_does_not_store_groups_and_put_needs_a_fresh_directory(world):
    client, headers = world["client"](world["admin"])
    revision = client.get(PATH, headers=headers).json["revision"]
    assert km.ClinicKeycloakMapState.query.count() == 0
    assert km.ClinicKeycloakIssuer.query.count() == 0
    world["catalog"].fail_list = True
    assert client.get(PATH, headers=headers).json["directory_status"] == "unavailable"
    reply = _put(world, client, headers, revision, [
        {"group_id":world["author_group"], "target_id":world["pool"].id}])
    assert reply.status_code == 503
    assert km.ClinicKeycloakMapping.query.count() == 0


def test_reconcile_applies_rules_and_revokes_only_mapped_paths(world):
    _save(world, [
        {"group_id": world["role_group"], "target_id": world["staff"].id},
        {"group_id": world["author_group"], "target_id": world["pool"].id},
        {"group_id": world["decoy"], "target_id": str(world["manual"].id)},
    ])
    db.session.add(GroupMembership(group_id=world["manual"].id, user_id=world["person"].id, role="member"))
    db.session.commit()
    world["catalog"].members[world["person_sub"]] = {world["admission"], world["decoy"]}
    missed = km.reconcile(world["person"].id, world["person"].email)
    assert missed == {"changed": False, "reason": "identity_unverified"}
    assert world["catalog"].subject_calls == []
    claimed = km.reconcile(world["person"].id, world["other_sub"])
    assert claimed["reason"] == "identity_unverified"
    world["catalog"].members[world["person_sub"]] = {
        world["admission"], world["role_group"], world["author_group"]}
    applied = km.reconcile(world["person"].id, world["person_sub"])
    assert applied["reason"] == "ok" and applied["changed"] is True
    again = km.reconcile(world["person"].id, world["person_sub"])
    assert again == {"changed": False, "reason": "ok"}
    assert world["pool"].id in author_pool_ids(world["person"].id)
    staff_row = GroupMembership.query.filter_by(
        group_id=world["staff"].group_id, user_id=world["person"].id).one()
    assert staff_row.role == "member"
    assert pools.ui_role(world["person"].id) == "typist"
    assert db.session.get(User, world["person"].id).is_admin is False
    assert db.session.get(identity.ClinicAccountPolicy, world["person"].id).is_identity_admin is False
    assert GroupMembership.query.filter_by(user_id=world["other"].id).count() == 0
    assert pools.ClinicAuthorPoolMember.query.filter_by(user_id=world["other"].id).count() == 0
    recording = Recording(user_id=world["author"].id, title="d", status="PENDING")
    db.session.add(recording)
    db.session.flush()
    dictation = ClinicDictation(
        recording_id=recording.id, author_user_id=world["author"].id, pool_id=world["pool"].id)
    db.session.add(dictation)
    db.session.commit()
    allowed = pools.grants_for(world["person"].id, dictation)["allowed"]
    assert allowed["view"]["reason"] == "staff_link"
    world["catalog"].members[world["person_sub"]] = {world["admission"]}
    revoked = km.reconcile(world["person"].id, world["person_sub"])
    assert revoked["reason"] == "ok" and revoked["changed"] is True
    assert author_pool_ids(world["person"].id) == frozenset()
    assert GroupMembership.query.filter_by(
        group_id=world["staff"].group_id, user_id=world["person"].id).count() == 0
    manual = GroupMembership.query.filter_by(
        group_id=world["manual"].id, user_id=world["person"].id).one()
    assert manual.role == "member"
    assert pools.ui_role(world["person"].id) == "author"
    assert pools.grants_for(world["person"].id, dictation)["allowed"] == {}


def test_same_name_and_email_do_not_grant(world):
    _save(world, [{"group_id": world["role_group"], "target_id": world["staff"].id}])
    world["catalog"].members[world["person_sub"]] = {world["admission"], world["decoy"]}
    result = km.reconcile(world["person"].id, world["person_sub"])
    assert result["reason"] == "ok"
    assert GroupMembership.query.filter_by(
        group_id=world["staff"].group_id, user_id=world["person"].id).count() == 0
    world["catalog"].members[world["person_sub"]] = {"AP-Ploudrli", world["person"].email}
    named = km.reconcile(world["person"].id, world["person_sub"])
    assert named["reason"] == "directory_unavailable"
    assert GroupMembership.query.filter_by(user_id=world["person"].id).count() == 0


def test_directory_failure_grants_nothing_and_revokes_nothing(world):
    _save(world, [{"group_id": world["role_group"], "target_id": world["staff"].id}])
    world["catalog"].fail_subject = True
    blocked = km.reconcile(world["person"].id, world["person_sub"])
    assert blocked == {"changed": False, "reason": "directory_unavailable"}
    assert GroupMembership.query.filter_by(user_id=world["person"].id).count() == 0
    world["catalog"].fail_subject = False
    assert km.reconcile(world["person"].id, world["person_sub"])["reason"] == "ok"
    assert GroupMembership.query.filter_by(
        group_id=world["staff"].group_id, user_id=world["person"].id).count() == 1
    world["catalog"].fail_subject = True
    world["catalog"].members[world["person_sub"]] = set()
    held = km.reconcile(world["person"].id, world["person_sub"])
    assert held["reason"] == "directory_unavailable"
    assert GroupMembership.query.filter_by(
        group_id=world["staff"].group_id, user_id=world["person"].id).count() == 1


def test_leaving_admission_revokes_mapped_rights_only(world):
    _save(world, [{"group_id": world["role_group"], "target_id": world["staff"].id}])
    db.session.add(GroupMembership(group_id=world["manual"].id, user_id=world["person"].id, role="member"))
    db.session.commit()
    assert km.reconcile(world["person"].id, world["person_sub"])["reason"] == "ok"
    world["catalog"].members[world["person_sub"]] = {world["role_group"]}
    left = km.reconcile(world["person"].id, world["person_sub"])
    assert left["reason"] == "not_admitted" and left["changed"] is True
    assert GroupMembership.query.filter_by(
        group_id=world["staff"].group_id, user_id=world["person"].id).count() == 0
    assert GroupMembership.query.filter_by(
        group_id=world["manual"].id, user_id=world["person"].id).count() == 1


def test_local_lead_role_is_not_removed(world):
    _save(world, [{"group_id": world["role_group"], "target_id": world["staff"].id}])
    assert km.reconcile(world["person"].id, world["person_sub"])["changed"] is True
    row = GroupMembership.query.filter_by(
        group_id=world["staff"].group_id, user_id=world["person"].id).one()
    row.role = "admin"
    db.session.commit()
    world["catalog"].members[world["person_sub"]] = {world["admission"]}
    assert km.reconcile(world["person"].id, world["person_sub"])["reason"] == "ok"
    kept = GroupMembership.query.filter_by(
        group_id=world["staff"].group_id, user_id=world["person"].id).one()
    assert kept.role == "admin"
    assert km.ClinicKeycloakAssignment.query.filter_by(user_id=world["person"].id).count() == 0


def test_ambiguous_admission_grants_nothing(world):
    other = _gid()
    world["catalog"].groups = [
        {"id": world["admission"], "name": "AP-Ploudrli", "path": "/eins"},
        {"id": other, "name": "AP-Ploudrli", "path": "/zwei"},
        {"id": world["role_group"], "name": "Schreiber", "path": "/Schreiber"},
    ]
    assert km._choose_admission(world["catalog"].groups) is None
    result = km.reconcile(world["person"].id, world["person_sub"])
    assert not result["changed"]
    assert GroupMembership.query.filter_by(user_id=world["person"].id).count() == 0


def test_attribute_catalog_is_used_when_no_override_is_set(world):
    km.set_directory(None)
    client, headers = world["client"](world["admin"])
    body = client.get(PATH, headers=headers).json
    assert body["directory_status"] == "ok"
    assert body["client_id"] == "ploudrli"
