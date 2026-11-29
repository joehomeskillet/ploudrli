"""Caution words (PAR-VOC-004): open markers, revision-bound confirmations, pool isolation.

Real database through the app fixtures. No mocks.
"""

import uuid
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from src.app import app, db
from src.clinic.audio_revisions import init_audio_revision
from src.clinic.caution_words import (
    CautionRuleSet,
    confirm,
    confirmed_hits,
    find_hits,
    inspect,
    open_hits,
)
from src.clinic.correction import ClinicMarker, CorrectionError, marker_events
from src.clinic.lease import acquire
from src.clinic.models import ClinicDictation, ClinicOriginal
from src.clinic.revisions import add_asr_revision, add_human_revision
from src.models import Recording, User

BODY = "Verdacht auf Pneumonie, Allergie gegen Penicillin. Kein Verdacht auf Embolie."
POOL_A = "11111111-1111-1111-1111-111111111111"
POOL_B = "22222222-2222-2222-2222-222222222222"
RULES = CautionRuleSet(POOL_A, "v1", ("Verdacht", "Allergie"), authorized=True)


@pytest.fixture
def clinic_db():
    with app.app_context():
        db.create_all()
        db.session.rollback()
        yield
        db.session.rollback()


def _scene(pool_id=POOL_A):
    tag = uuid.uuid4().hex[:10]
    user = User(username="cw" + tag, email=tag + "@example.invalid", password="x")
    db.session.add(user)
    db.session.flush()
    recording = Recording(user_id=user.id, title="clinic", status="PENDING")
    db.session.add(recording)
    db.session.flush()
    dictation = ClinicDictation(
        recording_id=recording.id, author_user_id=user.id, pool_id=pool_id)
    db.session.add(dictation)
    db.session.flush()
    original = ClinicOriginal(
        dictation_id=dictation.id, content_hash="o" * 64, size_bytes=1,
        storage_key="originals/" + uuid.uuid4().hex, receipt="stored", origin_ref="device:test",
    )
    db.session.add(original)
    db.session.flush()
    asr = add_asr_revision(dictation, original, BODY, "model:test")
    audio = init_audio_revision(dictation, original, 1000)
    held = acquire(dictation.id, user.id, datetime.now(timezone.utc))
    return SimpleNamespace(
        user=user, dictation=dictation, asr=asr, audio_revision_id=audio.id,
        lease_generation=held.generation,
    )


def _inspect(scene, rules):
    return inspect(
        scene.dictation, rules, scene.user.id, audio_revision_id=scene.audio_revision_id,
        lease_generation=scene.lease_generation,
    )


def test_find_hits_whole_words_case_insensitive():
    assert find_hits("verdacht, Verdachts und VERDACHT", ["Verdacht"]) == [
        ("Verdacht", 0), ("Verdacht", 24)]


def test_matching_creates_open_markers_once(clinic_db):
    s = _scene()
    hits = _inspect(s, RULES)
    assert [(h.word, h.offset) for h in hits] == [
        ("Verdacht", 0), ("Allergie", 24), ("Verdacht", 56)]
    assert [h.marker_id for h in _inspect(s, RULES)] == [
        h.marker_id for h in hits]
    assert len(open_hits(s.dictation, RULES)) == 3


def test_two_hits_confirm_one_other_stays_open(clinic_db):
    s = _scene()
    rules = CautionRuleSet(POOL_A, "v1", ("Pneumonie", "Embolie"), authorized=True)
    first, second = _inspect(s, rules)
    confirm(s.dictation, rules, first.marker_id, s.user.id, lease_generation=s.lease_generation)
    assert [h.marker_id for h in open_hits(s.dictation, rules)] == [second.marker_id]
    assert [h.marker_id for h in confirmed_hits(s.dictation, rules)] == [first.marker_id]
    assert [h.marker_id for h in _inspect(s, rules)] == [second.marker_id]
    marker = db.session.get(ClinicMarker, first.marker_id)
    assert [e.action for e in marker_events(marker)] == ["CREATE", "DELETE"]


def test_edit_invalidates_superseded_confirmation(clinic_db):
    s = _scene()
    rules = CautionRuleSet(POOL_A, "v1", ("Embolie",), authorized=True)
    (hit,) = _inspect(s, rules)
    confirm(s.dictation, rules, hit.marker_id, s.user.id, lease_generation=s.lease_generation)
    assert open_hits(s.dictation, rules) == []
    human = add_human_revision(s.dictation, s.asr, BODY + " Embolie ausgeschlossen.", s.user.id)
    assert confirmed_hits(s.dictation, rules) == []
    again = _inspect(s, rules)
    assert [h.offset for h in again] == [hit.offset, len(BODY) + 1]
    assert human.id != s.asr.id
    with pytest.raises(CorrectionError):
        confirm(s.dictation, rules, hit.marker_id, s.user.id, lease_generation=s.lease_generation)


def test_new_rule_set_version_drops_old_confirmation(clinic_db):
    s = _scene()
    v1 = CautionRuleSet(POOL_A, "v1", ("Embolie",), authorized=True)
    v2 = CautionRuleSet(POOL_A, "v2", ("Embolie",), authorized=True)
    (hit,) = _inspect(s, v1)
    confirm(s.dictation, v1, hit.marker_id, s.user.id, lease_generation=s.lease_generation)
    assert confirmed_hits(s.dictation, v2) == []
    assert len(_inspect(s, v2)) == 1


def test_no_marker_leaks_to_another_pool(clinic_db):
    s = _scene(POOL_A)
    other = CautionRuleSet(POOL_B, "v1", ("Verdacht",), authorized=True)
    assert _inspect(s, other) == []
    assert open_hits(s.dictation, other) == []
    _inspect(s, RULES)
    assert open_hits(s.dictation, other) == []
    with pytest.raises(CorrectionError):
        confirm(s.dictation, other, open_hits(s.dictation, RULES)[0].marker_id, s.user.id,
                lease_generation=s.lease_generation)
    assert len(open_hits(s.dictation, RULES)) == 3


def test_unauthorized_rule_set_is_refused(clinic_db):
    s = _scene()
    with pytest.raises(CorrectionError):
        _inspect(s, CautionRuleSet(POOL_A, "v1", ("Verdacht",)))
