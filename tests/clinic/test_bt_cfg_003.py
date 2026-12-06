"""BT-CFG-003 / PAR-CFG-003 oracle (software slice).

Given: Kategorieset Testbereich with Rot/Blau and required flag.
When: send without selection; select and send; turn required off and allow empty.
Then: required blocks before send; chosen value lands in notes; empty OK when optional.
Also: no clinical ID may be chosen as category target_field.

Original BT-CFG-003 stays not_run (reference lab). This file is the fork software evidence.
"""

from __future__ import annotations

import pytest
from flask import Flask, g, jsonify
from flask_login import LoginManager, login_user
from flask_wtf.csrf import CSRFProtect, generate_csrf

from src.app import app as real_app
from src.clinic import presets
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.routes_categories import (
    PREFIX,
    CategoryError,
    blueprint,
    check_submission,
    selection_notes,
)
from src.database import db
from src.models import User

from test_pools import _suffix, _user, pool_db as pool_db


@pytest.fixture
def world(pool_db, monkeypatch):
    monkeypatch.setenv("CLINIC_MODE", "1")
    presets.ClinicCategorySet.__table__.create(db.engine, checkfirst=True)
    ClinicAccountPolicy.__table__.create(db.engine, checkfirst=True)
    admin, author = _user(admin=True), _user()
    db.session.add(ClinicAccountPolicy(user_id=admin.id, status="active"))
    db.session.commit()
    created: list[str] = []

    flask = Flask(__name__)
    flask.config.update(
        TESTING=True,
        SECRET_KEY="synthetic",
        SQLALCHEMY_DATABASE_URI=real_app.config["SQLALCHEMY_DATABASE_URI"],
    )
    db.init_app(flask)
    login = LoginManager(flask)
    CSRFProtect(flask)
    login.user_loader(lambda uid: db.session.get(User, int(uid)))

    @flask.get("/login/<int:uid>")
    def _login(uid):
        login_user(db.session.get(User, uid))
        return jsonify(csrf=generate_csrf())

    flask.register_blueprint(blueprint)

    def client(user):
        for key in ("_login_user", "csrf_token"):
            g.pop(key, None)
        c = flask.test_client()
        return c, {"X-CSRF-Token": c.get(f"/login/{user.id}").json["csrf"]}

    outer = db.session()
    outer.commit()
    with flask.app_context():
        yield dict(client=client, author=author, admin=admin, created=created)
        outer.rollback()
        db.session.rollback()
        if created:
            db.session.query(presets.ClinicCategorySet).filter(
                presets.ClinicCategorySet.id.in_(created)).delete(synchronize_session=False)
        db.session.query(ClinicAccountPolicy).filter_by(user_id=admin.id).delete(
            synchronize_session=False)
        db.session.commit()


@pytest.fixture
def testbereich(world):
    """Required set Testbereich with Rot/Blau (BT-CFG-003 given)."""
    row = presets.save_category_set(
        "Testbereich-" + _suffix(), ["Rot", "Blau"], is_required=True)
    db.session.commit()
    world["created"].append(row.id)
    return row


def _sel(row, value, version=None):
    return {
        "set_id": row.id,
        "version": row.version if version is None else version,
        "value": value,
    }


def test_bt_cfg_003_required_blocks_send_without_selection(world, testbereich):
    c, h = world["client"](world["author"])
    omitted = c.post(PREFIX + "/check", headers=h, json={"selections": []})
    assert (omitted.status_code, omitted.json["code"], omitted.json["set_id"]) == (
        422, "missing_category", testbereich.id)
    empty = c.post(PREFIX + "/check", headers=h, json={"selections": [_sel(testbereich, "")]})
    assert (empty.status_code, empty.json["code"]) == (422, "missing_category")


def test_bt_cfg_003_chosen_value_stored_as_notes(world, testbereich):
    c, h = world["client"](world["author"])
    ok = c.post(PREFIX + "/check", headers=h, json={"selections": [_sel(testbereich, "Rot")]})
    assert (ok.status_code, ok.json) == (200, {"ok": True})
    assert selection_notes(world["author"].id, [_sel(testbereich, "Rot")]) == "Rot"
    assert selection_notes(world["author"].id, [_sel(testbereich, "Blau-Befund")]) == "Blau"


def test_bt_cfg_003_optional_allows_empty_after_required_off(world, testbereich):
    c, h = world["client"](world["admin"])
    updated = c.put(PREFIX, headers=h, json={
        "id": testbereich.id, "version": testbereich.version, "required": False})
    assert updated.status_code == 200
    assert updated.json["required"] is False
    db.session.expire_all()
    row = db.session.get(presets.ClinicCategorySet, testbereich.id)
    assert row is not None and row.is_required is False
    author, ah = world["client"](world["author"])
    empty = author.post(PREFIX + "/check", headers=ah, json={"selections": []})
    assert (empty.status_code, empty.json) == (200, {"ok": True})
    blank = author.post(PREFIX + "/check", headers=ah, json={"selections": [_sel(row, "")]})
    assert (blank.status_code, blank.json) == (200, {"ok": True})


@pytest.mark.parametrize(
    "target",
    sorted(presets.FORBIDDEN_CATEGORY_TARGETS) + ["title", "patient", "tags"],
)
def test_bt_cfg_003_rejects_clinical_or_non_notes_target(world, target):
    with pytest.raises(presets.ValidationError) as err:
        presets.save_category_set("Bad-" + _suffix(), ["Rot"], target_field=target)
    assert err.value.code == "forbidden_category_target"
    assert err.value.field == "target_field"
    c, h = world["client"](world["admin"])
    refused = c.post(PREFIX, headers={"X-CSRFToken": h["X-CSRF-Token"]}, json={
        "name": "ID-" + _suffix(), "categories": ["Rot"], "required": True,
        "target_field": target})
    assert refused.status_code == 400
    assert refused.json["code"] == "invalid_payload"


def test_bt_cfg_003_check_submission_unit_matches_http(world, testbereich):
    with pytest.raises(CategoryError) as missing:
        check_submission(world["author"].id, [])
    assert missing.value.code == "missing_category"
    check_submission(world["author"].id, [_sel(testbereich, "Blau")])
    testbereich.is_required = False
    db.session.commit()
    check_submission(world["author"].id, [])
