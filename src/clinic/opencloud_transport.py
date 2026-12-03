"""Same-origin, server-side transport for the current user's OpenCloud resources."""
from contextlib import contextmanager
from urllib.parse import quote, unquote, urlsplit

import requests
from werkzeug.exceptions import HTTPException


class CloudError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def invalid_response():
    return CloudError(502, 'CLOUD_RESPONSE', 'OpenCloud hat eine unerwartete Antwort geliefert.')


def denied():
    return CloudError(403, 'TARGET_UNAVAILABLE', 'Dieser Zielordner ist nicht verfügbar.')


def connection_error():
    return CloudError(503, 'CLOUD_OFFLINE', 'OpenCloud ist gerade nicht erreichbar.')


def checked_status(status, allowed):
    if status in allowed:
        return
    if status == 401:
        raise CloudError(401, 'CLOUD_REAUTH', 'Melde dich erneut bei OpenCloud an.')
    if status in (403, 404):
        raise denied()
    if status in (409, 412, 423):
        raise CloudError(409, 'NAME_CONFLICT', 'Der Dateiname ist bereits belegt.')
    if status == 429 or status >= 500:
        raise connection_error()
    raise invalid_response()


def segment(value):
    if (not isinstance(value, str) or not value or value in ('.', '..') or '/' in value
            or '\\' in value or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise invalid_response()
    return value


def encode_path(parts):
    return '/' + '/'.join(quote(segment(s), safe='') for s in parts)


def local_url(origin, value):
    """Accept an absolute local path or exactly this origin, never userinfo or redirects."""
    if not isinstance(value, str) or not value or any(ord(c) < 32 for c in value):
        raise invalid_response()
    try:
        u = urlsplit(value)
    except ValueError:
        raise invalid_response() from None
    if u.fragment or value.startswith('//') or '\\' in value or u.username is not None or u.password is not None:
        raise invalid_response()
    if u.scheme or u.netloc:
        configured = urlsplit(origin)
        if u.scheme != 'https' or u.netloc != configured.netloc:
            raise invalid_response()
    if not u.path.startswith('/') or '//' in u.path:
        raise invalid_response()
    return u


def path_parts(origin, href):
    parsed = local_url(origin, href)
    if parsed.query:
        raise invalid_response()
    try:
        return tuple(segment(unquote(s, errors='strict')) for s in parsed.path.strip('/').split('/'))
    except UnicodeError:
        raise invalid_response() from None


class Client:
    def __init__(self, origin, session):
        self.origin, self.session = origin, session

    def request(self, method, path, allowed=(200,), **kwargs):
        parsed = local_url(self.origin, path)
        if not parsed.path.startswith(('/dav/spaces/', '/graph/')):
            raise invalid_response()
        url = self.origin + parsed.path + (('?' + parsed.query) if parsed.query else '')
        try:
            response = self.session.request(method, url, timeout=(5, 25), allow_redirects=False, **kwargs)
        except requests.RequestException:
            raise connection_error() from None
        if response.status_code not in allowed:
            response.close()
            checked_status(response.status_code, allowed)
        return response


@contextmanager
def connect():
    from src.clinic import opencloud_settings
    from src.clinic.opencloud_connection import user_token
    if not opencloud_settings.enabled():
        raise CloudError(503, 'CLOUD_DISABLED', 'Der OpenCloud-Export ist deaktiviert.')
    try:
        token = user_token()
    except HTTPException as exc:
        checked_status(exc.code, ())
        raise
    with requests.Session() as session:
        session.trust_env = False
        session.verify = opencloud_settings.ca_bundle()
        session.headers['Authorization'] = 'Bearer ' + token
        yield Client(opencloud_settings.base_url(), session)
