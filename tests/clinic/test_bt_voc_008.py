"""BT-VOC-008 / PAR-VOC-008 oracle (software slice).

Given: Unkritische Testkommandos (Diktierfeld öffnen, Testphrase einfügen,
       zur Markierung springen) und persönliche/Pool-Geltung.
When:  Befehl anlegen/ändern und auslösen; Reihenfolge vor/eingebaut/nach;
       Beschreibung (Menügruppe) ändern; Import/Export mit Kollision
       bestätigen/ablehnen; Textbaustein anlegen und lesen.
Then:  Sichtbare Aktionen laufen in konfigurierter Reihenfolge;
       Importkollision wird nicht still überschrieben;
       Benutzer-/Poolgeltung und deaktivierte Befehle werden eingehalten;
       before/after nur erlaubte Webaktionen (kein Shell/eval).

Original BT-VOC-008 stays not_run (reference lab). This file is the fork
software evidence for NS-18e.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from flask import Flask, jsonify
from flask_login import LoginManager, UserMixin, login_user
from flask_wtf.csrf import CSRFProtect, generate_csrf

from src.clinic import pools, presets, vocabulary
from src.clinic.identity import ClinicAccountPolicy, create_tables as create_identity_tables
from src.clinic.parity_dispatch import CommandProblem, ParityDispatch
from src.clinic.routes_commands import commands_blueprint, register_commands_adapters
from src.clinic.voice_command_runtime import catalog_version
from src.database import db

PARITY_PATH = "/api/clinic/v1/parity/commands"
EXECUTE_PATH = "/api/clinic/v1/commands/execute"
EXPORT_PATH = "/api/clinic/v1/commands/export"
IMPORT_PATH = "/api/clinic/v1/commands/import"
BLOCKS = "/api/clinic/v1/resources/text-blocks"
NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


class ActorUser(UserMixin):
    def __init__(self, user_id: int = 7, admin: bool = False):
        self.id = user_id
        self.is_admin = admin

    def get_id(self):
        return str(self.id)


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("CLINIC_MODE", "1")
    monkeypatch.setenv("CLINIC_ORIGINALS_ROOT", str(tmp_path))
    flask_app = Flask(__name__)
    flask_app.config.update(
        TESTING=True,
        SECRET_KEY="synthetic-bt-voc-008",
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{tmp_path / 'bt_voc_008.db'}",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        WTF_CSRF_ENABLED=True,
    )
    db.init_app(flask_app)
    login_mgr = LoginManager(flask_app)
    login_mgr.user_loader(lambda uid: ActorUser(int(uid)))
    login_mgr.request_loader(
        lambda req: ActorUser(int(req.headers["X-Test-User"])) if "X-Test-User" in req.headers else None
    )
    CSRFProtect(flask_app)

    with flask_app.app_context():
        pools.create_tables()
        presets.create_tables()
        vocabulary.create_tables()
        create_identity_tables()
        from src.clinic import text_blocks
        text_blocks.ClinicTextBlock.__table__.create(db.engine, checkfirst=True)
        db.session.add(ClinicAccountPolicy(user_id=7, status="active"))
        db.session.commit()

    @flask_app.get("/test-login")
    def do_login():
        uid = int(flask_app.test_request_context().request.args.get("user_id", 7))
        login_user(ActorUser(uid))
        return jsonify(csrf=generate_csrf(), user_id=uid)

    receipts = {}

    def run_once(scope, digest, operation):
        if scope in receipts:
            saved_digest, result = receipts[scope]
            if saved_digest != digest:
                raise CommandProblem("IDEMPOTENCY_CONFLICT")
            return result
        result = operation()
        receipts[scope] = digest, result
        return result

    dispatch = ParityDispatch(run_once)
    register_commands_adapters(dispatch)
    flask_app.register_blueprint(dispatch.blueprint)
    flask_app.register_blueprint(commands_blueprint)
    flask_app.extensions["parity_dispatch"] = dispatch
    return flask_app


@pytest.fixture
def client_session(app):
    client = app.test_client()
    resp = client.get("/test-login?user_id=7")
    headers = {"X-CSRF-Token": resp.json["csrf"], "Idempotency-Key": str(uuid4())}
    return client, headers, 7


def _save(client, headers, user_id, phrase, action_ids, *, expected_revision=0, key=None):
    body = {
        "command": "save_command",
        "request_id": str(uuid4()),
        "expected_revision": expected_revision,
        "payload": {
            "scope_type": "user",
            "scope_id": str(user_id),
            "phrase": phrase,
            "action_ids": action_ids,
        },
    }
    hdrs = dict(headers, **{"Idempotency-Key": key or str(uuid4())})
    return client.post(PARITY_PATH, headers=hdrs, json=body)


def test_bt_voc_008_create_change_and_execute_safe_actions(client_session, app):
    """Befehl anlegen, ändern und auslösen — nur erlaubte Webaktionen."""
    client, headers, user_id = client_session

    created = _save(client, headers, user_id, "Testphrase einfügen", ["Patient wohlauf."])
    assert created.status_code == 200
    assert created.json["status"] == "committed"
    rev = created.json["revision"]

    # Change via vocabulary upsert (parity save_command revision gate is create-once).
    with app.app_context():
        vocabulary.add_voice_command(
            "user", "Testphrase einfügen", action_type="insert_text",
            action_payload="Geänderte Testphrase.", user_id=user_id,
        )
        db.session.commit()

    focus = _save(client, headers, user_id, "Diktierfeld öffnen", ["focus_editor"])
    assert focus.status_code == 200
    marker = _save(client, headers, user_id, "Zur Markierung springen", ["next_marker"])
    assert marker.status_code == 200

    listed = client.get("/resources/commands")
    assert listed.status_code == 200
    phrases = {item["trigger_phrase"]: item for item in listed.json["items"]}
    assert phrases["Testphrase einfügen"]["action_type"] == "insert_text"
    assert phrases["Diktierfeld öffnen"]["action_type"] == "app_command"
    assert phrases["Zur Markierung springen"]["action_type"] == "app_command"
    assert rev == 1

    with app.app_context():
        ver = catalog_version(user_id)
    executed = client.post(EXECUTE_PATH, headers=headers, json={
        "phrase": "Testphrase einfügen",
        "recording_id": 1,
        "expected_version": ver,
    })
    assert executed.status_code == 200
    assert executed.json["actions"] == [
        {"kind": "insert_text", "value": "Geänderte Testphrase."},
    ]


def test_bt_voc_008_before_builtin_after_order_and_menu_description(client_session, app):
    """Reihenfolge vor/eingebaut/nach; Beschreibung (Menügruppe) änderbar und exportierbar."""
    client, headers, user_id = client_session
    with app.app_context():
        vocabulary.add_voice_command(
            "user", "Markierung setzen", action_type="app_command",
            action_payload="insert_marker", user_id=user_id,
            description="Korrektur",
        )
        vocabulary.add_voice_command(
            "user", "Komplexbefehl", action_type="insert_text",
            action_payload="Befund abgeschlossen.",
            user_id=user_id, before_hook="focus_editor", after_hook="insert_marker",
            description="Abschluss",
        )
        db.session.commit()
        ver = catalog_version(user_id)

    plan = client.post(EXECUTE_PATH, headers=headers, json={
        "phrase": "Komplexbefehl",
        "recording_id": 1,
        "expected_version": ver,
    })
    assert plan.status_code == 200
    assert [a["value"] for a in plan.json["actions"]] == [
        "focus_editor", "Befund abgeschlossen.", "insert_marker",
    ]

    with app.app_context():
        vocabulary.add_voice_command(
            "user", "Komplexbefehl", action_type="insert_text",
            action_payload="Befund abgeschlossen.",
            user_id=user_id, before_hook="focus_editor", after_hook="insert_marker",
            description="Entlassung",
        )
        db.session.commit()

    exported = client.get(EXPORT_PATH)
    assert exported.status_code == 200
    brief = next(c for c in exported.json["commands"] if c["trigger_phrase"] == "Komplexbefehl")
    assert brief["description"] == "Entlassung"
    assert brief["before_hook"] == "focus_editor"
    assert brief["after_hook"] == "insert_marker"


def test_bt_voc_008_import_export_collision_confirm_and_reject(client_session, app):
    """Importkollision nicht still überschrieben; Ablehnen und Bestätigen."""
    client, headers, user_id = client_session
    with app.app_context():
        vocabulary.add_voice_command(
            "user", "Gruss", action_type="insert_text", action_payload="Hallo",
            user_id=user_id,
        )
        vocabulary.add_voice_command(
            "user", "Brief", action_type="template",
            action_payload="Sehr geehrte Kollegen",
            user_id=user_id, before_hook="Gruss", after_hook="focus_editor",
            description="Korrespondenz",
        )
        db.session.commit()

    bundle = client.get(EXPORT_PATH).json
    assert bundle["format"] == "clinic-commands"

    with app.app_context():
        vocabulary.add_voice_command(
            "user", "Brief", action_type="template", action_payload="Geaendert",
            user_id=user_id,
        )
        db.session.commit()

    body = {"bundle": bundle, "scope_type": "user", "scope_id": str(user_id)}
    refused = client.post(IMPORT_PATH, headers=headers, json=body)
    assert refused.status_code == 409
    assert refused.json["code"] == "import_conflict"
    assert "Brief" in refused.json["conflicts"]
    with app.app_context():
        cmd = vocabulary.ClinicVoiceCommand.query.filter_by(
            user_id=user_id, trigger_phrase="Brief",
        ).one()
        assert cmd.action_payload == "Geaendert"

    confirmed = client.post(IMPORT_PATH, headers=headers, json={**body, "overwrite": True})
    assert confirmed.status_code == 200
    with app.app_context():
        cmd = vocabulary.ClinicVoiceCommand.query.filter_by(
            user_id=user_id, trigger_phrase="Brief",
        ).one()
        assert cmd.action_payload == "Sehr geehrte Kollegen"
        assert cmd.description == "Korrespondenz"


def test_bt_voc_008_rejects_shell_eval_and_unlisted_hooks(client_session, app):
    """before/after nur erlaubte Webaktionen; kein Shell/eval."""
    client, headers, user_id = client_session
    with app.app_context():
        vocabulary.add_voice_command(
            "user", "Unsicher", action_type="eval", action_payload="1+1",
            user_id=user_id,
        )
        vocabulary.add_voice_command(
            "user", "Shell", action_type="shell", action_payload="whoami",
            user_id=user_id,
        )
        db.session.commit()
        ver = catalog_version(user_id)

    for phrase in ("Unsicher", "Shell"):
        resp = client.post(EXECUTE_PATH, headers=headers, json={
            "phrase": phrase, "recording_id": 1, "expected_version": ver,
        })
        assert resp.status_code == 403
        assert resp.json["code"] == "POLICY_DENIED"

    scope = {"scope_type": "user", "scope_id": str(user_id)}
    bad = client.post(IMPORT_PATH, headers=headers, json={
        "bundle": {
            "format": "clinic-commands", "version": 1,
            "commands": [{
                "trigger_phrase": "Boese",
                "action_type": "insert_text",
                "action_payload": "x",
                "before_hook": "rm -rf /",
            }],
        },
        **scope,
    })
    assert bad.status_code == 422
    assert bad.json["code"] == "hook_not_allowed"
    with app.app_context():
        assert vocabulary.ClinicVoiceCommand.query.filter_by(trigger_phrase="Boese").count() == 0


def test_bt_voc_008_user_pool_scope_and_disabled_commands(client_session, app):
    """Benutzer-/Poolgeltung und deaktivierte Befehle."""
    client, headers, user_id = client_session
    with app.app_context():
        vocabulary.add_voice_command(
            "pool", "Gemeinsam", action_type="insert_text",
            action_payload="Pool-Text", pool_id="pool-1",
        )
        vocabulary.add_voice_command(
            "user", "Gemeinsam", action_type="insert_text",
            action_payload="Mein-Text", user_id=user_id,
        )
        vocabulary.add_voice_command(
            "user", "Aus", action_type="insert_text",
            action_payload="sollte nicht laufen", user_id=user_id,
            status=vocabulary.COMMAND_STATUS_DISABLED,
        )
        vocabulary.add_voice_command(
            "pool", "Aus", action_type="insert_text",
            action_payload="Pool-Ersatz", pool_id="pool-1",
        )
        db.session.commit()
        ver = catalog_version(user_id, ["pool-1"])

    listed = client.get("/resources/commands?pool_id=pool-1")
    assert listed.status_code == 200
    by_phrase = {item["trigger_phrase"]: item for item in listed.json["items"]}
    assert "Gemeinsam" in by_phrase
    # Disabled personal command must not expose the pool namesake.
    assert "Aus" not in by_phrase

    personal = client.post(EXECUTE_PATH, headers=headers, json={
        "phrase": "Gemeinsam", "recording_id": 1, "expected_version": ver,
        "pool_ids": ["pool-1"],
    })
    assert personal.status_code == 200
    assert personal.json["actions"] == [{"kind": "insert_text", "value": "Mein-Text"}]

    disabled = client.post(EXECUTE_PATH, headers=headers, json={
        "phrase": "Aus", "recording_id": 1, "expected_version": ver,
        "pool_ids": ["pool-1"],
    })
    assert disabled.status_code == 404
    assert disabled.json["code"] == "unknown_command"


def test_bt_voc_008_personal_text_block_create_and_read(client_session, app):
    """Globale/persönliche Textbausteine anlegen und beim Diktieren lesbar."""
    client, headers, user_id = client_session
    created = client.post(BLOCKS, headers=headers, json={
        "scope": "personal",
        "title": "Schlussformel",
        "text": "Mit freundlichen Grüssen",
        "graphics": [],
    })
    assert created.status_code == 201
    block = created.json
    assert block["title"] == "Schlussformel"
    assert block["insert_text"] == "Mit freundlichen Grüssen"
    assert block["scope"] == "personal"

    listed = client.get(BLOCKS)
    assert listed.status_code == 200
    assert any(row["id"] == block["id"] for row in listed.json["items"])

    detail = client.get(f"{BLOCKS}/{block['id']}")
    assert detail.status_code == 200
    assert detail.json["insert_text"] == "Mit freundlichen Grüssen"

    foreign = app.test_client()
    assert foreign.get(BLOCKS).status_code == 401
