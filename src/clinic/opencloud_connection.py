"""A user's grant on the configured OpenCloud instance. Tokens never enter Flask sessions."""
import json
import os
import secrets
from pathlib import Path
from time import time

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from flask import abort, session
from flask_login import current_user
from sqlalchemy import delete, update
from sqlalchemy.orm import Session
from werkzeug.exceptions import Forbidden, Unauthorized

from src.clinic import opencloud_identity as identity, opencloud_identity_oidc as oidc
from src.database import db

Grant = identity.ClinicOpenCloudGrant
Binding = identity.ClinicOpenCloudIdentity


def _context():
    from src.clinic import opencloud_settings as settings
    if not current_user.is_authenticated or session.get("_user_id") != current_user.get_id():
        abort(401)
    if not settings.enabled():
        abort(403)
    identity.eligible(current_user.id)
    row = db.session.get(Binding, current_user.id, populate_existing=True)
    if not row or row.issuer != identity.issuer():
        abort(403)
    return row, settings.base_url()


def _cipher():
    try:
        keys = Path(os.environ["PLOUDRLI_OPENCLOUD_TOKEN_KEY_FILE"]).read_bytes().splitlines()
        return MultiFernet([Fernet(key.strip()) for key in keys if key.strip()])
    except (ValueError, TypeError, KeyError, OSError):
        abort(503, description="Die geschützte Tokenablage ist nicht verfügbar.")


def _aad(row, origin):
    return [row.user_id, row.issuer, row.subject, row.object_guid, origin]


def _pack(row, origin, issued, old_refresh=None):
    access, refresh = issued.get("access_token"), issued.get("refresh_token", old_refresh)
    if not all(isinstance(item, str) and 0 < len(item) <= 32768 for item in (access, refresh)):
        abort(401)
    data = json.dumps([_aad(row, origin), access, refresh]).encode()
    return _cipher().encrypt(data)


def _unpack(row, origin, grant):
    try:
        context, access, refresh = json.loads(_cipher().decrypt(grant.ciphertext))
        if context != _aad(row, origin):
            abort(401)
        return access, refresh
    except (InvalidToken, TypeError, ValueError):
        abort(401, description="Bitte OpenCloud erneut verbinden.")


def connect(pending, result):
    row, origin = _context()
    issued, access = result
    if row.user_id != pending.user_id or (row.subject, row.object_guid) != (access["sub"], access["uuid"]):
        abort(403)
    # Serializes callback and disconnect on both SQLite and PostgreSQL.
    changed = db.session.execute(update(Binding).where(Binding.user_id == row.user_id,
        Binding.grant_generation == pending.grant_generation).values(grant_generation=Binding.grant_generation+1))
    if changed.rowcount != 1:
        db.session.rollback()
        abort(409, description="Die Verbindung hat sich geändert.")
    grant = db.session.get(Grant, (row.user_id, origin)) or Grant(user_id=row.user_id, origin=origin)
    grant.ciphertext = _pack(row, origin, issued)
    grant.expires, grant.refresh_until, grant.version = access["exp"], 0, secrets.token_urlsafe(24)
    db.session.add(grant)
    db.session.commit()


def disconnect():
    row, origin = _context()
    db.session.execute(update(Binding).where(Binding.user_id == row.user_id)
                       .values(grant_generation=Binding.grant_generation+1))
    db.session.execute(delete(Grant).where(Grant.user_id == row.user_id, Grant.origin == origin))
    db.session.commit()


def status():
    from src.clinic import opencloud_settings as settings
    if not current_user.is_authenticated or session.get("_user_id") != current_user.get_id():
        abort(401)
    enabled = settings.enabled()
    if not enabled:
        return dict(enabled=False, connected=False, needs_reauth=False)
    row = db.session.get(Binding, current_user.id)
    grant = db.session.get(Grant, (current_user.id, settings.base_url())) if row and row.issuer == identity.issuer() else None
    needs_reauth = bool(grant and (not grant.ciphertext or 0 < grant.refresh_until <= time()))
    return dict(enabled=True, connected=bool(grant and not needs_reauth), needs_reauth=needs_reauth)


def user_token():
    """Return only the calling browser user's token. Lease and CAS protect rotating refresh tokens."""
    row, origin = _context()
    # A DAV caller may already have pending work on Flask's request transaction.
    # Committing a refresh must never publish that work or release its locks.
    with Session(db.engine, expire_on_commit=False) as store:
        return _user_token(store, row, origin)


def _user_token(store, row, origin):
    uid = row.user_id
    grant = store.get(Grant, (uid, origin))
    if not grant or not grant.ciphertext:
        abort(401, description="Bitte OpenCloud verbinden.")
    access, refresh = _unpack(row, origin, grant)
    now = int(time())
    if grant.expires > now+15:
        return access
    # After an abandoned refresh the result is unknown. Require a new user authorization.
    # Replaying a possibly consumed refresh token can invalidate the new token family.
    if grant.refresh_until:
        if grant.refresh_until > now:
            abort(503, description="Die Verbindung wird erneuert. Bitte kurz warten.")
        abort(401, description="Bitte OpenCloud erneut verbinden.")
    lease = secrets.token_urlsafe(24)
    lock = store.execute(update(Grant).where(Grant.user_id == uid, Grant.origin == origin,
        Grant.version == grant.version, Grant.refresh_until == 0).values(version=lease, refresh_until=now+45))
    store.commit()
    if lock.rowcount != 1:
        abort(503, description="Die Verbindung wurde gleichzeitig geändert.")
    same = (Grant.user_id == uid, Grant.origin == origin, Grant.version == lease)
    try:
        issued, claims = oidc.refresh(refresh)
        if (claims["sub"], claims["uuid"]) != (row.subject, row.object_guid):
            abort(403)
        ciphertext = _pack(row, origin, issued, refresh)
    except (Forbidden, Unauthorized):
        store.execute(update(Grant).where(*same).values(ciphertext=b"", expires=0, refresh_until=0))
        store.commit()
        abort(401, description="Bitte OpenCloud erneut verbinden.")
    updated = store.execute(update(Grant).where(*same).values(ciphertext=ciphertext, expires=claims["exp"],
                                     refresh_until=0, version=secrets.token_urlsafe(24)))
    store.commit()
    if updated.rowcount != 1:
        abort(401, description="Die Verbindung wurde geändert.")
    return issued["access_token"]
