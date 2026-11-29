"""Bounded template parsing and refusal of external documents.

Synthetic files only.
"""
from __future__ import annotations

import uuid
import zipfile
from io import BytesIO

import pytest

from src.app import app, db
from src.clinic import document_ingest as di
from src.clinic.batch_ingest import REJECTED, BatchFile, ingest_batch
from src.clinic.document_ingest import DocumentIngestError, parse_document
from src.clinic.ingest import IngestService
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.clinic.revisions import add_human_revision, current_revision, history
from src.models import Recording, User

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
T = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"


def _zip(members):
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, payload in members:
            archive.writestr(name, payload)
    return buffer.getvalue()


def _docx(*paragraphs, extra=()):
    body = "".join(f'<w:p><w:r><w:t>{p}</w:t></w:r></w:p>' for p in paragraphs)
    xml = f'<?xml version="1.0"?><w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>'
    return _zip([("word/document.xml", xml), *extra])


def _odt(*paragraphs, content=None):
    body = "".join(f"<text:p>{p}</text:p>" for p in paragraphs)
    xml = content or (
        f'<?xml version="1.0"?><office:document-content xmlns:office="urn:x" xmlns:text="{T}">'
        f"<office:body><text:h>Titel</text:h>{body}</office:body></office:document-content>"
    )
    return _zip([("mimetype", "application/vnd.oasis.opendocument.text"), ("content.xml", xml)])


RTF = rb"{\rtf1\ansi\ansicpg1252\deff0 Befund \'e4hnlich.\par Zweiter Absatz.}"


@pytest.fixture
def ctx(tmp_path):
    with app.app_context():
        suffix = uuid.uuid4().hex[:10]
        author = User(username=f"a{suffix}", email=f"a{suffix}@example.invalid", password="x")
        db.session.add(author)
        db.session.flush()
        recording = Recording(user_id=author.id, status="PENDING", is_inbox=False)
        db.session.add(recording)
        db.session.flush()
        dictation = ClinicDictation(recording_id=recording.id, author_user_id=author.id)
        db.session.add(dictation)
        db.session.commit()
        yield IngestService(tmp_path), dictation.id, author.id


def test_parse_all_four_formats():
    assert parse_document("Grüsse\r\nZeile".encode(), "a.txt").text == "Grüsse\nZeile"
    assert parse_document(RTF, "a.RTF").text == "Befund ähnlich.\nZweiter Absatz."
    assert parse_document(_docx("Eins", "Zwei"), "a.docx").text == "Eins\nZwei"
    assert parse_document(_odt("Eins"), "a.odt").text == "Titel\nEins"


@pytest.mark.parametrize("data,name,code", [
    (b"x", "a.pdf", "unsupported_format"),
    (b"", "a.txt", "empty"),
    (b"\x00\x01\x02", "a.txt", "malformed"),
    (b"plain", "a.docx", "format_mismatch"),
    (b"plain", "a.rtf", "format_mismatch"),
    (_odt("x"), "a.docx", "malformed"),
    (_docx("x"), "a.odt", "malformed"),
    (RTF.replace(b"Befund", rb"{\*\objdata 00}Befund"), "a.rtf", "unsafe_archive"),
    (_docx("x", extra=[("word/vbaProject.bin", b"x")]), "a.docx", "unsafe_archive"),
    (_docx("x", extra=[("../evil", b"x")]), "a.docx", "unsafe_archive"),
    (_docx(" "), "a.docx", "empty"),
    (_zip([("word/document.xml", b"<w:document")]), "a.docx", "malformed"),
])
def test_refusals(data, name, code):
    with pytest.raises(DocumentIngestError) as exc:
        parse_document(data, name)
    assert exc.value.code == code
    assert exc.value.message


def test_xml_entity_bomb_and_size_limits(monkeypatch):
    bomb = ('<?xml version="1.0"?><!DOCTYPE d [<!ENTITY a "aaaa">]>'
            f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>&a;</w:t></w:r></w:p></w:body></w:document>')
    with pytest.raises(DocumentIngestError) as exc:
        parse_document(_zip([("word/document.xml", bomb)]), "a.docx")
    assert exc.value.code == "unsafe_xml"
    with pytest.raises(DocumentIngestError) as exc:
        parse_document(_zip([("word/document.xml", b"a" * 200_000)]), "a.docx")
    assert exc.value.code == "unsafe_archive"  # ratio limit
    monkeypatch.setattr(di, "MAX_FILE_BYTES", 10)
    with pytest.raises(DocumentIngestError) as exc:
        parse_document(b"x" * 11, "a.txt")
    assert exc.value.code == "too_large"


@pytest.mark.parametrize(("name", "data"), [
    ("brief.txt", b"Synthetic note"),
    ("brief.rtf", RTF),
    ("brief.docx", _docx("Synthetischer Befund")),
    ("brief.odt", _odt("Synthetischer Befund")),
    ("brief.pdf", b"%PDF-1.4"),
    ("bild.png", b"\x89PNG\r\n\x1a\n"),
])
@pytest.mark.parametrize("existing_audio", [False, True])
def test_external_document_never_persists(ctx, name, data, existing_audio):
    service, dictation_id, author = ctx
    dictation = db.session.get(ClinicDictation, dictation_id)
    original = revision = None
    if existing_audio:
        original = ClinicOriginal(
            dictation_id=dictation_id, content_hash="a" * 64, size_bytes=4, storage_key="audio",
            receipt="{}", origin_ref="agent:x",
        )
        db.session.add(original)
        db.session.flush()
        revision = add_human_revision(dictation, None, "Korrigiert", author, original_version=original)
        dictation.version_counter = 1
        db.session.commit()
    originals_before = {row.id for row in ClinicOriginal.query.all()}
    dictations_before = ClinicDictation.query.count()

    for _ in range(2):  # Same batch key and bytes must still be rejected on retry.
        outcome, = ingest_batch(
            service, batch_id="external-document", actor_user_id=author,
            files=[BatchFile(name, data, author)], authorize_target=lambda *_: True,
        )
        assert (outcome.status, outcome.code) == (REJECTED, "unsupported")
        assert outcome.original_id is None and outcome.dictation_id is None

    db.session.expire_all()
    assert {row.id for row in ClinicOriginal.query.all()} == originals_before
    assert ClinicDictation.query.count() == dictations_before
    assert list(service.root.iterdir()) == []
    assert dictation.version_counter == int(existing_audio)
    assert history(dictation) == ([revision] if existing_audio else [])
    if existing_audio:
        head = current_revision(dictation)
        assert head.id == revision.id and head.body == "Korrigiert"
        assert head.original_version_id == original.id
