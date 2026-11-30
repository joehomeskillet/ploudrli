#!/usr/bin/env python3
"""
Tests for specific bug fixes.

- Issue #230: Delete crash when recordings have speaker_snippets
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.models import User, Recording
from src.models.speaker_snippet import SpeakerSnippet

# Disable CSRF for testing
app.config['WTF_CSRF_ENABLED'] = False


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_or_create_user():
    user = User.query.filter_by(username="bugfix_test_user").first()
    if not user:
        user = User(username="bugfix_test_user", email="bugfix@local.test")
        db.session.add(user)
        db.session.commit()
    return user


def teardown_module(module):
    """Drop the synthetic user created by this test module so it does not
    accumulate in the dev database and surface in admin / user-facing screens.
    pytest auto-calls teardown_module after every test in the file completes.
    """
    with app.app_context():
        user = User.query.filter_by(username="bugfix_test_user").first()
        if user:
            db.session.delete(user)
            db.session.commit()


def _create_recording_with_snippets(user):
    """Create a recording that has speaker_snippet records attached."""
    rec = Recording(
        user_id=user.id,
        title="Recording with snippets",
        status="COMPLETED",
        transcription=json.dumps([
            {"speaker": "SPEAKER_00", "sentence": "Hello there."},
        ]),
    )
    db.session.add(rec)
    db.session.commit()

    # We need a speaker to attach snippets to
    from src.models import Speaker
    speaker = Speaker.query.filter_by(user_id=user.id, name="BugfixTestSpeaker").first()
    if not speaker:
        speaker = Speaker(name="BugfixTestSpeaker", user_id=user.id)
        db.session.add(speaker)
        db.session.commit()

    snippet = SpeakerSnippet(
        speaker_id=speaker.id,
        recording_id=rec.id,
        segment_index=0,
        text_snippet="Hello there.",
    )
    db.session.add(snippet)
    db.session.commit()

    return rec, speaker, snippet


# ---------------------------------------------------------------------------
# Issue #230: Deleting recordings with speaker_snippets
# ---------------------------------------------------------------------------

class TestIssue230BulkDeleteCascade:
    """API v1 hard delete of a recording with speaker_snippets.

    The hard delete is locked (feature clinical_user_hard_delete): the guard
    refuses it, and the recording and its snippets stay.
    """

    @staticmethod
    def _assert_refused(resp):
        assert resp.status_code == 403, resp.get_json()
        assert resp.get_json()['code'] == 'clinic_feature_disabled'
        assert resp.get_json()['feature'] == 'clinical_user_hard_delete'

    @staticmethod
    def _cleanup(rec_ids, speaker):
        db.session.rollback()
        SpeakerSnippet.query.filter(SpeakerSnippet.recording_id.in_(rec_ids)).delete(synchronize_session=False)
        Recording.query.filter(Recording.id.in_(rec_ids)).delete(synchronize_session=False)
        db.session.delete(speaker)
        db.session.commit()

    def test_single_delete_with_snippets_is_refused(self):
        with app.app_context():
            user = _get_or_create_user()
            rec, speaker, snippet = _create_recording_with_snippets(user)
            rec_id = rec.id
            snippet_id = snippet.id

            with app.test_client() as client:
                with client.session_transaction() as sess:
                    sess['_user_id'] = str(user.id)
                self._assert_refused(client.delete(f'/api/v1/recordings/{rec_id}'))

            db.session.expire_all()
            assert db.session.get(Recording, rec_id) is not None
            assert db.session.get(SpeakerSnippet, snippet_id) is not None
            self._cleanup([rec_id], speaker)

    def test_bulk_delete_with_snippets_is_refused(self):
        with app.app_context():
            user = _get_or_create_user()
            rec, speaker, snippet = _create_recording_with_snippets(user)
            rec_id = rec.id
            snippet_id = snippet.id

            with app.test_client() as client:
                with client.session_transaction() as sess:
                    sess['_user_id'] = str(user.id)
                self._assert_refused(client.delete(
                    '/api/v1/recordings/batch',
                    json={'recording_ids': [rec_id]},
                    content_type='application/json',
                ))

            db.session.expire_all()
            assert db.session.get(Recording, rec_id) is not None
            assert db.session.get(SpeakerSnippet, snippet_id) is not None
            self._cleanup([rec_id], speaker)

    def test_bulk_delete_multiple_with_snippets_is_refused(self):
        with app.app_context():
            user = _get_or_create_user()
            rec1, speaker, snippet = _create_recording_with_snippets(user)
            rec2 = Recording(user_id=user.id, title="No snippets", status="COMPLETED")
            db.session.add(rec2)
            db.session.commit()

            rec1_id, rec2_id = rec1.id, rec2.id

            with app.test_client() as client:
                with client.session_transaction() as sess:
                    sess['_user_id'] = str(user.id)
                self._assert_refused(client.delete(
                    '/api/v1/recordings/batch',
                    json={'recording_ids': [rec1_id, rec2_id]},
                    content_type='application/json',
                ))

            db.session.expire_all()
            assert db.session.get(Recording, rec1_id) is not None
            assert db.session.get(Recording, rec2_id) is not None
            self._cleanup([rec1_id, rec2_id], speaker)


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))
