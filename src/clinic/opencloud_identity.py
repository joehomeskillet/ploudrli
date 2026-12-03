"""Operator-approved AD bindings and browser-bound, single-use Keycloak intents."""
import hashlib
import os
import secrets
from time import time
from urllib.parse import urlsplit
from uuid import UUID

from flask import abort, session
from sqlalchemy import delete, update
from sqlalchemy.exc import IntegrityError

from src.clinic import identity
from src.database import db
from src.models import User


class ClinicOpenCloudIdentity(db.Model):
    __tablename__ = "clinic_opencloud_identity"
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), primary_key=True)
    issuer = db.Column(db.String(255), nullable=False)
    object_guid = db.Column(db.String(36), nullable=False)
    subject = db.Column(db.String(255))
    grant_generation = db.Column(db.Integer, nullable=False, default=0)
    __table_args__ = (db.UniqueConstraint("issuer", "object_guid"), db.UniqueConstraint("issuer", "subject"))


class ClinicOpenCloudPending(db.Model):
    __tablename__ = "clinic_opencloud_pending"
    state_hash = db.Column(db.String(64), primary_key=True)
    browser_hash = db.Column(db.String(64), nullable=False)
    purpose = db.Column(db.String(12), nullable=False)
    expires = db.Column(db.BigInteger, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    account_version = db.Column(db.Integer)
    grant_generation = db.Column(db.Integer)
    issuer = db.Column(db.String(255), nullable=False)
    nonce = db.Column(db.String(64), nullable=False)
    verifier = db.Column(db.String(96), nullable=False)


class ClinicOpenCloudGrant(db.Model):
    __tablename__ = "clinic_opencloud_grant"
    user_id = db.Column(db.Integer, db.ForeignKey("clinic_opencloud_identity.user_id"), primary_key=True)
    origin = db.Column(db.String(255), primary_key=True)
    ciphertext = db.Column(db.LargeBinary, nullable=False)
    expires = db.Column(db.BigInteger, nullable=False)
    refresh_until = db.Column(db.BigInteger, nullable=False)
    version = db.Column(db.String(64), nullable=False)


def create_tables(bind=None):
    from src.clinic.keycloak_session import ClinicKeycloakLogin
    db.metadata.create_all(bind=bind if bind is not None else db.engine,
                           tables=[cls.__table__ for cls in (ClinicOpenCloudIdentity, ClinicOpenCloudPending,
                                                               ClinicOpenCloudGrant, ClinicKeycloakLogin)],
                           checkfirst=True)


def _url(key, origin_only=False):
    value = os.environ.get(key, "").strip().rstrip("/")
    parsed = urlsplit(value)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or parsed.password is not None or parsed.query or parsed.fragment
            or (origin_only and parsed.path) or len(value) > 255):
        abort(503, description="Der Anmeldedienst ist nicht konfiguriert.")
    return value


def issuer():
    return _url("PLOUDRLI_KEYCLOAK_ISSUER")


def callback(purpose):
    suffix = "opencloud/connection/callback" if purpose == "connection" else "oidc/keycloak/callback"
    return _url("PLOUDRLI_PUBLIC_ORIGIN", origin_only=True) + "/api/clinic/v1/" + suffix


def configured():
    return bool(os.getenv("PLOUDRLI_KEYCLOAK_ISSUER"))


def enforce_admission():
    required = os.getenv("PLOUDRLI_KEYCLOAK_ENFORCE_ADMISSION", "").strip().lower()
    return configured() or required not in ("", "0", "false", "no")


def allow_local_login():
    """Explicit deployment opt-in allowing unbound local password accounts when Keycloak is active."""
    allowed = os.getenv("PLOUDRLI_KEYCLOAK_ALLOW_LOCAL_LOGIN", "").strip().lower()
    return allowed in ("1", "true", "yes")


def local_login_permitted(user_id):
    """True when local password sign-in may complete without a Keycloak admission."""
    if not enforce_admission():
        return True
    if not allow_local_login() or not user_id:
        return False
    policy = db.session.get(identity.ClinicAccountPolicy, user_id, populate_existing=True)
    if (policy is None or policy.status != "active" or policy.must_change_password
            or policy.login_policy not in ("local_only", "local_and_entra")
            or identity.account_locked(user_id)):
        return False
    return db.session.get(ClinicOpenCloudIdentity, user_id, populate_existing=True) is None


def _local_session_admitted():
    if not allow_local_login():
        return False
    if (session.get("clinic_provider") != "local"
            or "clinic_reauth_at" not in session
            or "clinic_security_version" not in session
            or "keycloak_admitted_until" in session
            or "keycloak_admitted_uid" in session
            or "keycloak_admitted_issuer" in session):
        return False
    uid = session.get("_user_id")
    try:
        user_id = int(str(uid).partition(":")[0])
    except (TypeError, ValueError):
        return False
    user = db.session.get(User, user_id, populate_existing=True)
    policy = db.session.get(identity.ClinicAccountPolicy, user_id, populate_existing=True)
    if (user is None or user.get_id() != uid or policy is None or policy.status != "active"
            or policy.must_change_password
            or policy.login_policy not in ("local_only", "local_and_entra")
            or policy.security_version != session.get("clinic_security_version")
            or identity.account_locked(user_id)):
        return False
    return db.session.get(ClinicOpenCloudIdentity, user_id, populate_existing=True) is None


