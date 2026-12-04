"""WP-ACC-17: supply chain, local workflow, startup and training acceptance."""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import runpy
import subprocess
import sys
import wave
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from xml.etree import ElementTree

import pytest

from src.app import app, db
from src.clinic import config, identity, startup
from src.clinic.asr_profiles import profile_history, set_profile
from src.clinic.correction import set_manual_link
from src.clinic.entra import EntraConfig, EntraDisabled, begin_authorization
from src.clinic.ingest import IngestService
from src.clinic.models import ClinicAudioRevision, ClinicContextRevision, ClinicDictation, ClinicOriginal
from src.clinic.release import create_release
from src.clinic.revisions import add_asr_revision, add_human_revision
from src.clinic.voice_consent import grant_consent
from src.models import ProcessingJob, Recording, User
from src.services.job_queue import FairJobQueue, job_queue
from src.services.storage import get_storage_service
from src.services.transcription.registry import get_registry
from src.utils import audio_conversion
from tests.clinic.clinic_support import csrf_header, join_author_pool

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "clinic-spec"
FORK_URL = "https://github.com/joehomeskillet/ploudrli"
UPSTREAM = "48d3018fb7d80b77f897bedd86bcc89b5034d1f5"
LOCKS = ("requirements.lock", "requirements-dev.lock", "requirements-embeddings.lock")
GPU = ROOT / "deployment/gpu-asr-service"
SPEAKER = ROOT / "deployment/speaker-service"
API = "/api/clinic/v1"
TRAINING = "/api/admin/clinic/training"
PASSWORD = "Synthetic WP-ACC-17 login"


def _read(path):
    return path.read_text(encoding="utf-8")


def _load(path):
    return json.loads(_read(path))


def _git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


@pytest.fixture(scope="module")
def tracked():
    return [Path(name) for name in _git("ls-files", "-z").split("\0") if name]


def _gate(gate_id):
    return next(row for row in _load(SPEC / "planning/blockers.json")["gates"] if row["id"] == gate_id)


@pytest.fixture(scope="module")
def sealed_model_builds():
    """Check build recipes and their exact inputs without downloading model weights."""
    gpu, speaker = (_read(directory / "Dockerfile") for directory in (GPU, SPEAKER))
    model_entries = [line.split() for line in _read(GPU / "model.sha256").splitlines()]
    assert len({name for _, name in model_entries}) == len(model_entries) == 19
    assert all(re.fullmatch(r"[0-9a-f]{64}", digest) for digest, _ in model_entries)
    assert re.search(r"^ARG MODEL_REV=[a-f0-9]{40}$", gpu, re.MULTILINE)
    assert "/resolve/${MODEL_REV}/" in gpu
    assert "sha256sum -c /srv/gpu-asr/model.sha256" in gpu
    assert len(re.findall(r"[a-f0-9]{64}  [^'\s]+\.deb", gpu)) == 5
    assert "sha256sum -c SHA256SUMS" in gpu
    speaker_hashes = dict(re.findall(r"^ARG (SPEAKER_\w+_SHA256)=([a-f0-9]{64})$", speaker, re.MULTILINE))
    assert speaker_hashes.keys() == {
        "SPEAKER_SEG_ARCHIVE_SHA256", "SPEAKER_SEG_MODEL_SHA256", "SPEAKER_EMB_MODEL_SHA256",
    }
    assert "python fetch_models.py /models" in speaker
    assert "ASR_MODEL_DIR=/models/" in gpu and "SPEAKER_MODEL_DIR=/models" in speaker
    return gpu, speaker


