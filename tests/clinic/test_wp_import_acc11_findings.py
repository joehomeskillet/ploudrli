"""Follow-up behaviour of the WP-ACC-11 findings: EOL removal (X-001) and changed source files (T-004).

Synthetic files only; nothing here is evidence for a Philips device or the Windows agent.
"""
# ruff: noqa: F811 - pytest fixtures imported from sibling test modules are named again as arguments

from src.app import app
from src.clinic import agent_channel as ch
from src.clinic import import_centre as ic

from test_acc_11_import_identity_eol import (
    _draft, _ds2, _file, _get, _redock_changed_source, _upload, _web, _wire,
)
from test_wp_author_aliases_wire import machine  # noqa: F401 - registered-route fixture
from test_wp_autosend_evaluator import _poll, _report, autosend  # noqa: F401 - fixture
from test_wp_v8_agent_routes import _begin


def _statuses():
    return ([row.status for row in ch.ClinicAgentIntent.query.all()],
            [row.status for row in ic.ClinicImportIntent.query.all()])


def test_eol_removal_withdraws_the_autosend_pair_and_a_new_mark_reopens_it(autosend):
    env = autosend
    env['source'](bound_author=env['author_id'], autosend_enabled=True)
    data = _ds2()
    _report(env, _file(data, 'withdraw', eol=True))
    wire = _wire(env, 'withdraw')
    _report(env, _draft(data, 'withdraw'))
    _report(env, _draft(data, 'withdraw'))
    assert _poll(env) == []
    assert _statuses() == (['CANCELLED'], ['CANCELLED'])
    assert _begin(env, wire, data, key='withdraw-begin').status_code == 409
    client = _web(env['admin_id'])
    row, = _get(client, 'inventory')['items']
    assert row['eol_revoked_at']
    _report(env, _file(data, 'withdraw', eol=True))
    assert [w['intent_id'] for w in _poll(env)] == [wire['intent_id']]
    assert _statuses() == (['OPEN'], ['OPEN'])
    row, = _get(client, 'inventory')['items']
    assert 'eol_revoked_at' not in row


def test_a_manual_request_after_the_removal_is_not_doubled_by_a_new_mark(autosend):
    env = autosend
    env['source'](bound_author=env['author_id'], autosend_enabled=True)
    data = _ds2()
    _report(env, _file(data, 'byhand', eol=True))
    _report(env, _draft(data, 'byhand'))
    manual = ch.create_intent(env['policy'], actor_user_id=env['admin_id'], agent_id=env['agent_id'],
                              source_id='byhand', snapshot_version='v1')
    _report(env, _file(data, 'byhand', eol=True))
    assert [w['intent_id'] for w in _poll(env)] == [manual['intent_id']]


def test_without_eol_filter_a_removed_mark_does_not_withdraw(autosend):
    env = autosend
    env['source'](bound_author=env['author_id'], autosend_enabled=True, eol_filter_enabled=False)
    data = _ds2()
    _report(env, _file(data, 'unfiltered', eol=True))
    wire = _wire(env, 'unfiltered')
    _report(env, _draft(data, 'unfiltered'))
    assert [w['intent_id'] for w in _poll(env)] == [wire['intent_id']]


def test_a_production_server_withdraws_an_order_built_on_a_fixture_mark(autosend, monkeypatch):
    env = autosend
    env['source'](bound_author=env['author_id'], autosend_enabled=True)
    data = _ds2()
    _report(env, _file(data, 'synthetic', eol=True))
    assert len(_poll(env)) == 1
    monkeypatch.setenv('CLINIC_PROFILE', 'production')
    _report(env, _file(data, 'synthetic', eol=True))
    assert _poll(env) == []


def test_follow_up_names_its_predecessor_in_receipt_inventory_and_history(autosend):
    env = autosend
    first, second = _redock_changed_source(env)
    assert 'predecessor_dictation_id' not in first['import']
    assert second['import']['predecessor_dictation_id'] == first['dictation_id']
    client = _web(env['admin_id'])
    rows = {row['snapshot_version']: row for row in _get(client, 'inventory')['items']}
    assert 'predecessor_dictation_id' not in rows['v1']
    assert rows['v2']['predecessor_dictation_id'] == first['dictation_id']
    for receipt, expected in ((first, []), (second, [first['dictation_id']])):
        with app.app_context():
            events = client.get(f"/api/clinic/v1/dictations/{receipt['dictation_id']}/history").get_json()['events']
        assert [e['predecessor_dictation_id'] for e in events if e['action'] == 'source_changed'] == expected


def test_follow_up_assigned_by_hand_still_names_its_predecessor(autosend):
    env = autosend
    env['source'](bound_author=env['author_id'], autosend_enabled=True)
    data, revised = _ds2(tail=b'a'), _ds2(b'NOBODY', tail=b'b')
    _report(env, _file(data, 'hand', eol=True))
    _, first, _ = _upload(env, _wire(env, 'hand'), data, key='hand-first')
    _report(env, _file(revised, 'hand', eol=True, snapshot='v2'))
    _, locked, finalize = _upload(env, _wire(env, 'hand', 'v2'), revised, key='hand-second')
    assert locked['import']['status'] == 'UNASSIGNED'
    intent = ic.create_import_intent(actor_user_id=env['admin_id'], target_author_user_id=env['author_id'],
                                     may_assign_author=lambda *_: True, source_kind='device', source_ref='usb-1')
    delivery = ic.db.session.get(ic.ClinicImportDelivery, locked['import']['delivery_id'])
    token = ic._claim_for_visibility.set((env['admin_id'], delivery.id, intent['id']))
    try:
        ic.assign_unassigned(actor_user_id=env['admin_id'], delivery_id=delivery.id, intent_id=intent['id'])
    finally:
        ic._claim_for_visibility.reset(token)
    assert finalize()['import']['predecessor_dictation_id'] == first['dictation_id']