def admitted_session():
    """The signed cookie admits for at most 300 seconds. Only a fresh user token extends it."""
    if not enforce_admission() and "keycloak_admitted_until" not in session:
        return True
    if _local_session_admitted():
        return True
    if _admission_open():
        return True
    from src.clinic.keycloak_session import renew_admission
    return renew_admission()


def _admission_open():
    end = session.get("keycloak_admitted_until")
    now = time()
    return (bool(session.get("_user_id")) and session.get("keycloak_admitted_uid") == session["_user_id"]
            and session.get("keycloak_admitted_issuer") == issuer()
            and isinstance(end, (int, float)) and not isinstance(end, bool)
            and now < end <= now + 300)


def eligible(user_id):
    policy = db.session.get(identity.ClinicAccountPolicy, user_id, populate_existing=True)
    user = db.session.get(User, user_id, populate_existing=True)
    if (user is None or policy is None or policy.status != "active" or policy.login_policy == "device_only"
            or policy.must_change_password or identity.account_locked(user_id)):
        abort(403)
    return user, policy


def bind_user(user_id, object_guid):
    """Called only by the operator CLI or provisioning in an app context; never inferred."""
    eligible(user_id)
    guid = str(UUID(str(object_guid)))
    provider = issuer()
    existing = db.session.get(ClinicOpenCloudIdentity, user_id)
    if existing:
        if (existing.issuer, existing.object_guid) == (provider, guid):
            return existing
        raise ValueError("Dieses Konto hat bereits eine andere Identitätsbindung.")
    row = ClinicOpenCloudIdentity(user_id=user_id, issuer=provider, object_guid=guid)
    db.session.add(row)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ValueError("Diese Identität ist bereits gebunden.") from None
    return row


def resolve_binding(claims, *, expected_user=None):
    try:
        guid = str(UUID(claims["uuid"]))
        subject = claims["sub"]
    except (AttributeError, KeyError, TypeError, ValueError):
        abort(403)
    if claims.get("iss") != issuer() or not isinstance(subject, str) or not 0 < len(subject) <= 255:
        abort(403)
    row = ClinicOpenCloudIdentity.query.filter_by(issuer=issuer(), object_guid=guid).one_or_none()
    if not row or (expected_user is not None and row.user_id != expected_user):
        abort(403)
    eligible(row.user_id)
    if row.subject is None:
        try:
            db.session.execute(update(ClinicOpenCloudIdentity).where(
                ClinicOpenCloudIdentity.user_id == row.user_id, ClinicOpenCloudIdentity.subject.is_(None)
            ).values(subject=subject))
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            abort(403)
        db.session.refresh(row)
    if row.subject != subject:
        abort(403)
    return row


def _digest(value):
    if not isinstance(value, str) or not 0 < len(value) <= 128 or not value.isascii():
        abort(403)
    return hashlib.sha256(value.encode("ascii")).hexdigest()


def new_pending(purpose, user_id=None):
    now = int(time())
    browser = session.setdefault("keycloak_browser", secrets.token_urlsafe(32))
    state, nonce, verifier = (secrets.token_urlsafe(48) for _ in range(3))
    policy = eligible(user_id)[1] if user_id is not None else None
    binding = db.session.get(ClinicOpenCloudIdentity, user_id) if user_id is not None else None
    if user_id is not None and (not binding or binding.issuer != issuer()):
        abort(403)
    db.session.execute(delete(ClinicOpenCloudPending).where(ClinicOpenCloudPending.expires <= now))
    db.session.add(ClinicOpenCloudPending(state_hash=_digest(state), browser_hash=_digest(browser),
                  purpose=purpose, expires=now+300, issuer=issuer(), user_id=user_id,
                  account_version=policy.security_version if policy else None,
                  grant_generation=binding.grant_generation if binding else None, nonce=nonce, verifier=verifier))
    db.session.commit()
    return state, nonce, verifier


def consume(state, purpose):
    stmt = delete(ClinicOpenCloudPending).where(
        ClinicOpenCloudPending.state_hash == _digest(state),
        ClinicOpenCloudPending.browser_hash == _digest(session.get("keycloak_browser")),
        ClinicOpenCloudPending.issuer == issuer(), ClinicOpenCloudPending.purpose == purpose,
        ClinicOpenCloudPending.expires > int(time())).returning(ClinicOpenCloudPending)
    row = db.session.scalars(stmt).one_or_none()
    if row is None:
        db.session.rollback()
        abort(403)
    db.session.expunge(row)
    db.session.commit()
    return row
