"""BT-VOC-001 / PAR-VOC-001 oracle (software slice).

Given: Alpha/Beta in Pool A, Gamma in Pool B; empty newly created test word lists.
When: assign a made-up word only to Alpha and another to Pool A;
      change written/spoken once aborted (no write) and once saved.
Then: personal phrase belongs to Alpha only; pool phrase is visible to Pool A members;
      confirmed forms and version/status persist; aborted change does not.

Staff pools stay out of vocabulary scope. Original BT-VOC-001 stays not_run
(reference lab). This file is the fork software evidence for NS-18a.
"""

from __future__ import annotations

import pytest
from flask import Flask, g, jsonify
from flask_login import LoginManager, login_user
from flask_wtf.csrf import CSRFProtect, generate_csrf

from src.app import app as real_app
from src.clinic import pools, vocabulary
from src.clinic.routes_vocabulary import PREFIX, VocabularyApi
from src.database import db
from src.models import User

from test_pools import _suffix, _user, pool_db as pool_db


@pytest.fixture
def world(pool_db, monkeypatch):
    """Alpha/Beta in Pool A, Gamma in Pool B; empty vocabularies; staff pool present."""
    monkeypatch.setenv("CLINIC_MODE", "1")
    vocabulary.create_tables()
    admin = _user(admin=True)
    alpha, beta, gamma = _user(), _user(), _user()
    pool_a = pools.create_author_pool("A-" + _suffix(), actor_id=admin.id)
    pool_b = pools.create_author_pool("B-" + _suffix(), actor_id=admin.id)
    staff = pools.create_staff_pool("S-" + _suffix(), actor_id=admin.id)
    pools.add_author_member(pool_a.id, alpha.id, actor_id=admin.id)
    pools.add_author_member(pool_a.id, beta.id, actor_id=admin.id)
    pools.add_author_member(pool_b.id, gamma.id, actor_id=admin.id)
    writers = {alpha.id}  # Alpha may write Pool A; Beta reads only
    api = VocabularyApi(lambda uid, pid: uid in writers)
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

    flask.register_blueprint(api.blueprint)

    def client(user):
        g.pop("csrf_token", None)
        c = flask.test_client()
        return c, {"X-CSRF-Token": c.get(f"/login/{user.id}").json["csrf"]}

    outer = db.session()
    outer.commit()
    with flask.app_context():
        yield dict(
            client=client,
            admin=admin,
            alpha=alpha,
            beta=beta,
            gamma=gamma,
            pool_a=pool_a,
            pool_b=pool_b,
            staff=staff,
        )
        outer.rollback()
        db.session.rollback()
        db.session.query(vocabulary.ClinicVocabularyEntry).filter(
            (vocabulary.ClinicVocabularyEntry.user_id.in_(
                [admin.id, alpha.id, beta.id, gamma.id]))
            | (vocabulary.ClinicVocabularyEntry.pool_id.in_(
                [pool_a.id, pool_b.id, staff.id]))
        ).delete(synchronize_session=False)
        db.session.commit()


def _add(c, h, **body):
    return c.post(PREFIX + "/additions", headers=h, json=body)


def _search(c, **params):
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return c.get(PREFIX + "/search?" + query)


def test_bt_voc_001_lists_start_empty(world):
    for user in (world["alpha"], world["beta"], world["gamma"]):
        c, _ = world["client"](user)
        assert _search(c, scope="user", q="", status="all").json["entries"] == []
    c, _ = world["client"](world["alpha"])
    pid = world["pool_a"].id
    assert _search(c, scope="pool", pool_id=pid, q="", status="all").json["entries"] == []


def test_bt_voc_001_personal_phrase_only_for_alpha(world):
    alpha, ah = world["client"](world["alpha"])
    created = _add(alpha, ah, scope="user", written="KunstwortAlpha", spoken="kunst wort alpha")
    assert created.status_code == 201
    entry = created.json["entry"]
    assert entry["written"] == "KunstwortAlpha"
    assert entry["spoken"] == "kunst wort alpha"
    assert entry["status"] == "active"
    assert entry["scope"] == "user"
    assert entry["version"]

    found = _search(alpha, scope="user", q="KunstwortAlpha", mode="exact").json["entries"]
    assert [e["id"] for e in found] == [entry["id"]]

    # Beta and Gamma never see Alpha's personal list.
    for other in (world["beta"], world["gamma"]):
        c, h = world["client"](other)
        assert _search(c, scope="user", q="KunstwortAlpha").json["entries"] == []
        denied = c.put(
            f"{PREFIX}/entries/{entry['id']}",
            headers=h,
            json={"expected_version": entry["version"], "written": "Fremd", "spoken": None},
        )
        assert (denied.status_code, denied.json["code"]) == (404, "not_found")


