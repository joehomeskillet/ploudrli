"""X4-023 software evidence: web document and audio package binding.

Foreign document+audio packages from different dictations are refused.
Document-only text does not invent an audio source. The native Word Add-in
BT-EXP-010 and open WG-EXP-010 stay outside this software slice.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.app import app, db
from src.clinic import richtext_formats as formats
from src.clinic.models import (
    ClinicAudioRevision,
    ClinicContextRevision,
    ClinicDictation,
    ClinicOriginal,
)
from src.clinic.output_attempts import OutputAttemptError, bind_output_source
from src.clinic.release import ReleaseError, create_release
from src.clinic.revisions import add_human_revision
from src.clinic.routes_bundle import text_to_document
from src.clinic.sdict_bundle import read_bundle

SPEC = Path(__file__).resolve().parents[2] / "clinic-spec"
NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
AUTH = {"allowed": True, "role": "physician", "rule": "release"}


@pytest.fixture
def pair(world):
    """Two dictations of the same author with distinct audio and text."""
    with app.app_context():
        actor = world["user_a"]
        rows = []
        for recording_id, body, digest in (
            (world["rec_a"], "Dokument A synthetisch", "a" * 64),
            (world["rec_b"], "Dokument B synthetisch", "b" * 64),
        ):
            dictation = ClinicDictation(recording_id=recording_id, author_user_id=actor)
            db.session.add(dictation)
            db.session.flush()
            audio = ClinicAudioRevision(dictation_id=dictation.id, content_hash=digest)
            original = ClinicOriginal(
                dictation_id=dictation.id, content_hash=digest, size_bytes=1,
                storage_key=f"originals/{digest[:8]}", receipt="stored", origin_ref="test",
            )
            context = ClinicContextRevision(
                dictation_id=dictation.id, source_system="test", tenant_scope="site",
                case_ref="case", patient_ref="patient",
            )
            db.session.add_all([audio, original, context])
            db.session.flush()
            text = add_human_revision(
                dictation, None, body, actor, original_version=original,
            )
            rows.append((dictation, audio, text, context))
        yield actor, rows[0], rows[1]
        db.session.rollback()


def test_x4_023_foreign_package_binding_refused_and_document_only_creates_no_audio(pair):
    """X4-023: document A with audio B is refused; document-only invents no audio source."""
    actor, (dict_a, _audio_a, text_a, context_a), (_dict_b, audio_b, _text_b, _context_b) = pair

    with pytest.raises(OutputAttemptError, match="same dictation"):
        bind_output_source(dict_a, audio_b, text_a, context_a)

    with pytest.raises(ReleaseError, match="another dictation"):
        create_release(
            dict_a, audio_b, text_a, context_a, text_a.normalised_text_hash, actor, AUTH, NOW,
            document_type="report", release_type="clinical",
        )

    audio_before = {
        row.id for row in db.session.query(ClinicAudioRevision).filter_by(dictation_id=dict_a.id)
    }
    document = formats.with_audio_links(
        text_to_document(b"Dokument ohne Paketbindung"), ((0, 8, 0, 20),),
    )
    exported = formats.export_document(document, expected_version=1, allowed=True)
    bundle = read_bundle(exported.bundle)
    section = bundle.manifest["audio_links"]
    section["audio_sha256"] = "0" * 64
    reloaded = formats.document_from_bundle(bundle)
    assert formats.audio_links(reloaded) == ()
    audio_after = {
        row.id for row in db.session.query(ClinicAudioRevision).filter_by(dictation_id=dict_a.id)
    }
    assert audio_after == audio_before

    gaps = json.loads((SPEC / "planning" / "web-parity-gaps.json").read_text(encoding="utf-8-sig"))
    gap = next(item for item in gaps["gaps"] if item["id"] == "WG-EXP-010")
    assert gap["status"] == "open"
    acceptance = json.loads((SPEC / "tests" / "acceptance.json").read_text(encoding="utf-8"))
    bench = next(item for item in acceptance["tests"] if item["id"] == "BT-EXP-010")
    assert bench["status"] == "not_run"