def test_t_035_dependency_image_and_build_pins(sealed_model_builds):
    for lockfile in LOCKS:
        lock = _read(ROOT / lockfile).replace("\\\n", " ")
        entries = [line for line in lock.splitlines() if line.strip() and not line.lstrip().startswith("#")]
        assert entries
        for entry in entries:
            assert re.match(r"^[\w.-]+==[^;\s*]+(?:\s|$)", entry), lockfile
            assert re.search(r"--hash=sha256:[a-f0-9]{64}(?:\s|$)", entry), lockfile

    node_lock = _load(ROOT / "package-lock.json")
    assert node_lock["lockfileVersion"] == 3 and node_lock["packages"]
    for package in node_lock["packages"].values():
        if "resolved" in package:
            assert package["integrity"].startswith("sha512-")

    import_agent = ROOT / "apps/windows-import"
    assert ElementTree.parse(import_agent / "Directory.Build.props").findtext(".//Deterministic") == "true"
    for project in import_agent.rglob("*.csproj"):
        for package in ElementTree.parse(project).iter("PackageReference"):
            assert re.fullmatch(r"(?:\d+\.\d+\.\d+|\[\d+\.\d+\.\d+\])", package.attrib["Version"]), project

    app_image = _read(ROOT / "Dockerfile")
    assert "--require-hashes --no-deps" in app_image
    assert all(re.fullmatch(r"\S+@sha256:[a-f0-9]{64}", image) for image in re.findall(r"^FROM (\S+)", app_image, re.M))
    for dockerfile in (app_image, *sealed_model_builds):
        images = re.findall(r"^FROM (\S+)", dockerfile, re.M)
        assert images and all(":" in image.rsplit("/", 1)[-1] and ":latest" not in image for image in images)
    compose = _read(ROOT / "config/docker-compose.example.yml")
    assert ":latest" not in compose
    css = _read(ROOT / "scripts/build_css.sh")
    assert re.search(r"^TAILWIND_VERSION=v\d+\.\d+\.\d+$", css, re.M)
    assert "sha256sum -c" in css
    assert "Apache License" in _read(SPEAKER / "THIRD-PARTY-NOTICES")
    gate = _gate("G-SOURCE-RIGHTS")
    assert gate["production_gate"] is True and gate["status"] == "open"


def test_t_035_build_model_download_rejects_changed_bytes(tmp_path):
    # Exercise the real build helper using a local source and its original digest.
    download = runpy.run_path(str(SPEAKER / "fetch_models.py"))["download"]
    source, target = tmp_path / "published.onnx", tmp_path / "downloaded.onnx"
    original = b"synthetic model payload"
    source.write_bytes(original)
    digest = hashlib.sha256(original).hexdigest()
    download(source.as_uri(), digest, target)
    assert target.read_bytes() == original
    source.write_bytes(b"changed synthetic payload")
    with pytest.raises(SystemExit, match=r"SHA-256 mismatch"):
        download(source.as_uri(), digest, target)
    assert not target.exists()


def test_t_035_runtime_and_ci_do_not_fetch_unpinned_models_or_use_clinic_inputs(tracked):
    runtime = [path for path in tracked if path.suffix == ".py" and path.parts[0] in ("src", "deployment")
               and path != (SPEAKER / "fetch_models.py").relative_to(ROOT)]
    assert runtime
    unpinned = re.compile(r"\b(?:snapshot_download|hf_hub_download|from_pretrained|whisper\.load_model|torch\.hub\.load)\s*\(")
    assert not [path for path in runtime if unpinned.search(_read(ROOT / path))]

    workflows = [path for path in tracked if len(path.parts) > 2 and path.parts[:2] in (
        (".github", "workflows"), (".forgejo", "workflows"),
    )]
    assert workflows
    for path in workflows:
        text = _read(ROOT / path)
        secret_refs = re.findall(r"\bsecrets\s*(?:\.\s*(\w+)|\[\s*['\"]([^'\"]+))", text)
        assert {first or second for first, second in secret_refs} <= {"GITHUB_TOKEN"}, path
        assert not re.search(r"\b(?:02_Originalartefakte|patient[_-]data|production[_-]data)\b", text, re.I), path
    sensitive_names = re.compile(r"^(?:\.env|id_rsa|id_ed25519|credentials\.json|patient[_-]data)$", re.I)
    assert not [path for path in tracked if any(sensitive_names.fullmatch(part) for part in path.parts)]


@pytest.fixture
def local_user(monkeypatch):
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    with app.app_context():
        name = f"acc17-{uuid4().hex[:10]}"
        user = User(username=name, email=f"{name}@example.invalid",
                    password=identity.hash_password(PASSWORD), is_admin=True)
        db.session.add(user)
        db.session.flush()
        user_id = user.id
        db.session.add(identity.ClinicAccountPolicy(user_id=user_id, status="active", login_policy="local_only"))
        db.session.commit()
        join_author_pool(user_id)

    client = app.test_client()
    signed_in = client.post("/login", data={"login_id": name, "password": PASSWORD}, headers=csrf_header(client))
    assert signed_in.status_code == 302
    with client.session_transaction() as session:
        assert (session["_user_id"], session["clinic_provider"]) == (str(user_id), "local")
    return client, user_id


