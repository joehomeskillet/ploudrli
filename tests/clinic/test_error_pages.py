"""HTTP contracts for the clinic error pages, including the real app's startup wiring."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from flask import Blueprint, Flask, abort, jsonify
from flask.testing import FlaskClient
from flask_login import LoginManager, login_required
from jinja2 import TemplateNotFound
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge, TooManyRequests

from src.app import app as upstream_app
from src.app import handle_request_entity_too_large
from src.clinic.error_pages import register_error_pages

ROOT = Path(__file__).resolve().parents[2]
HTML = {"Accept": "text/html"}
JSON = {"Accept": "text/html;q=0.2, application/json;q=0.9"}
DETAIL = "INTERNAL SQL SELECT private_column FROM synthetic_table"
SPOOFED_ID = "f" * 32
PROBLEM = {"type": "about:blank", "title": "Conflict", "status": 409, "code": "probe_conflict"}


@pytest.fixture
def client() -> FlaskClient:
    # Isolate probe routes from the shared app's route policy and registration state.
    app = Flask(__name__, template_folder=str(ROOT / "templates"))
    app.config["TESTING"] = True
    login = LoginManager(app)

    @login.user_loader
    def anonymous(_user_id):
        return None

    app.add_url_rule("/", "recordings.index", lambda: "home")
    app.add_url_rule("/login", "auth.login", lambda: "sign in")
    app.add_url_rule("/account", "auth.account", lambda: "account")
    app.add_url_rule("/protected", view_func=login_required(lambda: "protected"),
                     methods=["GET", "POST"])
    app.register_error_handler(RequestEntityTooLarge, handle_request_entity_too_large)

    @app.post("/raise/<int:status>")
    def raise_status(status):
        if status == 429:
            raise TooManyRequests(description=DETAIL, retry_after=17)
        abort(status, description=DETAIL)

    @app.post("/unexpected")
    def unexpected():
        raise RuntimeError(DETAIL)

    @app.post("/returned")
    def returned():
        return jsonify(error=DETAIL, code="probe_error"), 422, {
            "Cache-Control": "public, max-age=600", "ETag": '"old-body"',
        }

    @app.get("/marked-data")
    def marked_data():
        abort(403, description=DETAIL)

    marked_data.is_data_route = True

    bp = Blueprint("error_probe", __name__, url_prefix="/clinic/api/probe")

    @bp.post("/conflict")
    def conflict():
        abort(409)

    @bp.errorhandler(HTTPException)
    def problem(error):
        return jsonify(PROBLEM), error.code, {"Content-Type": "application/problem+json"}

    app.register_blueprint(bp)
    register_error_pages(app)
    return app.test_client()


def _assert_page(response, status: int, *, view: str = "page") -> str:
    assert response.status_code == status
    assert response.mimetype == "text/html"
    assert response.headers["Cache-Control"] == "no-store"
    assert "Accept" in response.vary
    body = response.get_data(as_text=True)
    reference = response.headers["X-Request-ID"]
    assert re.fullmatch(r"[0-9a-f]{32}", reference)
    assert reference != SPOOFED_ID
    assert "Referenz:" in body and reference in body
    assert f'data-error-view="{view}"' in body
    assert f"Fehler {status}" in body
    assert "Ploudrli" in body
    assert 'data-testid="clinic-header"' in body
    assert "data-user-menu-toggle" not in body
    assert len(re.findall(r"<a\b", body, flags=re.IGNORECASE)) == 1
    assert not re.search(r"<(?:script|style)\b|\sstyle\s*=", body, flags=re.IGNORECASE)
    assert DETAIL not in body and SPOOFED_ID not in body and "Traceback" not in body
    return body


@pytest.mark.parametrize("status", [400, 401, 403, 404, 405, 409, 410, 413, 422, 429, 500, 502, 503, 504])
def test_status_negotiates_html_and_json(client, status):
    html = client.post(f"/raise/{status}", data={"field": "value"},
                       headers={"Accept": "application/json;q=0.2, text/html;q=0.9"})
    body = _assert_page(html, status, view="minimal" if status >= 500 else "page")
    data = client.post(f"/raise/{status}", headers=JSON)
    assert data.status_code == status
    assert data.mimetype == "application/json"
    payload = data.get_json()
    assert payload["error"]
    assert DETAIL not in data.get_data(as_text=True)
    assert data.headers["Cache-Control"] == "no-store"
    assert "Accept" in data.vary
    if status == 429:
        assert html.headers["Retry-After"] == data.headers["Retry-After"] == "17"
        assert "17 Sekunden" in body
    if status == 413:
        limit_mb = upstream_app.config["MAX_CONTENT_LENGTH"] / (1024 * 1024)
        assert payload == {
            "error": payload["error"], "code": "file_too_large_max",
            "max_size_mb": limit_mb, "effective_limit_mb": limit_mb, "audio_only_mode": False,
        }


@pytest.mark.parametrize("path", ["/api/missing-error-probe", "/clinic/api/missing-error-probe"])
def test_unmatched_api_path_stays_json(client, path):
    response = client.get(path, headers=HTML)
    assert response.status_code == 404
    assert response.mimetype == "application/json"
    assert response.get_json()["error"]
    assert response.headers["Cache-Control"] == "no-store"


def test_blueprint_problem_response_keeps_precedence(client):
    response = client.post("/clinic/api/probe/conflict", headers=HTML)
    assert response.status_code == 409
    assert response.mimetype == "application/problem+json"
    assert response.get_json() == PROBLEM
    assert response.headers["Cache-Control"] == "no-store"


def test_returned_json_becomes_html_for_forms_but_not_json_requests(client):
    form = client.post("/returned", headers=HTML, data={"field": "value"})
    _assert_page(form, 422)
    assert "ETag" not in form.headers
    data = client.post("/returned", headers=HTML, json={"field": "value"})
    assert data.status_code == 422
    assert data.mimetype == "application/json"
    assert data.get_json() == {"error": DETAIL, "code": "probe_error"}
    assert data.headers["Cache-Control"] == "no-store"
    assert data.headers["ETag"] == '"old-body"'


def test_problem_accept_and_marked_data_route(client):
    for response in (
        client.post("/raise/403", headers={"Accept": "application/problem+json"}),
        client.get("/marked-data", headers=HTML),
    ):
        assert response.status_code == 403
        assert response.get_json()["error"]


def test_routing_405_keeps_allow_header(client):
    response = client.delete("/protected", headers=HTML)
    _assert_page(response, 405)
    assert {"GET", "HEAD", "POST"} <= set(response.allow)


@pytest.mark.parametrize("method", ["GET", "HEAD"])
def test_unauthenticated_navigation_redirects_with_local_next(client, method):
    response = client.open("/protected?next=//untrusted.invalid&private=not-for-login",
                           method=method, headers={**HTML, "Referer": "https://untrusted.invalid/"})
    assert response.status_code == 302
    location = urlsplit(response.headers["Location"])
    assert (location.scheme, location.netloc, location.path) == ("", "", "/login")
    assert parse_qs(location.query) == {"next": ["/protected"]}
    assert response.headers["Cache-Control"] == "no-store"
    if method == "HEAD":
        assert response.data == b""


def test_unauthenticated_form_and_json_do_not_redirect(client):
    form = client.post("/protected", headers=HTML, data={"field": "value"})
    _assert_page(form, 401)
    assert "Location" not in form.headers
    data = client.get("/protected", headers=JSON)
    assert data.status_code == 401
    assert data.get_json()["code"] == "authentication_required"
    assert "WWW-Authenticate" not in data.headers
    assert "Location" not in data.headers


@pytest.mark.parametrize(("headers", "action", "label"), [
    ({"Referer": "http://localhost/account?private=hidden"}, "/account", "Zurück zur vorherigen Seite"),
    ({"Referer": "https://untrusted.invalid/account"}, "/", "Zur Startseite"),
    ({"User-Agent": "Mobile", "Referer": "http://localhost/account"}, "/#/neu", "Zur Aufnahme"),
])
def test_recovery_action_is_local_and_suited_to_device(client, headers, action, label):
    body = _assert_page(client.get("/missing-error-probe", headers={**HTML, **headers}), 404)
    assert f'href="{action}">{label}</a>' in body
    assert "private=hidden" not in body and "untrusted.invalid" not in body


def test_unhandled_exception_uses_minimal_page_with_header_and_logs_generated_reference(client, caplog):
    @client.application.context_processor
    def unavailable_shell():
        pytest.fail("The minimal 5xx page must not load app context processors")

    html = client.post("/unexpected", headers={**HTML, "X-Request-ID": SPOOFED_ID})
    body = _assert_page(html, 500, view="minimal")
    assert "Ob Ihre letzte Änderung gespeichert wurde, ist unklar" in body
    assert DETAIL not in caplog.text
    assert html.headers["X-Request-ID"] in caplog.text
    data = client.post("/unexpected", headers={**JSON, "X-Request-ID": SPOOFED_ID})
    assert data.status_code == 500
    assert data.get_json()["error"]
    assert DETAIL not in data.get_data(as_text=True)
    assert data.headers["Cache-Control"] == "no-store"
    reference = data.headers["X-Request-ID"]
    assert re.fullmatch(r"[0-9a-f]{32}", reference)
    assert reference not in {SPOOFED_ID, html.headers["X-Request-ID"]}
    assert reference in caplog.text


def test_theme_defaults_use_page_context_but_not_on_minimal_errors(client):
    @client.application.context_processor
    def configured_theme():
        return {'theme_defaults': {'colorScheme': 'amber', 'uiTheme': 'default'},
                'account_theme': {'dark': True, 'scheme': 'teal', 'ui_theme': 'cards'}}

    page = _assert_page(client.get('/missing-error-probe', headers=HTML), 404)
    minimal = _assert_page(client.post('/unexpected', headers=HTML), 500, view='minimal')

    for body, expected in ((page, {'colorScheme': 'amber', 'uiTheme': 'default'}),
                           (minimal, {'colorScheme': 'emerald', 'uiTheme': 'cards'})):
        match = re.search(r"<meta name=\"speakr-theme-defaults\" content='([^']+)'>", body)
        assert match is not None
        assert json.loads(match[1]) == expected


def test_failed_primary_template_uses_minimal_template(client, monkeypatch, caplog):
    env = client.application.jinja_env
    get_template = env.get_template

    def without_primary(name, *args, **kwargs):
        if name == "errors/page.html":
            raise TemplateNotFound(name, message=DETAIL)
        return get_template(name, *args, **kwargs)

    monkeypatch.setattr(env, "get_template", without_primary)
    response = client.get("/missing-error-probe", headers=HTML)
    _assert_page(response, 404, view="minimal")
    assert response.headers["X-Request-ID"] in caplog.text


def test_both_broken_templates_keep_safe_error_response(client, monkeypatch):
    def unavailable(*args, **kwargs):
        raise RuntimeError(DETAIL)

    monkeypatch.setattr(client.application.jinja_env, 'get_template', unavailable)
    response = client.get('/missing-error-probe', headers=HTML)
    assert response.status_code == 404
    assert response.headers['Cache-Control'] == 'no-store'
    body = response.get_data(as_text=True)
    assert DETAIL not in body and response.headers['X-Request-ID'] in body
    assert '<a href="/">Zur Startseite</a>' in body


@pytest.mark.parametrize("clinic_mode", ["0", "1"], ids=["upstream", "clinic"])
def test_real_app_startup_respects_clinic_mode(tmp_path, clinic_mode):
    # A fresh interpreter exercises the one-time registration without changing the suite app.
    script = """
