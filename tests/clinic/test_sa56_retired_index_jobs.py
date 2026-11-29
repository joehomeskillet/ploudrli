"""Upgrades retire old index jobs without changing the underlying dictation."""

from src.app import app, db
from src.models import ProcessingJob, Recording
from src.services.job_queue import job_queue


def test_startup_recovery_retires_legacy_index_jobs(clinic_on, world, monkeypatch):
    monkeypatch.setattr(job_queue, '_is_owner', True)
    with app.app_context():
        recording = db.session.get(Recording, world['rec_a'])
        before = (recording.status, recording.transcription)
        jobs = [
            ProcessingJob(user_id=world['user_a'], recording_id=world['rec_a'],
                          job_type='index_chunks', status='queued'),
            ProcessingJob(user_id=world['user_b'], recording_id=world['rec_b'],
                          job_type='index_chunks', status='processing', claimed_by='previous-worker'),
        ]
        db.session.add_all(jobs)
        db.session.commit()

        with app.test_client() as client:
            with client.session_transaction() as session:
                session['_user_id'] = str(world['user_a'])
            response = client.get('/api/recordings/job-queue-status')
            assert response.status_code == 200
            shown = {job['id'] for job in response.json['jobs']}
            assert world['job_a'] in shown
            assert jobs[0].id not in shown

        job_queue.recover_orphaned_jobs()
        db.session.expire_all()
        assert [(job.status, job.claimed_by) for job in jobs] == [('canceled', None), ('canceled', None)]
        completed = [job.completed_at for job in jobs]
        assert all(completed)
        assert (recording.status, recording.transcription) == before

        job_queue.recover_orphaned_jobs()
        db.session.expire_all()
        assert [job.completed_at for job in jobs] == completed
