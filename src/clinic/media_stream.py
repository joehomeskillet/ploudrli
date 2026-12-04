"""Stop an in-flight audio body when the account or the session is no longer valid.

``send_file`` checks the session once, then the server reads the file to the end.
A disable, a revoked or expired server row, or the absolute or idle limit during
that read must end the body within one megabyte or a few seconds. An 8 KiB block
does not query the database. Playback itself does not renew the idle clock; a
recording that does is read from the server row.
"""

from __future__ import annotations

import time
from collections.abc import Iterable, Iterator

from flask import Response, current_app, session, stream_with_context
from flask_login import current_user

from src.database import db

# At most one account lookup per megabyte or per few seconds.
CHECK_BYTES = 1024 * 1024
CHECK_SECONDS = 3
_PIECE = 64 * 1024


def account_stream_allowed(user_id: int) -> bool:
    """Whether a new request from this browser would still be allowed to play.

    Same fields as ``clinic_session_matches`` and the clinic session guard
    (``src/api/auth.py``, ``src/services/session_policy.py``), read again so a
    commit from the account screen is visible. The server row for this sid is
    read again too. The cached user is not asked for ``get_id()``: that object
    belongs to the request that opened the file.
    """
    from src.clinic.opencloud_identity import admitted_session
    from src.models import User

    try:
        _end_read_snapshot()
        cookie = session.get('_user_id')
        if not cookie or not current_user.is_authenticated or not admitted_session():
            return False
        user = db.session.get(User, user_id)
        if user is None or cookie != user.get_id():
            return False
        if not _account_still_active(user):
            return False
        return _server_session_open()
    except Exception as exc:
        # Any failed check stops the body. Sending the rest would keep the audio going.
        current_app.logger.warning(f'audio stream account check failed: {type(exc).__name__}')
        return False


def _account_still_active(user) -> bool:
    """The account half of ``account_stream_allowed``, without the server row."""
    from src.clinic.identity import ClinicAccountPolicy

    signed_in_by_clinic = 'clinic_reauth_at' in session
    has_clinic = (
        signed_in_by_clinic
        or 'clinic_provider' in session
        or 'clinic_security_version' in session
    )
    if not has_clinic:
        return '_id' in session or session.get('_fresh') is not False
    policy = db.session.get(ClinicAccountPolicy, user.id)
    if policy is None:
        return not signed_in_by_clinic
    if policy.status != 'active':
        return False
    if (
        session.get('clinic_provider') == 'keycloak'
        and session.get('clinic_security_version') == policy.security_version
        and not policy.must_change_password
    ):
        return True
    return (
        session.get('clinic_security_version') == policy.security_version
        and session.get('clinic_provider') == 'local'
    )


def _server_session_open() -> bool:
    """The sid's row is present and inside the same limits as a new request."""
    from src.clinic.browser_session import server_session_payload

    state = session._get_current_object()
    stored = server_session_payload(getattr(state, 'reference', None))
    if stored is None:
        return False
    return _stored_limits_allow(stored)


def _stored_limits_allow(stored: dict) -> bool:
    """False when the stored session is past the absolute or idle limit.

    Activity is the later of the row and this request. A recording saves a
    newer clock on the row while playback is open, and that keeps the body
    going. This playback does not move the clock.
    """
    from src.services import session_policy

    authenticated_at = stored.get('clinic_reauth_at', session.get('clinic_reauth_at'))
    stored_last = stored.get(session_policy.LAST_ACTIVITY_KEY, authenticated_at)
    memory_last = session.get(session_policy.LAST_ACTIVITY_KEY)
    last = stored_last
    if isinstance(memory_last, (int, float)) and (
        not isinstance(stored_last, (int, float)) or memory_last > stored_last
    ):
        last = memory_last
    now = int(session_policy.time.time())
    minutes = session_policy.idle_timeout_minutes()
    return not session_policy.session_limits_expired(authenticated_at, last, now, minutes)


def guard_media_response(response: Response, user_id: int) -> Response:
    """Keep ``send_file`` headers and ranges; stop the body when the account ends.

    304 and other empty answers are unchanged. ``direct_passthrough`` is cleared
    so the server cannot hand the file descriptor to ``sendfile`` and skip the check.
    """
    if response.status_code not in (200, 206) or response.response is None:
        return response
    body = response.response
    response.direct_passthrough = False
    response.response = stream_with_context(_limited(body, int(user_id)))
    return response


def _end_read_snapshot() -> None:
    """Finish the request's read transaction so the next SELECT sees a newer commit."""
    if db.session.new or db.session.dirty or db.session.deleted:
        db.session.commit()
    else:
        db.session.rollback()


def _limited(body: Iterable[bytes], user_id: int) -> Iterator[bytes]:
    sent = 0
    last = time.monotonic()
    try:
        for raw in body:
            if not raw:
                continue
            offset = 0
            view = memoryview(raw)
            while offset < len(view):
                now = time.monotonic()
                if sent >= CHECK_BYTES or now - last >= CHECK_SECONDS:
                    if not account_stream_allowed(user_id):
                        current_app.logger.info(f'audio stream stopped for user {user_id}')
                        return
                    sent = 0
                    last = now
                step = min(_PIECE, len(view) - offset)
                yield bytes(view[offset:offset + step])
                sent += step
                offset += step
    finally:
        close = getattr(body, 'close', None)
        if close is not None:
            close()
