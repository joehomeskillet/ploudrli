"""Keep authenticated Flask sessions in the shared application database."""

from hashlib import sha256
from secrets import token_urlsafe
from time import time

from flask import session
from flask.sessions import SecureCookieSession, SecureCookieSessionInterface
from sqlalchemy import delete, select, update

from src.database import db
from src.services.session_policy import ABSOLUTE_TIMEOUT_SECONDS, LAST_ACTIVITY_KEY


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


def _revoke(state):
    if state.reference is not None:
        with db.engine.begin() as conn:
            conn.execute(delete(ClinicBrowserSession).where(ClinicBrowserSession.id == _session_id(state.reference)))
        state.reference = None


def revoke_current():
    state = session._get_current_object()
    if isinstance(state, BrowserSession):
        _revoke(state)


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
        with db.engine.begin() as conn:
            if conn.dialect.name == 'sqlite':
                conn.exec_driver_sql('BEGIN IMMEDIATE')
            payload = conn.scalar(select(ClinicBrowserSession.payload).where(row_id).with_for_update())
            if payload is None:
                return
            data = self.serializer.loads(payload)
            for key in original.keys() - state.keys():
                data.pop(key, None)
            # A slower request must not move a concurrently renewed idle clock backwards.
            current_activity = data.get(LAST_ACTIVITY_KEY)
            if (LAST_ACTIVITY_KEY in changes and current_activity is not None
                    and current_activity != original.get(LAST_ACTIVITY_KEY)):
                changes[LAST_ACTIVITY_KEY] = max(current_activity, changes[LAST_ACTIVITY_KEY])
            data.update(changes)
            conn.execute(update(ClinicBrowserSession).where(row_id).values(payload=self.serializer.dumps(data)))
