"""WP-ACC-12 acceptance at the Flask HTTP, database and source-contract boundaries."""

import json
import re
import wave
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from flask import Flask
from sqlalchemy.exc import OperationalError

from src.app import app, db
from src.clinic import agent_channel, import_source_config, ingest, routes_agent, routes_agent_admin
from src.clinic.author_aliases import resolve_stored_author
from src.clinic.config import dev_defaults
from src.clinic.identity import ClinicAccountPolicy
from src.clinic.import_centre import ClinicImportDelivery
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.clinic.routes_import_sources_web import may_agent_remove_source
from src.models import User

ROOT = Path(__file__).resolve().parents[2]
IMPORTS = "/api/clinic/v1/imports"
RELATIVE_PATH = "Inbox/Dict1.wav"
AGENT_OPERATIONS = {
    ("put", "/inventory"), ("get", "/intents"), ("post", "/ingests"),
    ("get", "/ingests/{ingest_id}"), ("put", "/ingests/{ingest_id}/chunks/{sequence}"),
    ("post", "/ingests/{ingest_id}/finalize"), ("post", "/ingests/{ingest_id}/abort"),
    ("post", "/outcomes"),
}


def _certificate_fingerprint():
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "WP-ACC-12 synthetic agent")])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(minutes=1))
            .not_valid_after(now + timedelta(hours=1))
            .add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.CLIENT_AUTH]), critical=False)
            .sign(key, hashes.SHA256()))
    cert.verify_directly_issued_by(cert)
    return cert.fingerprint(hashes.SHA256()).hex()


@pytest.fixture
def boundary(tmp_path, monkeypatch):
    monkeypatch.setenv("CLINIC_IMPORT_ROOT_ALLOWLIST", str(tmp_path))
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    monkeypatch.setitem(dev_defaults()["features"], "device_delete_runtime_enabled", False)
    source_files, configs = {}, {}
    proxy_secret = uuid4().hex + uuid4().hex
    fingerprint = _certificate_fingerprint()
    with app.app_context():
        name = f"acc12-{uuid4().hex}"
        admin = User(username=name, email=f"{name}@example.invalid", password="unused", is_admin=True)
        db.session.add(admin)
        db.session.flush()
        account = ClinicAccountPolicy(user_id=admin.id, status="active")
        db.session.add(account)
        db.session.commit()
        user_id, security_version = admin.get_id(), account.security_version
        admin_id = admin.id
        channel_policy = agent_channel.ChannelPolicy(
            uuid4().bytes + uuid4().bytes,
            authorise=lambda actor, action: actor == admin_id and action == "register_agent",
            may_remove_source=may_agent_remove_source,
        )
        registered = agent_channel.register_agent(
            channel_policy, actor_user_id=admin_id, display_name="Synthetic import agent",
            allowed_sources=["usb-1", "usb-2"], credential_fingerprint=fingerprint,
        )
        for index in (1, 2):
            root_id = f"usb-{index}"
            source = tmp_path / root_id / RELATIVE_PATH
            source.parent.mkdir(parents=True)
            with wave.open(str(source), "wb") as wav:
                wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
                wav.writeframes(b"\0\0" * 800)
            source_files[f"src-{index}"] = source
            configs[root_id] = import_source_config.create_source_config(
                actor_user_id=admin.id, source_kind="device", source_ref=root_id,
                approved_root=str(tmp_path / root_id), target_author_user_id=admin.id,
                backup_root=str(tmp_path / "backup"), backup_enabled=True, backup_retention_days=30,
            )

    web = app.test_client()
    with web.session_transaction() as session:
        session.update(_user_id=user_id, _fresh=True, clinic_provider="local",
                       clinic_security_version=security_version)
    csrf = web.get("/api/csrf-token").json["csrf_token"]

    # Exercise the production machine blueprint at the trusted-ingress contract.
    machine = Flask(__name__)
    machine.config.update(TESTING=True, SQLALCHEMY_DATABASE_URI=app.config["SQLALCHEMY_DATABASE_URI"],
                          SQLALCHEMY_ENGINE_OPTIONS=app.config.get("SQLALCHEMY_ENGINE_OPTIONS", {}))
    db.init_app(machine)
    store = ingest.IngestService(tmp_path / "originals")
    machine.register_blueprint(routes_agent.create_agent_blueprint(
        channel_policy, store, proxy_secret, author_lookup=resolve_stored_author,
    ))
    return SimpleNamespace(
        web=web, csrf=csrf, agent=machine.test_client(), agent_id=registered["agent_id"], author_id=admin_id,
        agent_headers={routes_agent.FINGERPRINT_HEADER: fingerprint, routes_agent.PROXY_SECRET_HEADER: proxy_secret},
        sources=source_files, configs=configs, store=store,
    )


