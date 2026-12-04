"""WP-ACC-18: governance gates survive simulator, consent and core-workflow success.

Covers the software part of GRK-T-02, -04, -06, -08 and -09. Synthetic users and
files, the registered routes, real SQLite state and the real package validator.
The DSS decoder and the KIS adapter are synthetic doubles: nothing here is
evidence for a Philips device, an encryption key, a KIS or a named approval.
Acceptance rows stay not_run; no gate is closed by this module.
"""

import json
import os
import runpy
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import pytest
from flask import Flask
from sqlalchemy import inspect

import tests.released_lock  # noqa: F401  (must precede src.app)
from src.app import app, db
from src.clinic import agent_channel as ch
from src.clinic import dictation_upload, import_centre as ic, kis, workflow
from src.clinic.models import ClinicDictation, ClinicOriginal, ClinicRelease, ClinicTranscriptRevision
from src.clinic.pools import add_author_member, create_author_pool
from src.init_db import initialize_database
from src.models import ProcessingJob, Recording
from src.services.storage import get_storage_service

from test_ds2_upload import _RecordingStub, _stub_failing, stub_decoder  # noqa: F401 - synthetic decoder
from test_wp_author_aliases_wire import machine  # noqa: F401 - registered-route fixture
from test_wp_autosend_evaluator import _eol, _poll, _report, autosend  # noqa: F401
from test_wp_mount_correction import _env
from test_wp_v8_agent_routes import _begin, _finalize, _item, _put_chunks

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "clinic-spec"
SCHEMA = ROOT / "tests" / "fixtures" / "schemas" / "v0.10.10-alpha.sql"
API = "/api/clinic/v1"
TEXT = "Synthetischer Text zur Gate-Abnahme."


def _json(relative, root=SPEC):
    return json.loads((root / relative).read_text(encoding="utf-8"))


def _by_id(rows):
    return {row["id"]: row for row in rows}


def _assert_open(*gate_ids):
    """The checked-in gate register still holds the named production gates open."""
    gates = _by_id(_json("planning/blockers.json")["gates"])
    for gate_id in gate_ids:
        gate = gates[gate_id]
        assert (gate["status"], gate["evidence"], gate["production_gate"]) == ("open", None, True), gate_id
        assert gate["owner_role"] and gate["missing_evidence"] and gate["blocks"], gate_id
    assert _json("planning/web-parity-gaps.json")["full_parity_claim_allowed"] is False
    return gates


class SpecCopy:
    """A throwaway copy of the spec package, judged by the real package validator."""

    def __init__(self, target):
        shutil.copytree(SPEC, target, ignore=shutil.ignore_patterns("__pycache__"))
        self.root = target
        self.validate = runpy.run_path(str(SPEC / "scripts" / "Verify-SuedhangPackage.py"))["validate"]

    def errors(self, relative=None, change=None, *, integrity=False):
        """Validator errors with one JSON file changed; the file is restored."""
        if relative is None:
            return self.validate(self.root, verify_integrity=integrity)["errors"]
        path = self.root / relative
        before = path.read_bytes()
        try:
            data = json.loads(before)
            change(data)
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return self.validate(self.root, verify_integrity=integrity)["errors"]
        finally:
            path.write_bytes(before)


@pytest.fixture(scope="module")
def spec_copy(tmp_path_factory):
    copy = SpecCopy(tmp_path_factory.mktemp("acc18") / "clinic-spec")
    assert copy.errors(integrity=True) == []
    return copy


# --- synthetic core workflow in an isolated app process -----------------------------------------

