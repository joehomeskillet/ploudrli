"""Provision only the isolated OpenCloud test OU. Run dry-run before apply."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import secrets
import subprocess

HERE = Path(__file__).resolve().parent
RUNTIME = Path("/var/lib/ploudrli-oc-test")
BIND_FILES = {"oc-kc-reader": "ldap-keycloak.password", "oc-ldap-reader": "ldap-opencloud.password",
              "oc-test-admin": "opencloud-admin.password"}


def run(mode, passwords=None):
    return directory_request({"mode": mode, "passwords": passwords or {}})


def directory_request(request):
    result = subprocess.run(
        ["docker", "exec", "-i", "samba-ad-test", "python3", "-c", (HERE / "directory.py").read_text()],
        input=json.dumps(request), text=True,
        capture_output=True, timeout=120)
    if result.returncode:
        raise SystemExit("Samba management operation failed: " + result.stderr.strip()[:220])
    return json.loads(result.stdout)


def secret_file(name):
    return RUNTIME / "secrets" / BIND_FILES.get(name, "personas/" + name + ".password")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["dry-run", "apply"])
    mode = cli.parse_args().mode
    plan = run("dry-run")
    if mode == "dry-run":
        print(json.dumps(plan["changes"]))
        return
    os.umask(0o077)
    (RUNTIME / "secrets" / "personas").mkdir(mode=0o700, parents=True, exist_ok=True)
    with (RUNTIME / "secrets" / ".seed.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        plan = run("dry-run")
        values = {}
        for name in plan["accounts"]:
            path = secret_file(name)
            if not path.exists():
                if "create " + name not in plan["changes"]:
                    raise SystemExit("Missing credential for managed account " + name)
                with path.open("x") as handle:
                    handle.write("aA1!" + secrets.token_urlsafe(36) + "\n")
            if path.is_symlink() or path.stat().st_mode & 0o077:
                raise SystemExit("Unsafe secret permissions")
            values[name] = path.read_text().strip()
        result = run("apply", values)
        if run("dry-run")["changes"]:
            raise SystemExit("Second plan must be empty")
        target = RUNTIME / "ad-matrix.json"
        staged = target.with_suffix(".tmp")
        staged.write_text(json.dumps({k: v for k,v in result.items() if k != "changes"}, indent=2) + "\n")
        staged.chmod(0o644)
        staged.replace(target)
        print(json.dumps({"changes": result["changes"], "second_dry_run": [], "objects": len(result["objects"])}))


if __name__ == "__main__":
    main()
