"""Verify the twelve original personas against LDAP-derived identities in both live APIs."""
from datetime import datetime, timezone
import json
from urllib.parse import urljoin, urlsplit

from configure_realm import CLOUD, STATE
from probe import user_session


# The original twelve fixture personas own the personal-space regression contract.
ORIGINAL_PERSONAS = ("assistenzaerztin", "arzt_ambulant", "chefarzt", "datenschutz", "klinik_it",
                     "leitung_schreibdienst", "pflege", "psychologe", "psychologe_ambulant",
                     "schreibkraft", "schreibkraft_ambulant", "sozialarbeit")


def personal_drives(session):
    url = CLOUD + "/graph/v1.0/me/drives"
    seen = set()
    drives = []
    while url:
        target = urlsplit(url)
        if (target.scheme != "https" or target.netloc != urlsplit(CLOUD).netloc
                or not target.path.startswith("/graph/") or url in seen):
            raise RuntimeError("Unexpected drive-list continuation")
        seen.add(url)
        response = session.get(url, timeout=20)
        if response.status_code != 200:
            raise RuntimeError(f"Drive-list HTTP {response.status_code}")
        page = response.json()
        drives.extend(page["value"])
        url = urljoin(url, page["@odata.nextLink"]) if page.get("@odata.nextLink") else None
    return [drive["id"] for drive in drives if drive["driveType"] == "personal"]


def main():
    matrix = json.loads((STATE / "ad-matrix.json").read_text())
    personal_ids = set()
    evidence = []
    for persona in ORIGINAL_PERSONAS:
        sam = matrix["personas"][persona]
        with user_session(sam) as session:
            claims = session.test_claims
            expected = matrix["objects"][sam]["objectGUID"]
            if claims["uuid"] != expected or "opencloudAdmin" in claims.get("roles", []):
                raise RuntimeError(f"Identity or global role mismatch for {sam}")
            me = session.get(CLOUD + "/graph/v1.0/me", timeout=20)
            if me.status_code != 200 or me.json().get("id") != expected:
                raise RuntimeError(f"OpenCloud identity mismatch for {sam} (HTTP {me.status_code})")
            personal = personal_drives(session)
            if len(personal) != 1 or personal[0] in personal_ids:
                raise RuntimeError(f"Unexpected personal space for {sam}")
            personal_ids.add(personal[0])
            groups = sorted(claims.get("groups", []))
            if persona == "pflege" and not {"OC-Klinik", "OC-Pflege"}.issubset(groups):
                raise RuntimeError("Keycloak did not report the effective nested clinical group")
            evidence.append({"persona": persona, "login": sam, "ad_guid": expected,
                             "opencloud_graph": me.status_code, "personal_space": personal[0],
                             "keycloak_groups": groups})
    if len(evidence) != 12:
        raise RuntimeError("Expected twelve personas")
    print(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "verified": evidence}, indent=2))


if __name__ == "__main__":
    main()