def _workflow_process(profile: str) -> dict:
    """Seed one synthetic dictation and drive the registered routes under ``profile``."""
    from src.clinic import pools, revisions
    from src.clinic.identity import ClinicAccountPolicy
    from src.clinic.models import ClinicAudioRevision, ClinicContextRevision
    from src.clinic.routes_consent import PREFIX as CONSENT
    from src.models import User

    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        users = {}
        for role in ("author", "admin"):
            user = User(username=role, email=f"{role}@example.invalid", password="synthetic",
                        is_admin=role == "admin")
            db.session.add(user)
            db.session.flush()
            db.session.add(ClinicAccountPolicy(user_id=user.id, status="active", login_policy="local_only"))
            users[role] = user.id
        author, admin = users["author"], users["admin"]
        pool = pools.create_author_pool("Synthetic authors", actor_id=admin)
        pools.add_author_member(pool.id, author, actor_id=admin)
        pools.allow(author, "own", actor_id=admin, actions=("edit", "release", "export"))
        item = workflow.start(db.session(), "create", author_user_id=author, pool_id=pool.id,
                              assignee_user_id=author)
        recording = Recording(user_id=author, title="Synthetisch", status="COMPLETED")
        db.session.add(recording)
        db.session.flush()
        dictation = ClinicDictation(id=item.id, recording_id=recording.id, author_user_id=author, pool_id=pool.id)
        db.session.add(dictation)
        db.session.flush()
        for trigger in ("send_offline", "skip_recognition"):
            workflow.transition(db.session(), dictation.id, trigger)
        original = ClinicOriginal(dictation_id=dictation.id, content_hash="a" * 64, size_bytes=1,
                                  storage_key="original/synthetic", receipt="stored", origin_ref="test")
        db.session.add(original)
        db.session.flush()
        revisions.add_human_revision(dictation, None, TEXT, author, original_version=original)
        db.session.add(ClinicAudioRevision(dictation_id=dictation.id, content_hash="b" * 64))
        if profile == "production":
            # An unverified context row, as a pilot without a KIS contract could only have.
            db.session.add(ClinicContextRevision(dictation_id=dictation.id, source_system="kis-mock",
                                                 tenant_scope="staging", case_ref="SYN-0018",
                                                 patient_ref="opaque"))
        db.session.commit()
        did = dictation.id

    client = app.test_client()
    with client.session_transaction() as session:
        session["_user_id"] = str(author)
        session["_fresh"] = True
    csrf = client.get("/api/csrf-token").json["csrf_token"]
    path = f"{API}/dictations/{did}"

    def post(url, body=None, **extra):
        return client.post(url, json=body, headers={"X-CSRFToken": csrf, "X-CSRF-Token": csrf,
                                                 "Idempotency-Key": str(uuid4()), **extra})

    consent = post(CONSENT + "/grant", {"expected_consent_id": 0,
                                        "statement_text": "Synthetische Einwilligung ins eigene Stimmprofil."})
    lease = post(path + "/leases")
    held = lease.json
    context = post(path + "/context", {"case_reference": "SYN-0018"})
    detail = client.get(path + "/detail")
    binding = (detail.json.get("binding") or {}).get("release")
    if binding is None:
        with app.app_context():
            rows = {model: model.query.filter_by(dictation_id=did).one()
                    for model in (ClinicAudioRevision, ClinicContextRevision, ClinicTranscriptRevision)}
            binding = {"original_version_id": rows[ClinicAudioRevision].id,
                       "transcript_revision_id": rows[ClinicTranscriptRevision].id,
                       "context_revision_id": rows[ClinicContextRevision].id,
                       "document_type": "report", "mode": "PLATFORM_REVIEWED_KIS_DRAFT",
                       "text_sha256": revisions.text_hash(TEXT)}
    release = post(path + "/releases", {**binding, "lease_id": held.get("lease_id"),
                                        "lease_generation": held.get("generation"),
                                        "confirmed_content": True, "confirmed_context": True},
                   **{"If-Match": detail.json["etag"]})
    export = post(path + "/exports", {"revision_id": binding["transcript_revision_id"], "format": "txt"})
    download = client.get(f"{path}/exports/{export.json['id']}/download") if export.status_code == 201 else None
    try:
        kis.MockKisAdapter()
        mock_allowed = True
    except kis.MockInProductionError:
        mock_allowed = False
    with app.app_context():
        releases = ClinicRelease.query.filter_by(dictation_id=did).count()
    return {"consent": consent.status_code, "lease": lease.status_code, "context": context.status_code,
            "release": [release.status_code, release.json], "export": export.status_code,
            "download_has_text": download is not None and TEXT in download.get_data(as_text=True),
            "releases": releases, "mock_kis_allowed": mock_allowed}


@pytest.fixture(scope="module")
def core_workflow(tmp_path_factory):
    """The same synthetic journey, once as development (staging) and once as a requested pilot."""
    results = {}
    for profile in ("staging", "production"):
        env = {**_env(tmp_path_factory.mktemp("acc18-" + profile), True), "PYTHONPATH": str(ROOT),
               "CLINIC_PROFILE": profile, "SPEAKR_SKIP_BACKGROUND_TASKS": "true",
               "TRANSCRIPTION_BASE_URL": "http://127.0.0.1:9/v1", "LOG_LEVEL": "WARNING"}
        env.pop("CLINIC_KIS_DELIVERY_ENABLED", None)
        done = subprocess.run([sys.executable, __file__, profile], cwd=ROOT, env=env,
                              capture_output=True, text=True, timeout=120)
        assert done.returncode == 0, done.stdout + done.stderr
        line = next(row for row in done.stdout.splitlines() if row.startswith("ACC18 "))
        results[profile] = json.loads(line[6:])
    return results


