"""Clinic-only error negotiation and recovery pages."""

from html import escape
import re
from urllib.parse import quote, unquote, urlencode, urlsplit
from uuid import uuid4

from flask import current_app, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.exceptions import HTTPException, InternalServerError
from werkzeug.routing import RequestRedirect

from src.config import ui_themes
from src.utils.localization import api_error
from src.utils.security import is_safe_url

_READ = {'GET', 'HEAD'}
_MOBILE = re.compile(r'Android|iPhone|iPad|iPod|Mobile|Tablet', re.IGNORECASE)
_DATA_PREFIXES = ('/api/', '/clinic/api/', '/recording/', '/audio/', '/upload/',
                  '/status/', '/speakers/', '/admin/')
_DATA_PATHS = {'/api', '/clinic/api', '/recordings', '/save', '/upload', '/speakers'}
_START_HINTS = (('user', 120), ('pool', 36))
_PREVIOUS_PAGES = {'recordings.index', 'auth.account', 'admin.admin', 'admin.group_management'}
_MESSAGES = {
    400: ('Eingaben prüfen', 'Die Anfrage war ungültig. Prüfen Sie Ihre Eingaben.'),
    401: ('Anmeldung erforderlich', 'Melden Sie sich an, bevor Sie die Aktion erneut ausführen.'),
    403: ('Kein Zugriff', 'Sie dürfen diese Aktion nicht ausführen. Wenden Sie sich bei Fragen an die Verwaltung.'),
    404: ('Seite nicht gefunden', 'Diese Seite ist nicht verfügbar. Prüfen Sie die Adresse.'),
    405: ('Aktion hier nicht möglich', 'Öffnen Sie die gewünschte Seite über die Navigation.'),
    409: ('Stand hat sich geändert', 'Prüfen Sie den aktuellen Stand, bevor Sie Ihre Änderung wiederholen.'),
    413: ('Datei oder Eingabe zu gross', 'Verkleinern Sie die Datei oder teilen Sie die Eingabe auf.'),
    422: ('Eingaben prüfen', 'Mindestens eine Eingabe wurde nicht angenommen. Prüfen Sie Ihre Angaben.'),
    429: ('Bitte kurz warten', 'Es gab zu viele Anfragen. Versuchen Sie es in einem Moment erneut.'),
    500: ('Aktion fehlgeschlagen', 'Die Aktion konnte nicht abgeschlossen werden. Nennen Sie bei einer Meldung die Referenz unten.'),
    502: ('Dienst antwortet nicht', 'Die Anwendung hat keine gültige Antwort erhalten. Versuchen Sie es später erneut.'),
    503: ('Vorübergehend nicht verfügbar', 'Die Anwendung ist gerade nicht bereit. Versuchen Sie es später erneut.'),
}


def wants_json() -> bool:
    view = current_app.view_functions.get(request.endpoint)
    seen = set()
    while view is not None and id(view) not in seen:
        if getattr(view, 'is_data_route', False):
            return True
        seen.add(id(view))
        view = getattr(view, '__wrapped__', None)
    if (request.path in _DATA_PATHS or request.path.startswith(_DATA_PREFIXES)
            or request.blueprint == 'recording_sessions' or request.is_json
            or request.headers.get('X-Requested-With') == 'XMLHttpRequest'):
        return True
    return request.accept_mimetypes.best_match(
        ('text/html', 'application/json', 'application/problem+json')
    ) in {'application/json', 'application/problem+json'}


def _request_id() -> str:
    if 'clinic_error_id' not in g:
        g.clinic_error_id = uuid4().hex
    return g.clinic_error_id


def _previous_page() -> str | None:
    try:
        parts = urlsplit(request.referrer or '')
        path = parts.path
        if (parts.scheme != request.scheme or parts.netloc != request.host
                or len(path) > 500 or not is_safe_url(path) or path == request.path):
            return None
        adapter = current_app.url_map.bind_to_environ(request.environ)
        endpoint, _ = adapter.match(path, method='GET')
    except (HTTPException, ValueError):
        return None
    if endpoint in _PREVIOUS_PAGES and not _route_disabled(endpoint):
        return path
    return None


def _route_disabled(endpoint: str) -> bool:
    from src.clinic.config import feature_locked
    from src.clinic.route_policy import DISABLED, ROUTE_POLICY

    rule = ROUTE_POLICY.get(endpoint)
    return bool(rule and rule.kind == DISABLED and feature_locked(rule.feature or ''))