def _agent(boundary, method, path, **kwargs):
    headers = boundary.agent_headers | kwargs.pop("headers", {})
    return boundary.agent.open(routes_agent.PREFIX + path, method=method, headers=headers, **kwargs)


def _web(boundary, method, path, body):
    return boundary.web.open(path, method=method, json=body,
                             headers={"X-CSRF-Token": boundary.csrf, "Idempotency-Key": str(uuid4())})


def _ok(response, status=200):
    assert response.status_code == status, response.get_data(as_text=True)
    return response.get_json()


def _snapshot(boundary, source_id, version="snapshot-1"):
    source = boundary.sources[source_id]
    data = source.read_bytes()
    return dict(source_id=source_id, root_id=source.parents[1].name, relative_path=RELATIVE_PATH,
                snapshot_version=version, size=len(data), sha256=sha256(data).hexdigest(),
                mtime_utc="2026-11-18T07:00:00Z", device_type="LFH9600", firmware_version="1.02")


def _report(boundary, *items, **extra):
    assert _ok(_agent(boundary, "PUT", "/inventory", json={"items": items, **extra})) == {"accepted": len(items)}
    with app.app_context():
        return [agent_channel.inventory_row(boundary.agent_id, item["source_id"], item["snapshot_version"]).id
                for item in items]


def _queue(boundary, *snapshot_ids):
    result = _ok(_web(boundary, "POST", IMPORTS + "/device-send",
                      {"agent_id": boundary.agent_id, "source_snapshot_ids": snapshot_ids}))
    assert [row["status"] for row in result["items"]] == ["OPEN"] * len(snapshot_ids), result
    expected = {row["intent_id"] for row in result["items"]}
    polled = _ok(_agent(boundary, "GET", "/intents"))["intents"]
    assert {intent["intent_id"] for intent in polled} == expected
    assert all(intent["agent_id"] == boundary.agent_id and intent["post_step"] == "none" for intent in polled)
    return {intent["source_id"]: intent for intent in polled}


def _begin(boundary, intent, data):
    return _ok(_agent(boundary, "POST", "/ingests",
                      headers={"Idempotency-Key": "begin-" + intent["intent_id"]},
                      json={"intent_id": intent["intent_id"], "declared_size": len(data),
                            "declared_sha256": sha256(data).hexdigest()}), 201)


def _finalize_body(data):
    digest = sha256(data).hexdigest()
    return {"chunks": [{"sequence": 0, "bytes": len(data), "sha256": digest}], "sha256": digest,
            "total_bytes": len(data), "source_finished_reading": True}


def _upload_chunk(boundary, receipt, data):
    assert receipt["state"] == "RECEIVING"
    result = _ok(_agent(boundary, "PUT", f"/ingests/{receipt['ingest_id']}/chunks/0", data=data,
                        content_type="application/octet-stream",
                        headers={"X-Chunk-Offset": "0", "X-Chunk-SHA256": sha256(data).hexdigest()}))
    assert result["received_chunks"] == [0] and result["received_bytes"] == len(data)


def _finalize(boundary, receipt, data):
    return _ok(_agent(boundary, "POST", f"/ingests/{receipt['ingest_id']}/finalize", json=_finalize_body(data),
                      headers={"Idempotency-Key": "finalize-" + receipt["intent_id"]}))


def _pending(boundary):
    snapshot_id, = _report(boundary, _snapshot(boundary, "src-1"))
    intent = _queue(boundary, snapshot_id)["src-1"]
    data = boundary.sources["src-1"].read_bytes()
    receipt = _begin(boundary, intent, data)
    _upload_chunk(boundary, receipt, data)
    return snapshot_id, intent, receipt, data


