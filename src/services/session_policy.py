"""Session idle timeout, and the warning about a session cookie without Secure.

**Idle timeout.** With session_idle_timeout_minutes (SESSION_IDLE_TIMEOUT_MINUTES)
above 0, a browser session ends when no request of the user arrived for that
many minutes: the next request is treated as signed out, and the user signs in
again. The default is 15 minutes. A setting of 0 disables only the idle
limit. The eight-hour limit still applies from sign-in.

* API tokens are not affected: a request without a browser session is not
  looked at.
* The requests a page sends by itself (PASSIVE_PATHS: the notification count,
  the job queue status, the CSRF token refresh) are answered while the session
  is valid and do not count as activity, so an open tab left alone does time
  out.
* The remember-me cookie is not accepted while a timeout is set. It would sign
  the user in again right after the timeout.

**Cookie warning.** SESSION_COOKIE_SECURE defaults to false so that a plain
http installation works. When Ploudrli is reached over HTTPS, or APP_BASE_URL is
an https address, while the cookie is not marked Secure, a warning is logged:
once at startup for APP_BASE_URL, and once per process for the first HTTPS
request. The default is not changed.
"""

import logging
import time

from flask import after_this_request, current_app, request, session
from flask_login import current_user
from flask_login.utils import decode_cookie

logger = logging.getLogger(__name__)

LAST_ACTIVITY_KEY = '_last_activity'
ABSOLUTE_TIMEOUT_SECONDS = 8 * 60 * 60
# The stored time is renewed at most this often, so that most responses do
# not carry a new session cookie.
RENEW_AFTER_SECONDS = 30
PASSIVE_PATHS = frozenset({
    '/api/notifications/count',
    '/api/recordings/job-queue-status',
    '/api/csrf-token',
})
UPLOAD_ENDPOINTS = frozenset({
    'recordings.upload_file', 'recording_sessions.upload_chunk',
    'recording_sessions.finalize_session', 'recording_sessions.finalize_sliced_upload',
})

_https_cookie_warned = False


def enforce_clinic_session():
    """Reject obsolete browser credentials before the guard resolves an actor."""
    if not request.endpoint or request.endpoint == 'static':
        return None
    if getattr(session, 'invalid_browser_session', False):
        from src.api.auth import expire_clinic_session
        return expire_clinic_session()
    user_id = session.get('_user_id')
    if user_id:
        from src.clinic.opencloud_identity import admitted_session
        if not admitted_session():
            from src.api.auth import expire_clinic_session
            return expire_clinic_session()
    remember_name = current_app.config.get('REMEMBER_COOKIE_NAME', 'remember_token')
    remember = request.cookies.get(remember_name)
    if remember is not None:
        # Prevent Flask-Login from falling back to this cookie in this request.
        session['_remember'] = 'clear'
    signed_in_by_clinic = 'clinic_reauth_at' in session
    if signed_in_by_clinic or 'clinic_provider' in session or 'clinic_security_version' in session:
        from src.api.auth import clinic_session_matches
        from src.clinic.identity import ClinicAccountPolicy
        from src.database import db

        if current_user.is_authenticated and user_id == current_user.get_id():
            policy = db.session.get(ClinicAccountPolicy, current_user.id)
            # A direct login can carry provider/version metadata without an
            # enrolled policy. A clinic sign-in always records the auth time.
            if policy is None and not signed_in_by_clinic:
                return None
            if (policy and session.get('clinic_provider') == 'keycloak'
                    and session.get('clinic_security_version') == policy.security_version
                    and policy.status == 'active' and not policy.must_change_password):
                return None
            if policy and clinic_session_matches(policy):
                return None
    else:
        # Flask-Login restores _user_id and _fresh from a remember cookie but
        # only a direct login sets _id. Leave ordinary sessions and CSRF alone.
        if user_id and ('_id' in session or session.get('_fresh') is not False):
            return None
        if remember is None or decode_cookie(remember) is None:
            return None

    from src.api.auth import expire_clinic_session
    return expire_clinic_session()


