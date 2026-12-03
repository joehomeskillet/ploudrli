"""Encrypted clinic-login refresh tokens. They are not the OpenCloud grant.

The browser cookie keeps only the admission window (at most 300 seconds).
Renewal uses this user's refresh token at the configured issuer. A missing
token, a failed check, or an issuer error does not extend the window.
"""
import json
import os
import secrets
from pathlib import Path
from time import time

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from flask import abort, session
from sqlalchemy import delete, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from werkzeug.exceptions import Forbidden, HTTPException, ServiceUnavailable, Unauthorized

from src.database import db


class ClinicKeycloakLogin(db.Model):
    __tablename__ = "clinic_keycloak_login"
    user_id = db.Column(db.Integer, db.ForeignKey("clinic_opencloud_identity.user_id"), primary_key=True)
    browser = db.Column(db.String(64), primary_key=True)
    ciphertext = db.Column(db.LargeBinary, nullable=False)
    expires = db.Column(db.BigInteger, nullable=False)
    refresh_until = db.Column(db.BigInteger, nullable=False)
    version = db.Column(db.String(64), nullable=False)


def _cipher():
    try:
        keys = Path(os.environ["PLOUDRLI_OPENCLOUD_TOKEN_KEY_FILE"]).read_bytes().splitlines()
        return MultiFernet([Fernet(key.strip()) for key in keys if key.strip()])
    except (ValueError, TypeError, KeyError, OSError):
        abort(503, description="Die geschützte Tokenablage ist nicht verfügbar.")


def _aad(row, browser_hash):
    return [row.user_id, row.issuer, row.subject, row.object_guid, browser_hash, "login"]


def _pack(row, browser_hash, refresh):
    if not isinstance(refresh, str) or not 0 < len(refresh) <= 32768:
        abort(401)
    return _cipher().encrypt(json.dumps([_aad(row, browser_hash), refresh]).encode())


def _unpack(row, browser_hash, grant):
    try:
        context, refresh = json.loads(_cipher().decrypt(grant.ciphertext))
        if context != _aad(row, browser_hash) or not isinstance(refresh, str):
            abort(401)
        return refresh
    except (InvalidToken, TypeError, ValueError):
        abort(401, description="Bitte erneut anmelden.")


def _wipe(user_id, browser_hash):
    with Session(db.engine) as store:
        store.execute(delete(ClinicKeycloakLogin).where(
            ClinicKeycloakLogin.user_id == user_id, ClinicKeycloakLogin.browser == browser_hash))
        store.commit()


def remember(row, refresh_token, browser):
    """Store one browser's login refresh token. The token is not written to the session."""
    from src.clinic import opencloud_identity as identity
    if row is None or not row.subject or row.issuer != identity.issuer():
        abort(403)
    browser_hash = identity._digest(browser)
    grant = db.session.get(ClinicKeycloakLogin, (row.user_id, browser_hash))
    if grant is None:
        grant = ClinicKeycloakLogin(user_id=row.user_id, browser=browser_hash)
    grant.ciphertext = _pack(row, browser_hash, refresh_token)
    grant.expires, grant.refresh_until, grant.version = 0, 0, secrets.token_urlsafe(24)
    db.session.add(grant)
    db.session.commit()


def forget_current():
    """Drop the login token for this browser. Logout must still finish if the row is already gone."""
    uid, browser = session.get("_user_id"), session.get("keycloak_browser")
    if not uid or not isinstance(browser, str):
        return
    try:
        from src.clinic import opencloud_identity as identity
        _wipe(int(str(uid).partition(":")[0]), identity._digest(browser))
    except (TypeError, ValueError, HTTPException, SQLAlchemyError):
        return


def renew_admission():
    """Extend a finished 300s window only after a fresh user-token check. Otherwise deny."""
    from src.clinic import opencloud_identity as identity
    uid = session.get("_user_id")
    if not uid or session.get("keycloak_admitted_uid") != uid:
        return False
    try:
        provider = identity.issuer()
        user_id = int(str(uid).partition(":")[0])
        browser_hash = identity._digest(session.get("keycloak_browser"))
    except (TypeError, ValueError, HTTPException):
        return False
    if session.get("keycloak_admitted_issuer") != provider:
        return False
    row = db.session.get(identity.ClinicOpenCloudIdentity, user_id)
    if row is None or row.issuer != provider or not row.subject:
        return False
    try:
        user, policy = identity.eligible(user_id)
    except HTTPException:
        _wipe(user_id, browser_hash)
        return False
    if user.get_id() != uid or session.get("clinic_security_version") != policy.security_version:
        _wipe(user_id, browser_hash)
        return False
    # A 503 here is another request already renewing this browser. Do not wipe its token.
    claims = _rotate(row, browser_hash)
    now = int(time())
    exp = None if claims is None else claims.get("exp")
    if type(exp) is not int or exp <= now:
        return False
    session["keycloak_admitted_until"] = min(exp, now + 300)
    return True


def _rotate(row, browser_hash):
    from src.clinic import opencloud_identity_oidc as oidc
    uid = row.user_id
    with Session(db.engine, expire_on_commit=False) as store:
        grant = store.get(ClinicKeycloakLogin, (uid, browser_hash))
        if not grant or not grant.ciphertext:
            return None
        now = int(time())
        # An abandoned refresh may already have consumed the token. Do not replay it.
        if grant.refresh_until:
            if grant.refresh_until > now:
                abort(503, description="Die Anmeldung wird erneuert. Bitte kurz warten.")
            _wipe(uid, browser_hash)
            return None
        try:
            refresh = _unpack(row, browser_hash, grant)
        except (Forbidden, Unauthorized):
            _wipe(uid, browser_hash)
            return None
        lease = secrets.token_urlsafe(24)
        lock = store.execute(update(ClinicKeycloakLogin).where(
            ClinicKeycloakLogin.user_id == uid, ClinicKeycloakLogin.browser == browser_hash,
            ClinicKeycloakLogin.version == grant.version, ClinicKeycloakLogin.refresh_until == 0,
        ).values(version=lease, refresh_until=now + 45))
        store.commit()
        if lock.rowcount != 1:
            abort(503, description="Die Anmeldung wurde gleichzeitig geändert.")
        same = (ClinicKeycloakLogin.user_id == uid, ClinicKeycloakLogin.browser == browser_hash,
                ClinicKeycloakLogin.version == lease)
        try:
            issued, claims = oidc.refresh_user(refresh)
            if (claims.get("sub"), claims.get("uuid"), claims.get("iss")) != (row.subject, row.object_guid, row.issuer):
                abort(403)
            ciphertext = _pack(row, browser_hash, issued["refresh_token"])
        except (Forbidden, Unauthorized, ServiceUnavailable):
            store.execute(delete(ClinicKeycloakLogin).where(*same))
            store.commit()
            return None
        updated = store.execute(update(ClinicKeycloakLogin).where(*same).values(
            ciphertext=ciphertext, expires=claims["exp"], refresh_until=0, version=secrets.token_urlsafe(24)))
        store.commit()
        if updated.rowcount != 1:
            return None
        return claims