import os
from urllib.parse import parse_qs, urlsplit
from src.app import app

client = app.test_client()
html = {'Accept': 'text/html'}
missing = client.get('/missing-error-probe', headers=html)
api = client.get('/api/missing-error-probe', headers=html)
protected = client.get('/account?private=not-for-login', headers=html)
assert missing.status_code == api.status_code == 404
assert protected.status_code == 302, protected.status_code
login = urlsplit(protected.headers['Location'])
assert login.path == '/login', login
assert missing.headers['X-Content-Type-Options'] == 'nosniff'
assert missing.headers['Content-Security-Policy'] == "default-src 'self'"
assert 'noindex' in missing.headers['X-Robots-Tag']
if os.environ['CLINIC_MODE'] == '1':
    assert b'Ploudrli' in missing.data and b'Referenz:' in missing.data
    assert missing.headers['X-Request-ID'].encode() in missing.data
    assert missing.headers['Cache-Control'] == api.headers['Cache-Control'] == 'no-store'
    assert api.is_json and api.get_json()['error']
    assert parse_qs(login.query) == {'next': ['/account']}, login
    form = client.get(protected.headers['Location'], headers=html)
    assert b'action="/login?next=/account"' in form.data
    assert b'action="/login?next=/fall"' in client.get('/login?next=/fall', headers=html).data
    for unsafe in ('//foreign.invalid', '/%2Fforeign.invalid', '/not-a-route', '/login'):
        form = client.get('/login', query_string={'next': unsafe}, headers=html)
        assert b'action="/login"' in form.data
        assert b'action="/login?next=' not in form.data
    start = client.get('/?user=synthetic&private=not-for-login', headers=html)
    assert parse_qs(urlsplit(start.headers['Location']).query) == {'next': ['/?user=synthetic']}
    csrf = client.post('/login', headers=html, data={'username': 'synthetic'})
    assert csrf.status_code == 400, csrf.status_code
    assert b'Formular nicht gesendet' in csrf.data
    assert b'Es wurde nichts gespeichert' in csrf.data
    assert b'CSRF token' not in csrf.data
    for headers in (html, {'Accept': 'application/json'}):
        stale = app.test_client()
        with stale.session_transaction() as state:
            state['_user_id'] = '2147483647:1'
        response = stale.post('/change_password', headers=headers)
        if headers == html:
            assert response.status_code == 302 and response.location == '/login', response.status_code
            assert 'Bitte melde dich erneut an.' in stale.get(response.location).get_data(as_text=True)
        else:
            assert response.status_code == 401
            assert response.json['code'] == 'authentication_required'
            assert response.headers['WWW-Authenticate'] == 'Bearer'
        with stale.session_transaction() as state:
            assert '_user_id' not in state
else:
    assert b'<h1>Not Found</h1>' in missing.data
    assert api.mimetype == 'text/html' and not api.is_json
    assert 'X-Request-ID' not in missing.headers
    assert missing.headers.get('Cache-Control') != 'no-store'
    assert parse_qs(login.query) == {'next': ['/account?private=not-for-login']}, login
"""
    env = {
        **os.environ,
        "CLINIC_MODE": clinic_mode,
        "CLINIC_WEB_ONLY": "0",
        "SPEAKR_SKIP_BACKGROUND_TASKS": "true",
        "RATELIMIT_ENABLED": "false",
        "SECURITY_HEADERS_ENABLED": "true",
        "CONTENT_SECURITY_POLICY": "default-src 'self'",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'errors.db'}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
    }
    result = subprocess.run([sys.executable, "-c", script], cwd=ROOT, env=env,
                            capture_output=True, text=True, timeout=60, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