def _assert_stored(boundary, receipt, data):
    assert receipt["state"] == receipt["durability"] == "STORED"
    assert receipt["sha256"] == sha256(data).hexdigest() and receipt["received_bytes"] == len(data)
    assert receipt["import"]["status"] == "MATCHED"
    with app.app_context():
        original = db.session.get(ClinicOriginal, receipt["original_id"])
        assert original is not None and original.dictation_id == receipt["dictation_id"]
        assert db.session.get(ClinicDictation, original.dictation_id) is not None
        assert (original.content_hash, original.size_bytes) == (receipt["sha256"], len(data))
        path = boundary.store.file_path(original.storage_key)
    assert path.read_bytes() == data
    return path


def _fail_finalize_commit(boundary, receipt, data, monkeypatch):
    key = f"agent-ingest:{boundary.agent_id}:begin-{receipt['intent_id']}"
    key = ingest.storage_key_for(key)
    published = boundary.store.file_path(key)
    reached = []

    def fail_commit():
        # _insert_row has actually flushed all receipt rows, and _publish has already synced the file.
        original = ClinicOriginal.query.filter_by(storage_key=key).one()
        reached.append((original.dictation_id, published.read_bytes(), published.stat().st_ino))
        raise OperationalError("COMMIT", {}, RuntimeError("synthetic failure before durable DB commit"))

    with monkeypatch.context() as patch:
        patch.setattr(ingest, "_commit", fail_commit)
        failed = _finalize(boundary, receipt, data)

    [(dictation_id, published_bytes, inode)] = reached
    assert published_bytes == published.read_bytes() == data
    with app.app_context():
        assert ClinicOriginal.query.filter_by(storage_key=key).count() == 0
        assert db.session.get(ClinicDictation, dictation_id) is None
    return failed, published, inode


def _assert_unacknowledged(receipt):
    assert receipt["state"] == "UNKNOWN" and receipt["durability"] == "RECEIVED"
    assert receipt["original_id"] is receipt["dictation_id"] is None
    assert receipt["permitted_post_step"] == "none" and receipt["deletion_permitted"] is False


def _enable_manual_cleanup(boundary, monkeypatch):
    monkeypatch.setitem(dev_defaults()["features"], "device_delete_runtime_enabled", True)
    monkeypatch.setitem(dev_defaults()["privacy"], "retention_policy_approved", True)
    config = boundary.configs["usb-1"]
    updated = _ok(_web(boundary, "PUT", f"{IMPORTS}/sources/{config['id']}",
                       {"expected_version": config["policy_version"], "allow_source_delete": True}))
    assert updated["allow_source_delete"] is True
    return updated["policy_version"]


def _cleanup_target(boundary, snapshot_id, receipt):
    return dict(agent_id=boundary.agent_id, source_snapshot_id=snapshot_id, receipt_id=receipt["ingest_id"])


def _request_cleanup(boundary, target, revision, expected_code):
    body = target | {"expected_revision": revision, "confirmation": True}
    refused = _ok(_web(boundary, "POST", IMPORTS + "/source-cleanup", body), 409)
    assert (refused["status"], refused["action"], refused["code"]) == ("DENIED", "none", expected_code)
    assert all(refused[key] == value for key, value in target.items())


def test_t_007_failed_finalize_cannot_acknowledge_or_authorize_source_deletion(boundary, monkeypatch):
    snapshot_id, _, pending, data = _pending(boundary)
    failed, _, _ = _fail_finalize_commit(boundary, pending, data, monkeypatch)
    _assert_unacknowledged(failed)
    _assert_unacknowledged(_ok(_agent(boundary, "GET", f"/ingests/{pending['ingest_id']}")))
    target = _cleanup_target(boundary, snapshot_id, pending)
    _request_cleanup(boundary, target, 1, "SOURCE_DELETE_DISABLED")
    revision = _enable_manual_cleanup(boundary, monkeypatch)
    _request_cleanup(boundary, target, revision, "STORED_RECEIPT_REQUIRED")
    assert boundary.sources["src-1"].read_bytes() == data