@pytest.fixture
def wav_bytes():
    data = io.BytesIO()
    with wave.open(data, "wb") as tone:
        tone.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        tone.writeframes((b"\xd0\x07" * 40 + b"\x30\xf8" * 40) * 600)
    return data.getvalue()


def _upload(client, payload):
    response = client.post("/upload", headers=csrf_header(client), data={
        "file": (io.BytesIO(payload), "synthetic-acc17.wav"),
        "recording_type": "bericht",
    })
    assert response.status_code == 202, response.get_json()
    return response.get_json()


def _process(job_id):
    with app.app_context():
        job_queue._process_job(db.session.get(ProcessingJob, job_id))
        db.session.expire_all()
        job = db.session.get(ProcessingJob, job_id)
        return job.status, job.error_message


@pytest.mark.parametrize("compress_uploads", [
    pytest.param(False, id="pcm-upload"),
<<<<<<< HEAD
    pytest.param(True, id="default-compression", marks=pytest.mark.xfail(
        strict=True, raises=AssertionError,
        reason="recording_ingestion.py transcodes the WAV to MP3 by default; clinic_stub accepts only PCM WAV",
    )),
=======
    pytest.param(True, id="default-compression"),
>>>>>>> fix/acc17-supply-chain
])
def test_t_056_dev_mock_upload_runs_through_the_real_queue(
    local_user, wav_bytes, monkeypatch, compress_uploads,
):
    monkeypatch.setenv("CLINIC_PROFILE", "dev-mock")
    monkeypatch.setenv("TRANSCRIPTION_CONNECTOR", "clinic_stub")
    registry = get_registry()
    monkeypatch.setattr(registry, "_active_connector", None)
    monkeypatch.setattr(registry, "_connector_name", "")
    monkeypatch.setattr(audio_conversion, "AUDIO_COMPRESS_UPLOADS", compress_uploads)
    client, user_id = local_user
    receipt = _upload(client, wav_bytes)
    with app.app_context():
        job = ProcessingJob.query.filter_by(user_id=user_id, recording_id=receipt["id"], job_type="transcribe").one()
        assert job.status == "queued"
        job_id = job.id
    result = _process(job_id)
    assert result == ("completed", None), str(result)
    reply = client.get(f"{API}/dictations/{receipt['dictation_id']}/correction")
    assert reply.status_code == 200
    assert reply.json["text"].startswith("Synthetischer Diktattext eins.")


def _boot_production(tmp_path, connector):
    # Import the same WSGI application as the image, against an empty synthetic DB.
    return subprocess.run(
        [sys.executable, "-c", "from src.app import app\nprint('LOGIN_STATUS', app.test_client().get('/login').status_code)"],
        cwd=ROOT, text=True, capture_output=True, timeout=25,
        env={"PATH": os.environ["PATH"], "CLINIC_PROFILE": "production", "TRANSCRIPTION_CONNECTOR": connector,
             "TRANSCRIPTION_BASE_URL": "http://127.0.0.1:9/v1",
             "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'boot.sqlite'}",
             "PLOUDRLI_TEST_SQLITE": "1",
             "UPLOAD_FOLDER": str(tmp_path / "uploads"), "CLINIC_ORIGINALS_ROOT": str(tmp_path / "originals"),
             "SPEAKR_SKIP_BACKGROUND_TASKS": "true", "DISABLE_VOICE_EMBEDDING_CHECK": "true"},
    )


def test_t_056_production_rejects_mock_at_startup(tmp_path):
    child = _boot_production(tmp_path, "clinic_stub")
    assert child.returncode != 0, f"Production loaded the app with clinic_stub: {child.stdout.strip()}"
    message = "clinic_stub is a synthetic test connector and refuses to run with CLINIC_PROFILE=production."
    assert message in child.stderr + child.stdout


