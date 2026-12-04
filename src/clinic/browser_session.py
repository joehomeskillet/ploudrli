"""Keep authenticated Flask sessions in the shared application database."""

from contextlib import contextmanager
from hashlib import sha256
from secrets import token_urlsafe
from sqlite3 import SQLITE_BUSY, SQLITE_LOCKED
from time import time

from flask import current_app, session
from flask.sessions import SecureCookieSession, SecureCookieSessionInterface
from sqlalchemy import delete, select, update
from sqlalchemy.exc import OperationalError

from src.clinic.session_limits import ABSOLUTE_TIMEOUT_SECONDS
from src.database import db
from src.services.session_policy import LAST_ACTIVITY_KEY


class ClinicBrowserSession(db.Model):
    __tablename__ = 'clinic_browser_session'
    id = db.Column(db.String(64), primary_key=True)
    expires_at = db.Column(db.BigInteger, nullable=False, index=True)
    payload = db.Column(db.Text, nullable=False)


class BrowserSession(SecureCookieSession):
    reference = None
    invalid_browser_session = False
    original = None


def _session_id(reference):
    return sha256(reference.encode()).hexdigest()


def server_session_payload(reference: str | None) -> dict | None:
    """Stored session for this sid, or None when the row is missing or expired.

    Same row and ``expires_at`` test as ``open_session``. Logout deletes the row;
    an in-flight audio body must see that on its next check.
    """
    if not isinstance(reference, str) or len(reference) != 43:
        return None
    with db.engine.connect() as conn:
        payload = conn.scalar(select(ClinicBrowserSession.payload).where(
            ClinicBrowserSession.id == _session_id(reference),
            ClinicBrowserSession.expires_at > int(time())))
    if not isinstance(payload, str) or not payload:
        return None
    loaded = current_app.session_interface.serializer.loads(payload)
    return loaded if isinstance(loaded, dict) else None


def _revoke(state):
    if state.reference is not None:
        with db.engine.begin() as conn:
            conn.execute(delete(ClinicBrowserSession).where(ClinicBrowserSession.id == _session_id(state.reference)))
        state.reference = None


def revoke_current():
    state = session._get_current_object()
    if isinstance(state, BrowserSession):
        _revoke(state)


@contextmanager
def _write_transaction(activity_only):
    with db.engine.connect() as conn:
        busy_timeout = None
        try:
            with conn.begin():
                if conn.dialect.name == 'sqlite':
                    if activity_only:
                        busy_timeout = conn.exec_driver_sql('PRAGMA busy_timeout').scalar_one()
                        conn.exec_driver_sql('PRAGMA busy_timeout = 0')
                    conn.exec_driver_sql('BEGIN IMMEDIATE')
                yield conn
        finally:
            if busy_timeout is not None and not conn.invalidated:
                conn.exec_driver_sql(f'PRAGMA busy_timeout = {int(busy_timeout)}')


class ClinicBrowserSessionInterface(SecureCookieSessionInterface):
    session_class = BrowserSession

    def open_session(self, app, request):
        cookie = super().open_session(app, request)
        if cookie is None:
            return None
        reference = cookie.get('sid')
        if reference is None and '_user_id' not in cookie:
            return cookie  # anonymous login, CSRF and flash state

        payload = None
        if isinstance(reference, str) and len(reference) == 43:
            with db.engine.connect() as conn:
                payload = conn.scalar(select(ClinicBrowserSession.payload).where(
                    ClinicBrowserSession.id == _session_id(reference), ClinicBrowserSession.expires_at > int(time())))
        if payload is None:
            state = self.session_class()
            state.invalid_browser_session = True
            return state
        state = self.session_class(self.serializer.loads(payload))
        state.reference = reference
        state.original = payload
        return state

    def save_session(self, app, state, response):
        if not state.get('_user_id'):
            _revoke(state)
            return super().save_session(app, state, response)
        response.vary.add('Cookie')
        if state.reference is not None:
            if state.modified:
                self._update(state)
            return  # the browser's reference stays stable until sign-in rotates it

        reference = token_urlsafe(32)
        now = int(time())
        with db.engine.begin() as conn:
            conn.execute(delete(ClinicBrowserSession).where(ClinicBrowserSession.expires_at <= now))
            conn.execute(ClinicBrowserSession.__table__.insert().values(
                id=_session_id(reference), expires_at=now + ABSOLUTE_TIMEOUT_SECONDS,
                payload=self.serializer.dumps(dict(state))))
        cookie = self.session_class({'sid': reference})
        cookie.modified = True
        return super().save_session(app, cookie, response)

    def _update(self, state):
        """Merge changed keys without resurrecting a revoked session."""
        row_id = ClinicBrowserSession.id == _session_id(state.reference)
        original = self.serializer.loads(state.original)
        changes = {key: value for key, value in state.items() if key not in original or original[key] != value}
        removed = original.keys() - state.keys()
        if not changes and not removed:
            return
        activity_only = not removed and changes.keys() == {LAST_ACTIVITY_KEY}
        try:
            with _write_transaction(activity_only) as conn:
                payload = conn.scalar(select(ClinicBrowserSession.payload).where(row_id).with_for_update())
                if payload is None:
                    return
                data = self.serializer.loads(payload)
                for key in removed:
                    data.pop(key, None)
                # A slower request must not move a concurrently renewed idle clock backwards.
                current_activity = data.get(LAST_ACTIVITY_KEY)
                if (LAST_ACTIVITY_KEY in changes and current_activity is not None
                        and current_activity != original.get(LAST_ACTIVITY_KEY)):
                    changes[LAST_ACTIVITY_KEY] = max(current_activity, changes[LAST_ACTIVITY_KEY])
                data.update(changes)
                conn.execute(update(ClinicBrowserSession).where(row_id).values(payload=self.serializer.dumps(data)))
        except OperationalError as error:
            error_code = getattr(error.orig, 'sqlite_errorcode', 0) & 0xff
            if not activity_only or error_code not in (SQLITE_BUSY, SQLITE_LOCKED):
                raise
            # A later request can renew from the last persisted clock.
