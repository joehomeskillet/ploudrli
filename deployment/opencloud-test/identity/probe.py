"""A synthetic test user's interactive authorization-code flow. No token is printed or persisted."""
import argparse
import base64
import hashlib
import hmac
import json
import re
import secrets
from urllib.parse import parse_qs, urljoin, urlsplit

from bs4 import BeautifulSoup
import jwt
import requests

from configure_realm import APP, CA, CLOUD, ORIGIN, REALM, SECRETS

ISSUER = ORIGIN + "/realms/" + REALM
CLIENT = "ploudrli-infra-probe"
REDIRECT = "http://127.0.0.1:18255/callback"


def b64(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def browser_session():
    session = requests.Session()
    session.trust_env = False
    session.verify = CA
    return session


def client_credentials(data):
    if data["client_id"] == "ploudrli":
        data["client_secret"] = (SECRETS / "ploudrli-client.secret").read_text().strip()
    return data


def browser_tokens(sam, *, flow="probe", browser=None, silent=False, require_sso=False,
                   denied_message=None, token_observer=None):
    if not re.fullmatch(r"(p-[a-z0-9-]{1,18}|oc-test-admin)", sam):
        raise ValueError("Not a managed test login")
    flows = {
        "probe": (CLIENT, REDIRECT, "openid profile email"),
        "web": ("web", CLOUD + "/oidc-callback.html", "openid profile email"),
        "login": ("ploudrli", APP + "/api/clinic/v1/oidc/keycloak/callback", "openid profile email"),
        "export": ("ploudrli", APP + "/api/clinic/v1/opencloud/connection/callback",
                   "openid profile email opencloud-api"),
    }
    client_id, redirect_uri, scope = flows[flow]
    session = browser if browser is not None else browser_session()
    oidc = ISSUER + "/protocol/openid-connect"
    verifier = secrets.token_urlsafe(48)
    state, nonce = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    page = session.get(oidc + "/auth", params={"client_id": client_id, "response_type": "code",
                       "redirect_uri": redirect_uri, "scope": scope,
                       "state": state, "nonce": nonce, **({"prompt": "none"} if silent else {}),
                       "code_challenge_method": "S256",
                       "code_challenge": b64(hashlib.sha256(verifier.encode()).digest())},
                       allow_redirects=False, timeout=20)
    form = (BeautifulSoup(page.content, "html.parser").select_one("form#kc-form-login")
            if page.status_code == 200 else None)
    response = page
    if form is not None:
        if page.status_code != 200 or silent or require_sso:
            raise RuntimeError("Unexpected password prompt in silent browser session")
        url = urljoin(ORIGIN, form.get("action", ""))
        target = urlsplit(url)
        if target.scheme != "https" or target.netloc != urlsplit(ORIGIN).netloc or not target.path.startswith(
                f"/realms/{REALM}/login-actions/"):
            raise RuntimeError("Unexpected login action")
        password_file = (SECRETS / "opencloud-admin.password" if sam == "oc-test-admin"
                         else SECRETS / "personas" / (sam + ".password"))
        response = session.post(url, data={"username": sam, "password": password_file.read_text().strip()},
                                allow_redirects=False, timeout=30)
    if denied_message is not None:
        if response.status_code == 401 and denied_message in BeautifulSoup(response.content, "html.parser").get_text():
            return None
        target = urlsplit(response.headers.get("Location", ""))
        query = parse_qs(target.query)
        error = query.get("error", [""])[0]
        if (silent and response.status_code in (302, 303) and query.get("state") == [state]
                and "code" not in query and target._replace(query="", fragment="").geturl() == redirect_uri
                and error in {"access_denied", "login_required"}):
            return None
        known = error if error in {"access_denied","login_required","interaction_required"} else "other"
        raise RuntimeError(f"Expected explicit application denial (HTTP {response.status_code}, "
                           f"prompt_none={silent}, code_present={'code' in query}, callback_error={known})")
    callback = urlsplit(response.headers.get("Location", ""))
    if response.status_code not in (302, 303) or callback._replace(query="", fragment="").geturl() != redirect_uri:
        raise RuntimeError(f"Persona login did not reach callback ({response.status_code})")
    query = parse_qs(callback.query)
    if query.get("state") != [state] or "code" not in query:
        raise RuntimeError("Callback state or code invalid")
    data = {"grant_type": "authorization_code", "client_id": client_id, "redirect_uri": redirect_uri,
            "code": query["code"][0], "code_verifier": verifier}
    token_response = session.post(oidc + "/token", data=client_credentials(data),
                                  allow_redirects=False, timeout=20)
    if token_response.status_code != 200:
        raise RuntimeError(f"Code exchange failed ({token_response.status_code})")
    tokens = token_response.json()
    if token_observer is not None:
        token_observer(tokens)
    response = session.get(oidc + "/certs", allow_redirects=False, timeout=15)
    response.raise_for_status()
    def verify_token(token, audience):
        kid = jwt.get_unverified_header(token)["kid"]
        key = next(k for k in response.json()["keys"] if k["kid"] == kid and k.get("use") == "sig")
        return jwt.decode(token, jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key)),
                          algorithms=["RS256"], audience=audience, issuer=ISSUER,
                          options={"verify_aud": audience is not None})
    identity = verify_token(tokens["id_token"], client_id)
    claims = verify_token(tokens["access_token"], None if flow == "login" else "opencloud")
    if (not hmac.compare_digest(identity.get("nonce", ""), nonce) or
            claims.get("preferred_username") != sam or claims.get("sub") != identity.get("sub") or
            claims.get("azp") != client_id or not claims.get("uuid")):
        raise RuntimeError("Signed user, UUID or nonce mismatch")
    if flow == "login" and "opencloud" in claims.get("aud", []):
        raise RuntimeError("Plain Ploudrli login unexpectedly grants an OpenCloud audience")
    if flow == "export" and "opencloud-api" not in claims.get("scope", "").split():
        raise RuntimeError("Expected the user-authorized OpenCloud scope")
    return tokens["access_token"], claims