def _assert_development_works(result):
    assert (result["consent"], result["lease"], result["context"]) == (201, 200, 201), result
    assert result["release"][0] == 201, result
    assert (result["export"], result["download_has_text"], result["releases"]) == (201, True, 1), result


def _assert_pilot_refused(result):
    assert result["context"] == 503, result  # no simulated KIS context outside staging
    assert result["release"][0] >= 400, result
    assert (result["releases"], result["export"] >= 400, result["download_has_text"]) == (0, True, False), result
    assert result["mock_kis_allowed"] is False


# --- GRK-T-02 -----------------------------------------------------------------------------------

def test_grk_t_02_unknown_withdrawn_and_shared_never_auto_submit(autosend):  # noqa: F811 - fixture
    """GRK-T-02: unknown EOL, withdrawn EOL on a new or unqueued snapshot and a shared device queue nothing."""
    env = autosend
    env["source"](bound_author=env["author_id"], autosend_enabled=True)
    env["source"]("usb-2", bound_author=env["author_id"], autosend_enabled=True)
    ch.register_agent(env["policy"], actor_user_id=env["admin_id"], display_name="Second synthetic recorder",
                      allowed_sources=["USB-2"], credential_fingerprint="bb" * 20)

    unknown = _item(b"unknown eol", "unknown")
    stable_only = _eol(data=b"stable only", snapshot="stable-only", basis="mtime")
    withdrawn_draft = _eol(data=b"withdrawn draft", snapshot="draft", observed_completion="draft")
    withdrawn_unknown = _eol(data=b"withdrawn unknown", snapshot="withdrawn", observed_completion="unknown")
    unverified = _eol(data=b"unverified", snapshot="unverified", evidence_level="unverified")
    shared = {**_eol(data=b"shared device", snapshot="shared"), "root_id": "usb-2", "source_id": "src-2"}
    _report(env, unknown, stable_only, withdrawn_draft, withdrawn_unknown, unverified, shared)
    # The reopened recording got more audio and lost its end mark.
    _report(env, _item(b"withdrawn draft plus appended audio", "reopened"))

    assert _poll(env) == []
    assert ch.ClinicAgentIntent.query.count() == ic.ClinicImportIntent.query.count() == 0
    assert ClinicDictation.query.count() == 0 and ProcessingJob.query.count() == 0
    assert ch.ClinicAgentInventory.query.count() == 7  # visible, not submitted

    # Control: the same pipeline does queue one verified fixture EOL on the unshared device.
    _report(env, _eol(data=b"control", snapshot="control"))
    assert [wire["snapshot_version"] for wire in _poll(env)] == ["control"]
    assert ch.ClinicAgentInventory.query.filter_by(snapshot_version="control").one().evidence_level == "fixture"
    _assert_open("G-DEVICE")


