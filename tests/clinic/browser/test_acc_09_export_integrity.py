"""Export integrity acceptance in one file (T-021, X4-015, X4-016, WB-013, WB-014, WB-016, BT-EXP-006 Web).

Synthetic dictations, a throwaway Flask process, Chromium and the real SQLite
file. KIS, Office, Philips, pedals and phones are not mocked.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
import zipfile
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree

import pytest
from playwright.sync_api import expect

import v8_browser_support as support
from src.clinic.rich_text_doc import Node, to_html
from src.clinic.richtext import SCHEMA_VERSION, CanonicalDocument, Segment
from src.clinic.richtext_formats import (
    FormatError, export_document, import_html, reload_bundle, reload_docx, reload_odt,
)
from src.clinic.sdict_bundle import FORMAT_VERSION, BundleError, build_bundle, read_bundle

ROOT = Path(__file__).resolve().parents[3]
DRAFT_ID = "acc09000-0000-4000-8000-000000000001"
RELEASED_ID = "acc09000-0000-4000-8000-000000000002"
DRAFT_TEXT = "Ungeprüfter Entwurf mit Grösse und Öl."
RELEASED_TEXT = "Freigegebener Befund mit Grösse und Öl."
DOWNLOAD_HINT = "Ob die Datei auf diesem Gerät gespeichert wurde, bestätigt der Browser nicht."
_WAV = b"RIFF\x24\x00\x00\x00WAVEfmt " + b"\x00" * 24
_SEED_ANCHOR = '''    rec = Recording(user_id=author.id, title="Synthetisch", status="COMPLETED", original_filename="s.wav")
    db.session.add(rec)
    db.session.flush()
    dic = ClinicDictation(recording_id=rec.id, author_user_id=author.id, pool_id=pool.id, version_counter=0)
    db.session.add(dic)
    db.session.flush()
    original = ClinicOriginal(dictation_id=dic.id, content_hash="o" * 64, size_bytes=1000,
                              storage_key="orig/" + uuid.uuid4().hex, receipt="stored", origin_ref="device:synthetic")
    db.session.add(original)
    db.session.flush()
    add_asr_revision(dic, original, "Anamnese Husten seit drei Tagen.", "model:synthetic")
    init_audio_revision(dic, original, 4000)
    db.session.add(workflow.ClinicWorkflowDictation(
        id=dic.id, author_user_id=author.id, pool_id=pool.id, assignee_user_id=typist.id,
        status=workflow.TO_WRITE, audio_seconds=4))
    db.session.commit()
'''
_SEED_REPLACEMENT = '''    from datetime import datetime, timezone
    from src.clinic.models import ClinicContextRevision
    from src.clinic.presets import save_template
    from src.clinic.release import create_release
    from src.clinic.revisions import add_human_revision, current_revision

    pools.allow(author.id, "own", actor_id=admin.id, actions=("export",))

    def plant(dictation_id, title, filename, human_text, digest):
        rec = Recording(user_id=author.id, title=title, status="COMPLETED", original_filename=filename)
        db.session.add(rec)
        db.session.flush()
        row = ClinicDictation(id=dictation_id, recording_id=rec.id, author_user_id=author.id,
                              pool_id=pool.id, version_counter=0)
        db.session.add(row)
        db.session.flush()
        original = ClinicOriginal(dictation_id=row.id, content_hash=digest, size_bytes=1000,
                                  storage_key="orig/" + dictation_id, receipt="stored",
                                  origin_ref="device:synthetic")
        db.session.add(original)
        db.session.flush()
        add_asr_revision(row, original, "ASR " + title, "model:synthetic")
        audio = init_audio_revision(row, original, 4000)
        text = add_human_revision(row, current_revision(row), human_text, author.id, original_version=original)
        context = ClinicContextRevision(dictation_id=row.id, source_system="synthetic", tenant_scope="acc09",
                                        case_ref="SYN-ACC09", patient_ref="opaque")
        db.session.add(context)
        db.session.add(workflow.ClinicWorkflowDictation(
            id=row.id, author_user_id=author.id, pool_id=pool.id, assignee_user_id=typist.id,
            status=workflow.TO_WRITE, audio_seconds=4))
        db.session.flush()
        return row, audio, text, context

    plant("acc09000-0000-4000-8000-000000000001", "Entwurf ACC09", "entwurf.wav",
          "Ungeprüfter Entwurf mit Grösse und Öl.", "a" * 64)
    released, audio, text, context = plant(
        "acc09000-0000-4000-8000-000000000002", "Freigabe ACC09", "freigabe.wav",
        "Freigegebener Befund mit Grösse und Öl.", "b" * 64)
    rel = create_release(
        released, audio, text, context, text.normalised_text_hash, author.id, {"allowed": True},
        datetime.now(timezone.utc), document_type="report", release_type="clinical")
    save_template("Synthetische Vorlage", b"PKsynthetic", insertion_mark="DIKTAT_TEXT")
    db.session.commit()
    print("ACC09-IDS", "acc09000-0000-4000-8000-000000000001", released.id, text.id, rel.id, flush=True)
'''


class SetupGap(RuntimeError):
    """A fixture or navigation failure. Not the product gap under test."""


def _child_source(config: Path, alias: Path) -> str:
    if _SEED_ANCHOR not in support.SERVER:
        raise SetupGap("V8 seed anchor missing")
    boot = (
        "import os\n"
        f"os.environ['CLINIC_CONFIG_DIR'] = {str(config)!r}\n"
        "os.environ['CLINIC_KIS_DELIVERY_ENABLED'] = 'false'\n"
        "os.environ['SPEAKR_SKIP_BACKGROUND_TASKS'] = 'true'\n"
        "os.environ['TRANSCRIPTION_BASE_URL'] = 'http://127.0.0.1:9/v1'\n"
        f"print('ACC09-ALIAS', {str(alias)!r}, flush=True)\n"
    )
    return boot + support.SERVER.replace(_SEED_ANCHOR, _SEED_REPLACEMENT, 1)


def _parse_ids(log: str) -> dict:
    ids = alias = None
    for line in log.splitlines():
        if line.startswith("ACC09-IDS "):
            _, draft, released, transcript, release = line.split()
            ids = {"draft": draft, "released": released, "transcript": transcript, "release": release}
        elif line.startswith("ACC09-ALIAS "):
            alias = line.split(" ", 1)[1]
    if ids is None or alias is None:
        raise SetupGap(log[-2000:])
    return {**ids, "alias": alias}


@pytest.fixture(scope="module")
def acc09(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("acc09")
    config = tmp / "config"
    alias = tmp / "alias"
    config.mkdir()
    alias.mkdir()
    source_config = ROOT / "clinic-spec" / "config"
    for item in source_config.iterdir():
        if item.is_file():
            (config / item.name).write_bytes(item.read_bytes())
    (config / "output-destinations.json").write_text(json.dumps({"aliases": [{
        "name": "workflow", "root": str(alias), "kind": "workflow",
        "label": "Workflow-Ablage", "version": 1,
    }]}), encoding="utf-8")
    with support.serve_app(tmp, _child_source(config, alias)) as base:
        parsed = _parse_ids((tmp / "server.log").read_text(encoding="utf-8"))
        if parsed["draft"] != DRAFT_ID or parsed["released"] != RELEASED_ID:
            raise SetupGap(str(parsed))
        yield {"base": base, "db": tmp / "v860.db", **parsed}


@pytest.fixture
def author_page(browser, acc09):
    base = acc09["base"]
    context = browser.new_context(
        storage_state=support.login(browser, base, support.ROLES["author"]),
        viewport={"width": 1440, "height": 900}, locale="de-CH",
    )
    context.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
    page = context.new_page()
    try:
        page.goto(base + "/")
        support._wait_loading_overlay_gone(page)
        yield page
    finally:
        context.close()


def _open_output(page, base, dictation_id):
    page.goto(base + "/#/aufnahmen", wait_until="domcontentloaded")
    support._wait_loading_overlay_gone(page)
    page.get_by_test_id("clinic-recordings-view").wait_for(state="visible", timeout=support.SHOW_TIMEOUT_MS)
    page.locator(f'[data-testid=open-link][data-id="{dictation_id}"]').click()
    page.get_by_test_id("clinic-dictation-link-output").click(timeout=support.SHOW_TIMEOUT_MS)
    output = page.get_by_test_id("output-view")
    close = page.get_by_test_id("session-review-close")
    page.locator("[data-testid=output-view], [data-testid=session-review-close]").first.wait_for(
        state="visible", timeout=support.SHOW_TIMEOUT_MS)
    if close.is_visible():
        close.click()
    output.wait_for(state="visible", timeout=support.SHOW_TIMEOUT_MS)
    expect(output.get_by_test_id("not-released").or_(output.get_by_test_id("revision"))).to_be_visible(
        timeout=support.SHOW_TIMEOUT_MS)
    return output


def _key() -> str:
    return str(uuid.uuid4())


def _csrf(page, base) -> str:
    response = page.request.get(base + "/api/csrf-token")
    if not response.ok:
        raise SetupGap(f"csrf {response.status}")
    return response.json()["csrf_token"]


def _headers(page, base, key: str) -> dict:
    return {"X-CSRF-Token": _csrf(page, base), "Idempotency-Key": key, "Content-Type": "application/json"}


def _targets(page, base, dictation_id) -> dict:
    response = page.request.get(
        f"{base}/api/clinic/v1/dictations/{dictation_id}/output-targets?file_formats=all")
    if not response.ok:
        raise SetupGap(response.text()[:500])
    return response.json()


def _export(page, base, dictation_id, revision_id, fmt, key=None):
    key = key or _key()
    return page.request.post(
        f"{base}/api/clinic/v1/dictations/{dictation_id}/exports",
        headers=_headers(page, base, key),
        data=json.dumps({"revision_id": revision_id, "format": fmt}),
    )


def _prepare(page, base, dictation_id, revision_id, key):
    return page.request.get(
        f"{base}/api/clinic/v1/dictations/{dictation_id}/clipboard/{revision_id}?format=plain",
        headers={"Idempotency-Key": key},
    )


def _outcome(page, base, dictation_id, revision_id, key, outcome):
    return page.request.post(
        f"{base}/api/clinic/v1/dictations/{dictation_id}/clipboard/{revision_id}/outcome",
        headers=_headers(page, base, key),
        data=json.dumps({"outcome": outcome}),
    )


def _scalar(db_path, sql, args=()):
    connection = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=5)
    try:
        connection.execute("PRAGMA query_only=ON")
        row = connection.execute(sql, args).fetchone()
    finally:
        connection.close()
    return row[0]


def _docx_text(data: bytes) -> str:
    with zipfile.ZipFile(BytesIO(data)) as archive:
        root = ElementTree.fromstring(archive.read("word/document.xml"))
    return "".join(root.itertext())


def _odt_parts(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(BytesIO(data)) as archive:
        names = archive.namelist()
        assert names[:1] == ["mimetype"], names[:3]
        assert archive.read("mimetype") == b"application/vnd.oasis.opendocument.text"
        return {name: archive.read(name) for name in names}


def _odt_text(data: bytes) -> str:
    root = ElementTree.fromstring(_odt_parts(data)["content.xml"])
    return "".join(root.itertext())


def _spec(name: str) -> dict:
    path = ROOT / "clinic-spec" / name
    return json.loads(path.read_text(encoding="utf-8"))


def _document() -> CanonicalDocument:
    return CanonicalDocument((
        Node("p1", "paragraph", (
            Segment(id="s1", text="Grösse "),
            Segment(id="s2", text="fett", bold=True),
            Segment(id="s3", text=" und "),
            Segment(id="s4", text="kursiv", italic=True),
        )),
        Node("l1", "list_item", (Segment(id="s5", text="Ärztin", audio_anchor_id="a1"),)),
        Node("l2", "list_item", (Segment(id="s6", text="Öl", bold=True, italic=True),)),
    ))


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _manifest(files: dict) -> dict:
    audio = files["audio/a.wav"]
    return {
        "format_version": FORMAT_VERSION,
        "audio_sources": [{"id": "a1", "path": "audio/a.wav", "sha256": _sha(audio), "bytes": len(audio)}],
        "edit_list": [],
        "text_revisions": [{"id": "r1", "path": "text/rev1.txt", "text": "Grösse, Ärztin Öl"}],
        "anchors": [],
        "checksums": {path: _sha(data) for path, data in files.items()},
    }


def _hostile(manifest: dict, files: dict) -> bytes:
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("manifest.json", json.dumps(manifest).encode())
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def test_wb_016_richtext_roundtrip_shows_losses_and_refuses_macros_and_active_sdict():
    """WB-016 / PAR-REC-008: webbundle, RTF, ODT and DOCX round-trip; losses stay visible; macros and active .sdict parts are refused."""
    body = _document()
    exported = export_document(body, expected_version=SCHEMA_VERSION, allowed=True)
    assert "Grösse" in exported.plain and "Ärztin" in exported.plain and "Öl" in exported.plain
    reloaded = reload_bundle(exported.bundle, expected_version=SCHEMA_VERSION, allowed=True)
    assert reloaded.nodes[1].runs[0].audio_anchor_id == "a1"
    assert "\n".join(reload_odt(exported.odt, expected_version=SCHEMA_VERSION, allowed=True)) == exported.plain
    assert reload_docx(exported.docx, expected_version=SCHEMA_VERSION, allowed=True) == exported.plain
    assert {"list_plain", "odt_marks", "plain_unformatted", "html_anchors"} <= {loss.code for loss in exported.losses}
    assert b"vbaProject" not in exported.docx and b"vbaProject" not in exported.bundle
    table = import_html(
        "<p>Grösse</p><table><tr><td>Zelle</td></tr></table><img src='grafik.png'>",
        expected_version=SCHEMA_VERSION, allowed=True,
    )
    assert {loss.code for loss in table.losses} == {"table", "graphic"}
    rendered = to_html(table.document)
    assert "<table" not in rendered and "<img" not in rendered
    with pytest.raises(FormatError) as macro_html:
        import_html("<p>Grösse</p><script>alert(1)</script>", expected_version=SCHEMA_VERSION, allowed=True)
    assert macro_html.value.code == "macro_refused"
    hostile = BytesIO()
    with zipfile.ZipFile(hostile, "w") as archive:
        archive.writestr("word/vbaProject.bin", b"vbaProject")
        archive.writestr("word/document.xml", b"<xml/>")
    with pytest.raises(FormatError) as macro_docx:
        reload_docx(hostile.getvalue(), expected_version=SCHEMA_VERSION, allowed=True)
    assert macro_docx.value.code == "macro_refused"
    files = {"audio/a.wav": _WAV, "text/rev1.txt": "Grösse, Ärztin Öl".encode()}
    for name in ("a.exe", "a.VBS"):
        extra = {**files, f"extra/{name}": b"payload"}
        manifest = _manifest(extra)
        with pytest.raises(BundleError) as refused:
            build_bundle(manifest, extra)
        assert refused.value.code == "active_content"
        with pytest.raises(BundleError) as incoming:
            read_bundle(_hostile(manifest, extra))
        assert incoming.value.code == "active_content"


def test_t_021_docx_and_clipboard_show_template_draft_context_and_version(author_page, acc09):
    """T-021 / R-021: template, draft or release mark, destination and version id are visible; a download is not a KIS receipt."""
    page, base, db_path = author_page, acc09["base"], acc09["db"]
    page.evaluate("window.showSaveFilePicker = undefined")
    draft = _open_output(page, base, DRAFT_ID)
    expect(draft.get_by_role("group", name="Zwischenablage")).to_be_visible()
    expect(draft.get_by_text("Arbeitskopie", exact=True)).to_be_visible()
    expect(draft.get_by_text("Ohne Freigabe")).to_be_visible()
    expect(draft.get_by_text("Kopieren gibt den Text nicht frei.", exact=True)).to_be_visible()
    expect(draft.get_by_text("Vorlage", exact=True).first).to_be_visible()
    expect(draft.get_by_test_id("template-select-docx")).to_be_disabled()
    expect(draft.get_by_test_id("not-released")).to_be_visible()
    expect(draft.get_by_text("Wohin soll die Datei?", exact=True)).to_have_count(0)
    expect(draft.locator("[data-target=docx]").get_by_role("button", name="Ausgabe starten")).to_be_disabled()

    output = _open_output(page, base, RELEASED_ID)
    expect(output.get_by_role("group", name="Zwischenablage")).to_be_visible()
    expect(output.get_by_text("Freigegebene Version", exact=True)).to_be_visible()
    expect(output.get_by_test_id("revision")).to_contain_text(acc09["transcript"])
    expect(output.get_by_test_id("template-select-docx").locator(
        "option", has_text="Synthetische Vorlage (v1)")).to_have_count(1, timeout=support.SHOW_TIMEOUT_MS)
    destination = output.get_by_label("Wohin soll die Datei?")
    expect(destination).to_be_visible()
    expect(destination.locator("option", has_text="Workflow-Ablage")).to_have_count(1)
    # OSD-Q-05 (clinic-spec/planning/owner-scope-deviations.json, 2026-11-27): no KIS delivery,
    # so the output view offers no KIS checkbox and no KIS notice.
    expect(output.get_by_role("checkbox", name="KIS", exact=True)).to_have_count(0)
    expect(output.get_by_text("Ausgabe ans KIS nicht verfügbar.", exact=True)).to_have_count(0)
    row = output.locator("[data-target=docx]")
    with page.expect_response(lambda r: r.url.endswith("/exports") and r.request.method == "POST") as exported:
        row.get_by_role("button", name="Ausgabe starten").click()
    assert exported.value.status == 201, exported.value.text()[:500]
    expect(output.get_by_text(DOWNLOAD_HINT, exact=True)).to_be_visible()
    with page.expect_download() as downloaded:
        row.get_by_role("link", name="Herunterladen").click()
    expect(row.get_by_role("status")).to_have_text("Download gestartet — der Browser bestätigt das Speichern nicht")
    payload = Path(downloaded.value.path()).read_bytes()
    assert payload.startswith(b"PK")
    text = _docx_text(payload)
    assert RELEASED_TEXT in text and "ENTWURF" not in text
    assert _scalar(db_path, "SELECT COUNT(*) FROM clinic_delivery") == 0


def test_x4_016_working_copy_of_unchecked_draft_refuses_final_kis_and_release(author_page, acc09):
    """X4-016: an unchecked draft is copied as a working copy and final KIS or release output is refused."""
    page, base, db_path = author_page, acc09["base"], acc09["db"]
    output = _open_output(page, base, DRAFT_ID)
    expect(output.get_by_text("Arbeitskopie", exact=True)).to_be_visible()
    expect(output.get_by_text("Ohne Freigabe")).to_be_visible()
    expect(output.get_by_text("Kopieren gibt den Text nicht frei.", exact=True)).to_be_visible()
    expect(output.locator("[data-target=docx]").get_by_role("button", name="Ausgabe starten")).to_be_disabled()
    with page.expect_response(lambda r: "/clipboard/" in r.url and r.request.method == "GET") as prepared:
        with page.expect_response(lambda r: r.url.endswith("/outcome") and "/clipboard/" in r.url) as reported:
            output.get_by_role("button", name="Als Text kopieren", exact=True).click()
    assert prepared.value.ok, prepared.value.text()[:500]
    assert reported.value.ok, reported.value.text()[:500]
    assert prepared.value.headers.get("x-clipboard-label") == "Arbeitskopie"
    expect(output.get_by_role("group", name="Zwischenablage").get_by_role("status")).to_have_text(
        "In die Zwischenablage kopiert.")
    assert page.evaluate("navigator.clipboard.readText()") == DRAFT_TEXT
    revision_id = prepared.value.json()["revision_id"]
    docx = _export(page, base, DRAFT_ID, revision_id, "docx")
    assert docx.status == 409 and docx.json()["code"] == "NOT_RELEASED"
    kis = _export(page, base, DRAFT_ID, revision_id, "kis")
    assert kis.status == 400 and kis.json()["code"] == "INVALID_PAYLOAD"
    assert _scalar(db_path, "SELECT COUNT(*) FROM clinic_release WHERE dictation_id = ?", (DRAFT_ID,)) == 0
    assert _scalar(
        db_path,
        "SELECT COUNT(*) FROM clinic_output_receipt WHERE dictation_id = ? AND channel = 'CLIPBOARD'",
        (DRAFT_ID,),
    ) >= 1
    assert _scalar(db_path, "SELECT COUNT(*) FROM clinic_delivery") == 0


def test_wb_013_docx_export_evidence_leaves_wg_exp_004_and_bt_exp_004_open(author_page, acc09):
    """WB-013 / PAR-EXP-004: a real DOCX export is only server-side evidence; WG-EXP-004 stays open and BT-EXP-004 stays not_run."""
    page, base, db_path = author_page, acc09["base"], acc09["db"]
    exported = _export(page, base, RELEASED_ID, acc09["transcript"], "docx")
    assert exported.status == 201, exported.text()[:500]
    job = exported.json()
    assert job["status"] == "ready" and job["format"] == "docx"
    assert job.get("local_save_proven") is not True
    status = page.request.get(f"{base}/api/clinic/v1/dictations/{RELEASED_ID}/exports/{job['id']}")
    assert status.ok and status.json()["status"] == "ready" and status.json()["sha256"] == job["sha256"]
    download = page.request.get(f"{base}/api/clinic/v1/dictations/{RELEASED_ID}/exports/{job['id']}/download")
    assert download.ok and download.body().startswith(b"PK")
    text = _docx_text(download.body())
    assert RELEASED_TEXT in text and "ENTWURF" not in text
    catalog = page.request.get(f"{base}/api/clinic/v1/dictations/{RELEASED_ID}/output-destinations")
    assert catalog.ok and catalog.json()["local_save_proven"] is False
    assert _scalar(db_path, "SELECT COUNT(*) FROM clinic_delivery WHERE release_id = ?", (acc09["release"],)) == 0
    gaps = _spec("planning/web-parity-gaps.json")
    gap = next(item for item in gaps["gaps"] if item["id"] == "WG-EXP-004")
    assert gap["status"] == "open"
    catalog_tests = _spec("tests/acceptance.json")
    bench = next(item for item in catalog_tests["tests"] if item["id"] == "BT-EXP-004")
    assert bench["status"] == "not_run"


def test_bt_exp_005_web_odt_export_leaves_wg_exp_005_and_bt_exp_005_open(author_page, acc09):
    """BT-EXP-005 Web / PAR-EXP-005: server-side ODT download only; WG-EXP-005 stays open and BT-EXP-005 stays not_run."""
    page, base, db_path = author_page, acc09["base"], acc09["db"]
    page.evaluate("window.showSaveFilePicker = undefined")
    output = _open_output(page, base, RELEASED_ID)
    row = output.locator("[data-target=odt]")
    expect(row).to_be_visible()
    expect(row.get_by_test_id("template-select-odt")).to_be_visible()
    with page.expect_response(lambda r: r.url.endswith("/exports") and r.request.method == "POST") as exported:
        row.get_by_role("button", name="Ausgabe starten").click()
    assert exported.value.status == 201, exported.value.text()[:500]
    job = exported.value.json()
    assert job["status"] == "ready" and job["format"] == "odt"
    assert job.get("local_save_proven") is not True
    expect(output.get_by_text(DOWNLOAD_HINT, exact=True)).to_be_visible()
    with page.expect_download() as downloaded:
        row.get_by_role("link", name="Herunterladen").click()
    payload = Path(downloaded.value.path()).read_bytes()
    assert payload.startswith(b"PK")
    text = _odt_text(payload)
    assert RELEASED_TEXT in text and "ENTWURF" not in text
    api = _export(page, base, RELEASED_ID, acc09["transcript"], "odt")
    assert api.status == 201, api.text()[:500]
    download = page.request.get(
        f"{base}/api/clinic/v1/dictations/{RELEASED_ID}/exports/{api.json()['id']}/download")
    assert download.ok
    assert "mimetype" in _odt_parts(download.body())
    assert _scalar(db_path, "SELECT COUNT(*) FROM clinic_delivery WHERE release_id = ?", (acc09["release"],)) == 0
    gaps = _spec("planning/web-parity-gaps.json")
    gap = next(item for item in gaps["gaps"] if item["id"] == "WG-EXP-005")
    assert gap["status"] == "open"
    catalog_tests = _spec("tests/acceptance.json")
    bench = next(item for item in catalog_tests["tests"] if item["id"] == "BT-EXP-005")
    assert bench["status"] == "not_run"


def test_x4_015_unknown_blocks_a_new_file_channel(author_page, acc09):
    """X4-015 / PAR-EXP-001: an unresolved clipboard attempt must block a new file channel."""
    page, base = author_page, acc09["base"]
    targets = _targets(page, base, RELEASED_ID)
    if targets.get("released_revision_id") != acc09["transcript"]:
        raise SetupGap(str(targets)[:500])
    key = _key()
    prepared = _prepare(page, base, RELEASED_ID, acc09["transcript"], key)
    if prepared.status != 200 or prepared.json().get("status") != "UNKNOWN":
        raise SetupGap(f"prepare {prepared.status} {prepared.text()[:400]}")
    try:
        exported = _export(page, base, RELEASED_ID, acc09["transcript"], "docx")
        assert exported.status == 409, exported.text()[:500]
        assert "reconcile unresolved output before delivery" in exported.text()
    finally:
        _outcome(page, base, RELEASED_ID, acc09["transcript"], key, "denied")


def test_x4_015_unknown_blocks_retry_and_new_channel_while_success_stays_logged(author_page, acc09):
    """X4-015 / PAR-EXP-001: UNKNOWN blocks the same key and a new clipboard key; the succeeded file target stays logged."""
    page, base, db_path = author_page, acc09["base"], acc09["db"]
    targets = _targets(page, base, RELEASED_ID)
    assert targets["released_revision_id"] == acc09["transcript"]
    succeeded = next(item for item in targets["targets"] if item["id"] == "txt")
    assert succeeded["channel"] == "file" and succeeded["available"] is True
    exported = _export(page, base, RELEASED_ID, acc09["transcript"], "txt")
    assert exported.status == 201, exported.text()[:500]
    job = exported.json()
    assert job["status"] == "ready" and job["sha256"]
    key = _key()
    claimed = False
    try:
        prepared = _prepare(page, base, RELEASED_ID, acc09["transcript"], key)
        assert prepared.status == 200, prepared.text()[:500]
        assert prepared.json()["status"] == "UNKNOWN"
        claimed = True
        assert _prepare(page, base, RELEASED_ID, acc09["transcript"], key).status == 409
        assert _prepare(page, base, RELEASED_ID, acc09["transcript"], _key()).status == 409
        status = page.request.get(f"{base}/api/clinic/v1/dictations/{RELEASED_ID}/exports/{job['id']}")
        assert status.ok and status.json()["status"] == "ready" and status.json()["sha256"] == job["sha256"]
        assert _scalar(db_path, "SELECT COUNT(*) FROM clinic_parity_receipt WHERE result LIKE ?", (f"%{job['id']}%",)) >= 1
        assert _scalar(db_path, "SELECT COUNT(*) FROM clinic_delivery WHERE release_id = ?", (acc09["release"],)) == 0
    finally:
        if claimed:
            denied = _outcome(page, base, RELEASED_ID, acc09["transcript"], key, "denied")
            if not denied.ok:
                raise SetupGap(denied.text()[:400])
    fresh_key = _key()
    fresh = _prepare(page, base, RELEASED_ID, acc09["transcript"], fresh_key)
    assert fresh.status == 200, fresh.text()[:400]
    cleared = _outcome(page, base, RELEASED_ID, acc09["transcript"], fresh_key, "denied")
    assert cleared.ok, cleared.text()[:400]


def test_wb_014_browser_picker_cancel_collision_and_permission_invent_no_local_save(author_page, acc09):
    """WB-014 / PAR-EXP-006: picker abort, name collision and PermissionError must not invent a local save."""
    page, base = author_page, acc09["base"]
    page.evaluate("""() => {
        window.__pickerCalls = [];
        window.showSaveFilePicker = async ({ suggestedName }) => {
            const mode = window.__pickerMode;
            window.__pickerCalls.push([mode, suggestedName]);
            if (mode === 'success') {
                return { createWritable: async () => ({
                    write: async (blob) => { window.__written = new Uint8Array(await blob.arrayBuffer()); },
                    close: async () => { window.__closed = true; },
                }) };
            }
            const error = new Error(mode);
            error.name = mode === 'abort' ? 'AbortError'
                : mode === 'collision' ? 'InvalidStateError' : 'PermissionError';
            throw error;
        };
    }""")
    output = _open_output(page, base, RELEASED_ID)
    row = output.locator("[data-target=docx]")
    save = row.get_by_role("button", name="Auf dem Gerät speichern", exact=True)
    if row.get_by_role("button", name="Ausgabe starten").count():
        with page.expect_response(lambda r: r.url.endswith("/exports") and r.request.method == "POST") as exported:
            row.get_by_role("button", name="Ausgabe starten").click()
        assert exported.value.status == 201, exported.value.text()[:500]
    expect(save).to_be_enabled(timeout=support.SHOW_TIMEOUT_MS)
    downloads = []
    page.on("download", lambda download: downloads.append(download))
    status = row.get_by_role("status")
    messages = {
        "abort": "Speichern abgebrochen.",
        "collision": "Dieser Dateiname ist bereits vergeben. Wählen Sie einen anderen Namen.",
        "permission": "An diesem Ort darf die Datei nicht gespeichert werden. Wählen Sie einen anderen Ordner.",
    }
    for mode, message in messages.items():
        page.evaluate("(mode) => { window.__pickerMode = mode; }", mode)
        save.click()
        expect(status).to_have_text(message)
        expect(save).to_be_enabled()

    page.evaluate("window.__pickerMode = 'success'")
    with page.expect_response(lambda response: response.url.endswith("/download")) as saved:
        save.click()
    assert saved.value.ok
    expect(status).to_have_text("Auf dem Gerät gespeichert")
    assert page.evaluate("window.__closed") is True
    assert RELEASED_TEXT in _docx_text(bytes(page.evaluate("Array.from(window.__written)")))
    assert not downloads
    calls = page.evaluate("window.__pickerCalls")
    assert [mode for mode, _ in calls] == [*messages, "success"]
    assert all(name.endswith(".docx") for _, name in calls)


def test_bt_exp_006_web_filename_collision_workflow_and_download_not_local_save(author_page, acc09):
    """BT-EXP-006 Web / PAR-EXP-006: placeholders, collision, workflow place; download is not a disk save; BT stays not_run."""
    page, base = author_page, acc09["base"]
    alias = Path(acc09["alias"])
    page.evaluate("window.showSaveFilePicker = undefined")
    output = _open_output(page, base, RELEASED_ID)
    destination = output.get_by_label("Wohin soll die Datei?")
    expect(destination.locator("option", has_text="Workflow-Ablage")).to_have_count(1)
    expect(output.get_by_text("Datei benennen", exact=True)).to_be_visible()
    expect(output.get_by_text("Wenn der Name schon vergeben ist", exact=True)).to_have_count(0)
    destination.select_option(label="Workflow-Ablage")
    expect(output.get_by_text("Wenn der Name schon vergeben ist", exact=True)).to_be_visible()
    output.get_by_label("Datei benennen").select_option(label="Muster verwenden")
    output.get_by_label("Dateiname ohne Endung").fill("%T - %A")
    expect(output.get_by_text("%A steht für den Autor, %T für den Titel.", exact=True)).to_be_visible()
    row = output.locator("[data-target=txt]")
    with page.expect_response(lambda r: r.url.endswith("/exports") and r.request.method == "POST") as placed:
        row.get_by_role("button", name="Ablegen").click()
    assert placed.value.status == 201, placed.value.text()[:500]
    job = placed.value.json()
    assert job["status"] == "ready" and job["format"] == "txt"
    assert job.get("local_save_proven") is not True
    destination_info = job["destination"]
    assert destination_info["outcome"] == "created"
    assert destination_info["local_save_proven"] is False
    assert destination_info["filename"] == "Freigabe ACC09 - author-v860.txt"
    assert (alias / destination_info["filename"]).is_file()
    expect(row.get_by_role("status")).to_contain_text("Abgelegt: Freigabe ACC09 - author-v860.txt")
    expect(row.get_by_role("status")).to_contain_text("Workflow-Ablage")

    collision = page.request.post(
        f"{base}/api/clinic/v1/dictations/{RELEASED_ID}/exports",
        headers=_headers(page, base, _key()),
        data=json.dumps({
            "revision_id": acc09["transcript"], "format": "txt",
            "filename_pattern": "%T - %A", "destination_alias": "workflow",
            "collision_policy": "fail",
        }),
    )
    assert collision.status == 409, collision.text()[:500]
    body = collision.json()
    assert body["code"] == "NAME_COLLISION"
    assert body["destination"]["outcome"] == "collision"
    assert body["local_save_proven"] is False
    assert list(alias.iterdir()) == [alias / destination_info["filename"]]

    hostile = page.request.post(
        f"{base}/api/clinic/v1/dictations/{RELEASED_ID}/exports",
        headers=_headers(page, base, _key()),
        data=json.dumps({
            "revision_id": acc09["transcript"], "format": "txt",
            "manual_name": "Ärzt:Bericht*", "destination_alias": "workflow",
            "collision_policy": "fail",
        }),
    )
    assert hostile.status == 201, hostile.text()[:500]
    sanitized = hostile.json()["destination"]["filename"]
    assert sanitized == "Ärzt_Bericht_.txt"
    assert ":" not in sanitized and "*" not in sanitized
    assert (alias / sanitized).is_file()
    assert hostile.json()["local_save_proven"] is False

    traversal = page.request.post(
        f"{base}/api/clinic/v1/dictations/{RELEASED_ID}/exports",
        headers=_headers(page, base, _key()),
        data=json.dumps({
            "revision_id": acc09["transcript"], "format": "txt",
            "manual_name": "Ärzt/Bericht", "destination_alias": "workflow",
            "collision_policy": "fail",
        }),
    )
    assert traversal.status == 409, traversal.text()[:500]
    assert traversal.json()["code"] == "DESTINATION_REJECTED"
    assert traversal.json()["reason"] == "traversal_rejected"
    assert traversal.json().get("local_save_proven") is not True

    catalog = page.request.get(f"{base}/api/clinic/v1/dictations/{RELEASED_ID}/output-destinations")
    assert catalog.ok and catalog.json()["local_save_proven"] is False
    assert str(alias) not in catalog.text()

    destination.select_option(label="Browser-Download")
    with page.expect_response(lambda r: r.url.endswith("/exports") and r.request.method == "POST") as exported:
        row.get_by_role("button", name="Ausgabe starten").click()
    assert exported.value.status == 201, exported.value.text()[:500]
    download_job = exported.value.json()
    assert download_job.get("local_save_proven") is not True
    expect(output.get_by_text(DOWNLOAD_HINT, exact=True)).to_be_visible()
    with page.expect_download() as downloaded:
        row.get_by_role("link", name="Herunterladen").click()
    expect(row.get_by_role("status")).to_have_text(
        "Download gestartet — der Browser bestätigt das Speichern nicht")
    expect(row.get_by_role("status")).not_to_have_text("Auf dem Gerät gespeichert")
    expect(row.get_by_role("status")).not_to_have_text(re.compile(r"Datenträger", re.I))
    assert Path(downloaded.value.path()).read_bytes()
    catalog_tests = _spec("tests/acceptance.json")
    bench = next(item for item in catalog_tests["tests"] if item["id"] == "BT-EXP-006")
    assert bench["status"] == "not_run"
    assert bench.get("original_oracle_not_replaced") is True