def idle_timeout_minutes():
    """session_idle_timeout_minutes; 0 or less means no idle timeout."""
    from src.models import SystemSetting
    from src.utils.system_settings import ENV_BACKED_SETTINGS, env_fallback
    env_var, default = ENV_BACKED_SETTINGS['session_idle_timeout_minutes'][:2]
    fallback = env_fallback(env_var, default)
    try:
        value = SystemSetting.get_setting('session_idle_timeout_minutes', fallback)
        return max(0, int(fallback if value is None else value))
    except Exception:
        return max(0, int(fallback or 0))


def session_limits_expired(authenticated_at: object, last_activity: object, now: int, minutes: int) -> bool:
    """Whether this browser session is past the absolute or idle limit.

    Shared with an in-flight audio body so the two decisions cannot drift.
    No write and no sign-out. ``minutes`` is ``idle_timeout_minutes()``.
    """
    absolute_expired = (
        isinstance(authenticated_at, (int, float))
        and now - authenticated_at >= ABSOLUTE_TIMEOUT_SECONDS)
    idle_expired = (
        minutes > 0 and isinstance(last_activity, (int, float))
        and now - last_activity >= minutes * 60)
    return absolute_expired or idle_expired


def record_media_activity():
    """Record authenticated audio capture or transfer as browser activity."""
    _record_activity(int(time.time()), session.get(LAST_ACTIVITY_KEY))


def _record_activity(now, last):
    if not isinstance(last, (int, float)) or now - last >= RENEW_AFTER_SECONDS:
        session[LAST_ACTIVITY_KEY] = now


def _enforce_idle_timeout():
    if not request.endpoint or request.endpoint == 'static':
        return
    has_session = bool(session.get('_user_id'))
    if not has_session:
        return  # a token request or an anonymous one: the setting is not read

    now = int(time.time())
    authenticated_at = session.get('clinic_reauth_at')
    last = session.get(LAST_ACTIVITY_KEY, authenticated_at)
    minutes = idle_timeout_minutes()
    if session_limits_expired(authenticated_at, last, now, minutes):
        from src.api.auth import expire_clinic_session

        return expire_clinic_session()
    if minutes <= 0:
        return
    if request.endpoint in UPLOAD_ENDPOINTS:
        # A request admitted before expiry can finish transferring or ingesting.
        # Renew at completion so the next slice gets a full idle window.
        @after_this_request
        def record_upload_activity(response):
            if 200 <= response.status_code < 300 and session.get('_user_id'):
                record_media_activity()
            return response

    if request.endpoint == 'auth.media_activity':
        return  # the view renews only after CSRF validation
    if request.endpoint == 'clinic_history.review_lease' and request.view_args.get('operation') == 'renew':
        return
    if request.path in PASSIVE_PATHS and last is not None:
        return
    _record_activity(now, last)


def _warn_https_without_secure_cookie():
    global _https_cookie_warned
    if _https_cookie_warned:
        return
    from flask import current_app
    if current_app.config.get('SESSION_COOKIE_SECURE'):
        _https_cookie_warned = True
        return
    if request.is_secure:
        _https_cookie_warned = True
        logger.warning(
            "This request arrived over HTTPS, but the session cookie is not marked Secure. "
            "Set SESSION_COOKIE_SECURE=true so that the cookie is never sent over plain http.")


def secure_cookie_startup_warning(config, base_url):
    """The warning for an https APP_BASE_URL with SESSION_COOKIE_SECURE off, or None."""
    from urllib.parse import urlparse
    if config.get('SESSION_COOKIE_SECURE') or not base_url:
        return None
    if urlparse(base_url).scheme.lower() != 'https':
        return None
    return ("APP_BASE_URL is an https address, but the session cookie is not marked Secure. "
            "Set SESSION_COOKIE_SECURE=true so that the cookie is never sent over plain http.")


def init_app(app):
    """Register the hooks. The idle check runs before every other request hook."""
    hooks = app.before_request_funcs.setdefault(None, [])
    if _enforce_idle_timeout not in hooks:
        hooks.insert(0, _enforce_idle_timeout)
    if _warn_https_without_secure_cookie not in hooks:
        hooks.append(_warn_https_without_secure_cookie)
    from src.config.app_config import get_app_base_url
    warning = secure_cookie_startup_warning(app.config, get_app_base_url())
    if warning:
        app.logger.warning(warning)