def test_grk_t_02_missing_key_yields_no_text_and_no_release(autosend, stub_decoder):  # noqa: F811
    """GRK-T-02: an encrypted dictation without key keeps its original and never becomes text or a release."""
    env = autosend
    pool = create_author_pool("Synthetic routing", actor_id=env["admin_id"])
    add_author_member(pool.id, env["author_id"], actor_id=env["admin_id"])
    env["source"](bound_author=env["author_id"], autosend_enabled=True, target_pool_id=pool.id)
    stub_decoder(_stub_failing("Error decoding x: file is encrypted, password required"))
    audio = b"\x03ds2" + bytes(2044)
    _report(env, _eol(data=audio, snapshot="encrypted"))
    wire, = _poll(env)
    begun = _begin(env, wire, audio)
    assert begun.status_code == 201, begun.get_json()
    ingest_id = begun.get_json()["ingest_id"]
    reply = _finalize(env, ingest_id, _put_chunks(env, ingest_id, audio), audio)
    assert reply.status_code == 200, reply.get_json()
    did = reply.get_json()["dictation_id"]
    original = db.session.get(ClinicOriginal, reply.get_json()["original_id"])
    job = ProcessingJob.query.filter_by(user_id=env["author_id"], job_type="transcribe").one()
    recording_id = job.recording_id
    assert original.origin_ref == f"upload:recording:{recording_id}:time=upload"
    assert job.status == "queued"
    recording = db.session.get(Recording, recording_id)
    source, name = recording.audio_path, recording.original_filename
    db.session.commit()

    from src.tasks.processing import transcribe_audio_task

    with app.app_context(), get_storage_service().materialize(source) as stored:
        with patch("src.services.transcription.get_connector", return_value=_RecordingStub({})), \
                patch("src.tasks.processing.generate_title_task"), \
                patch("src.services.job_queue.job_queue.enqueue"):
            returned = transcribe_audio_task(app.app_context(), recording_id, stored.local_path, name,
                                             recording.created_at, language="de")
        assert Path(stored.local_path).read_bytes() == audio
    assert returned == dictation_upload.MSG_ENCRYPTED
    db.session.rollback()
    db.session.expire_all()
    recording = db.session.get(Recording, recording_id)
    assert (recording.status, recording.error_message) == ("FAILED", dictation_upload.MSG_ENCRYPTED)
    assert not recording.transcription
    assert ClinicTranscriptRevision.query.filter_by(dictation_id=did).count() == 0
    assert ClinicRelease.query.filter_by(dictation_id=did).count() == 0
    assert db.session.get(workflow.ClinicWorkflowDictation, did).status != "fertiggestellt"
    _assert_open("G-DEVICE")


def test_grk_t_02_register_cannot_gain_a_hardware_gate_silently(spec_copy):
    """GRK-T-02: simulator results are separate from the hardware gate; editing the gate breaks the package."""
    _assert_open("G-DEVICE", "G-DEVICE-ADMIN")

    def close(data):
        _by_id(data["gates"])["G-DEVICE"].update(status="closed", evidence="simulator run")

    assert "Build SHA256 planning/blockers.json" in spec_copy.errors("planning/blockers.json", close, integrity=True)
    delta = _by_id(_json("supplements/grok-review/planning/grok-delta.json")["items"])["GRK-C02"]
    assert delta["related_gate"] == "G-DEVICE" and "Simulator bleibt als solcher gekennzeichnet" in delta["action"]


# --- GRK-T-04 -----------------------------------------------------------------------------------

def test_grk_t_04_synthetic_work_runs_but_pilot_stays_locked(core_workflow, spec_copy):
    """GRK-T-04: without named approvals development works, a requested pilot does not."""
    _assert_development_works(core_workflow["staging"])
    _assert_pilot_refused(core_workflow["production"])

    entries = _json("supplements/grok-review/planning/decision-register.json")["entries"]
    assert [row["id"] for row in entries] == [f"GRK-DEC-{n:02d}" for n in range(1, 10)]
    for row in entries:
        assert row["owner_role"] and row["topic"] and row["required_evidence"]
        assert (row["owner_name"], row["approved_at"], row["evidence_reference"], row["status"]) == (
            None, None, None, "open"), row["id"]

    _assert_open("G-CLINICAL", "G-OPS", "G-SOURCE-RIGHTS", "G-DEVICE", "G-PARITY")
    production = _json("config/production.template.json")
    assert (production["enabled"], production["approved_gates"]) == (False, [])
    assert all(value is None for value in production["release"].values())

    for key in ("production_approved", "allow_real_data"):
        errors = spec_copy.errors("config/dev.defaults.json", lambda data: data["privacy"].update({key: True}))
        assert errors == ["No implicit production/real-data approval"], key
    errors = spec_copy.errors("config/production.template.json",
                              lambda data: data.update(enabled=True, approved_gates=["G-CLINICAL"]), integrity=True)
    assert "Build SHA256 config/production.template.json" in errors


# --- GRK-T-06 -----------------------------------------------------------------------------------

