"""Every page shows the same header controls and menu.

The controls on the right of the header are one template,
components/header-controls.html. The main app renders it in its own Vue app;
account, admin and group management render it through page-header.html and
static/js/global-header.js. These tests
pin that every page carries the shared menu and none keeps an old copy.

SHARED-DB: the test users are removed afterwards.
"""

import os
import re
import sys
import uuid
from importlib import import_module

import pytest
from flask import g
from flask.testing import FlaskClient
from lxml import html as lxml_html

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app, db
from src.clinic.identity import ClinicAccountPolicy
from src.models import User

app.config["WTF_CSRF_ENABLED"] = False

# Markers only the shared template has.
SHARED_MARKERS = ('data-notifications-toggle', 'openColorSchemeModal', 'switchToUploadView')


class _Client(FlaskClient):
    def open(self, *args, **kwargs):
        g.pop('_login_user', None)
        return super().open(*args, **kwargs)


@pytest.fixture
def admin_client(request):
    with app.app_context():
        s = uuid.uuid4().hex[:8]
        user = User(username=f"uh_{s}", email=f"uh_{s}@local.test", password="x", is_admin=True,
                    ui_language=getattr(request, "param", None))
        db.session.add(user)
        db.session.flush()
        policy = ClinicAccountPolicy(user_id=user.id, status="active", login_policy="local_only")
        db.session.add(policy)
        db.session.commit()
        client = _Client(app, app.response_class)
        with client.session_transaction() as sess:
            sess["_user_id"] = str(user.id)
            sess["_fresh"] = True
            sess.update(clinic_provider="local", clinic_security_version=policy.security_version)
        yield client
        db.session.delete(db.session.get(ClinicAccountPolicy, user.id))
        db.session.delete(db.session.get(User, user.id))
        db.session.commit()


@pytest.mark.parametrize("path", ["/account", "/admin"])
def test_each_page_renders_the_shared_header_controls(admin_client, path):
    html = admin_client.get(path).get_data(as_text=True)
    markers = (*SHARED_MARKERS[:2], 'data-testid="clinic-pages-menu"', 'data-testid="nav-clinic-new"')
    for marker in markers:
        assert marker in html, (path, marker)
    assert 'switchToUploadView' not in html
    buttons = re.findall(r'<button[^>]*data-user-menu-toggle', html)
    assert len(buttons) == 1, (path, len(buttons))


def test_recordings_uses_the_clinic_header(admin_client, monkeypatch):
    monkeypatch.setenv("CLINIC_MODE", "1")
    html = admin_client.get("/").get_data(as_text=True)
    assert 'data-testid="clinic-header"' in html
    assert 'data-testid="clinic-recorder-header"' in html
    assert 'data-testid="clinic-primary-nav"' in html
    for marker in ('data-notifications-toggle', 'openColorSchemeModal'):
        assert marker in html
    assert len(re.findall(r'<button[^>]*data-user-menu-toggle', html)) == 1
    assert '@click="switchToUploadView"' not in html


@pytest.mark.parametrize("path", ["/account", "/admin"])
def test_pages_outside_the_main_app_mount_the_header_app_and_drop_the_old_controls(admin_client, path):
    html = admin_client.get(path).get_data(as_text=True)
    assert 'id="global-header"' in html
    assert 'js/global-header.js' in html
    assert 'id="darkModeToggle"' not in html and 'id="userDropdownButton"' not in html


def test_the_shared_header_has_no_fallback_content_inside_v_text(admin_client):
    """Vue refuses to compile an element with both v-text and children, and
    the header app then renders nothing."""
    response = admin_client.get("/account")
    root = lxml_html.fromstring(response.data)
    translated_controls = root.xpath('//*[@data-testid="clinic-header"]//*[@v-text]')
    assert translated_controls
    for element in translated_controls:
        assert len(element) == 0 and not (element.text or "").strip(), element.get("v-text")


@pytest.mark.parametrize(("path", "module"), [("/", "recordings"), ("/account", "auth")])
@pytest.mark.parametrize("admin_client", [""], indirect=True)
def test_html_language_falls_back_to_swiss_german(admin_client, monkeypatch, path, module):
    monkeypatch.setattr(import_module(f"src.api.{module}"), "default_language", lambda: "")
    response = admin_client.get(path)
    assert response.status_code == 200
    assert lxml_html.fromstring(response.data).get("lang") == "de-CH"


def test_account_about_and_password_have_swiss_german_html_fallbacks(admin_client):
    response = admin_client.get("/account")
    assert response.status_code == 200
    root = lxml_html.fromstring(response.data)
    assert root.get_element_by_id("account-system-title").text_content() == "Systemkonfiguration"
    assert root.get_element_by_id("system-version").text_content() == "Lädt…"
    assert root.get_element_by_id("change-password-title").text_content() == "Passwort ändern"
    assert root.get_element_by_id("closeModalBtn").get("title") == "Schliessen"
    assert root.get_element_by_id("cancelBtn").text_content() == "Abbrechen"


def test_the_loading_overlay_follows_the_theme_and_waits_before_showing(admin_client):
    html = admin_client.get("/account").get_data(as_text=True)
    assert "background: var(--bg-primary" in html
    assert "app-loading-appear" in html


_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def _source(*parts):
    with open(os.path.join(_ROOT, *parts), encoding="utf-8") as f:
        return f.read()


@pytest.mark.parametrize("template", ["components/page-header.html"])
def test_the_page_label_shows_from_768px(template):
    html = _source("templates", *template.split("/"))
    assert 't-meta hidden md:inline' in html and 't-meta hidden sm:inline' not in html