def test_t_067_identical_bytes_from_two_approved_devices_keep_two_dictations(boundary):
    snapshots = [_snapshot(boundary, source) for source in boundary.sources]
    assert snapshots[0]["sha256"] == snapshots[1]["sha256"]
    intents = _queue(boundary, *_report(boundary, *snapshots))
    receipts = {}
    for source, file in boundary.sources.items():
        data = file.read_bytes()
        pending = _begin(boundary, intents[source], data)
        _upload_chunk(boundary, pending, data)
        stored = _finalize(boundary, pending, data)
        assert stored["source_id"] == source and stored["intent_id"] == intents[source]["intent_id"]
        _assert_stored(boundary, stored, data)
        for _ in range(2):
            assert _begin(boundary, intents[source], data)["dictation_id"] == stored["dictation_id"]
            assert _finalize(boundary, pending, data) == stored
        receipts[source] = stored

    assert len({row["dictation_id"] for row in receipts.values()}) == 2
    assert len({row["original_id"] for row in receipts.values()}) == 2
    with app.app_context():
        deliveries = ClinicImportDelivery.query.filter_by(agent_id=boundary.agent_id).all()
        dictations = ClinicDictation.query.filter_by(author_user_id=boundary.author_id).all()
        assert sorted((row.source_id, row.root_id) for row in deliveries) == [("src-1", "usb-1"), ("src-2", "usb-2")]
        assert {row.id for row in dictations} == {row["dictation_id"] for row in receipts.values()}
        assert ClinicOriginal.query.filter_by(content_hash=snapshots[0]["sha256"]).count() == 2


def test_t_068_replayed_finalize_recovers_the_same_flushed_original(boundary, monkeypatch):
    _, intent, pending, data = _pending(boundary)
    failed, published, inode = _fail_finalize_commit(boundary, pending, data, monkeypatch)
    _assert_unacknowledged(failed)
    status = _ok(_agent(boundary, "GET", f"/ingests/{pending['ingest_id']}"))
    _assert_unacknowledged(status)
    assert status["received_chunks"] == [0]
    done = _finalize(boundary, pending, boundary.sources["src-1"].read_bytes())
    assert _assert_stored(boundary, done, data) == published and published.stat().st_ino == inode
    assert done["permitted_post_step"] == "none" and done["deletion_permitted"] is False
    assert _finalize(boundary, pending, data) == done
    assert _begin(boundary, intent, data)["original_id"] == done["original_id"]
    assert _ok(_agent(boundary, "GET", f"/ingests/{done['ingest_id']}"))["dictation_id"] == done["dictation_id"]
    assert boundary.sources["src-1"].read_bytes() == data


class _WindowsResumeBlocked(AssertionError):
    """The next Begin gives the Windows uploader a terminal UNKNOWN receipt."""


@pytest.mark.xfail(
    strict=True, raises=_WindowsResumeBlocked,
    reason="Begin replay returns UNKNOWN after failed Finalize; ResumableUploader rejects it before retrying Finalize.",
)
def test_t_068_begin_retry_allows_windows_uploader_to_resume(boundary, monkeypatch):
    _, intent, pending, data = _pending(boundary)
    failed, _, _ = _fail_finalize_commit(boundary, pending, data, monkeypatch)
    _assert_unacknowledged(failed)
    retry = _begin(boundary, intent, boundary.sources["src-1"].read_bytes())
    assert retry["ingest_id"] == pending["ingest_id"]
    # ResumableUploader.RequireProgressable runs before any subsequent chunk or finalize.
    if retry["state"] == "UNKNOWN":
        raise _WindowsResumeBlocked("Expected RECEIVING or STORED from Begin retry, got UNKNOWN")
    assert retry["state"] in {"RECEIVING", "STORED"}, retry
    if retry["state"] == "RECEIVING" and not retry["received_chunks"]:
        _upload_chunk(boundary, retry, data)
    _assert_stored(boundary, _finalize(boundary, retry, data), data)


