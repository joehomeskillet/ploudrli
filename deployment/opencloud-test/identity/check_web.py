"""Log a regular test user into the actual OpenCloud web UI and record minimal evidence."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import secrets
from urllib.parse import parse_qs, urlencode, urlsplit

from browser_trust import trusted_browser
from client_access import DENIED
from configure_realm import APP, CA, CLOUD, ORIGIN, SECRETS
from probe import ISSUER, b64


def check_admission(context, expected):
    """Reuse the actual web login cookie; capture only the redirect classification in memory."""
    callback = APP + "/api/clinic/v1/oidc/keycloak/callback"
    state = secrets.token_urlsafe(32)
    params = {"client_id": "ploudrli", "scope": "openid", "response_type": "code", "state": state,
              "redirect_uri": callback, "code_challenge_method": "S256",
              "code_challenge": b64(hashlib.sha256(secrets.token_bytes(48)).digest())}
    page = context.new_page()
    page.goto(ISSUER + "/.well-known/openid-configuration")
    devtools = context.new_cdp_session(page)
    received = []
    def observe(info):
        if info.get("statusCode") not in (302, 303):
            return
        location = next((v for k,v in info["headers"].items() if k.lower() == "location"), "")
        destination = urlsplit(location)
        query = parse_qs(destination.query)
        received.append(destination._replace(query="", fragment="").geturl() == callback
                        and query.get("state") == [state] and bool(query.get("code")) and "error" not in query)
    devtools.on("Network.responseReceivedExtraInfo", observe)
    devtools.send("Network.enable")
    # Browser fetch rejects following the redirect, even when the product callback exists.
    reply = page.evaluate("""async ([url, reason]) => {
        const r = await fetch(url, {redirect: "manual", credentials: "include"});
        return {redirect: r.type === "opaqueredirect", denied: r.status === 401 && (await r.text()).includes(reason)};
    }""", [ISSUER + "/protocol/openid-connect/auth?" + urlencode(params), DENIED])
    if (expected and (not reply["redirect"] or received != [True])) or (not expected and (not reply["denied"] or received)):
        raise RuntimeError("Chromium SSO did not enforce Ploudrli group admission")
    page.close()
    return "code_before_product_callback" if expected else "explicit_401"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("persona", choices=["p-assistenzaerztin", "p-pflege", "p-klinik-it", "p-ceo"])
    parser.add_argument("--check-admission", action="store_true", help="Probe Ploudrli with the same browser SSO")
    parser.add_argument("--open-fixture", action="store_true", help="Open the seeded personal Markdown file")
    args = parser.parse_args()
    graph = []
    with trusted_browser(CA) as browser:
        context = browser.new_context(viewport={"width": 1280, "height": 850})
        # Match the user's browser permission for this site's connection to the private issuer.
        context.grant_permissions(["local-network-access"], origin=CLOUD)
        page = context.new_page()
        def record(response):
            url = urlsplit(response.url)
            if url.netloc == urlsplit(CLOUD).netloc and url.path.startswith("/graph/") and response.status == 200:
                graph.append(url.path)
        page.on("response", record)
        page.goto(CLOUD, wait_until="domcontentloaded", timeout=30000)
        page.locator("#username").wait_for(timeout=35000)
        if not page.url.startswith(ORIGIN + "/realms/ploudrli-test/"):
            raise RuntimeError("Unexpected origin for test credential entry")
        page.locator("#username").fill(args.persona)
        password = (SECRETS / "personas" / (args.persona + ".password")).read_text().strip()
        page.locator("#password").fill(password)
        page.locator("#kc-login").click()
        page.wait_for_url(CLOUD + "/**", timeout=30000)
        for _ in range(60):
            if graph and not urlsplit(page.url).path.startswith("/oidc-") and page.locator("main").count():
                break
            page.wait_for_timeout(500)
        if not graph or urlsplit(page.url).path.startswith("/oidc-") or not page.locator("main").count():
            raise RuntimeError("OpenCloud did not render an authenticated page with successful Graph calls")
        if args.open_fixture:
            page.get_by_text(args.persona + "-00142.md", exact=False).first.dblclick()
            page.get_by_text("FID: 00142", exact=False).first.wait_for(timeout=20000)
            if not page.title().startswith(args.persona + "-00142.md"):
                raise RuntimeError("Expected the seeded synthetic Markdown document")
        result = {"utc": datetime.now(timezone.utc).isoformat(), "user": args.persona,
                  "opencloud_path": urlsplit(page.url).path, "successful_graph_paths": sorted(set(graph))}
        if args.check_admission:
            result["ploudrli_oidc_existing_web_sso"] = check_admission(context, args.persona != "p-ceo")
        print(json.dumps(result))


if __name__ == "__main__":
    main()
