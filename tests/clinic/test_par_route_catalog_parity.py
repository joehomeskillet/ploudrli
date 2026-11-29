"""One exact clinic route catalog (P-018, SA-28).

tests/clinic/data/clinic_route_table.txt holds one line per URL rule of the clinic app:
"<endpoint> <methods> <path> <rule json>". A package that adds, removes or changes a
route regenerates it with
``venv/bin/python tests/clinic/test_par_route_catalog_parity.py --write-baseline``.
The check sorts both sides so Git union merges can reorder lines.

The route table and the central policy no longer depend on the retired mode flag.
The app still mounts the clinic blueprints only when the flag is set (SA-29 moves that
to every startup), so the snapshot is taken from a fresh app process with the mounts.
"""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from src.clinic import (  # noqa: E402
    policy,
    route_policy,
    route_policy_admin,
    route_policy_editor,
    route_policy_imports,
    route_policy_output,
)

CATALOGS = (
    route_policy_output,
    route_policy_editor,
    route_policy_imports,
    route_policy_admin,
)

BASELINE_FILE = Path(__file__).parent / "data" / "clinic_route_table.txt"
IGNORED_METHODS = {"HEAD", "OPTIONS"}

# Endpoints of the route table before the standalone packages (25b87ee9e) that those
# packages removed. None of them may come back unnoticed. The clinic identity-provider
# routes (Entra, IWA) are left out on purpose: their web sign-in is a separate decision.
RETIRED_ENDPOINTS = tuple("""
    admin.admin_get_auto_process_status admin.admin_inquire_status
    admin.admin_process_recordings_for_inquire admin.admin_start_auto_process
    admin.admin_stop_auto_process admin.admin_trigger_auto_process
    admin.admin_update_auto_process_config admin.migrate_existing_recordings_api
    api_v1.add_external_ref api_v1.add_tags_to_recording api_v1.chat_with_recording
    api_v1.create_folder api_v1.create_speaker api_v1.create_tag api_v1.delete_external_ref
    api_v1.delete_folder api_v1.delete_speaker api_v1.delete_tag api_v1.exchange_sso_token
    api_v1.get_current_token api_v1.get_folder api_v1.get_sso_status
    api_v1.get_transcription_info api_v1.identify_speakers api_v1.inquire_v1
    api_v1.list_external_refs api_v1.list_folders api_v1.list_speakers api_v1.list_tags
    api_v1.remove_tag_from_recording api_v1.replace_external_refs
    api_v1.replace_recording_tags api_v1.revoke_current_token
    api_v1.update_auto_summarization api_v1.update_folder api_v1.update_speaker
    api_v1.update_tag api_v1.upload_from_asr_voice_recorder api_v1.upload_recording
    auth.sso_callback auth.sso_link auth.sso_login auth.sso_unlink
    clinic_correction_documents.preview_document
    export_templates.apply_filename_template
    folders.create_group_folder folders.get_group_folders folders.remove_recording_folder
    groups.add_team_member groups.create_team groups.delete_team groups.get_team
    groups.get_teams groups.remove_team_member groups.update_team groups.update_team_member
    inquire.create_inquire_session inquire.download_inquire_conversation
    inquire.get_available_filters inquire.get_inquire_sessions inquire.inquire
    inquire.inquire_chat inquire.inquire_search
    push.get_push_config push.subscribe push.unsubscribe
    recordings.bulk_delete_recordings recordings.chat_with_transcription
    recordings.delete_recording recordings.delete_recording_audio
    recordings.download_chat_word recordings.export_existing_recordings
    recordings.process_recording_chunks_endpoint recordings.share_target
    system.check_deletion_permission
    tags.create_group_tag tags.get_group_tags
    tokens.create_token tokens.list_tokens tokens.revoke_token tokens.update_token
    webhooks.create_webhook webhooks.delete_webhook webhooks.get_delivery webhooks.get_webhook
    webhooks.list_deliveries webhooks.list_webhooks webhooks.replay_delivery
    webhooks.rotate_secret webhooks.test_fire webhooks.update_webhook
""".split())

# Endpoints the clinic cannot work without, with their exact methods.
MANDATORY_ENDPOINTS = {
    "static": {"GET"},
    "auth.login": {"GET", "POST"},
    "auth.logout": {"POST"},
    "system.get_csrf_token": {"GET"},
    "clinic_parity.execute": {"POST"},
    "clinic_recordings.list_recordings": {"GET"},
    "clinic_worklist.rows": {"GET"},
    "clinic_dictation_detail.get_detail": {"GET"},
    "clinic_correction.save": {"POST"},
    "clinic_workflow.send": {"POST"},
    "clinic_workflow.release": {"POST"},
    "clinic_output.request_export": {"POST"},
    "clinic_agent.finalize": {"POST"},
}


def _baseline_lines() -> list[str]:
    return BASELINE_FILE.read_text(encoding="utf-8").splitlines()