@pytest.mark.parametrize("change", ["snapshot-version", "source-hash"])
def test_x4_004_cleanup_refuses_changed_snapshot_or_hash(boundary, monkeypatch, change):
    snapshot_id, _, pending, data = _pending(boundary)
    done = _finalize(boundary, pending, data)
    stored = _assert_stored(boundary, done, data)
    revision = _enable_manual_cleanup(boundary, monkeypatch)
    target = _cleanup_target(boundary, snapshot_id, done)
    preview = _ok(_web(boundary, "POST", IMPORTS + "/source-cleanup/preview", target))
    assert (preview["status"], preview["action"]) == ("ELIGIBLE", "delete")
    pre_change = _ok(_agent(boundary, "GET", "/intents"))

    source = boundary.sources["src-1"]
    if change == "source-hash":
        source.write_bytes(data[:-1] + b"\x01")
        current_id, = _report(boundary, _snapshot(boundary, "src-1"))
        assert current_id == snapshot_id
        _request_cleanup(boundary, target, revision, "RECEIPT_NOT_BOUND")
        assert source.read_bytes() == data[:-1] + b"\x01"
    else:
        current_id, = _report(boundary, _snapshot(boundary, "src-1", version="snapshot-2"))
        assert current_id != snapshot_id
        _request_cleanup(boundary, target, revision, "SNAPSHOT_CHANGED")
        _request_cleanup(boundary, target | {"source_snapshot_id": current_id}, revision, "RECEIPT_NOT_BOUND")
        assert source.read_bytes() == data
    assert stored.read_bytes() == data
    assert _ok(_agent(boundary, "GET", "/intents")) == pre_change


def _assert_no_source_matches(paths, pattern):
    assert paths
    forbidden = re.compile(pattern, re.IGNORECASE)
    hits = [f"{path.relative_to(ROOT)}:{line_no}: {match.group()}"
            for path in paths for line_no, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1)
            for match in forbidden.finditer(line)]
    assert not hits, "\n".join(hits)


def _source_files(directory):
    root = ROOT / directory
    return sorted(path for path in root.rglob("*")
                  if path.is_file() and not {"bin", "obj", "__pycache__"}.intersection(path.relative_to(root).parts))


def test_x4_010_no_browser_to_agent_bridge_protocol_handler_or_command_rpc():
    pattern = (
        r"(?:https?|wss?)://(?:localhost|127\.\d+\.\d+\.\d+|\[::1\])(?=[:/?#\x22'\s]|$)|"
        r"\b(?:HttpListener|TcpListener|NamedPipe(?:Client|Server)Stream|NativeMessaging|"
        r"connectNative|sendNativeMessage|registerProtocolHandler|URLProtocol|RegisteredProtocolHandlers|"
        r"setAsDefaultProtocolClient|Launcher\.LaunchUriAsync|Kestrel|UseUrls|"
        r"ExecuteCommandAsync|DispatchCommandAsync)\b|"
        r"/agent/(?:commands?|rpc|exec(?:ute)?|shell)\b|\b(?:ploudrli|speakr|import-agent)://"
    )
    for directory in ("apps/windows-import/src", "apps/windows-import/packaging", "static/js", "templates"):
        _assert_no_source_matches(_source_files(directory), pattern)


def test_wb_002_agent_source_openapi_and_routes_expose_only_import(boundary):
    _assert_no_source_matches(_source_files("apps/windows-import/src"), (
        r"\b(?:NAudio|PortAudio|MediaCapture|Microphone|WasapiCapture|WaveIn(?:Event)?|WaveOut(?:Event)?|"
        r"MediaPlayer|AudioPlayback|System\.Speech|SpeechRecognizer|SpeechRecognitionEngine|Whisper|"
        r"TextEditor|RichTextBox|StartRecording|StartPlayback|Transcribe(?:Audio|Async)|EditDictation|"
        r"Map(?:Get|Post|Put|Methods)|(?:capture|microphone|playback|asr|editor|transcripts?)Rpc)\b|"
        r"/(?:capture|microphone|playback|asr|editor|transcripts?)(?=[/\x22])"
    ))
    schema = json.loads((ROOT / "clinic-evidence/contracts/agent-channel.openapi.json").read_text())
    actual = {(method, path) for path, operations in schema["paths"].items()
              for method in operations.keys() & {"get", "post", "put", "patch", "delete", "head", "options", "trace"}}
    expected = {(method, routes_agent.PREFIX + path) for method, path in AGENT_OPERATIONS}
    assert actual == expected
    intent = schema["components"]["schemas"]["Intent"]
    assert intent["additionalProperties"] is False
    assert intent["properties"]["kind"]["enum"] == ["import_snapshot"]
    registered = {(method.lower(), re.sub(r"<(?:int:)?(\w+)>", r"{\1}", rule.rule))
                  for rule in boundary.agent.application.url_map.iter_rules()
                  if rule.endpoint.startswith("clinic_agent.") for method in rule.methods - {"HEAD", "OPTIONS"}}
    assert registered == expected


