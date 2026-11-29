"""Statistics route (v8-30): 403 without scope, service aggregate shape, Zurich bounds.

Synthetic users and dictations in the shared clinic test database.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from flask import Flask, jsonify
from flask_login import LoginManager, login_user

from src.app import app as main_app, db
from src.clinic import routes_history, routes_statistics, statistics_access, statistics_retention
from src.clinic.identity import ClinicAccountPolicy, create_tables as create_identity_tables
from src.clinic.models import ClinicDictation
from src.clinic.release import ClinicWorkStateTransfer
from src.clinic.routes_statistics import PATH, blueprint
from src.clinic.workflow import TO_WRITE, ClinicWorkflowDictation
from src.models import ProcessingJob, Recording, User

from test_pools import _user, pool_db as pool_db


@pytest.fixture
def stats_app(clinic_on):
    create_identity_tables()
    app = Flask('stats-routes-test')
    app.config.update(TESTING=True, SECRET_KEY='synthetic-test-key',
                      SQLALCHEMY_DATABASE_URI=main_app.config['SQLALCHEMY_DATABASE_URI'])
    db.init_app(app)
    LoginManager(app).user_loader(lambda uid: db.session.get(User, int(uid)))

    @app.get('/test-session/<int:uid>')
    def browser_session(uid):
        login_user(db.session.get(User, uid))
        return jsonify(ok=True)

    app.register_blueprint(blueprint)
    return app


def _account(status='active'):
    user = _user()
    db.session.add(ClinicAccountPolicy(user_id=user.id, status=status))
    db.session.commit()
    return user


def _login(app, user):
    client = app.test_client()
    client.get(f'/test-session/{user.id}')
    return client


def _dictation(author, when, seconds=None):
    recording = Recording(user_id=author.id, title='d', status='PENDING', audio_duration_seconds=seconds)
    db.session.add(recording)
    db.session.flush()
    row = ClinicDictation(recording_id=recording.id, author_user_id=author.id, created_at=when)
    db.session.add(row)
    db.session.commit()
    return row


@pytest.fixture(params=[None, '0', '1'], ids=['unset', 'old-false', 'old-true'])
def report_app(stats_app, monkeypatch, request):
    if request.param is None:
        monkeypatch.delenv('CLINIC_MODE', raising=False)
    else:
        monkeypatch.setenv('CLINIC_MODE', request.param)
    return stats_app


def test_anonymous_gets_401(report_app):
    assert report_app.test_client().get(PATH).status_code == 401


def test_account_without_grant_or_with_inactive_account_gets_403(stats_app):
    no_grant = _account()
    disabled = _account('disabled')
    statistics_access.grant_aggregate(disabled.id, 'author', author_ids=[no_grant.id])
    assert _login(stats_app, no_grant).get(PATH).status_code == 403
    assert _login(stats_app, disabled).get(PATH).status_code == 403
    admin = _user(admin=True)
    db.session.add(ClinicAccountPolicy(user_id=admin.id, status='active'))
    db.session.commit()
    assert _login(stats_app, admin).get(PATH).status_code == 403


def test_authorised_user_gets_service_shape_inside_grant_only(report_app):
    stats, author, other = _account(), _user(), _user()
    when = datetime(2026, 3, 2, 8, tzinfo=timezone.utc)
    _dictation(author, when, 10)
    _dictation(other, when, 99)
    grant = statistics_access.grant_aggregate(stats.id, 'author', author_ids=[author.id])
    reply = _login(report_app, stats).get(PATH)
    assert reply.status_code == 200
    assert reply.headers['X-Grant-Version'] == str(grant.version)
    body = reply.json
    assert set(body) == {'time_basis', 'zone', 'window', 'start', 'end', 'grain', 'group_by',
                         'as_of', 'excluded_missing_timestamp', 'buckets'}
    assert body['zone'] == 'Europe/Zurich'
    assert body['buckets'] == [{'count': 1, 'total_seconds': 10.0, 'average_seconds': 10.0,
                                'known_duration_count': 1, 'incomplete': False}]
    grouped = _login(report_app, stats).get(PATH + '?group_by=author').json['buckets']
    assert [b['author_user_id'] for b in grouped] == [author.id]


def test_request_cannot_name_actor_or_role_and_bad_input_is_400(stats_app):
    stats, author = _account(), _user()
    statistics_access.grant_aggregate(stats.id, 'author', author_ids=[author.id])
    client = _login(stats_app, stats)
    for query in ('?role=statistics', '?actor_id=1', '?time_basis=bogus', '?from=2026-13-40',
                  '?from=2026-03-02T00:00:00', '?from=2026-03-05&to=2026-03-01',
                  '?group_by=period', '?expected_version=x'):
        assert client.get(PATH + query).status_code == 400, query


def test_stale_version_is_409(stats_app):
    stats, author = _account(), _user()
    grant = statistics_access.grant_aggregate(stats.id, 'author', author_ids=[author.id])
    client = _login(stats_app, stats)
    assert client.get(PATH + '?expected_version=1').status_code == 200
    assert client.get(PATH + '?expected_version=0').status_code == 409
    assert statistics_access.revoke_aggregate(stats.id, grant.id, expected_version=1) == 2
    assert client.get(PATH).status_code == 403
    assert client.get(PATH + '?expected_version=1').status_code == 409


def test_reports_apply_both_filters_after_grants_and_keep_provenance(stats_app, monkeypatch):
    stats, author, other, typist, other_typist = _account(), _user(), _user(), _user(), _user()
    start = datetime(2026, 3, 2, 8, tzinfo=timezone.utc)
    now = start + timedelta(days=3)
    monkeypatch.setattr(routes_statistics, '_now', lambda: now)
    for owner, recipient in ((author, typist), (author, other_typist), (other, typist)):
        row = _dictation(owner, start, 10)
        row.pool_id = 'report-pool' if owner.id == author.id else 'private-pool'
        db.session.add_all([
            ClinicWorkStateTransfer(dictation_id=row.id, from_user_id=owner.id, to_user_id=recipient.id,
                                    transferred_at=start),
            ClinicWorkflowDictation(id=row.id, author_user_id=owner.id, pool_id=row.pool_id,
                                    status=TO_WRITE, deadline_date=start.date(),
                                    deadline_at=start + timedelta(hours=3)),
            ProcessingJob(user_id=owner.id, recording_id=row.recording_id, job_type='transcribe', status='completed',
                          started_at=start, completed_at=start + timedelta(seconds=45 if owner.id == author.id else 99)),
        ])
        db.session.commit()
    grant = statistics_access.grant_aggregate(stats.id, 'author', author_ids=[author.id])
    pool_grant = statistics_access.grant_aggregate(stats.id, 'author_pool', pool_ids=['report-pool'])
    client = _login(stats_app, stats)
    params = {'report': 'deadlines', 'group_by': 'author,typist', 'from': '2026-03-02',
              'to': '2026-03-03', 'author_user_id': author.id, 'typist_user_id': typist.id}
    reply = client.get(PATH, query_string=params)
    assert reply.status_code == 200
    assert reply.headers['X-Grant-Version'] == str(pool_grant.version)
    assert reply.headers['Cache-Control'] == 'no-store'
    body = reply.json
    assert {key: value for key, value in body.items() if key != 'buckets'} == {
        'report': 'deadlines', 'time_basis': 'created', 'zone': 'Europe/Zurich', 'window': '[start, end)',
        'start': '2026-03-01T23:00:00+00:00', 'end': '2026-03-02T23:00:00+00:00', 'grain': None,
        'group_by': ['author', 'typist'], 'as_of': now.isoformat(), 'excluded_missing_timestamp': 0,
    }
    assert [(bucket['author_user_id'], bucket['typist_user_id'], bucket['missed_deadlines'])
            for bucket in body['buckets']] == [(author.id, typist.id, 1)]
    ungranted = client.get(PATH, query_string=dict(params, author_user_id=other.id)).json
    unknown = client.get(PATH, query_string=dict(params, author_user_id=2**31 - 1)).json
    assert ungranted == unknown and unknown['buckets'] == []
    ungranted_typist = _user()
    private_row = _dictation(other, start)
    db.session.add(ClinicWorkStateTransfer(dictation_id=private_row.id, from_user_id=other.id,
                                         to_user_id=ungranted_typist.id, transferred_at=start))
    db.session.commit()
    private_typist_params = {key: value for key, value in params.items() if key != 'author_user_id'}
    private_typist = client.get(PATH, query_string=dict(private_typist_params, typist_user_id=ungranted_typist.id)).json
    unknown_typist = client.get(PATH, query_string=dict(private_typist_params, typist_user_id=2**31 - 1)).json
    assert private_typist == unknown_typist and unknown_typist['buckets'] == []
    turnaround = client.get(PATH, query_string=dict(params, report='turnaround')).json
    assert turnaround['buckets'][0]['turnaround'] == {
        'processing': {'sample_count': 1, 'median_seconds': 45, 'average_seconds': 45},
        'acceptance': {'sample_count': 0, 'median_seconds': None, 'average_seconds': None},
        'completion': {'sample_count': 0, 'median_seconds': None, 'average_seconds': None},
    }
    result = client.get(PATH, query_string=dict(params, report='turnaround', time_basis='completed')).json
    assert result['excluded_missing_timestamp'] == 1 and result['buckets'] == []
    deletion_reply = client.get(PATH, query_string=dict(params, report='deletions'))
    assert deletion_reply.status_code == 200
    assert deletion_reply.headers['X-Grant-Version'] == str(pool_grant.version)
    assert deletion_reply.headers['Cache-Control'] == 'no-store'
    deleted = deletion_reply.json
    assert 'deleted_count' in deleted and deleted['deleted_count'] is None
    assert deleted['deletion_coverage'] == 'unavailable'
    assert deleted['report'] == 'deletions' and deleted['as_of'] == now.isoformat()
    for query in ('report=unknown', 'author_user_id=0', 'typist_user_id=-1', 'author_user_id=2147483648',
                  'typist_user_id=1&typist_user_id=2', 'report=deadlines&report=turnaround'):
        assert client.get(f'{PATH}?{query}').status_code == 400
    assert statistics_access.revoke_aggregate(stats.id, grant.id) == 3
    assert client.get(PATH, query_string=params).json['buckets'] == body['buckets']
    assert statistics_access.revoke_aggregate(stats.id, pool_grant.id) == 4
    assert client.get(PATH, query_string=params).status_code == 403
    assert client.get(PATH, query_string=dict(params, expected_version=pool_grant.version)).status_code == 409


def test_app_usage_counts_only_retained_attributable_actions_in_scope(stats_app, monkeypatch):
    stats_app.register_blueprint(routes_history.create_blueprint(
        authorize=lambda user, _action, row: user.id == row.author_user_id,
        run_once=None, dictation_snapshot=None,
    ))
    monkeypatch.setenv('CLINIC_PROFILE', 'staging')
    start = datetime(2026, 4, 5, 8, tzinfo=timezone.utc)
    clock = [start]
    monkeypatch.setattr(routes_statistics, '_now', lambda: clock[0])
    reader, author, other = _account(), _account(), _account()
    allowed, denied = _dictation(author, start), _dictation(other, start)
    allowed_url = f'/api/clinic/v1/dictations/{allowed.id}/leases'
    statistics_access.grant_aggregate(reader.id, 'author', author_ids=[author.id])
    browser = _login(stats_app, author)
    client = _login(stats_app, reader)
    assert browser.get(allowed_url).status_code == 200
    clock[0] += timedelta(minutes=1)
    statistics_retention.change_switch(db.session, 'usage', True, 1, clock[0])
    statistics_retention.collect_sample(db.session, 'usage', clock[0])
    db.session.commit()
    assert browser.get(allowed_url).status_code == 200
    assert browser.get(f'/api/clinic/v1/dictations/{uuid4()}/leases').status_code == 404
    assert _login(stats_app, other).get(f'/api/clinic/v1/dictations/{denied.id}/leases').status_code == 200
    clock[0] += timedelta(minutes=1)

    report = client.get(PATH, query_string={'report': 'app_usage', 'from': start.isoformat()})
    assert report.status_code == 200
    assert report.json['app_usage']['count'] == 1
    assert report.json['app_usage']['coverage'] == 'partial'
    filtered = client.get(PATH, query_string={'report': 'app_usage', 'typist_user_id': author.id}).json['app_usage']
    assert filtered['count'] == 0
    clock[0] += timedelta(days=1)
    expired = client.get(PATH, query_string={'report': 'app_usage', 'from': start.isoformat()}).json['app_usage']
    assert (expired['count'], expired['expired'], expired['retention_limited']) == (0, 1, True)


def test_date_bounds_are_europe_zurich_across_the_dst_switch(stats_app):
    stats, author = _account(), _user()
    statistics_access.grant_aggregate(stats.id, 'author', author_ids=[author.id])
    # Zurich switches to summer time on 2026-03-29: 28 Mar 00:00 is +01:00, 30 Mar 00:00 is +02:00.
    body = _login(stats_app, stats).get(PATH + '?from=2026-03-28&to=2026-03-30').json
    assert body['start'] == '2026-03-27T23:00:00+00:00'
    assert body['end'] == '2026-03-29T22:00:00+00:00'
    # Winter and summer day edges: 23:30 UTC on 27 Mar is already 28 Mar in Zurich.
    inside = _dictation(author, datetime(2026, 3, 27, 23, 30, tzinfo=timezone.utc), 5)
    before = _dictation(author, datetime(2026, 3, 27, 22, 59, tzinfo=timezone.utc), 7)
    last = _dictation(author, datetime(2026, 3, 29, 21, 59, tzinfo=timezone.utc), 11)
    after = _dictation(author, datetime(2026, 3, 29, 22, 0, tzinfo=timezone.utc), 13)
    assert {inside.id, before.id, last.id, after.id}
    daily = _login(stats_app, stats).get(PATH + '?from=2026-03-28&to=2026-03-30&group_by=period&grain=day').json
    assert [(b['period_start'], b['count']) for b in daily['buckets']] == [
        ('2026-03-28', 1), ('2026-03-29', 1)]
    assert sum(b['total_seconds'] or 0 for b in daily['buckets']) == 5 + 11
    explicit = _login(stats_app, stats).get(PATH + '?from=2026-03-28T00:00:00%2B01:00&to=2026-03-30T00:00:00%2B02:00').json
    assert (explicit['start'], explicit['end']) == (body['start'], body['end'])