class CloudSession(requests.Session):
    def send(self, request, **kwargs):
        address = urlsplit(request.url)
        if address.scheme != "https" or address.netloc != urlsplit(CLOUD).netloc:
            raise ValueError("Test identities can only access the configured HTTPS OpenCloud")
        return super().send(request, **kwargs)


def user_session(sam, *, app_access=False):
    token, claims = browser_tokens(sam, flow="export" if app_access else "probe")
    session = CloudSession()
    session.trust_env = False
    session.headers["Authorization"] = "Bearer " + token
    session.test_claims = claims
    return session


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("persona")
    parser.add_argument("--graph", action="store_true")
    parser.add_argument("--app-access", action="store_true", help="Use the confidential Ploudrli client and export scope")
    parser.add_argument("--check-audience-denial", action="store_true")
    args = parser.parse_args()
    account = user_session(args.persona, app_access=args.app_access)
    claims = account.test_claims
    if args.graph:
        result = account.get(CLOUD + "/graph/v1.0/me", timeout=20)
        if result.status_code != 200 or result.json().get("id") != claims["uuid"]:
            raise SystemExit(f"OpenCloud identity check failed (HTTP {result.status_code})")
    if args.check_audience_denial:
        access, _ = browser_tokens(args.persona, flow="login")
        with CloudSession() as ordinary:
            ordinary.trust_env = False
            ordinary.headers["Authorization"] = "Bearer " + access
            denied = ordinary.get(CLOUD + "/graph/v1.0/me", timeout=15)
            if denied.status_code not in (401, 403):
                raise SystemExit(f"Wrong-audience access token was not rejected (HTTP {denied.status_code})")
    print(json.dumps({"sam": args.persona, "uuid": claims["uuid"], "client": claims["azp"],
                      "scope": claims.get("scope", ""), "roles": claims.get("roles"),
                      "groups": claims.get("groups", []), "graph_checked": args.graph,
                      "wrong_audience_denied": args.check_audience_denial}))


if __name__ == "__main__":
    main()
