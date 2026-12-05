"""Person picker for the team lead's Fachrechte page (owner decision O-ADM-LEAD-PICKER).

GET /api/clinic/v1/identity/grant-people names the people of the lead's own teams with id and
display name only; a site admin gets every account. A lead may read, never change, the grants of
exactly these people. Synthetic users and pools in the shared clinic test database.
"""

from src.app import db
from src.clinic import pools
from src.models import GroupMembership

from test_pools import _suffix, _user, pool_db as pool_db  # noqa: F401
from test_wp_grants_api import _account, _change, _login, _url, _writes, grants_app as grants_app  # noqa: F401

PEOPLE = '/api/clinic/v1/identity/grant-people'


def _person(name, *, status='active', admin=False):
    user = _user(admin=admin)
    user.name = f'{name} {_suffix()}'
    db.session.commit()
    return _account(user, status=status)


def _lead_of(staff, user):
    db.session.add(GroupMembership(group_id=staff.group_id, user_id=user.id, role='admin'))
    db.session.commit()


def _teams():
    """A lead with an own Sekretariat and Autorenpool, and a foreign team next to it."""
    admin = _person('Admin', admin=True)
    people = {key: _person(key.title()) for key in (
        'lead', 'typist', 'author', 'foreign_typist', 'foreign_author', 'idle_author', 'plain')}
    people['disabled_typist'] = _person('Ruhend', status='disabled')
    people['disabled_author'] = _person('Ruhend', status='disabled')
    staff = pools.create_staff_pool(f'S-{_suffix()}', actor_id=admin.id)
    foreign = pools.create_staff_pool(f'F-{_suffix()}', actor_id=admin.id)
    own_pool = pools.create_author_pool(f'A-{_suffix()}', actor_id=admin.id)
    idle_pool = pools.create_author_pool(f'I-{_suffix()}', actor_id=admin.id)
    foreign_pool = pools.create_author_pool(f'B-{_suffix()}', actor_id=admin.id)
    _lead_of(staff, people['lead'])
    for key in ('typist', 'disabled_typist'):
        pools.add_staff_member(staff.id, people[key].id, actor_id=admin.id)
    pools.add_staff_member(foreign.id, people['foreign_typist'].id, actor_id=admin.id)
    for pool, keys in ((own_pool, ('author', 'disabled_author')), (idle_pool, ('idle_author',)),
                       (foreign_pool, ('foreign_author',))):
        for key in keys:
            pools.add_author_member(pool.id, people[key].id, actor_id=admin.id)
    pools.link_staff_pool(own_pool.id, staff.id, actor_id=admin.id)
    pools.link_staff_pool(idle_pool.id, staff.id, actor_id=admin.id)
    pools.link_staff_pool(foreign_pool.id, foreign.id, actor_id=admin.id)
    pools.set_pool_active('author', idle_pool.id, False, actor_id=admin.id)
    return admin, people, staff


def test_lead_gets_only_id_and_name_of_active_people_in_own_teams(grants_app):
    _, people, _ = _teams()
    client, _ = _login(grants_app, people['lead'])
    resp = client.get(PEOPLE)
    assert resp.status_code == 200
    assert list(resp.json) == ['people']
    listed = resp.json['people']
    assert all(set(person) == {'id', 'name'} for person in listed)
    expected = [people[key] for key in ('author', 'lead', 'typist')]
    assert listed == [{'id': user.id, 'name': user.name} for user in expected]


def test_lead_reads_but_never_changes_grants_of_own_team_only(grants_app):
    admin, people, _ = _teams()
    pools.allow(people['typist'].id, 'own', actor_id=admin.id, actions=['export'])
    client, headers = _login(grants_app, people['lead'])
    for key in ('typist', 'author'):
        resp = client.get(_url(people[key]) + '?entries=1')
        assert resp.status_code == 200, key
        assert all('id' not in item for item in resp.json['items']), key
    assert client.get(_url(people['typist'])).json['items'] == [
        {'effect': 'allow', 'scope': 'own', 'actions': ['export']}]
    for key in ('foreign_typist', 'foreign_author', 'idle_author', 'disabled_typist', 'disabled_author', 'plain'):
        assert client.get(_url(people[key])).status_code == 403, key
    before = _writes()
    for key in ('typist', 'lead'):
        assert client.post(_url(people[key]), headers=headers, json=_change(rev=1)).status_code == 403, key
    assert _writes() == before


def test_people_list_refuses_everyone_but_leads_and_site_admins(grants_app):
    _, people, staff = _teams()
    disabled_lead = _person('Leitung', status='disabled')
    _lead_of(staff, disabled_lead)
    idle_lead = _person('Leitung')
    idle_staff = pools.create_staff_pool(f'Z-{_suffix()}', actor_id=_person('Admin', admin=True).id)
    _lead_of(idle_staff, idle_lead)
    idle_staff.active = False
    db.session.commit()
    identity_admin = _account(_user(), identity_admin=True)
    for user in (people['typist'], people['author'], people['plain'], disabled_lead, idle_lead, identity_admin):
        resp = _login(grants_app, user)[0].get(PEOPLE)
        assert (resp.status_code, resp.json['code']) == (403, 'FORBIDDEN'), user.name
        assert 'people' not in resp.json
    assert grants_app.test_client().get(PEOPLE).status_code == 401


def test_site_admin_gets_every_account_with_id_and_name_only(grants_app):
    admin, people, _ = _teams()
    resp = _login(grants_app, admin)[0].get(PEOPLE)
    assert resp.status_code == 200
    listed = resp.json['people']
    assert all(set(person) == {'id', 'name'} for person in listed)
    assert {user.id for user in (admin, *people.values())} <= {person['id'] for person in listed}
    order = [((person['name'] or '').casefold(), person['id']) for person in listed]
    assert order == sorted(order)