def _render(status: int) -> str:
    reference = _request_id()
    server_error = status >= 500
    title, message = _MESSAGES.get(status, _MESSAGES[500 if server_error else 400])
    if status == 400 and g.get('clinic_csrf_error'):
        title = 'Formular nicht gesendet'
        message = 'Öffnen Sie das Formular neu und prüfen Sie Ihre Eingaben.'
    if status == 429:
        wait = g.get('clinic_retry_after', '')
        if wait.isascii() and wait.isdecimal() and len(wait) <= 4 and 0 < int(wait) <= 3600:
            message = f'Es gab zu viele Anfragen. Versuchen Sie es in {int(wait)} Sekunden erneut.'
    note = ''
    if request.method not in _READ:
        if server_error:
            note = 'Ob Ihre letzte Änderung gespeichert wurde, ist unklar. Prüfen Sie den Stand, bevor Sie sie wiederholen.'
        elif g.get('clinic_csrf_error'):
            note = 'Es wurde nichts gespeichert.'
    start = url_for('recordings.index')
    if request.headers.get('Sec-CH-UA-Mobile') == '?1' or _MOBILE.search(request.user_agent.string):
        href, label = start + '#/neu', 'Zur Aufnahme'
    elif status == 401 and request.endpoint != 'auth.login':
        href, label = url_for('auth.login'), 'Anmelden'
    elif not server_error and (previous := _previous_page()):
        href, label = previous, 'Zurück zur vorherigen Seite'
    else:
        href, label = start, 'Zur Startseite'
    view = dict(status=status, title=title, message=message, note=note,
                request_id=reference, action_href=href, action_label=label,
                assets=url_for('static', filename=''),
                error_theme_defaults={'colorScheme': ui_themes.NEW_USER_COLOR_SCHEME,
                                      'uiTheme': ui_themes.NEW_USER_THEME})
    # The minimal fallback is rendered without context processors (they may be
    # the failure), so it gets the versioned stylesheet URL's value directly.
    from src.app import _app_version
    from src.clinic.asset_version import clinic_asset_version
    from src.clinic.config import clinic_mode_enabled
    view['app_version'] = (clinic_asset_version(_app_version, current_app.static_folder)
                           if clinic_mode_enabled() else _app_version)
    if not server_error:
        try:
            return render_template('errors/page.html', **view)
        except Exception:
            current_app.logger.error('clinic_error_page_failed request_id=%s', reference)
    try:
        return current_app.jinja_env.get_template('errors/minimal.html').render(**view)
    except Exception:
        current_app.logger.error('clinic_error_fallback_failed request_id=%s', reference)
        return ('<!doctype html><html lang="de-CH"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width, initial-scale=1">'
                f'<title>{escape(title)} · Ploudrli</title><main><h1>{escape(title)}</h1>'
                f'<p>{escape(message)}</p><p>{escape(note)}</p>'
                f'<p><a href="{escape(href)}">{escape(label)}</a></p></main>'
                f'<footer>Fehler {status} · Referenz: {reference}</footer></html>')


def _safe_login_next(value: str | None) -> str | None:
    if not is_safe_url(value):
        return None
    path = unquote(value)
    if not is_safe_url(path) or any(char in path for char in '?#') or len(path) > 500:
        return None
    root = request.script_root
    if root and not path.startswith(root + '/'):
        return None
    try:
        adapter = current_app.url_map.bind_to_environ(request.environ)
        endpoint, _ = adapter.match(path[len(root):], method='GET')
    except (HTTPException, ValueError):
        return None
    return value if endpoint != 'auth.login' and not _route_disabled(endpoint) else None


def _finish_error(response):
    """Also cover errors returned directly by views and request guards."""
    status = response.status_code
    if not 400 <= status <= 599:
        return response
    if not response.cache_control.no_store:
        response.headers['Cache-Control'] = 'no-store'
    response.vary.add('Accept')
    as_json = wants_json()
    if as_json and response.mimetype != 'text/html':
        return response
    reference = _request_id()
    if as_json:
        title, _ = _MESSAGES.get(status, _MESSAGES[500 if status >= 500 else 400])
        body = current_app.json.dumps({'error': title})
    elif status == 401 and request.method in _READ and request.endpoint != 'auth.login':
        path = quote(request.path, safe='/')
        root = url_for('recordings.index')
        target = _safe_login_next(request.script_root + path) or root
        if request.endpoint == 'recordings.index' and target == root:
            hints = {key: values[0] for key, limit in _START_HINTS
                     if len(values := request.args.getlist(key)) == 1 and 0 < len(values[0]) <= limit}
            if hints:
                target += '?' + urlencode(hints)
        login = redirect(url_for('auth.login', next=target))
        response.status_code = login.status_code
        response.headers['Location'] = login.headers['Location']
        body = ''
    else:
        g.clinic_retry_after = response.headers.get('Retry-After', '')
        body = _render(status)
    response.direct_passthrough = False
    response.set_data(body)
    response.content_type = 'application/json' if as_json else 'text/html; charset=utf-8'
    for header in ('Content-Encoding', 'Content-Disposition', 'ETag', 'Last-Modified'):
        response.headers.pop(header, None)
    # On 416, Content-Range describes the requested resource even after body replacement.
    if status != 416:
        response.headers.pop('Content-Range', None)
    response.headers['X-Request-ID'] = reference
    return response


def _http_error(error):
    if isinstance(error, RequestRedirect):
        return error
    return error.get_response()


def _unexpected_error(error):
    current_app.logger.error('clinic_unhandled_error class=%s request_id=%s',
                             type(error).__name__, _request_id())
    response = _http_error(InternalServerError())
    response.headers['X-Request-ID'] = _request_id()
    return response


def _unauthorized():
    if session.get('_user_id'):
        # The user loader refused the stored sign-in (account gone or session
        # version changed): drop it and ask the browser to sign in again.
        from src.api.auth import expire_clinic_session
        g.clinic_session_expired = True
        return expire_clinic_session()
    if wants_json():
        headers = {'WWW-Authenticate': 'Bearer'} if g.get('clinic_session_expired') else {}
        return jsonify(api_error('authentication_required')), 401, headers
    return '', 401


def register_error_pages(app):
    app.register_error_handler(HTTPException, _http_error)
    app.register_error_handler(Exception, _unexpected_error)
    app.login_manager.unauthorized_handler(_unauthorized)
    app.add_template_global(_safe_login_next, 'clinic_safe_login_next')
    app.after_request(_finish_error)
