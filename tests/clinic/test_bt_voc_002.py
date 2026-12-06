"""BT-VOC-002 / PAR-VOC-002 oracle (software slice).

Given: Neue UTF-Testwortliste mit Umlauten, Phrasen, gesprochenen Formen und Duplikat.
When: Import ausführen und Einträge prüfen; Liste exportieren und in eine zweite
      leere Testliste einlesen.
Then: Unterstützte Eintragsformen bleiben im dokumentierten Format erhalten;
      Duplikatbehandlung ist deterministisch und sichtbar;
      Zeichenkodierung und ungültige Zeilen werden im Testbericht festgehalten.

Original BT-VOC-002 stays not_run (reference lab). This file is the fork software
evidence for NS-18b.
"""

from __future__ import annotations

import base64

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

UTF_LIST = (
    "Grösse\tgroesse\n"
    "Herzinsuffizienz chronisch\therz in suf\n"
    "Ärztin\taerztin\n"
    "# Kommentar\n"
    "\n"
    + ("X" * 300) + "\n"
    "DuplikatWort\terst\n"
)


@pytest.fixture
def world(pool_db, monkeypatch):
    """Two empty author pools; Alpha may write both (new test lists only)."""
    monkeypatch.setenv("CLINIC_MODE", "1")
    vocabulary.create_tables()
    admin = _user(admin=True)
    alpha = _user()
    list_a = pools.create_author_pool("IA-" + _suffix(), actor_id=admin.id)
    list_b = pools.create_author_pool("IB-" + _suffix(), actor_id=admin.id)
    pools.add_author_member(list_a.id, alpha.id, actor_id=admin.id)
    pools.add_author_member(list_b.id, alpha.id, actor_id=admin.id)
    writers = {alpha.id}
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
        yield dict(client=client, alpha=alpha, list_a=list_a, list_b=list_b)
        outer.rollback()
        db.session.rollback()
        db.session.query(vocabulary.ClinicVocabularyEntry).filter(
            vocabulary.ClinicVocabularyEntry.pool_id.in_([list_a.id, list_b.id])
            | (vocabulary.ClinicVocabularyEntry.user_id == alpha.id)
        ).delete(synchronize_session=False)
        db.session.commit()


def _import(c, h, pool_id, content, **extra):
    body = {"scope": "pool", "pool_id": pool_id, "content": content, **extra}
    return c.post(PREFIX + "/import", headers=h, json=body)


def _export(c, pool_id):
    return c.get(PREFIX + f"/export?scope=pool&pool_id={pool_id}")


def _names(c, pool_id):
    res = c.get(PREFIX + f"/search?scope=pool&pool_id={pool_id}&status=all&q=")
    return [(e["written"], e.get("spoken")) for e in res.json["entries"]]


def test_bt_voc_002_lists_start_empty(world):
    c, _ = world["client"](world["alpha"])
    assert _names(c, world["list_a"].id) == []
    assert _names(c, world["list_b"].id) == []
    assert _export(c, world["list_a"].id).json["content"] == ""


def test_bt_voc_002_preview_then_import_keeps_forms_and_reports_bad_lines(world):
    c, h = world["client"](world["alpha"])
    pid = world["list_a"].id

    dry = _import(c, h, pid, UTF_LIST, dry_run=True, duplicate_rule="replace")
    assert dry.status_code == 200
    assert dry.json["dry_run"] is True
    assert dry.json["added"] == 4
    assert dry.json["updated"] == 0
    assert any(err["reason"] == "form_too_long" for err in dry.json["errors"])
    assert _names(c, pid) == []  # preview writes nothing

    real = _import(c, h, pid, UTF_LIST, dry_run=False, duplicate_rule="replace")
    assert real.status_code == 200
    assert real.json["dry_run"] is False
    assert real.json["added"] == 4
    assert any(err["line"] for err in real.json["errors"])
    stored = _names(c, pid)
    assert ("Grösse", "groesse") in stored
    assert ("Herzinsuffizienz chronisch", "herz in suf") in stored
    assert ("Ärztin", "aerztin") in stored
    assert ("DuplikatWort", "erst") in stored
    assert not any(len(w) > 255 for w, _ in stored)


def test_bt_voc_002_duplicate_rules_are_deterministic(world):
    c, h = world["client"](world["alpha"])
    pid = world["list_a"].id
    assert _import(c, h, pid, "DuplikatWort\terst\nFrisch").status_code == 200

    skipped = _import(c, h, pid, "DuplikatWort\tneu\nNeuWort", duplicate_rule="skip")
    assert (skipped.json["added"], skipped.json["skipped"], skipped.json["updated"]) == (1, 1, 0)
    assert ("DuplikatWort", "erst") in _names(c, pid)
    assert ("NeuWort", None) in _names(c, pid)

    replaced = _import(c, h, pid, "DuplikatWort\tnoch", duplicate_rule="replace")
    assert replaced.json["updated"] == 1 and replaced.json["added"] == 0
    assert ("DuplikatWort", "noch") in _names(c, pid)

    refused = _import(c, h, pid, "DuplikatWort\tanders", duplicate_rule="error")
    assert (refused.status_code, refused.json["code"]) == (409, "duplicate_entry")
    assert ("DuplikatWort", "noch") in _names(c, pid)


def test_bt_voc_002_export_roundtrip_into_second_empty_list(world):
    c, h = world["client"](world["alpha"])
    a, b = world["list_a"].id, world["list_b"].id
    assert _import(c, h, a, UTF_LIST).status_code == 200

    exported = _export(c, a)
    assert exported.status_code == 200
    content = exported.json["content"]
    lines = content.splitlines()
    assert "Grösse\tgroesse" in lines
    assert "Herzinsuffizienz chronisch\therz in suf" in lines
    assert "Ärztin\taerztin" in lines
    assert "DuplikatWort\terst" in lines
    assert not any(line.startswith("#") for line in lines)
    assert not any(len(line.split("\t", 1)[0]) > 255 for line in lines)

    assert _names(c, b) == []
    again = _import(c, h, b, content)
    assert again.status_code == 200
    assert again.json["added"] == 4 and again.json["errors"] == []
    assert _export(c, b).json["content"] == content
    assert set(_names(c, a)) == set(_names(c, b))


@pytest.mark.parametrize("encoding", ["utf-8", "cp1252", "latin-1"])
def test_bt_voc_002_encodings_keep_umlauts(world, encoding):
    c, h = world["client"](world["alpha"])
    pid = world["list_a"].id
    text = "Grösse\tgrosse\nÄrztin"
    payload = base64.b64encode(text.encode(encoding)).decode()
    res = c.post(
        PREFIX + "/import",
        headers=h,
        json={
            "scope": "pool",
            "pool_id": pid,
            "content_base64": payload,
            "encoding": encoding,
            "duplicate_rule": "replace",
        },
    )
    assert res.status_code == 200
    assert res.json["added"] == 2 and res.json["errors"] == []
    names = {w for w, _ in _names(c, pid)}
    assert "Grösse" in names
    assert "Ärztin" in names
