"""Operator switch for the OpenCloud integration.

The enabled flag is the system setting ``opencloud_enabled`` (default off).
The base origin and the optional CA file come only from Flask config or the
process environment (``OPENCLOUD_BASE_URL``, ``OPENCLOUD_CA_FILE``). This
module never opens a network connection and never reads a client secret or a
user token.

``enabled()`` is the gate other code must use before talking to OpenCloud.
``ca_bundle()`` is a ``verify`` value: an existing CA file, or ``True``.
It is never ``False``. A configured CA file that is missing makes
``enabled()`` false and still returns ``True``, so verification stays on.
"""

from __future__ import annotations

import ipaddress
import os
from datetime import datetime
from pathlib import Path
from typing import Literal, TypedDict
from urllib.parse import urlsplit

from flask import current_app, g, has_app_context
from sqlalchemy.exc import SQLAlchemyError

from src.database import db
from src.models.system import SystemSetting
from src.services import audit

SETTING_KEY = "opencloud_enabled"
_BASE_URL = "OPENCLOUD_BASE_URL"
_CA_FILE = "OPENCLOUD_CA_FILE"
_ISSUER = "PLOUDRLI_KEYCLOAK_ISSUER"
_CLIENT_ID = "PLOUDRLI_KEYCLOAK_CLIENT_ID"
_MAX_ORIGIN = 200
_MAX_ISSUER = 300
_CLIENT_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-")

Status = Literal["off", "ready", "origin_missing", "origin_invalid", "ca_missing"]
CaState = Literal["system", "custom", "missing"]


class OpenCloudAdminView(TypedDict):
    enabled: bool
    origin: str | None
    issuer: str | None
    client_id: str | None
    status: Status
    ca: CaState


def _configured(name: str) -> str:
    """Flask config wins when it holds a non-empty value; otherwise the environment."""
    if has_app_context() and name in current_app.config:
        value = current_app.config.get(name)
        if value not in (None, ""):
            return str(value).strip()
    value = os.environ.get(name, "")
    return value.strip() if isinstance(value, str) else ""


def _host_ok(host: str) -> bool:
    if not host or len(host) > 253 or host.endswith("."):
        return False
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        pass
    labels = host.split(".")
    for label in labels:
        if not label or len(label) > 63 or label.startswith("-") or label.endswith("-"):
            return False
        if not all(char.isalnum() or char == "-" for char in label):
            return False
    return True


def _origin(raw: str) -> str | None:
    """Bare ``https`` origin, or None when the value is not a fixed origin."""
    if not raw or len(raw) > _MAX_ORIGIN or any(char.isspace() or ord(char) < 32 for char in raw):
        return None
    if any(mark in raw for mark in ("?", "#", "\\", "@")):
        return None
    parts = urlsplit(raw)
    if parts.scheme != "https" or parts.username is not None or parts.password is not None:
        return None
    if parts.query or parts.fragment or parts.path not in ("", "/"):
        return None
    host = parts.hostname
    if host is None:
        return None
    try:
        host = host.encode("idna").decode("ascii")
        port = parts.port
    except (UnicodeError, ValueError):
        return None
    if port is not None and not 1 <= port <= 65535:
        return None
    if not _host_ok(host):
        return None
    netloc = f"[{host}]" if ":" in host else host
    if port not in (None, 443):
        netloc = f"{netloc}:{port}"
    return f"https://{netloc}"


