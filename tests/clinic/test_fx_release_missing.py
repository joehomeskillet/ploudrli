"""FX-RELEASE-MISSING: the server names exactly what a blocked release still lacks. Synthetic data only."""

from test_wp_v8_detail_api import DENIED, api, _clinic_mode, _scene  # noqa: F401
from src.app import db
from src.clinic import audio_revisions, revisions, workflow
from src.clinic.models import ClinicDictation, ClinicOriginal


def _read(api, *, with_context, with_versions):
    login_as, allowed, _ = api
    ids = _scene(with_context=with_context)
    flow = db.session.get(workflow.ClinicWorkflowDictation, ids['dictation'])
    flow.status, flow.acceptance_required = workflow.ACCEPTED, True
    if with_versions:
        row = db.session.get(ClinicDictation, ids['dictation'])
        original = ClinicOriginal(dictation_id=row.id, content_hash='0' * 64, size_bytes=1,
                                  storage_key='synthetic/missing', receipt='{}', origin_ref='synthetic')
        db.session.add(original)
        db.session.flush()
        revisions.add_human_revision(row, None, 'Synthetischer Text', ids['author'], original_version=original)
        audio_revisions.init_audio_revision(row, original, 1000)
    db.session.commit()
    allowed.add(ids['typist'])
    base = f'/api/clinic/v1/dictations/{ids["dictation"]}/'
    client = login_as(ids['typist'])
    return client.get(base + 'detail').json, client.get(base + 'review')


def test_only_the_missing_case_context_is_named(api):
    detail, review = _read(api, with_context=False, with_versions=True)
    assert detail['release_missing'] == review.json['release_missing'] == ['case_context']
    assert review.json['can_capture_context'] is True


def test_complete_versions_name_nothing(api):
    _, review = _read(api, with_context=True, with_versions=True)
    assert review.json['release_missing'] == []


def test_every_missing_version_is_listed(api):
    detail, _ = _read(api, with_context=False, with_versions=False)
    assert detail['release_missing'] == ['audio', 'reviewed_text', 'case_context']


def test_capture_right_follows_the_metadata_permission(api):
    DENIED.add('clinic.metadata')
    _, review = _read(api, with_context=False, with_versions=True)
    assert review.json['can_capture_context'] is False
