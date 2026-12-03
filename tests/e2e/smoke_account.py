"""Generate one synthetic login per run, or seed it in the run's fresh database."""

import argparse
import os
import secrets


def new_account():
    return {
        "SPEAKR_SMOKE_USER": f"ci-{secrets.token_hex(8)}@example.com",
        "SPEAKR_SMOKE_PASSWORD": secrets.token_urlsafe(32),
    }


def provision(*, for_upload=False):
    email = os.environ["SPEAKR_SMOKE_USER"]
    password = os.environ["SPEAKR_SMOKE_PASSWORD"]
    if not os.environ.get("SQLALCHEMY_DATABASE_URI"):
        raise SystemExit("Set the database URI for this test run.")

    from src.app import app
    from src.clinic.identity import bootstrap_first_admin
    from src.models import User

    with app.app_context():
        if User.query.first() is not None or not bootstrap_first_admin(email.split("@")[0], email, password):
            raise SystemExit("Smoke tests require a fresh database.")
        if for_upload:
            from tests.clinic.clinic_support import join_author_pool

            join_author_pool(User.find_by_email(email).id)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-env", metavar="FILE", help="create a private login file for the test job")
    parser.add_argument("--for-upload", action="store_true", help="join an author pool for the WhisperX upload tests")
    args = parser.parse_args()
    if args.write_env:
        fd = os.open(args.write_env, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as account_file:
            for key, value in new_account().items():
                account_file.write(f"{key}={value}\n")
    else:
        provision(for_upload=args.for_upload)
