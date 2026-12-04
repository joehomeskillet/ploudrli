"""Second release while the first ``clinic_finalize`` job is still active (FX-FINALIZE).

Release, context change, reopen, release again. A waiting job is replaced by the job of the new
binding; a running one refuses the second release with 409 before anything is stored.
Synthetic data only.
"""

import pytest

from src.clinic import revisions, workflow
from src.clinic.models import ClinicContextRevision, ClinicDictation, ClinicRelease
from src.clinic.release import ClinicReleaseSupersession, active_release
from src.database import db
from src.models import ProcessingJob
from src.services.job_queue import ClinicJobError

import test_wp_v8_acceptance_wire as wire
from test_wp_v8_acceptance_wire import _accept, _command, _release, _to_accept

world = wire.world


def _released_changed_and_reopened(w):
    """First release, then a new context and a reopen; ready for the second release."""
    _to_accept(w)
    assert _accept(w).status_code == 200
    first = _release(w, w['head'].id)
    assert first.status_code == 201, first.json
    newer = ClinicContextRevision(
        dictation_id=w['item'].id, parent_revision_id=w['context'].id, source_system='test',
        tenant_scope='test', case_ref='c2', patient_ref='p2')
    db.session.add(newer)
    db.session.commit()
    reopened = _command(w, 'reopen_dictation', {'reason': 'Fall korrigiert'})
    assert reopened.status_code == 200, reopened.json
    w['context'] = newer
    # Reopening appends a new working revision of the text.
    db.session.rollback()
    w['head'] = revisions.current_revision(
        db.session.get(ClinicDictation, w['item'].id, populate_existing=True))
    _to_accept(w)
    assert _accept(w).status_code == 200
    return first.json


def _stored(w):
    db.session.rollback()
    dictation = db.session.get(ClinicDictation, w['item'].id, populate_existing=True)
    item = db.session.get(workflow.ClinicWorkflowDictation, w['item'].id, populate_existing=True)
    active = active_release(dictation)
    return (item.status, dictation.version_counter, db.session.query(ClinicRelease).count(),
            db.session.query(ClinicReleaseSupersession).count(),
            active.id if active else None,
            [(job.status, job.params) for job in
             db.session.query(ProcessingJob).order_by(ProcessingJob.id)])


def test_second_release_replaces_the_waiting_job(world):
    w = world
    first = _released_changed_and_reopened(w)
    second = _release(w, w['head'].id)
    assert second.status_code == 201, second.json
    assert second.json['release_id'] != first['release_id']
    assert second.json['job_id'] != first['job_id']
    status, _version, releases, _superseded, active, jobs = _stored(w)
    assert (status, releases, active) == (workflow.DONE, 2, second.json['release_id'])
    assert [state for state, _params in jobs] == ['canceled', 'queued']
    assert second.json['release_id'] in jobs[1][1] and w['context'].id in jobs[1][1]


def test_second_release_is_refused_while_the_first_job_runs(world):
    w = world
    first = _released_changed_and_reopened(w)
    job = db.session.get(ProcessingJob, first['job_id'])
    job.status = 'processing'
    db.session.commit()
    before = _stored(w)
    refused = _release(w, w['head'].id)
    assert (refused.status_code, refused.json['code']) == (409, 'PREVIOUS_RELEASE_RUNNING')
    assert 'nichts gespeichert' in refused.json['detail']
    assert _stored(w) == before
    db.session.get(ProcessingJob, first['job_id']).status = 'completed'
    db.session.commit()
    assert _release(w, w['head'].id).status_code == 201


def test_retry_repairs_a_release_that_was_stored_without_its_job(world, monkeypatch):
    """State left behind by the former HTTP 500: new release active, old job still waiting."""
    from src.clinic import workflow_finalize

    w = world
    first = _released_changed_and_reopened(w)
    real = workflow_finalize._replace_waiting_job
    monkeypatch.setattr(workflow_finalize, '_replace_waiting_job', lambda *_: None)
    with pytest.raises(ClinicJobError):
        _release(w, w['head'].id)
    status, version, releases, _superseded, active, jobs = _stored(w)
    assert (status, releases, len(jobs)) == (workflow.DONE, 2, 1)
    assert active is not None and active != first['release_id']
    monkeypatch.setattr(workflow_finalize, '_replace_waiting_job', real)
    retried = _release(w, w['head'].id)
    assert retried.status_code == 200, retried.json
    assert (retried.json['release_id'], retried.json['replayed']) == (active, True)
    assert _stored(w)[1] == version
    assert [state for state, _params in _stored(w)[5]] == ['canceled', 'queued']