def test_bt_voc_001_pool_phrase_visible_to_pool_a_members(world):
    alpha, ah = world["client"](world["alpha"])
    pid = world["pool_a"].id
    created = _add(
        alpha, ah, scope="pool", pool_id=pid,
        written="KunstwortPoolA", spoken="pool a wort",
    )
    assert created.status_code == 201
    entry = created.json["entry"]
    assert (entry["scope"], entry["pool_id"], entry["status"]) == ("pool", pid, "active")

    # Alpha (writer) and Beta (member) both see the pool phrase.
    for user in (world["alpha"], world["beta"]):
        c, _ = world["client"](user)
        found = _search(c, scope="pool", pool_id=pid, q="KunstwortPoolA", mode="exact")
        assert found.status_code == 200
        assert [e["written"] for e in found.json["entries"]] == ["KunstwortPoolA"]
        assert found.json["entries"][0]["spoken"] == "pool a wort"

    # Gamma (Pool B only) has no membership on Pool A.
    gamma, _ = world["client"](world["gamma"])
    denied = _search(gamma, scope="pool", pool_id=pid, q="KunstwortPoolA")
    assert denied.status_code == 403

    # Beta may read but not mutate Pool A.
    beta, bh = world["client"](world["beta"])
    refused = _add(beta, bh, scope="pool", pool_id=pid, written="NurLesen")
    assert refused.status_code == 403


def test_bt_voc_001_abort_keeps_forms_save_updates_version(world):
    """Dialog abort = no PUT; Speichern = PUT with new written/spoken and version."""
    alpha, ah = world["client"](world["alpha"])
    created = _add(alpha, ah, scope="user", written="Ausgang", spoken="aus gang")
    assert created.status_code == 201
    entry = created.json["entry"]
    original = {
        "written": entry["written"],
        "spoken": entry["spoken"],
        "status": entry["status"],
        "version": entry["version"],
    }

    # Abort: client never sends PUT — server state unchanged.
    listed = _search(alpha, scope="user", q="Ausgang", mode="exact").json["entries"]
    assert listed == [entry]

    # Save: confirmed written/spoken persist; version and status stay coherent.
    saved = alpha.put(
        f"{PREFIX}/entries/{entry['id']}",
        headers=ah,
        json={
            "expected_version": entry["version"],
            "written": "  Geändert ",
            "spoken": " ge aendert ",
        },
    )
    assert saved.status_code == 200
    updated = saved.json["entry"]
    assert updated["written"] == "Geändert"
    assert updated["spoken"] == "ge aendert"
    assert updated["status"] == "active"
    assert updated["version"] != original["version"]

    # Stale abort-after-edit body (old version) changes nothing.
    stale = alpha.put(
        f"{PREFIX}/entries/{entry['id']}",
        headers=ah,
        json={
            "expected_version": original["version"],
            "written": "Verworfen",
            "spoken": "ver worfen",
        },
    )
    assert (stale.status_code, stale.json["code"]) == (409, "stale_version")
    assert _search(alpha, scope="user", q="", status="all").json["entries"] == [updated]


def test_bt_voc_001_staff_pool_id_rejected(world):
    """Vocabulary pool scope is author pools only — staff pool IDs stay unauthorized."""
    alpha, ah = world["client"](world["alpha"])
    sid = world["staff"].id
    refused = _add(alpha, ah, scope="pool", pool_id=sid, written="StaffWort")
    assert refused.status_code == 403
    listed = _search(alpha, scope="pool", pool_id=sid, q="")
    assert listed.status_code == 403
    assert _search(alpha, scope="user", q="StaffWort").json["entries"] == []