def test_wb_004_registered_machine_certificate_cannot_use_web_user_routes(boundary):
    _, _, pending, data = _pending(boundary)
    done = _finalize(boundary, pending, data)
    _assert_stored(boundary, done, data)
    assert _ok(_agent(boundary, "GET", f"/ingests/{done['ingest_id']}"))["state"] == "STORED"
    assert _agent(boundary, "GET", "/intents", headers={routes_agent.FINGERPRINT_HEADER: "00" * 32}).status_code == 401
    base = f"/api/clinic/v1/dictations/{done['dictation_id']}"
    adapter = app.url_map.bind("localhost")
    anonymous = app.test_client()
    csrf = _ok(anonymous.get("/api/csrf-token"))["csrf_token"]
    headers = boundary.agent_headers | {"X-CSRF-Token": csrf, "Idempotency-Key": str(uuid4())}
    bindings = "/api/clinic/v1/preferences/key-bindings"
    for method, url, body in (
        ("GET", base + "/correction", None),
        ("GET", base + "/audio/derived", None),
        ("GET", base + "/audio/original", None),
        ("POST", base + "/archive", {"action": "archive", "confirm": True}),
        ("POST", base + "/exports", {"format": "docx", "revision_id": str(uuid4())}),
        ("GET", bindings, None),
        ("PUT", bindings, {"action": "stop", "chord": "F1", "expected_version": 0}),
    ):
        adapter.match(url, method=method)
        response = anonymous.open(url, method=method, headers=headers, json=body)
        assert response.status_code in (401, 403), (method, url, response.status_code)


def test_wb_012_agent_and_admin_reject_device_writes_but_allow_inventory_and_import(boundary):
    snapshot = _snapshot(boundary, "src-1")
    device = {"device_id": "synthetic-philips", "device_type": "LFH9600", "driver_status": "available"}
    snapshot_id, = _report(boundary, snapshot, device_reports=[{"root_id": "usb-1", "devices": [device]}])
    firmware_url = IMPORTS + "/firmware/LFH9600"
    catalog_before = _ok(boundary.web.get(IMPORTS + "/firmware"))
    for field, value in (("pin", "1234"), ("author_list", ["SYNTHETIC"]), ("firmware_flash", True)):
        command = {field: value}
        # Neither the machine poll nor admin management accepts a write command for the device.
        assert _agent(boundary, "POST", "/intents", json=command).status_code == 405
        report = {"root_id": "usb-1", "devices": [device | command]}
        assert _ok(_agent(boundary, "PUT", "/inventory", json={"device_reports": [report]}), 400)["code"] == "invalid"
        admin_url = f"{routes_agent_admin.PREFIX}/{boundary.agent_id}"
        assert _ok(_web(boundary, "PATCH", admin_url, {"enabled": True} | command), 400)["code"] == "invalid"
        assert _web(boundary, "PUT", firmware_url, {"target_version": "1.10"} | command).status_code == 400
    assert _ok(_agent(boundary, "GET", "/intents")) == {"intents": []}
    catalog_after = _ok(boundary.web.get(IMPORTS + "/firmware"))
    assert catalog_after == catalog_before
    assert catalog_after["firmware_action"]["status"] == "blocked"
    assert catalog_after["firmware_action"]["control_command_issued"] is False
    inventory = _ok(boundary.web.get(IMPORTS + "/devices"))
    assert any(row["device_id"] == device["device_id"] for row in inventory["items"])

    intent = _queue(boundary, snapshot_id)["src-1"]
    data = boundary.sources["src-1"].read_bytes()
    pending = _begin(boundary, intent, data)
    _upload_chunk(boundary, pending, data)
    _assert_stored(boundary, _finalize(boundary, pending, data), data)
    gaps = json.loads((ROOT / "clinic-spec/planning/web-parity-gaps.json").read_text())
    gap, = [entry for entry in gaps["gaps"] if entry["id"] == "WG-IMP-009"]
    assert gap["status"] == "open"
