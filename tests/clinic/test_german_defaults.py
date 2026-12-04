"""German defaults do not overwrite explicit or persisted preferences."""

import re
import uuid

from lxml import html

from src.app import app, db
from src.models import User
from src.utils.localization import api_error, default_language, request_language, translate
from tests.clinic.clinic_support import csrf_header


def _saved_user(**kwargs):
    suffix = uuid.uuid4().hex[:12]
    user = User(username=f"de_{suffix}", email=f"de_{suffix}@example.invalid", **kwargs)
    db.session.add(user)
    db.session.flush()
    user_id = user.id
    db.session.expire_all()
    return db.session.get(User, user_id)


def test_default_language_with_clinic_mode(clinic_on):
    assert default_language() == 'de'
    with app.test_request_context('/'):
        assert request_language() == 'de'
    assert translate('nav.adminDashboard') == translate('nav.adminDashboard', 'de')


def test_default_language_is_german_without_clinic_mode(clinic_off):
    assert default_language() == 'de'
    with app.test_request_context('/'):
        assert request_language() == 'de'


def test_new_user_languages_are_german_in_clinic_mode(clinic_on):
    with app.app_context():
        try:
            saved = _saved_user()
            assert saved.transcription_language == 'de'
            assert saved.output_language == 'German'
            assert saved.ui_language == 'de'
        finally:
            db.session.rollback()


def test_new_user_languages_are_german_without_clinic_mode(clinic_off):
    with app.app_context():
        try:
            saved = _saved_user()
            assert saved.transcription_language == 'de'
            assert saved.output_language == 'German'
            assert saved.ui_language == 'de'
        finally:
            db.session.rollback()


def test_explicit_auto_detection_and_other_languages_persist(clinic_on):
    with app.app_context():
        try:
            saved = _saved_user(transcription_language=None, output_language=None, ui_language='en')
            assert saved.transcription_language is None
            assert saved.output_language is None
            assert saved.ui_language == 'en'
        finally:
            db.session.rollback()


def test_login_page_is_german_before_login(clinic_on):
    response = app.test_client().get('/login')
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert re.search(r'<html[^>]*\blang="de"', html)
    assert 'Anmelden' in html or 'Benutzername' in html or 'Passwort' in html


def test_login_page_stays_german_with_an_english_browser(clinic_on):
    response = app.test_client().get('/login', headers={'Accept-Language': 'en'})
    assert response.status_code == 200
    page = html.fromstring(response.data)
    assert page.get('lang') == 'de'
    assert page.xpath('string(//title)') == 'Anmelden - Ploudrli'
    assert page.xpath('string(//label[@for="password"])') == 'Passwort'
    assert page.xpath('//form[@method="POST"]//input[@type="submit"]/@value') == ['Anmelden']


def test_login_validation_stays_german_with_an_english_browser():
    client = app.test_client()
    response = client.post('/login', data={'password': ''},
                           headers={**csrf_header(client), 'Accept-Language': 'en'})
    assert response.status_code == 200
    page = html.fromstring(response.data)
    assert page.xpath('//span[@class="text-status error"]/text()') == ['Dieses Feld ist erforderlich.']


def test_login_page_is_german_without_clinic_mode(clinic_off):
    response = app.test_client().get('/login')
    assert re.search(r'<html[^>]*\blang="de"', response.get_data(as_text=True))


def test_error_messages_are_german_in_clinic_mode(clinic_on):
    with app.test_request_context('/'):
        german = api_error('recording_not_found', 'de')
        assert api_error('recording_not_found') == german
        assert api_error('recording_not_found', 'en') != german


def test_error_messages_are_german_without_clinic_mode(clinic_off):
    with app.test_request_context('/'):
        assert api_error('recording_not_found') == api_error('recording_not_found', 'de')


def test_signed_in_pages_fall_back_to_swiss_german():
    """A missing account language must not leave English in the page language
    or in the account texts shown before translations load."""
    index = open('templates/index.html', encoding='utf-8').read()
    account = open('templates/account.html', encoding='utf-8').read()
    header = open('templates/components/header-controls.html', encoding='utf-8').read()
    assert "user_language or 'de-CH'" in index
    assert "user_language or 'de-CH'" in account
    assert 'Loading…' not in account and 'Change password' not in account
    assert '>Abmelden</span>' in header
    admin = open('templates/admin.html', encoding='utf-8').read()
    assert "if (!localModels()) cards.push(" in admin
    assert "'CHF '" in admin and "'USD '" not in admin