def test_grk_t_06_core_success_never_becomes_full_replacement(core_workflow, spec_copy):
    """GRK-T-06: a working core flow with open BYOD/KIS proof allows no full replacement claim."""
    _assert_development_works(core_workflow["staging"])
    gates = _assert_open("G-PARITY", "G-OPS", "G-BYOD", "G-KIS", "G-WEB-PARITY", "G-ASR-PARITY")
    assert "Gesamtablösung" in gates["G-OPS"]["blocks"]
    assert "1:1-Ablösung" in gates["G-PARITY"]["blocks"]
    decision = _by_id(_json("supplements/grok-review/planning/decision-register.json")["entries"])["GRK-DEC-09"]
    assert "Teilablösung" in decision["topic"] and decision["status"] == "open" and decision["owner_name"] is None

    gaps = "planning/web-parity-gaps.json"
    assert spec_copy.errors(gaps, lambda d: d.update(full_parity_claim_allowed=True)) == [
        "No unsupported full-parity claim"]
    for change in (lambda d: d.update(scope_waivers=[d["gaps"][0]["id"]]), lambda d: d["gaps"].pop()):
        assert "13 open clause conflicts; no scope waiver" in spec_copy.errors(gaps, change)
    assert spec_copy.errors(gaps, lambda d: d["gaps"][0].update(automatically_waived=True))

    def claim(data):
        _by_id(data["tests"])["BT-OPS-003"].update(status="passed", evidence=[])

    assert spec_copy.errors("tests/acceptance.json", claim) == ["Evidence for passed test BT-OPS-003"]

    open_requirements = {gap["requirement_id"] for gap in _json(gaps)["gaps"] if gap["status"] == "open"}
    acceptance = _json("tests/acceptance.json")["tests"]
    assert not [t["id"] for t in acceptance
                if t["status"] == "passed" and (t["id"].startswith("BT-") or open_requirements & set(t["requirements"]))]

    # Real KIS output stays off for the requested replacement.
    _assert_pilot_refused(core_workflow["production"])
    assert kis.DisabledAdapter().enabled is False and not hasattr(kis, "deliver")


# --- GRK-T-08 -----------------------------------------------------------------------------------

def test_grk_t_08_filled_privacy_template_and_consent_are_no_approval(core_workflow, spec_copy):
    """GRK-T-08: a filled purpose/data-flow template plus a user consent approves no real-data run."""
    register = "supplements/grok-review/planning/decision-register.json"

    def fill(data):
        _by_id(data["entries"])["GRK-DEC-06"]["template"] = {
            "purpose": "Synthetisches Diktat", "data_flows": ["Browser -> lokale App"],
            "storage": "lokal", "recipients": ["Schreibdienst"], "retention": "offen",
            "approval_roles": ["Datenschutz", "Security"], "residual_risks": ["offen"]}

    assert spec_copy.errors(register, fill) == []  # preparing the template is allowed

    path = spec_copy.root / register
    before = path.read_bytes()
    try:
        data = json.loads(before)
        fill(data)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        filled = _by_id(_json(register, spec_copy.root)["entries"])["GRK-DEC-06"]
        assert filled["template"]["purpose"] and (filled["status"], filled["approved_at"]) == ("open", None)
        # The real-data run is requested with the filled template and without legal or security sign-off.
        errors = spec_copy.errors("config/dev.defaults.json", lambda d: d["privacy"].update(allow_real_data=True))
        assert errors == ["No implicit production/real-data approval"]
    finally:
        path.write_bytes(before)

    # Synthetic development stays allowed, including the consent; the pilot run is still refused.
    _assert_development_works(core_workflow["staging"])
    assert core_workflow["production"]["consent"] == 201
    _assert_pilot_refused(core_workflow["production"])
    gates = _assert_open("G-CLINICAL", "G-BYOD", "G-IDENTITY")
    assert gates["G-CLINICAL"]["blocks"] == "Echtdatenbetrieb"
    privacy = _json("config/dev.defaults.json")["privacy"]
    assert (privacy["allow_real_data"], privacy["production_approved"]) == (False, False)
    assert _json("config/dev.defaults.json")["synthetic_only"] is True
    assert _json("config/production.template.json")["release"]["privacy_security_signoff"] is None


# --- GRK-T-09 -----------------------------------------------------------------------------------

def _integrate_addendum(root):
    """Append-only integration by ID of the addendum tests into the acceptance catalog."""
    path = root / "tests" / "acceptance.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))
    known = {row["id"] for row in catalog["tests"]}
    added = [row for row in _json("supplements/grok-review/tests/review-additional-tests.json", root)["tests"]
             if row["id"] not in known]
    catalog["tests"].extend({**row, "status": "not_run", "evidence": []} for row in added)
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(added)


