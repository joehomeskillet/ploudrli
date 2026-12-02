"""ACC-04: the simplified account page (owner Q-ACCOUNT-SIMPLE, 2026-11-30).

The account shows only name, username, password and the Standard-Sekretariat;
the settings only light/dark and font size. The Speakr leftovers (statistics,
usage and limits, job title, organisation, theme collection, language lists,
chat/summary language) are gone. Synthetic data only.
"""

import contextlib
import re
import uuid

import pytest
from flask import g

from src.app import app, db
from src.clinic import identity, pools
from src.models import Group, User

PW = "Synthetisch-Passwort-1"


@pytest.fixture(autouse=True)
def _no_csrf():
    prev = app.config.get("WTF_CSRF_ENABLED")
    app.config["WTF_CSRF_ENABLED"] = False
    yield
    app.config["WTF_CSRF_ENABLED"] = prev


@pytest.fixture
def made():
    rows = []
    with app.app_context():
        yield rows
        for row in reversed(rows):
            db.session.delete(db.session.merge(row))
        db.session.commit()


def _user(made, **extra):
    from src.api import auth as auth_mod
    tag = uuid.uuid4().hex[:10]
    user = User(username="acc04_" + tag, email=tag + "@example.test",
                password=auth_mod.bcrypt.generate_password_hash(PW).decode("utf-8"), **extra)
    db.session.add(user)
    db.session.flush()
    policy = identity.ClinicAccountPolicy(user_id=user.id, status="active", login_policy="local_only")
    db.session.add(policy)
    db.session.commit()
    # clinic_isolation deletes test accounts after their pool-history entries.
    made.append(policy)
    return user


@contextlib.contextmanager
def _client(user):
    client = app.test_client()
    with client.session_transaction() as s:
        s["_user_id"] = str(user.id)
        s["_fresh"] = True
        s.update(clinic_provider="local", clinic_security_version=0)
    g.pop("_login_user", None)
    yield client


def _tab(page, name, following):
    return page.split(f'id="content-{name}"', 1)[1].split(f'id="content-{following}"', 1)[0]


def test_account_shows_exactly_the_four_parts(made):
    user = _user(made, name="Synthetische Ärztin", job_title="Oberärztin", company="Synthetik AG")
    with _client(user) as client:
        page = client.get("/account").get_data(as_text=True)
    account = _tab(page, "account", "preferences")
    sections = re.findall(r'<section id="(account-[a-z-]+)"', account)
    assert sections == ["account-person", "account-password", "account-secretariat"]
    assert 'name="user_name"' in account and 'value="Synthetische Ärztin"' in account
    assert user.username in account
    assert 'id="changePasswordBtn"' in account
    assert "Standard-Sekretariat" in account
    form_fields = re.findall(r'<(?:input|select|textarea)[^>]*\sname="([^"]+)"', account)
    assert form_fields == ["csrf_token", "user_name"]


@pytest.mark.parametrize("leftover", [
    'id="account-storage"', "account.statistics", "Total recordings", "account.usageAndLimits",
    'name="user_job_title"', 'name="user_company"', "Oberärztin", "Synthetik AG",
    'data-ui-theme-choice=', 'id="account-appearance"', 'name="ui_language"',
    'name="transcription_language"', 'name="output_language"', 'name="timezone"',
    'name="filename_date_pattern"', 'name="auto_translation"', 'name="audio_player_position"',
    'name="default_recording_sort"', 'name="keyboard_shortcuts"', 'name="editor_autosave"',
    'name="show_timestamps_simple_view"', 'id="preferencesForm"', 'data-i18n="account.email"',
])
def test_no_speakr_leftovers_on_the_account_page(made, leftover):
    user = _user(made, job_title="Oberärztin", company="Synthetik AG")
    with _client(user) as client:
        page = client.get("/account").get_data(as_text=True)
    assert leftover not in page.split('id="content-about"', 1)[0]


def test_settings_offer_only_light_dark_and_font_size(made):
    user = _user(made)
    with _client(user) as client:
        page = client.get("/account").get_data(as_text=True)
    settings = _tab(page, "preferences", "about")
    assert re.findall(r'<fieldset id="([^"]+)"', settings) == ["settings-mode", "settings-font-size"]
    assert re.findall(r'<input[^>]*\sname="([^"]+)"', settings) == ["settings_mode"] * 2 + ["settings_font_size"] * 3
    assert "<select" not in settings and "<form" not in settings
    assert "Hell" in settings and "Dunkel" in settings and "Schriftgrösse" in settings
    assert "ß" not in settings


def test_saving_the_name_keeps_job_title_and_organisation(made):
    user = _user(made, job_title="Oberärztin", company="Synthetik AG")
    with _client(user) as client:
        assert client.post("/account", data={"user_name": "Neuer Name"}).status_code == 302
    stored = db.session.get(User, user.id)
    db.session.refresh(stored)
    assert (stored.name, stored.job_title, stored.company) == ("Neuer Name", "Oberärztin", "Synthetik AG")


def test_secretariat_choices_are_the_staff_pools_of_the_author_pool(made):
    admin = _user(made, is_admin=True)
    author = _user(made)
    tag = uuid.uuid4().hex[:6]
    author_pool = pools.ClinicAuthorPool(name="ACC04 Autoren " + tag, created_by=admin.id)
    group = Group(name="ACC04 Sekretariat " + tag, created_by=admin.id)
    other_group = Group(name="ACC04 Fremd " + tag, created_by=admin.id)
    db.session.add_all([author_pool, group, other_group])
    db.session.flush()
    staff = pools.ClinicStaffPool(group_id=group.id, created_by=admin.id)
    other_staff = pools.ClinicStaffPool(group_id=other_group.id, created_by=admin.id)
    db.session.add_all([staff, other_staff])
    db.session.flush()
    route = pools.ClinicPoolRoute(author_pool_id=author_pool.id, staff_pool_id=staff.id, created_by=admin.id)
    db.session.add(route)
    db.session.commit()
    pools.add_author_member(author_pool.id, author.id, actor_id=admin.id)
    member = pools.ClinicAuthorPoolMember.query.filter_by(pool_id=author_pool.id, user_id=author.id).one()
    made.extend([group, other_group, author_pool, staff, other_staff, route, member])

    with _client(author) as client:
        page = client.get("/account").get_data(as_text=True)
    select = re.search(r'<select id="account-secretariat-select".*?</select>', page, re.S).group(0)
    assert re.findall(r'<option value="([^"]*)"', select) == ["", staff.id]
    assert group.name in select and other_group.name not in select
    assert "/api/clinic/v1/preferences/recipient-default" in page

    with _client(admin) as client:
        page = client.get("/account").get_data(as_text=True)
    assert 'id="account-secretariat-select"' not in page
    assert 'id="account-secretariat-none"' in page