def _catalog_lines(snapshot: dict) -> list[str]:
    table = snapshot["table"]
    return sorted(
        f"{rule['endpoint']} {','.join(rule['methods'])} {rule['path']} "
        f"{json.dumps(table[rule['endpoint']], sort_keys=True, separators=(',', ':'))}"
        for rule in snapshot["rules"]
    )


def _assert_same_lines(expected: list[str], actual: list[str], label: str) -> None:
    expected_counts = Counter(expected)
    actual_counts = Counter(actual)
    missing = sorted((expected_counts - actual_counts).elements())
    extra = sorted((actual_counts - expected_counts).elements())
    assert sorted(expected) == sorted(actual), (
        f"{label} differs from baseline file.\n"
        f"in baseline but not built ({len(missing)}):\n  " + "\n  ".join(missing) + "\n"
        f"built but not in baseline ({len(extra)}):\n  " + "\n  ".join(extra)
    )


_CHILD_INSPECT = r'''
import json
from dataclasses import asdict
from src.app import app
from src.clinic.route_policy import ROUTE_POLICY

rules = [
    {"endpoint": r.endpoint, "path": r.rule, "arguments": sorted(r.arguments),
     "methods": sorted(set(r.methods) - {"HEAD", "OPTIONS"})}
    for r in app.url_map.iter_rules()
]
print("RESULT " + json.dumps({
    "rules": rules,
    "table": {endpoint: asdict(rule) for endpoint, rule in ROUTE_POLICY.items()},
}))
'''


