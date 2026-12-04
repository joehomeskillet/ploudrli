"""Exercise AP admission through the real browser OIDC endpoints and OpenCloud Graph."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time

from client_access import ADMIN, DENIED, MAX_SESSION, install
from configure_realm import CLOUD, OU, STATE
from probe import CLIENT, ISSUER, CloudSession, browser_session, browser_tokens, client_credentials


def online_refresh(tokens):
    if (not tokens.get("refresh_token") or "offline_access" in tokens.get("scope", "").split()
            or not 0 < tokens.get("refresh_expires_in", 0) <= MAX_SESSION):
        raise RuntimeError("Expected a bounded online refresh grant")


def graph(sam, flow, expected, browser, *, silent=False, record=None):
    issued = {}
    def retain(tokens):
        online_refresh(tokens)
        issued["refresh_token"] = tokens["refresh_token"]
    _, claims = browser_tokens(sam, flow=flow, browser=browser, silent=silent, token_observer=retain)
    if claims["uuid"] != expected:
        raise RuntimeError(f"Unexpected AD identity on {flow} for {sam}")
    if not isinstance(claims.get("groups"), list) or "AP-OpenCloud" not in claims["groups"]:
        raise RuntimeError(f"Missing signed AP-OpenCloud group on {flow} for {sam}")
    data = client_credentials({"client_id": claims["azp"], "grant_type": "refresh_token", **issued})
    renewed = browser.post(ISSUER + "/protocol/openid-connect/token", data=data, timeout=15, allow_redirects=False)
    if renewed.status_code != 200:
        raise RuntimeError(f"Online refresh failed for {flow} (HTTP {renewed.status_code})")
    online_refresh(renewed.json())
    with CloudSession() as api:
        api.trust_env = False
        api.headers["Authorization"] = "Bearer " + renewed.json()["access_token"]
        me = api.get(CLOUD + "/graph/v1.0/me", timeout=15, allow_redirects=False)
    if me.status_code != 200 or me.json().get("id") != expected:
        raise RuntimeError(f"Graph identity mismatch for {sam} on {flow} (HTTP {me.status_code})")
    if record is not None:
        record["display_name"] = me.json()["displayName"]
    return me.status_code


def named_members(matrix, receipt, group):
    entry = receipt["groups"][group]
    technical = [ADMIN]
    ids = entry["persona_ids"]
    people = matrix["personas"]
    if (entry.get("technical_sAMAccountNames") != technical or len(set(ids)) != len(ids)
            or not set(ids) <= people.keys() or ADMIN in people.values()):
        raise RuntimeError("Unexpected technical or persona membership in the AD receipt")
    expected = sorted([people[persona] for persona in ids] + technical)
    if sorted(entry["sAMAccountNames"]) != expected:
        raise RuntimeError("Direct app membership differs from the named personas and operator")
    return set(expected)


def cutover():
    # Keep only this synthetic operator test's old grants in memory until the client cutoff is checked.
    held = {}
    flows = {"login": "ploudrli", "web": "web", "probe": CLIENT}
    for flow, client in flows.items():
        def retain(tokens):
            if "refresh_token" not in tokens:
                raise RuntimeError("Cutover check requires the original refresh-enabled clients")
            held[client] = tokens["refresh_token"]
        browser_tokens("p-pflege", flow=flow, token_observer=retain)
    applied = install()
    time.sleep(max(0, max(s["legacy_not_before"] for s in applied.values()) + 1 - time.time()))
    result = {}
    with browser_session() as browser:
        for client, old_refresh in held.items():
            data = client_credentials({"client_id": client, "grant_type": "refresh_token", "refresh_token": old_refresh})
            response = browser.post(ISSUER + "/protocol/openid-connect/token", data=data, timeout=15,
                                    allow_redirects=False)
            if response.status_code != 400 or response.json().get("error") != "invalid_grant":
                raise RuntimeError(f"Pre-cutover {client} refresh token was not rejected")
            result[client] = {"status": response.status_code, "error": "invalid_grant"}
    return result


def population(receipt, expected_cloud=None, expected_ploudrli=None):
    matrix = json.loads((STATE / "ad-matrix.json").read_text())
    clinical, cloud = (named_members(matrix, receipt, group) for group in ("AP-Ploudrli", "AP-OpenCloud"))
    operator = receipt.get("technical_operator", {})
    seeded = matrix["objects"][ADMIN]
    dn = f"CN={ADMIN},OU=People,{OU}".casefold()
    if (operator.get("sAMAccountName") != ADMIN or not seeded.get("objectGUID")
            or operator.get("objectGUID") != seeded["objectGUID"] or seeded.get("dn", "").casefold() != dn
            or operator.get("dn", "").casefold() != dn):
        raise RuntimeError("Technical operator does not match the AD seed identity")
    clinical_personas, cloud_personas = clinical - {ADMIN}, cloud - {ADMIN}
    if (not clinical_personas or not clinical_personas < cloud_personas or cloud_personas != set(matrix["personas"].values())
            or receipt.get("accounts") != matrix["personas"]):
        raise RuntimeError("Expected persona access from the reconciled AD receipts")
    if ((expected_cloud is not None and len(cloud_personas) != expected_cloud)
            or (expected_ploudrli is not None and len(clinical_personas) != expected_ploudrli)):
        raise RuntimeError("AD receipts differ from the requested admission counts")
    return matrix, clinical, cloud


def verify(matrix, clinical, cloud):
    ids = {sam: persona for persona, sam in matrix["personas"].items()}
    sample = []
    for sam in sorted(cloud):
        allowed = sam in clinical
        guid = matrix["objects"][sam]["objectGUID"]
        row = {"sam": sam, "persona_id": ids.get(sam), "technical": sam == ADMIN, "ploudrli_member": allowed}
        with browser_session() as session:
            # Fresh password login at web, followed by real silent SSO at the two other clients.
            row["opencloud_web_graph"] = graph(sam, "web", guid, session, record=row)
            row["opencloud_silent_web_graph"] = graph(sam, "web", guid, session, silent=True)
            row["opencloud_api_graph"] = graph(sam, "probe", guid, session, silent=True)
            for fresh in (True, False):
                kwargs = {} if fresh else {"browser": session, "require_sso": True}
                key = "ploudrli_fresh" if fresh else "ploudrli_existing_sso"
                if allowed:
                    _, claims = browser_tokens(sam, flow="login", token_observer=online_refresh, **kwargs)
                    if claims["uuid"] != guid or "AP-Ploudrli" not in claims.get("groups", []):
                        raise RuntimeError(f"Wrong clinical identity for {sam}")
                    row[key] = "signed_code_exchange"
                else:
                    browser_tokens(sam, flow="login", denied_message=DENIED, **kwargs)
                    row[key] = "access_denied"
            if allowed:
                row["ploudrli_export_graph"] = graph(sam, "export", guid, session, silent=True)
            else:
                browser_tokens(sam, flow="login", browser=session, silent=True, denied_message=DENIED)
                row["ploudrli_silent_callback"] = "no_authorization_code"
                browser_tokens(sam, flow="export", browser=session, silent=True, denied_message=DENIED)
                row["ploudrli_export_graph"] = "access_denied"
        sample.append(row)
    return sample


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutover", action="store_true", help="Capture pre-change refresh grants and APPLY once")
    parser.add_argument("--ad-receipt", type=Path, required=True, help="AD provisioning receipt with both AP groups")
    parser.add_argument("--expect-cloud", type=int, help="Expected OpenCloud persona count, excluding the technical operator")
    parser.add_argument("--expect-ploudrli", type=int, help="Expected Ploudrli persona count, excluding the technical operator")
    parser.add_argument("--evidence", type=Path, help="Write the secret-free result to a new file")
    args = parser.parse_args()
    receipt = json.loads(args.ad_receipt.read_text())
    principals = population(receipt, args.expect_cloud, args.expect_ploudrli)
    if args.evidence and (args.evidence.exists() or (args.cutover and args.evidence.with_suffix(".cutover.json").exists())):
        raise SystemExit("Choose a new evidence path")
    result = {"issuer": ISSUER, "utc": datetime.now(timezone.utc).isoformat(), "max_online_session": MAX_SESSION}
    if args.cutover:
        result["prechange_refresh"] = cutover()
        if args.evidence:
            with args.evidence.with_suffix(".cutover.json").open("x") as output:
                output.write(json.dumps(result, indent=2) + "\n")
    result["principals"] = verify(*principals)
    if args.evidence:
        with args.evidence.open("x") as output:
            output.write(json.dumps(result, indent=2) + "\n")
        print(f"Verified {len(result['principals']) - 1} personas and one technical administrator.")
    else:
        print(json.dumps(result, indent=2))