def test_t_057_licenses_hashes_dependency_scan_and_unresolved_pin(sealed_model_builds):
    assert "GNU AFFERO GENERAL PUBLIC LICENSE" in _read(ROOT / "LICENSE")
    assert "sherpa-onnx" in _read(SPEAKER / "THIRD-PARTY-NOTICES")
    upstream = _load(ROOT / "clinic-evidence/upstream-lock.resolved.json")
    components = {component["id"]: component for component in upstream["components"]}
    assert components["speakr"]["commit"] == _git("merge-base", "HEAD", UPSTREAM) == UPSTREAM
    assert all(re.fullmatch(r"[a-f0-9]{40}", entry["commit"]) for entry in components.values())
    assert upstream["status"] == "upstream_pinned_image_and_asr_hashes_unresolved_production_blocked"
    production = _load(SPEC / "config/production.template.json")
    assert production["enabled"] is False and production["approved_gates"] == []
    ci = _read(ROOT / ".github/workflows/test.yml")
    assert "run: scripts/audit-dependencies.sh" in ci
    audit = _read(ROOT / "scripts/audit-dependencies.sh")
    assert all(lockfile in audit for lockfile in LOCKS)
    assert "pip-audit --disable-pip --require-hashes" in audit


<<<<<<< HEAD
@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="templates/account.html links the repository root without the running fork commit")
=======
>>>>>>> fix/acc17-supply-chain
def test_t_057_source_offer_identifies_this_fork_commit(local_user):
    client, _ = local_user
    page = client.get("/account")
    assert page.status_code == 200
    content = page.get_data(as_text=True)
    assert 'id="about-attribution"' in content and "https://github.com/murtaza-nasir/speakr" in content
    assert f"?v={_read(ROOT / 'VERSION').strip()}" in content
    source = re.search(r'id="about-source-link"\s+href="([^"]+)"', content)
    assert source and source[1].startswith(FORK_URL)
    commit = _git("rev-parse", "HEAD")
    assert source[1] in (f"{FORK_URL}/tree/{commit}", f"{FORK_URL}/commit/{commit}"), source[1]


<<<<<<< HEAD
@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="src/app.py and initialize_config start production even with unresolved artifact pins")
=======
>>>>>>> fix/acc17-supply-chain
def test_t_057_production_rejects_unresolved_artifact_pins_at_startup(tmp_path):
    child = _boot_production(tmp_path, "openai_whisper")
    status = next((line for line in child.stdout.splitlines() if line.startswith("LOGIN_STATUS ")), None)
    assert child.returncode != 0, f"Unresolved artifact pins: process exited {child.returncode}, {status}"
    assert re.search(r"(?:unresolved|unpinned).{0,100}(?:image|artifact|model|pin)", child.stderr + child.stdout, re.I)


def test_t_059_upload_reuses_recording_queue_and_storage(local_user, wav_bytes):
    source_map = _load(SPEC / "evidence/upstream-map.json")
    mapped_paths = {entry["path"] for entry in source_map["upstream_paths"]["entries"]}
    for path in ("src/app.py", "src/models/recording.py", "src/models/processing_job.py",
                 "src/services/job_queue.py", "src/services/storage"):
        assert path in mapped_paths and _git("cat-file", "-t", f"{UPSTREAM}:{path}") in ("tree", "blob")

    client, user_id = local_user
    receipt = _upload(client, wav_bytes)
    with app.app_context():
        recording = db.session.get(Recording, receipt["id"])
        dictation = db.session.get(ClinicDictation, receipt["dictation_id"])
        assert dictation.author_user_id == recording.user_id == user_id
        assert isinstance(job_queue, FairJobQueue)
        assert job_queue._app is app
        job = ProcessingJob.query.filter_by(recording_id=recording.id, job_type="transcribe").one()
        assert (job.user_id, job.status) == (user_id, "queued")
        original = ClinicOriginal.query.filter_by(dictation_id=dictation.id).one()
        with get_storage_service().materialize(recording.audio_path) as stored:
            audio = Path(stored.local_path).read_bytes()
        assert audio and original.content_hash == hashlib.sha256(audio).hexdigest()
        assert IngestService(startup.originals_root(app)).file_path(original.storage_key).read_bytes() == audio
    assert any(row["dictation_id"] == receipt["dictation_id"] for row in client.get(API + "/recordings").json["items"])