def _inspect_app(tmp_path: Path) -> dict:
    env = {
        **os.environ,
        "PYTHON_DOTENV_DISABLED": "1",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'catalog.db'}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "RATELIMIT_ENABLED": "false",
        "DISABLE_VOICE_EMBEDDING_CHECK": "true",
        "ENABLE_AUTO_PROCESSING": "false",
        "SPEAKR_SKIP_BACKGROUND_TASKS": "true",
        # App startup requires a transcription configuration even for route inspection.
        "USE_ASR_ENDPOINT": "false",
        "TRANSCRIPTION_CONNECTOR": "openai_whisper",
        "TRANSCRIPTION_BASE_URL": "http://127.0.0.1:1/v1",
        "TRANSCRIPTION_API_KEY": "test-key",
        # Until SA-29 the clinic blueprints are mounted only with this flag.
        "CLINIC_MODE": "1",
    }
    done = subprocess.run(
        [sys.executable, "-c", _CHILD_INSPECT],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert done.returncode == 0, done.stderr[-3000:]
    line = next((x for x in done.stdout.splitlines() if x.startswith("RESULT ")), None)
    assert line, done.stderr[-3000:]
    return json.loads(line[len("RESULT "):])


@pytest.fixture(scope="module")
def snapshot(tmp_path_factory):
    return _inspect_app(tmp_path_factory.mktemp("catalog"))


def test_catalogs_are_strictly_data_only():
    for module in CATALOGS:
        path = Path(module.__file__)
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in tree.body:
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            assert isinstance(node, (ast.Assign, ast.AnnAssign)), (
                f"{path.name} must remain data-only, found {type(node).__name__}"
            )
            assert isinstance(ast.literal_eval(node.value), tuple)
        for attr in ("PUBLIC", "AUTH", "ADMIN"):
            entries = getattr(module, attr)
            assert isinstance(entries, tuple), f"{path.name}.{attr} must be a tuple"
            assert all(isinstance(e, str) and "." in e and e == e.strip() for e in entries), (
                f"{path.name}.{attr} contains invalid endpoint names"
            )


def test_catalogs_have_no_duplicate_endpoints():
    seen: dict[str, str] = {}
    for module in CATALOGS:
        name = module.__name__.rsplit(".", 1)[-1]
        for attr in ("PUBLIC", "AUTH", "ADMIN"):
            for endpoint in getattr(module, attr):
                location = f"{name}.{attr}"
                assert endpoint not in seen, f"duplicate endpoint {endpoint} in {seen[endpoint]} and {location}"
                seen[endpoint] = location


@pytest.mark.parametrize("flag", [None, "0", "1"])
def test_route_table_ignores_the_retired_mode_flag(flag, monkeypatch):
    if flag is None:
        monkeypatch.delenv("CLINIC_MODE", raising=False)
    else:
        monkeypatch.setenv("CLINIC_MODE", flag)
    table = route_policy._build()
    assert table == route_policy.ROUTE_POLICY
    kinds = {"PUBLIC": route_policy.PUBLIC, "AUTH": route_policy.AUTH, "ADMIN": route_policy.ADMIN}
    for module in CATALOGS:
        for attr, kind in kinds.items():
            for endpoint in getattr(module, attr):
                assert table[endpoint] == route_policy.RouteRule(kind), endpoint


def test_exact_route_and_method_catalog(snapshot):
    _assert_same_lines(_baseline_lines(), _catalog_lines(snapshot), "clinic route catalog")


def test_inventory_has_no_missing_or_stale_endpoints(snapshot):
    rules = snapshot["rules"]
    table = snapshot["table"]
    app_endpoints = {r["endpoint"] for r in rules}

    missing = sorted(app_endpoints - set(table))
    assert not missing, f"unclassified endpoints: {missing}"
    stale = sorted(set(table) - app_endpoints)
    assert not stale, f"stale/speculative endpoints: {stale}"
    assert all(r["methods"] for r in rules), "a rule without a request method"

    wrong_scope = sorted(
        r["endpoint"]
        for r in rules
        if "recording_id" in r["arguments"]
        and table[r["endpoint"]]["kind"] in (route_policy.PUBLIC, route_policy.AUTH, route_policy.ADMIN)
    )
    assert not wrong_scope, f"recording_id routes must not be public/auth/admin: {wrong_scope}"

    by_endpoint: dict[str, set[str]] = {}
    for r in rules:
        by_endpoint.setdefault(r["endpoint"], set()).update(r["arguments"])
    for endpoint, rule in table.items():
        assert rule["kind"] in (
            route_policy.PUBLIC,
            route_policy.AUTH,
            route_policy.ADMIN,
            route_policy.RECORDING,
            route_policy.DISABLED,
        )
        if rule["kind"] in (route_policy.RECORDING, route_policy.DISABLED):
            assert rule["action"] in policy.ACTIONS, endpoint
        if rule["kind"] == route_policy.DISABLED:
            assert rule["feature"], endpoint
        if rule["kind"] == route_policy.RECORDING and not rule["body_keys"]:
            assert rule["arg"] in by_endpoint[endpoint], endpoint


def test_retired_endpoints_are_absent(snapshot):
    app_endpoints = {r["endpoint"] for r in snapshot["rules"]}
    for endpoint in RETIRED_ENDPOINTS:
        assert endpoint not in app_endpoints, endpoint
        assert endpoint not in snapshot["table"], endpoint
        assert endpoint not in route_policy.ROUTE_POLICY, endpoint


def test_mandatory_endpoints_have_their_exact_methods(snapshot):
    methods: dict[str, set[str]] = {}
    for rule in snapshot["rules"]:
        methods.setdefault(rule["endpoint"], set()).update(rule["methods"])
    for endpoint, expected in MANDATORY_ENDPOINTS.items():
        assert methods.get(endpoint) == expected, endpoint
        assert endpoint in snapshot["table"], endpoint


def test_unknown_disallowed_and_allowed_requests(monkeypatch):
    """The guard refuses before any handler side effect and lets a classified route through."""
    from flask import Flask
    from flask_login import LoginManager, UserMixin, login_user

    from src.clinic import guard

    monkeypatch.setenv("CLINIC_MODE", "1")
    monkeypatch.setattr(guard, "enforce_clinic_session", lambda: None)
    calls: list[str] = []
    probe = Flask(__name__)
    probe.secret_key = "synthetic"
    login = LoginManager(probe)

    class Member(UserMixin):
        def __init__(self, user_id: int, admin: bool):
            self.id, self.is_admin = user_id, admin

    users = {"1": Member(1, False), "2": Member(2, True)}
    login.user_loader(users.get)

    def handler(name):
        def run():
            calls.append(name)
            return {"ok": True}
        return run

    # Same endpoint names as the app, plus one nobody classified.
    probe.add_url_rule("/probe/unclassified", "probe.unclassified", handler("unclassified"), methods=["POST"])
    probe.add_url_rule("/admin/users", "admin.admin_get_users", handler("admin"))
    probe.add_url_rule("/robots.txt", "robots_txt", handler("robots"))
    assert "probe.unclassified" not in route_policy.ROUTE_POLICY
    guard.install_clinic_guard(probe)

    def as_user(key):
        with probe.test_request_context():
            login_user(users[key])
        client = probe.test_client()
        with client.session_transaction() as session:
            session["_user_id"] = key
            session["_fresh"] = True
        return client

    unknown = probe.test_client().post("/probe/does-not-exist")
    assert unknown.status_code == 404
    unclassified = as_user("2").post("/probe/unclassified")
    assert (unclassified.status_code, unclassified.get_json()["code"]) == (403, "clinic_unclassified_route")
    disallowed = as_user("1").get("/admin/users")
    assert (disallowed.status_code, disallowed.get_json()["code"]) == (403, "forbidden")
    assert as_user("1").get("/robots.txt").status_code == 200
    assert as_user("2").get("/admin/users").status_code == 200
    assert calls == ["robots", "admin"]


def test_duplicate_endpoint_across_catalogs_is_rejected(monkeypatch):
    monkeypatch.setattr(route_policy_output, "AUTH", route_policy_output.AUTH + ("clinic_audio.get_current",))
    with pytest.raises(ValueError, match="classified twice"):
        route_policy._build()


if __name__ == "__main__":
    from argparse import ArgumentParser
    from tempfile import TemporaryDirectory

    parser = ArgumentParser(description="Regenerate the clinic route catalog baseline.")
    parser.add_argument("--write-baseline", action="store_true", required=True)
    parser.parse_args()

    with TemporaryDirectory() as catalog_dir:
        catalog = _inspect_app(Path(catalog_dir))

    BASELINE_FILE.write_text("\n".join(_catalog_lines(catalog)) + "\n", encoding="utf-8")
