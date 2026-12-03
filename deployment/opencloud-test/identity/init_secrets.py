"""Create credentials for this test instance once. Never echo or rotate them."""
import os
import secrets
from pathlib import Path

DIRECTORY = Path("/var/lib/ploudrli-oc-test/secrets")


def main():
    DIRECTORY.mkdir(parents=True, mode=0o700, exist_ok=True)
    if DIRECTORY.is_symlink() or (DIRECTORY.stat().st_mode & 0o077):
        raise SystemExit("Secret directory must be private")
    for name, keys in (
        ("identity.env", ["PLD_DATABASE_PASSWORD", "PLD_BOOTSTRAP_PASSWORD"]),
        ("ploudrli-client.secret", []),
    ):
        target = DIRECTORY / name
        if target.exists():
            if target.is_symlink() or not target.is_file() or target.stat().st_mode & 0o077:
                raise SystemExit("Unsafe existing secret file")
            continue
        data = "".join(f"{key}={secrets.token_hex(32)}\n" for key in keys)
        data = data or secrets.token_hex(32) + "\n"
        with os.fdopen(os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as output:
            output.write(data)
    print("Identity credentials ready (values hidden).")


if __name__ == "__main__":
    main()