def test_t_098_catalog_and_disabled_entra_with_local_workflow(local_user, wav_bytes):
    defaults = config.dev_defaults()["identity"]
    assert defaults["mode"] == "local" and defaults["local_enabled"] is True
    assert all(defaults[name] is False for name in ("entra_enabled", "keycloak_required", "smtp_required"))
    hybrid = _load(SPEC / "config/auth.hybrid.example.json")
    assert hybrid["entra_enabled"] is True and hybrid["activation"]["real_provider_approved"] is False
    with pytest.raises(EntraDisabled) as refused:
        begin_authorization(EntraConfig.from_dict(hybrid))
    assert refused.value.code == "entra_disabled"
    gate = _gate("G-ENTRA")
    assert (gate["status"], gate["evidence"]) == ("open", None)

    tests = {row["id"]: row for row in _load(SPEC / "tests/acceptance.json")["tests"]}
    grok = _load(SPEC / "supplements/grok-review/tests/review-additional-tests.json")["tests"]
    assert {row["id"] for row in grok} == {f"GRK-T-{index:02d}" for index in range(1, 10)}
    for row in grok:
        for field in ("requirements", "title", "action", "expected"):
            assert tests[row["id"]][field] == row[field], row["id"]
    invariants = _read(SPEC / "contracts/v2-invariants-retained.md")
    assert set(re.findall(r"\| (INV-\d+) \|", invariants)) == {f"INV-{index:02d}" for index in range(1, 17)}
    assert {test for test in tests if test.startswith("BT-")} == {
        row["id"] for row in _load(SPEC / "tests/dns-behavior-tests.original.json")["test_cases"]
    }
    requirements = _load(SPEC / "planning/requirements.json")["requirements"]
    assert {row["id"] for row in requirements if row["id"].startswith("PAR-")} == {
        row["id"] for row in _load(SPEC / "planning/parity-matrix.json")["features"]
    }

    client, _ = local_user
    assert client.get("/auth/sso/login").status_code == 404
    receipt = _upload(client, wav_bytes)
    detail = client.get(f"{API}/dictations/{receipt['dictation_id']}/detail")
    assert detail.status_code == 200
    assert detail.json["dictation_id"] == receipt["dictation_id"]
    audio = client.get(f"{API}/dictations/{receipt['dictation_id']}/audio/derived")
    assert audio.status_code == 200 and audio.mimetype.startswith("audio/")
    assert audio.data.startswith(b"RIFF")


def test_x4_021_no_vendor_artifacts_in_repository(tracked):
    forbidden = {".exe", ".dll", ".msi", ".sys", ".gpr", ".rep", ".gzf", ".mdb", ".sdf", ".sqlite", ".db"}
    legacy_names = {"02_originalartefakte", "ghidra", "decompiled", "pseudocode"}
    assert tracked
    assert not [path for path in tracked if path.suffix.lower() in forbidden
                or legacy_names.intersection(part.lower() for part in path.parts)]
    assert not (ROOT / "02_Originalartefakte").exists()
    for dockerfile in (ROOT / "Dockerfile", GPU / "Dockerfile", SPEAKER / "Dockerfile"):
        for instruction in re.findall(r"^(?:ADD|COPY) .+$", _read(dockerfile), re.M):
            assert not any(name in instruction.lower() for name in legacy_names)


<<<<<<< HEAD
@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="Dockerfile COPY . . includes a local 02_Originalartefakte directory if present")
=======
>>>>>>> fix/acc17-supply-chain
def test_x4_021_build_excludes_original_archive_from_copy_context():
    if re.search(r"^COPY\s+\.\s", _read(ROOT / "Dockerfile"), re.M):
        excludes = set(_read(ROOT / ".dockerignore").splitlines())
        assert excludes.intersection({"02_Originalartefakte", "02_Originalartefakte/", "02_Originalartefakte/**"})


@pytest.fixture(scope="module")
def validate_spec():
    return runpy.run_path(str(SPEC / "scripts/Verify-SuedhangPackage.py"))["validate"]


def test_x4_022_unmodified_mandatory_catalog_has_all_101_oracles(validate_spec):
    result = validate_spec(SPEC)
    assert result["status"] == "passed", result["errors"]
    assert result["counts"]["original_parity_functions"] == result["counts"]["original_behavior_tests"] == 101
    assert result["counts"]["open_web_clause_conflicts"] == 13


