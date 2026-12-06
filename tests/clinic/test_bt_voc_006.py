"""BT-VOC-006 / PAR-VOC-006 oracle (software slice).

Given: Neue Testeinträge mit ähnlichem Anfang und Ende sowie unterschiedlichen Sprechformen.
When: Suchmodi nacheinander anwenden; Markierung als editierbarer Vorschlag;
      Einzel- und Mehrfachlöschung mit Bestätigung.
Then: Treffermengen entsprechen dem Suchmodus;
      Markierter Text wird als Vorschlag übernommen und bleibt vor Speicherung änderbar;
      Mehrfachlöschung verlangt die dokumentierte Bestätigung (confirm=True).

Original BT-VOC-006 stays not_run (reference lab). This file is the fork software
evidence for NS-18d.
"""

from __future__ import annotations

import pytest
from flask import Flask, g, jsonify
from flask_login import LoginManager, login_user
from flask_wtf.csrf import CSRFProtect, generate_csrf

from src.app import app as real_app
from src.clinic import pools, vocabulary
from src.clinic.routes_vocabulary import PREFIX, VocabularyApi, canonical_selection
from src.database import db
from src.models import User

from test_pools import _suffix, _user, pool_db as pool_db


@pytest.fixture
def world(pool_db, monkeypatch):
    monkeypatch.setenv("CLINIC_MODE", "1")
    vocabulary.create_tables()
    admin = _user(admin=True)
    alpha = _user()
    pool = pools.create_author_pool("S-" + _suffix(), actor_id=admin.id)
    pools.add_author_member(pool.id, alpha.id, actor_id=admin.id)
    api = VocabularyApi(lambda uid, pid: uid == alpha.id)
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
        yield dict(client=client, alpha=alpha, pool=pool)
        outer.rollback()
        db.session.rollback()
        db.session.query(vocabulary.ClinicVocabularyEntry).filter(
            (vocabulary.ClinicVocabularyEntry.user_id == alpha.id)
            | (vocabulary.ClinicVocabularyEntry.pool_id == pool.id)
        ).delete(synchronize_session=False)
        db.session.commit()


def _add(c, h, **body):
    return c.post(PREFIX + "/additions", headers=h, json=body)


def _search(c, **params):
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return c.get(PREFIX + "/search?" + query)


def _seed(world):
    c, h = world["client"](world["alpha"])
    rows = [
        ("Hypertonie", "Bluthochdruck"),
        ("Hypotonie", "niedriger druck"),
        ("Blutbild", "Labor"),
        ("Anamnese", None),
        ("Herzinsuffizienz", "herz in suf"),
    ]
    entries = []
    for written, spoken in rows:
        res = _add(c, h, scope="user", written=written, spoken=spoken)
        assert res.status_code == 201
        entries.append(res.json["entry"])
    return c, h, entries


def test_bt_voc_006_search_modes_match_prefix_suffix_contains(world):
    c, h, _ = _seed(world)

    def names(field, mode, q):
        found = _search(c, scope="user", field=field, mode=mode, q=q).json["entries"]
        return [e["written"] for e in found]

    assert names("written", "prefix", "Hyper") == ["Hypertonie"]
    assert names("written", "prefix", "Hypo") == ["Hypotonie"]
    assert set(names("written", "suffix", "tonie")) == {"Hypertonie", "Hypotonie"}
    assert names("written", "contains", "tonie") == ["Hypertonie", "Hypotonie"]
    assert names("written", "exact", "Anamnese") == ["Anamnese"]

    assert names("spoken", "prefix", "Blut") == ["Hypertonie"]
    assert set(names("spoken", "suffix", "druck")) == {"Hypertonie", "Hypotonie"}
    assert names("spoken", "contains", "Labor") == ["Blutbild"]
    assert names("spoken", "exact", "Labor") == ["Blutbild"]

    assert set(names("all", "prefix", "Blut")) == {"Blutbild", "Hypertonie"}
    assert names("all", "suffix", "suf") == ["Herzinsuffizienz"]
    assert names("all", "contains", "herz") == ["Herzinsuffizienz"]


def test_bt_voc_006_selection_is_editable_before_save(world):
    """Marked text becomes the editable written suggestion; spoken stays empty until edit."""
    c, h = world["client"](world["alpha"])
    marked = canonical_selection("  Herz   insuffizienz chronisch ")
    assert marked == "Herz insuffizienz chronisch"

    # Suggestion before save: client may still change written/spoken.
    draft_written, draft_spoken = marked, ""
    draft_written = "Herzinsuffizienz chronisch"
    draft_spoken = "herz in suf chronisch"

    created = _add(
        c, h, scope="user", written=draft_written, spoken=draft_spoken, create_only=True,
    )
    assert created.status_code == 201
    entry = created.json["entry"]
    assert entry["written"] == "Herzinsuffizienz chronisch"
    assert entry["spoken"] == "herz in suf chronisch"

    # Abort path: no POST → nothing stored under the raw mark.
    assert _search(c, scope="user", q=marked, mode="exact").json["entries"] == []
    assert _search(c, scope="user", q=entry["written"], mode="exact").json["entries"] == [entry]


def test_bt_voc_006_bulk_delete_requires_confirm(world):
    c, h, entries = _seed(world)
    items = [{"id": e["id"], "expected_version": e["version"]} for e in entries[:2]]

    missing = c.post(
        PREFIX + "/entries/bulk",
        headers=h,
        json={"action": "delete", "entries": items},
    )
    assert missing.status_code == 400
    assert _search(c, scope="user", status="all", q="").json["entries"]
    assert len(_search(c, scope="user", status="all", q="").json["entries"]) == 5

    confirmed = c.post(
        PREFIX + "/entries/bulk",
        headers=h,
        json={"action": "delete", "confirm": True, "entries": items},
    )
    assert confirmed.status_code == 200
    assert confirmed.json["deleted"] == 2
    remaining = [e["written"] for e in _search(c, scope="user", status="all", q="").json["entries"]]
    assert "Hypertonie" not in remaining
    assert "Hypotonie" not in remaining
    assert "Blutbild" in remaining


def test_bt_voc_006_single_delete_via_confirmed_bulk(world):
    """Einzelöschung läuft über denselben Bestätigungsdialog (confirm=True, eine ID)."""
    c, h, entries = _seed(world)
    target = entries[0]
    stale = c.post(
        PREFIX + "/entries/bulk",
        headers=h,
        json={
            "action": "delete",
            "confirm": True,
            "entries": [{"id": target["id"], "expected_version": "1999-01-01T00:00:00+00:00"}],
        },
    )
    assert (stale.status_code, stale.json["code"]) == (409, "stale_version")
    assert any(
        e["id"] == target["id"]
        for e in _search(c, scope="user", status="all", q="").json["entries"]
    )

    gone = c.post(
        PREFIX + "/entries/bulk",
        headers=h,
        json={
            "action": "delete",
            "confirm": True,
            "entries": [{"id": target["id"], "expected_version": target["version"]}],
        },
    )
    assert (gone.status_code, gone.json["deleted"]) == (200, 1)
    assert not any(
        e["id"] == target["id"]
        for e in _search(c, scope="user", status="all", q="").json["entries"]
    )