def test_grk_t_09_addendum_twice_is_additive_and_unique(spec_copy):
    """GRK-T-09: integrating twice removes no requirement and creates no duplicate GRK ID."""
    path = spec_copy.root / "tests" / "acceptance.json"
    before = path.read_bytes()
    requirements = (spec_copy.root / "planning" / "requirements.json").read_bytes()
    try:
        catalog = json.loads(before)
        originals = [row for row in catalog["tests"] if not row["id"].startswith("GRK-")]
        path.write_text(json.dumps({**catalog, "tests": originals}, ensure_ascii=False), encoding="utf-8")
        assert _integrate_addendum(spec_copy.root) == 9
        once = path.read_bytes()
        assert _integrate_addendum(spec_copy.root) == 0
        assert path.read_bytes() == once
        merged = json.loads(once)["tests"]
        assert len(merged) == len({row["id"] for row in merged}) == 252
        assert [row for row in merged if not row["id"].startswith("GRK-")] == originals
        assert spec_copy.errors() == []
        assert (spec_copy.root / "planning" / "requirements.json").read_bytes() == requirements
    finally:
        path.write_bytes(before)

    supplement = _by_id(_json("supplements/grok-review/tests/review-additional-tests.json")["tests"])
    checked_in = _by_id(_json("tests/acceptance.json")["tests"])
    assert {i for i in checked_in if i.startswith("GRK-")} == set(supplement) == {
        f"GRK-T-{n:02d}" for n in range(1, 10)}
    for test_id, row in supplement.items():
        for field in ("requirements", "preconditions", "action", "expected"):
            assert checked_in[test_id][field] == row[field], (test_id, field)

    def twice(data):
        data["tests"].extend([row for row in data["tests"] if row["id"].startswith("GRK-")])

    assert "Unique test IDs" in spec_copy.errors("tests/acceptance.json", twice)
    assert "Unique requirement IDs" in spec_copy.errors(
        "planning/requirements.json", lambda d: d["requirements"].append(d["requirements"][0]))
    assert "62 baseline requirement IDs retained" in spec_copy.errors(
        "planning/requirements.json", lambda d: d["requirements"].remove(_by_id(d["requirements"])["R-020"]))


def test_grk_t_09_requirements_diff_keeps_every_earlier_id():
    """GRK-T-09: requirements diff against the first committed catalog removes nothing."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout

    relative = "clinic-spec/planning/requirements.json"
    first = git("log", "--diff-filter=A", "--format=%H", "--", relative).split()[-1]
    old = {row["id"] for row in json.loads(git("show", f"{first}:{relative}"))["requirements"]}
    new = {row["id"] for row in _json("planning/requirements.json")["requirements"]}
    assert {f"R-{n:03d}" for n in range(1, 63)} <= old
    assert old - new == set()


def test_grk_t_09_upstream_migration_twice_and_no_invented_ines_api(tmp_path):
    """GRK-T-09: the upstream schema migrates twice on the same stack; no ines endpoint is claimed."""
    target = tmp_path / "upstream.db"
    connection = sqlite3.connect(target)
    connection.executescript(SCHEMA.read_text(encoding="utf-8"))
    connection.execute('INSERT INTO "user" (id, username, email, password) '
                       "VALUES (1, 'synthetic', 's@example.invalid', 'hash')")
    connection.commit()
    connection.close()
    upgraded = Flask("acc18_migration")
    upgraded.config.update(SQLALCHEMY_DATABASE_URI=f"sqlite:///{target}", SQLALCHEMY_TRACK_MODIFICATIONS=False)
    db.init_app(upgraded)

    def schema():
        view = inspect(db.engine)
        return {name: sorted(column["name"] for column in view.get_columns(name)) for name in view.get_table_names()}

    with upgraded.app_context():
        initialize_database(upgraded)
        first = schema()
        initialize_database(upgraded)
        assert schema() == first
    assert {"user", "recording", "processing_job", "clinic_dictation"} <= set(first)
    connection = sqlite3.connect(target)
    assert connection.execute('SELECT id, username, password FROM "user"').fetchall() == [(1, "synthetic", "hash")]
    connection.close()

    contract_paths = [path for name in ("clinic-api.openapi.json", "parity-api.openapi.json")
                      for path in _json("contracts/" + name)["paths"]]
    served = [rule.rule for rule in app.url_map.iter_rules()]
    assert contract_paths and f"{API}/dictations/<uuid:dictation_id>/releases" in served
    for path in contract_paths + served:
        segments = set(path.lower().split("/"))
        assert not segments & {"ines", "ineskis", "ines-kis", "webview"}, path
    assert isinstance(app, Flask) and not any((ROOT / name).exists() for name in ("fastapi", "django"))


if __name__ == "__main__":
    os.environ.setdefault("CLINIC_PROFILE", sys.argv[1])
    print("ACC18 " + json.dumps(_workflow_process(sys.argv[1])))
