"""Measure access changes for one existing synthetic AD user; restore both changes."""
import fcntl
import json
import subprocess
import time
from datetime import datetime, timezone
from urllib.parse import quote

from configure_realm import CLOUD, STATE
from probe import user_session

USER = "p-chefarzt"
GROUP = "OC-Ambulanz"
DC = "samba-ad-test"


def samba(*args):
    return subprocess.check_output(["docker", "exec", DC, "samba-tool", *args], text=True, timeout=15)


def main():
    ledger = json.loads((STATE / "ad-matrix.json").read_text())
    expected = ledger["objects"][USER]
    identity = samba("user", "show", USER, "--attributes=objectGUID,userAccountControl")
    if (expected["dn"].lower() not in identity.lower() or expected["objectGUID"] not in identity
            or "userAccountControl: 512" not in identity or USER not in samba("group", "listmembers", GROUP).splitlines()):
        raise RuntimeError("Expected enabled, owned clinical test account and direct membership")
    drives = json.loads((STATE / "opencloud/fixtures.json").read_text())["drives"]
    target = CLOUD + "/dav/spaces/" + quote(drives["Team Ambulanz"], safe="") + "/Allgemein/Unterlagen"
    def status(session):
        return session.request("PROPFIND", target, headers={"Depth": "0"}, timeout=8,
                               allow_redirects=False).status_code

    result = {"account": USER, "group": GROUP, "utc": datetime.now(timezone.utc).isoformat()}
    with user_session(USER) as session:
        if status(session) != 207:
            raise RuntimeError("Test user cannot access known team folder at baseline")
        try:
            samba("group", "removemembers", GROUP, USER)
            begin = time.monotonic()
            samples = []
            while True:
                with user_session(USER) as fresh:
                    samples.append({"seconds": round(time.monotonic() - begin, 1), "existing_dav": status(session),
                                    "new_dav": status(fresh), "new_token_group": GROUP in fresh.test_claims["groups"]})
                if all(samples[-1][k] in (401, 403, 404) for k in ("existing_dav", "new_dav")):
                    break
                if time.monotonic() - begin > 75:
                    break
                time.sleep(5)
            result["group_removal"] = samples
        finally:
            if USER not in samba("group", "listmembers", GROUP).splitlines():
                samba("group", "addmembers", GROUP, USER)
    with user_session(USER) as session:
        if status(session) != 207:
            raise RuntimeError("Membership restored in AD but OpenCloud access has not returned")
        try:
            samba("user", "disable", USER)
            begin = time.monotonic()
            samples = []
            while True:
                try:
                    with user_session(USER):
                        login = "allowed"
                except RuntimeError as err:
                    if "Persona login did not reach callback (200)" not in str(err):
                        raise
                    login = "rejected"
                samples.append({"seconds": round(time.monotonic() - begin, 1),
                                "existing_dav": status(session), "new_login": login})
                if samples[-1]["existing_dav"] in (401, 403, 404) and login == "rejected":
                    break
                if time.time() >= session.test_claims["exp"] + 1:
                    break
                time.sleep(min(10, max(1, session.test_claims["exp"] - time.time())))
            result["account_disabled"] = samples
        finally:
            samba("user", "enable", USER)
    with user_session(USER) as final:
        result["restored_access"] = status(final)
        if result["restored_access"] != 207 or GROUP not in final.test_claims["groups"]:
            raise RuntimeError("Test access was not restored")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    with (STATE / "secrets/.seed.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        main()