def _reference_url(raw: str) -> str | None:
    """https URL without userinfo, query or fragment. A realm path may stay."""
    if not raw or len(raw) > _MAX_ISSUER or any(char.isspace() or ord(char) < 32 for char in raw):
        return None
    if any(mark in raw for mark in ("?", "#", "\\", "@")):
        return None
    parts = urlsplit(raw)
    if parts.scheme != "https" or parts.username is not None or parts.password is not None:
        return None
    host = parts.hostname
    if host is None or parts.query or parts.fragment:
        return None
    try:
        host = host.encode("idna").decode("ascii")
        port = parts.port
    except (UnicodeError, ValueError):
        return None
    if not _host_ok(host) or (port is not None and not 1 <= port <= 65535):
        return None
    path = "" if parts.path == "/" else parts.path
    if path.startswith("//") or "\\" in path:
        return None
    netloc = f"[{host}]" if ":" in host else host
    if port not in (None, 443):
        netloc = f"{netloc}:{port}"
    return f"https://{netloc}{path}"


def _client_reference(raw: str) -> str | None:
    if not raw or len(raw) > 128 or not raw[0].isalnum():
        return None
    if any(char not in _CLIENT_CHARS for char in raw):
        return None
    return raw


def _ca_path(raw: str) -> Path | None:
    if not raw or "\x00" in raw:
        return None
    try:
        path = Path(raw)
        if path.is_file():
            return path
    except OSError:
        return None
    return None


def stored_enabled() -> bool:
    """Persisted flag. A missing row is off."""
    return SystemSetting.get_setting(SETTING_KEY, False) is True


def base_url() -> str:
    """Bare https origin from operator config, or an empty string."""
    return _origin(_configured(_BASE_URL)) or ""


def ca_bundle() -> str | Literal[True]:
    """Existing CA file for ``verify``, otherwise ``True``. Never ``False``."""
    found = _ca_path(_configured(_CA_FILE))
    if found is None:
        return True
    return os.fspath(found)


def _ca_state() -> CaState:
    raw = _configured(_CA_FILE)
    if not raw:
        return "system"
    return "custom" if _ca_path(raw) is not None else "missing"


def enabled() -> bool:
    """True only when the stored flag is on and the operator origin and CA are usable."""
    return stored_enabled() and bool(base_url()) and _ca_state() != "missing"


def _status() -> Status:
    raw_origin = _configured(_BASE_URL)
    if not raw_origin:
        return "origin_missing"
    if not base_url():
        return "origin_invalid"
    if _ca_state() == "missing":
        return "ca_missing"
    return "ready" if stored_enabled() else "off"


def admin_view() -> OpenCloudAdminView:
    """Read-only admin payload. No secrets and no network."""
    origin = base_url()
    return {
        "enabled": stored_enabled(),
        "origin": origin or None,
        "issuer": _reference_url(_configured(_ISSUER)),
        "client_id": _client_reference(_configured(_CLIENT_ID)),
        "status": _status(),
        "ca": _ca_state(),
    }


def clear_setting_cache() -> None:
    """Drop the request cache and bump the process-wide setting generation."""
    import src.models.system as system_model

    system_model._SYSTEM_SETTING_CACHE_GENERATION += 1
    if has_app_context():
        cache = getattr(g, "_system_setting_cache", None)
        if isinstance(cache, dict):
            cache.pop(SETTING_KEY, None)


def persist_enabled(enabled_flag: bool) -> None:
    """Store the flag and the audit row in one transaction, then clear the cache."""
    new = "true" if enabled_flag else "false"
    row = db.session.query(SystemSetting).filter_by(key=SETTING_KEY).one_or_none()
    if row is None and not enabled_flag:
        return
    if row is not None and row.value == new and row.setting_type == "boolean":
        return
    old = None if row is None else row.value
    if row is None:
        db.session.add(SystemSetting(
            key=SETTING_KEY,
            value=new,
            description="OpenCloud in Ploudrli anbieten",
            setting_type="boolean",
        ))
    else:
        row.value = new
        row.setting_type = "boolean"
        row.updated_at = datetime.utcnow()
    audit.setting_changed(SETTING_KEY, old, new)
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise
    clear_setting_cache()


def can_enable() -> bool:
    """True when an enable would be accepted (valid origin and usable CA)."""
    return bool(base_url()) and _ca_state() != "missing"
