"""Confidential authorization-code client for one operator-configured Keycloak issuer."""
import hmac
import json
import os
from pathlib import Path
from time import time
from urllib.parse import urlencode
from uuid import UUID

import requests
from flask import abort
from joserfc import jwt
from joserfc.errors import JoseError

from src.clinic import entra, opencloud_identity as identity
from src.clinic.entra_transport import _ProviderSession


def client_id():
    return os.getenv("PLOUDRLI_KEYCLOAK_CLIENT_ID", "ploudrli")


def endpoint(name):
    return identity.issuer() + "/protocol/openid-connect/" + name


def authorize(purpose, user_id=None):
    state, nonce, verifier = identity.new_pending(purpose, user_id)
    scope = "openid profile email" + (" opencloud-api" if purpose == "connection" else "")
    return endpoint("auth") + "?" + urlencode(dict(client_id=client_id(), redirect_uri=identity.callback(purpose),
        response_type="code", scope=scope, state=state, nonce=nonce, code_challenge=entra.pkce_challenge(verifier),
        code_challenge_method="S256"))


def _request(method, name, data=None):
    try:
        with _ProviderSession() as http:
            http.trust_env = False
            with http.request(method, endpoint(name), data=data, verify=os.getenv("PLOUDRLI_KEYCLOAK_CA_FILE") or True,
                              timeout=(3, 8), allow_redirects=False, stream=True,
                              headers={"Accept": "application/json", "Accept-Encoding": "identity"}) as response:
                if response.status_code in (400, 401, 403):
                    abort(401, description="Bitte erneut anmelden.")
                if response.status_code != 200:
                    abort(503, description="Der Anmeldedienst ist nicht erreichbar.")
                body = bytearray()
                for chunk in response.iter_content(8192):
                    body.extend(chunk)
                    if len(body) > 128 * 1024:
                        abort(503)
                value = json.loads(body)
    except (requests.RequestException, OSError, ValueError, RecursionError):
        abort(503, description="Die Antwort des Anmeldedienstes konnte nicht geprüft werden.")
    if not isinstance(value, dict):
        abort(503)
    return value


def _tokens(params):
    try:
        secret = Path(os.environ["PLOUDRLI_KEYCLOAK_CLIENT_SECRET_FILE"]).read_text().strip()
    except (OSError, KeyError):
        abort(503)
    if not secret:
        abort(503)
    return _request("POST", "token", {**params, "client_id": client_id(), "client_secret": secret})


def claims(raw, keys, audience=None):
    if not isinstance(raw, str) or not 0 < len(raw) <= 32768:
        abort(403)
    try:
        header = entra._header(raw)
        if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str):
            abort(403)
        key = entra._key_for(keys, header["kid"])
        value = jwt.decode(raw, key, algorithms=["RS256"]).claims
        if (not isinstance(value, dict) or value.get("iss") != identity.issuer()
                or value.get("azp") != client_id() or not isinstance(value.get("sub"), str)
                or not 0 < len(value["sub"]) <= 255):
            abort(403)
        aud = value.get("aud", [])
        aud = [aud] if isinstance(aud, str) else aud
        if not isinstance(aud, list) or (audience is not None and audience not in aud):
            abort(403)
        now = int(time())
        if (type(value.get("exp")) is not int or value["exp"] <= now or type(value.get("iat")) is not int
                or value["iat"] > now+30 or type(value.get("nbf", 0)) is not int or value.get("nbf", 0) > now+30):
            abort(403)
        value["uuid"] = str(UUID(value["uuid"]))
    except (entra.EntraError, JoseError, KeyError, ValueError, TypeError, AttributeError):
        abort(403)
    groups = value.get("groups")
    if identity.enforce_admission() and (not isinstance(groups, list) or "AP-Ploudrli" not in groups):
        abort(403)
    return value


def access(raw, keys):
    value = claims(raw, keys, "opencloud")
    if (value.get("typ") != "Bearer" or "opencloud-api" not in str(value.get("scope", "")).split()
            or (identity.enforce_admission() and "AP-OpenCloud" not in value["groups"])):
        abort(403)
    return value


def exchange(pending, code):
    if not isinstance(code, str) or not 0 < len(code) <= 4096:
        abort(403)
    issued = _tokens(dict(grant_type="authorization_code", code=code, code_verifier=pending.verifier,
                          redirect_uri=identity.callback(pending.purpose)))
    keys = _request("GET", "certs")
    user = claims(issued.get("id_token"), keys, client_id())
    nonce = user.get("nonce")
    if not isinstance(nonce, str) or not nonce.isascii() or not hmac.compare_digest(nonce, pending.nonce):
        abort(403)
    if pending.purpose == "connection":
        token = access(issued.get("access_token"), keys)
        if (token["sub"], token["uuid"]) != (user["sub"], user["uuid"]):
            abort(403)
        return user, (issued, token)
    refresh_token = issued.get("refresh_token")
    if pending.purpose != "login" or not isinstance(refresh_token, str) or not 0 < len(refresh_token) <= 32768:
        abort(403)
    return user, refresh_token


def refresh(token):
    issued = _tokens({"grant_type": "refresh_token", "refresh_token": token})
    return issued, access(issued.get("access_token"), _request("GET", "certs"))


def refresh_user(token):
    """Refresh the clinic user's own token. Does not accept an OpenCloud access token or an admin grant."""
    if not isinstance(token, str) or not 0 < len(token) <= 32768:
        abort(403)
    issued = _tokens({"grant_type": "refresh_token", "refresh_token": token})
    user = claims(issued.get("id_token"), _request("GET", "certs"), client_id())
    refreshed = issued.get("refresh_token")
    if not isinstance(refreshed, str) or not 0 < len(refreshed) <= 32768:
        abort(401)
    return {"refresh_token": refreshed}, user