@pytest.mark.parametrize("change", ["remove", "downgrade", "pass_without_evidence"])
def test_x4_022_validator_rejects_mandatory_catalog_changes(change, validate_spec, tmp_path):
    from shutil import copytree

    candidate = tmp_path / "clinic-spec"
    copytree(SPEC, candidate)
    matrix_path = candidate / "planning/parity-matrix.json"
    matrix = _load(matrix_path)
    feature = matrix["features"][0]
    if change == "remove":
        matrix["features"].remove(feature)
        expected = "Exact 101-feature parity coverage"
    elif change == "downgrade":
        feature.update(mandatory=False, priority="OPTIONAL")
        expected = f"MUST priority {feature['id']}"
    else:
        acceptance_path = candidate / "tests/acceptance.json"
        acceptance = _load(acceptance_path)
        test = next(row for row in acceptance["tests"] if row["id"] in feature["tests"])
        test.update(status="passed", evidence=[])
        acceptance_path.write_text(json.dumps(acceptance), encoding="utf-8")
        expected = f"Evidence for passed test {test['id']}"
    matrix_path.write_text(json.dumps(matrix), encoding="utf-8")
    # Require the semantic refusal. The altered file would also fail the outer checksum.
    result = validate_spec(candidate, verify_integrity=False)
    assert result["status"] == "failed" and expected in result["errors"], result["errors"]


def test_wb_018_acoustic_training_is_refused_and_profile_survives_reload(local_user, monkeypatch):
    client, user_id = local_user
    monkeypatch.delitem(app.extensions, "clinic_capability_registry", raising=False)
    with app.app_context():
        set_profile(user_id, actor_id=user_id, language="de", model="stub")
        recording = Recording(user_id=user_id, title="Synthetic training sample", audio_duration_seconds=3)
        db.session.add(recording)
        db.session.flush()
        dictation = ClinicDictation(recording_id=recording.id, author_user_id=user_id)
        db.session.add(dictation)
        db.session.flush()
        original = ClinicOriginal(dictation_id=dictation.id, content_hash="a" * 64, size_bytes=32,
                                  storage_key="originals/acc17", receipt="stored", origin_ref="synthetic")
        audio = ClinicAudioRevision(dictation_id=dictation.id, content_hash="b" * 64)
        context = ClinicContextRevision(dictation_id=dictation.id, source_system="synthetic",
                                        tenant_scope="test", case_ref="case", patient_ref="opaque")
        db.session.add_all([original, audio, context])
        db.session.flush()
        asr = add_asr_revision(dictation, original, "Synthetic draft", "stub:1")
        reviewed = add_human_revision(dictation, asr, "Synthetic correction", user_id)
        set_manual_link(dictation, reviewed, 0, len(reviewed.body), 0, 1500, user_id)
        create_release(dictation, audio, reviewed, context, reviewed.normalised_text_hash,
                       user_id, {"allowed": True}, datetime.now(timezone.utc),
                       document_type="report", release_type="clinical")
        grant_consent(actor_user_id=user_id, user_id=user_id, statement_text="Synthetic training consent.")
        db.session.commit()
        before_history = [row.version for row in profile_history(user_id)]

    profile_path = API + "/asr-profiles"
    profile = client.get(profile_path)
    assert profile.status_code == 200 and profile.json["version"] == 1
    manifest = client.get(TRAINING + "/manifest?kind=acoustic")
    assert manifest.status_code == 200 and len(manifest.json["items"]) == 1
    assert manifest.json["learning_claimed"] is False
    started = client.post(TRAINING + "/runs", headers=csrf_header(client), json={
        "kind": "acoustic", "scope": "author", "expected_profile_version": profile.json["version"],
    })
    assert started.status_code == 201 and started.json["state"] == "scheduled", started.get_json()
    job_id = started.json["job_id"]
    assert _process(job_id) == ("failed", "CAPABILITY_UNAVAILABLE")
    status = client.get(f"{TRAINING}/runs/{job_id}")
    assert status.status_code == 200 and status.json["state"] == "failed"
    jobs = client.get(API + "/jobs/health")
    assert jobs.status_code == 200
    failure = next(row for row in jobs.json["recent_failures"] if row["id"] == job_id)
    assert failure["error_class"] == "CAPABILITY_UNAVAILABLE"

    reloaded = client.get(profile_path)
    assert reloaded.status_code == 200 and reloaded.json == profile.json
    with app.app_context():
        assert [row.version for row in profile_history(user_id)] == before_history
    gate = _gate("G-ASR-PARITY")
    assert (gate["status"], gate["production_gate"], gate["evidence"]) == ("open", True, None)
