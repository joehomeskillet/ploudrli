"""Acceptance tests T-075, T-076, T-077: one-time activation/reset codes and policy locks.

End-to-end HTTP checks against the Flask application using synthetic accounts only:
- T-075 (R-053): single-use activation code under parallel HTTP POST race on
  ``/login?activate=1``, expired code rejection, hash-only persistence, and
  clinical route lockout before activation.
- T-076 (R-053): admin-issued password reset without SMTP, immediate revocation
  of two active sessions, single-use reset code, and mandatory regular re-login.
- T-077 (R-053, R-058): policy matrix (``disabled``, ``entra_only``, ``device_only``)
  against reset, redemption, password-change, policy-bypass, and legacy/removed
  endpoints with generic refusal and no reactivation or policy mutation.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import re
from threading import Barrier
import uuid

from lxml import html
import pytest
from sqlalchemy import text

from clinic_support import login as fixture_login
from src.app import app, db
from src.api import auth
from src.clinic import identity
from src.models import AuditEvent, LoginFailure, Recording, User
from src.services import audit, login_lock

ADMIN_PASS = "synthetic-admin-passphrase-2026"
USER_PASS_1 = "synthetic-user-phrase-alpha-1"
USER_PASS_2 = "synthetic-user-phrase-bravo-2"
USER_PASS_3 = "synthetic-user-phrase-charlie-3"


@pytest.fixture(autouse=True)
def _clinic_http_env(monkeypatch):
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)
    monkeypatch.setattr(login_lock, "lock_settings", lambda: (0, 15))
    for smtp_var in (
        "MAIL_SERVER", "MAIL_PORT", "MAIL_USERNAME", "MAIL_PASSWORD",
        "MAIL_DEFAULT_SENDER", "SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD",
    ):
        monkeypatch.delenv(smtp_var, raising=False)
    with app.app_context():
        identity.create_tables()
        audit.flush()
        LoginFailure.query.delete()
        AuditEvent.query.delete()
        db.session.commit()
    yield
    with app.app_context():
        audit.flush()
        LoginFailure.query.delete()
        AuditEvent.query.delete()
        db.session.commit()


def _tag() -> str:
    return uuid.uuid4().hex[:8]


def _csrf(client, path: str = "/login") -> str:
    page = client.get(path)
    if page.status_code == 200:
        match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.get_data(as_text=True))
        if match:
            return match.group(1)
    return client.get("/api/csrf-token").json["csrf_token"]


def _http_login(client, login_id: str, password: str):
    return client.post(
        "/login",
        data={
            "login_id": login_id,
            "password": password,
            "csrf_token": _csrf(client),
        },
    )


def _bootstrap_admin_client():
    suffix = _tag()
    username = f"acc03_adm_{suffix}"
    email = f"acc03-adm-{suffix}@example.invalid"
    with app.app_context():
        assert identity.bootstrap_first_admin(username, email, ADMIN_PASS, name="Clinic Admin")
        admin_id = User.find_by_email(email).id
    client = app.test_client()
    resp = _http_login(client, username, ADMIN_PASS)
    assert resp.status_code == 302
    return client, admin_id


def _admin_create_pending_user(admin_client, prefix: str = "acc03_u"):
    suffix = _tag()
    username = f"{prefix}_{suffix}"
    email = f"{prefix}-{suffix}@example.invalid"
    resp = admin_client.post(
        "/admin/users",
        json={"username": username, "email": email, "name": "Synthetische Nutzerin"},
        headers={"X-CSRFToken": _csrf(admin_client)},
    )
    assert resp.status_code == 201, resp.get_data(as_text=True)
    return resp.json


def _admin_issue_recovery(admin_client, user_id: int, expected_version: int):
    return admin_client.put(
        f"/admin/users/{user_id}",
        json={"expected_version": expected_version, "issue_recovery": True},
        headers={"X-CSRFToken": _csrf(admin_client)},
    )


def _assert_no_clinical_access(client):
    assert client.get("/").status_code == 302
    assert client.get("/fall").status_code == 302
    assert client.get("/account").status_code == 302
    rec = client.get("/api/recordings")
    assert rec.status_code == 401
    assert rec.json["code"] == "authentication_required"
    wl = client.get("/api/clinic/v1/worklist/rows")
    assert wl.status_code == 401


def _assert_hash_only_recovery(user_id: int, plain_code: str, expected_purpose: str):
    expected_hash = hashlib.sha256(plain_code.encode()).hexdigest()
    with app.app_context():
        row = identity.ClinicLocalRecovery.query.filter_by(
            user_id=user_id, purpose=expected_purpose, token_hash=expected_hash
        ).one()
        assert row.token_hash == expected_hash
        assert plain_code not in row.token_hash
        raw_rows = db.session.execute(text("SELECT * FROM clinic_local_recovery")).fetchall()
        assert all(plain_code not in str(cell) for record in raw_rows for cell in record)
        audit.flush()
        audit_rows = AuditEvent.query.filter_by(target_user_id=user_id).all()
        assert all(plain_code not in str(ev.details) for ev in audit_rows)


# --- T-075: Codeaktivierung einmalig (R-053) ---------------------------------


def test_t_075_activation_code_parallel_race_expired_reuse_and_preactivation_lockout():
    """T-075 (R-053): parallel HTTP POST race on /login?activate=1, expired & reused codes, lockout."""
    admin_client, admin_id = _bootstrap_admin_client()
    created = _admin_create_pending_user(admin_client, prefix="t075")
    uid = created["id"]
    username = created["username"]
    assert (created["status"], created["login_policy"]) == ("pending_activation", "local_only")

    with app.app_context():
        user = db.session.get(User, uid)
        assert user.password is None
        rec = Recording(user_id=uid, title="Synthetic pending dictation", original_filename="p.wav")
        db.session.add(rec)
        db.session.commit()
        rec_id = rec.id

    # 1) Before activation: no clinical access and local login refused.
    anon = app.test_client()
    _assert_no_clinical_access(anon)
    assert anon.get(f"/api/recordings/{rec_id}").status_code == 401
    login_before = _http_login(anon, username, USER_PASS_1)
    assert login_before.status_code == 200
    assert "Anmeldung fehlgeschlagen." in login_before.get_data(as_text=True)
    with anon.session_transaction() as state:
        assert "_user_id" not in state

    # 2) Expired activation code rejected over HTTP /login?activate=1 (form + JSON).
    with app.app_context():
        expired_time = datetime.now(timezone.utc) - identity.RECOVERY_TTL - timedelta(minutes=1)
        expired_issued = identity.issue_recovery(
            uid, issued_by=admin_id, expected_version=created["version"], now=expired_time
        )
        _assert_hash_only_recovery(uid, expired_issued.code, "activate_local")

    exp_client = app.test_client()
    exp_csrf = _csrf(exp_client, "/login?activate=1")
    exp_resp = exp_client.post(
        "/login?activate=1",
        data={
            "csrf_token": exp_csrf,
            "purpose": "activate_local",
            "code": expired_issued.code,
            "new_password": USER_PASS_1,
            "confirmation": USER_PASS_1,
        },
    )
    assert exp_resp.status_code == 303 and exp_resp.location == "/login?activate=1"
    exp_page = html.fromstring(exp_client.get(exp_resp.location).data)
    assert "Der Einmalcode ist ungültig, abgelaufen oder wurde bereits verwendet." in (
        exp_page.xpath('//*[@role="alert"]')[0].text_content()
    )
    exp_json = exp_client.post(
        "/login",
        json={
            "code": expired_issued.code,
            "purpose": "activate_local",
            "new_password": USER_PASS_1,
            "confirmation": USER_PASS_1,
        },
        headers={"X-CSRFToken": _csrf(exp_client)},
    )
    assert exp_json.status_code == 400 and exp_json.json["code"] == "invalid_recovery_code"
    with app.app_context():
        assert db.session.get(User, uid).password is None
        assert db.session.get(identity.ClinicAccountPolicy, uid).status == "pending_activation"
        current_version = db.session.get(identity.ClinicAccountPolicy, uid).version

    # 3) Issue fresh activation code via admin HTTP API and verify hash-only persistence.
    issued_resp = _admin_issue_recovery(admin_client, uid, current_version)
    assert issued_resp.status_code == 201
    assert issued_resp.headers.get("Cache-Control") == "no-store"
    assert issued_resp.json["purpose"] == "activate_local"
    code = issued_resp.json["code"]
    _assert_hash_only_recovery(uid, code, "activate_local")

    # 4) Parallel HTTP POST race on /login?activate=1 with two distinct passwords.
    c1, c2 = app.test_client(), app.test_client()
    csrf1 = _csrf(c1, "/login?activate=1")
    csrf2 = _csrf(c2, "/login?activate=1")
    barrier = Barrier(2, timeout=10)

    def _submit_activation(args):
        client, token, password = args
        barrier.wait()
        resp = client.post(
            "/login?activate=1",
            data={
                "csrf_token": token,
                "purpose": "activate_local",
                "code": code,
                "new_password": password,
                "confirmation": password,
            },
        )
        return client, password, resp

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(_submit_activation, [(c1, csrf1, USER_PASS_1), (c2, csrf2, USER_PASS_2)]))

    winners = [item for item in results if item[2].status_code == 303 and item[2].location == "/login"]
    losers = [item for item in results if item[2].status_code == 303 and item[2].location == "/login?activate=1"]
    assert len(winners) == 1 and len(losers) == 1, [(p, r.status_code, r.location) for _, p, r in results]

    win_client, win_pw, win_resp = winners[0]
    lose_client, lose_pw, lose_resp = losers[0]
    assert win_resp.headers.get("Set-Cookie") and win_client.get_cookie(auth.SIGNED_OUT_COOKIE).value == "1"
    win_page = html.fromstring(win_client.get("/login").data)
    assert win_page.xpath('//*[@role="status" and contains(., "Ihr Konto ist aktiviert.")]')
    lose_page = html.fromstring(lose_client.get("/login?activate=1").data)
    assert "Der Einmalcode ist ungültig, abgelaufen oder wurde bereits verwendet." in (
        lose_page.xpath('//*[@role="alert"]')[0].text_content()
    )

    # Neither racing client was auto-logged in.
    for client in (win_client, lose_client):
        with client.session_transaction() as state:
            assert "_user_id" not in state
        _assert_no_clinical_access(client)

    # Only the winning password was persisted as an scrypt hash, and code is consumed.
    with app.app_context():
        user = db.session.get(User, uid, populate_existing=True)
        policy = db.session.get(identity.ClinicAccountPolicy, uid, populate_existing=True)
        assert policy.status == "active"
        assert user.password is not None and user.password.startswith("scrypt:131072:8:1$")
        assert USER_PASS_1 not in user.password and USER_PASS_2 not in user.password
        rec_row = identity.ClinicLocalRecovery.query.filter_by(token_hash=hashlib.sha256(code.encode()).hexdigest()).one()
        assert rec_row.consumed_at is not None
        audit.flush()
        assert AuditEvent.query.filter_by(event="auth.password.changed", target_user_id=uid).count() == 1

    # 5) Reuse of the same code fails (both form and JSON) and leaves winning password intact.
    reuse_client = app.test_client()
    reuse_form = reuse_client.post(
        "/login?activate=1",
        data={
            "csrf_token": _csrf(reuse_client, "/login?activate=1"),
            "purpose": "activate_local",
            "code": code,
            "new_password": USER_PASS_3,
            "confirmation": USER_PASS_3,
        },
    )
    assert reuse_form.status_code == 303 and reuse_form.location == "/login?activate=1"
    reuse_json = reuse_client.post(
        "/login",
        json={
            "code": code,
            "purpose": "activate_local",
            "new_password": USER_PASS_3,
            "confirmation": USER_PASS_3,
        },
        headers={"X-CSRFToken": _csrf(reuse_client)},
    )
    assert reuse_json.status_code == 400 and reuse_json.json["code"] == "invalid_recovery_code"

    # Losing/third passwords fail; winning password signs in and grants access to own recording.
    assert _http_login(app.test_client(), username, lose_pw).status_code == 200
    assert _http_login(app.test_client(), username, USER_PASS_3).status_code == 200
    active_client = app.test_client()
    assert _http_login(active_client, username, win_pw).status_code == 302
    assert active_client.get("/account").status_code == 200
    assert active_client.get(f"/api/recordings/{rec_id}").status_code == 200


# --- T-076: Reset ohne SMTP (R-053) ------------------------------------------


def test_t_076_reset_without_smtp_revokes_two_sessions_and_requires_new_login():
    """T-076 (R-053): admin issues reset without SMTP, two existing sessions die, re-login required."""
    admin_client, _admin_id = _bootstrap_admin_client()
    created = _admin_create_pending_user(admin_client, prefix="t076")
    uid = created["id"]
    username = created["username"]

    # Activate user through the HTTP flow first.
    act_resp = _admin_issue_recovery(admin_client, uid, created["version"])
    assert act_resp.status_code == 201
    act_code = act_resp.json["code"]
    act_client = app.test_client()
    done = act_client.post(
        "/login?activate=1",
        data={
            "csrf_token": _csrf(act_client, "/login?activate=1"),
            "purpose": "activate_local",
            "code": act_code,
            "new_password": USER_PASS_1,
            "confirmation": USER_PASS_1,
        },
    )
    assert done.status_code == 303 and done.location == "/login"

    # Establish two independent active sessions for the user.
    sess_1 = app.test_client()
    sess_2 = app.test_client()
    assert _http_login(sess_1, username, USER_PASS_1).status_code == 302
    assert _http_login(sess_2, username, USER_PASS_1).status_code == 302
    for sess in (sess_1, sess_2):
        assert sess.get("/account").status_code == 200
        assert sess.get("/api/recordings").status_code == 200
        assert sess.get("/api/clinic/v1/worklist/rows").status_code == 200

    # Snapshot both pre-reset cookies to verify cookie replay fails even after completion.
    session_cookie_name = app.config.get("SESSION_COOKIE_NAME", "session")
    sess_1_cookie_val = sess_1.get_cookie(session_cookie_name).value
    sess_2_cookie_val = sess_2.get_cookie(session_cookie_name).value

    # Admin issues first reset code, then a second one (testing supersession) — without any SMTP.
    with app.app_context():
        version_now = db.session.get(identity.ClinicAccountPolicy, uid).version
    reset_1 = _admin_issue_recovery(admin_client, uid, version_now)
    assert reset_1.status_code == 201 and reset_1.json["purpose"] == "reset_local"
    assert reset_1.headers.get("Cache-Control") == "no-store"
    old_reset_code = reset_1.json["code"]

    reset_2 = _admin_issue_recovery(admin_client, uid, reset_1.json["version"])
    assert reset_2.status_code == 201 and reset_2.json["purpose"] == "reset_local"
    active_reset_code = reset_2.json["code"]
    _assert_hash_only_recovery(uid, active_reset_code, "reset_local")

    # Both existing sessions are immediately revoked upon reset issuance.
    assert sess_1.get("/api/recordings").status_code == 401
    assert sess_1.get("/account").status_code == 302
    assert sess_2.get("/api/clinic/v1/worklist/rows").status_code == 401
    assert sess_2.get("/account").status_code == 302

    # Old password cannot log in while reset is pending.
    assert _http_login(app.test_client(), username, USER_PASS_1).status_code == 200

    # Superseded first reset code is rejected on /login.
    reset_client = app.test_client()
    superseded_resp = reset_client.post(
        "/login",
        json={
            "code": old_reset_code,
            "purpose": "reset_local",
            "new_password": USER_PASS_2,
            "confirmation": USER_PASS_2,
        },
        headers={"X-CSRFToken": _csrf(reset_client)},
    )
    assert superseded_resp.status_code == 400 and superseded_resp.json["code"] == "invalid_recovery_code"

    # Active reset code succeeds via /login without auto-login.
    redeem_resp = reset_client.post(
        "/login",
        json={
            "code": active_reset_code,
            "purpose": "reset_local",
            "new_password": USER_PASS_2,
            "confirmation": USER_PASS_2,
        },
        headers={"X-CSRFToken": _csrf(reset_client)},
    )
    assert redeem_resp.status_code == 204
    assert reset_client.get_cookie(auth.SIGNED_OUT_COOKIE).value == "1"
    with reset_client.session_transaction() as state:
        assert "_user_id" not in state
    _assert_no_clinical_access(reset_client)

    # Replaying pre-reset session cookies after password reset is still rejected.
    for old_cookie in (sess_1_cookie_val, sess_2_cookie_val):
        replay_client = app.test_client()
        replay_client.set_cookie(session_cookie_name, old_cookie)
        assert replay_client.get("/api/recordings").status_code == 401
        assert replay_client.get("/account").status_code == 302

    # Reusing the redeemed reset code fails.
    reuse_resp = reset_client.post(
        "/login",
        json={
            "code": active_reset_code,
            "purpose": "reset_local",
            "new_password": USER_PASS_3,
            "confirmation": USER_PASS_3,
        },
        headers={"X-CSRFToken": _csrf(reset_client)},
    )
    assert reuse_resp.status_code == 400 and reuse_resp.json["code"] == "invalid_recovery_code"

    # Old password fails; regular login with new password is required and succeeds.
    assert _http_login(app.test_client(), username, USER_PASS_1).status_code == 200
    fresh_client = app.test_client()
    assert _http_login(fresh_client, username, USER_PASS_2).status_code == 302
    assert fresh_client.get_cookie("remember_token") is None
    assert fresh_client.get("/account").status_code == 200
    assert fresh_client.get("/api/recordings").status_code == 200
    assert fresh_client.get("/api/clinic/v1/worklist/rows").status_code == 200

    with app.app_context():
        audit.flush()
        all_events = AuditEvent.query.filter_by(target_user_id=uid).all()
        for secret in (USER_PASS_1, USER_PASS_2, USER_PASS_3, act_code, old_reset_code, active_reset_code):
            assert all(secret not in str(ev.details) for ev in all_events)


# --- T-077: Reset ohne Policybypass (R-053, R-058) ----------------------------


@pytest.mark.parametrize(
    "status,login_policy,with_password",
    [
        ("disabled", "local_only", True),
        ("disabled", "local_and_entra", True),
        ("active", "entra_only", False),
        ("active", "device_only", False),
    ],
)
def test_t_077_policy_accounts_refuse_reset_password_and_legacy_endpoints(status, login_policy, with_password):
    """T-077 (R-053, R-058): disabled/entra_only/device_only block reset, password set, and legacy endpoints."""
    admin_client, admin_id = _bootstrap_admin_client()
    suffix = _tag()
    username = f"t077_{login_policy}_{status}_{suffix}"
    email = f"t077-{login_policy}-{status}-{suffix}@example.invalid"

    with app.app_context():
        pw_hash = identity.hash_password(USER_PASS_1) if with_password else None
        user = User(username=username, email=email, password=pw_hash, is_admin=False)
        db.session.add(user)
        db.session.flush()
        uid = user.id
        db.session.add(
            identity.ClinicAccountPolicy(user_id=uid, status=status, login_policy=login_policy)
        )
        # Seed a previously issued open code in DB to verify even an existing code cannot bypass policy.
        preexisting_code = f"preexisting-code-{_tag()}-{_tag()}"
        db.session.add(
            identity.ClinicLocalRecovery(
                user_id=uid,
                purpose="reset_local",
                token_hash=identity._hash_code(preexisting_code),
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
                issued_by=admin_id,
            )
        )
        db.session.commit()
        initial_version = db.session.get(identity.ClinicAccountPolicy, uid).version

    # 1) Admin recovery issuance refused with generic 403 recovery_not_permitted.
    issue_resp = _admin_issue_recovery(admin_client, uid, initial_version)
    assert issue_resp.status_code == 403
    assert issue_resp.json["code"] == "recovery_not_permitted"
    assert issue_resp.json["error"] == "Für dieses Konto ist kein lokaler Einmalcode möglich."

    # 2) Admin direct password assignment refused with 400 use_recovery_code.
    direct_pw_resp = admin_client.put(
        f"/admin/users/{uid}",
        json={"expected_version": initial_version, "password": USER_PASS_2},
        headers={"X-CSRFToken": _csrf(admin_client)},
    )
    assert direct_pw_resp.status_code == 400
    assert direct_pw_resp.json["code"] == "use_recovery_code"

    # 3) Admin policy switch to local_only refused (no unverified policy bypass).
    if login_policy in ("entra_only", "device_only"):
        policy_resp = admin_client.put(
            f"/admin/users/{uid}",
            json={"expected_version": initial_version, "login_policy": "local_only"},
            headers={"X-CSRFToken": _csrf(admin_client)},
        )
        assert policy_resp.status_code == 409
        assert policy_resp.json["code"] == "login_policy_not_permitted"

    # 4) Local login refuses identically to an unknown account.
    unknown_login = _http_login(app.test_client(), f"nonexistent-{suffix}", USER_PASS_1)
    target_login = _http_login(app.test_client(), username, USER_PASS_1)
    assert target_login.status_code == 200
    assert "Anmeldung fehlgeschlagen." in target_login.get_data(as_text=True)
    assert ("Anmeldung fehlgeschlagen." in unknown_login.get_data(as_text=True))

    # 5) Redemption via /login (JSON reset_local, JSON activate_local, and form /login?activate=1)
    #    refuses both bogus and preexisting codes with identical generic responses.
    c_unknown = app.test_client()
    unknown_redeem = c_unknown.post(
        "/login",
        json={
            "code": f"nonexistent-code-{_tag()}-{_tag()}",
            "purpose": "reset_local",
            "new_password": USER_PASS_2,
            "confirmation": USER_PASS_2,
        },
        headers={"X-CSRFToken": _csrf(c_unknown)},
    )
    for purpose in ("reset_local", "activate_local"):
        c_json = app.test_client()
        redeem_json = c_json.post(
            "/login",
            json={
                "code": preexisting_code,
                "purpose": purpose,
                "new_password": USER_PASS_2,
                "confirmation": USER_PASS_2,
            },
            headers={"X-CSRFToken": _csrf(c_json)},
        )
        assert redeem_json.status_code == 400
        assert redeem_json.json == unknown_redeem.json
        assert redeem_json.json["code"] == "invalid_recovery_code"
        with c_json.session_transaction() as state:
            assert "_user_id" not in state

    c_form = app.test_client()
    redeem_form = c_form.post(
        "/login?activate=1",
        data={
            "csrf_token": _csrf(c_form, "/login?activate=1"),
            "purpose": "activate_local",
            "code": preexisting_code,
            "new_password": USER_PASS_2,
            "confirmation": USER_PASS_2,
        },
    )
    assert redeem_form.status_code == 303 and redeem_form.location == "/login?activate=1"
    alert = html.fromstring(c_form.get(redeem_form.location).data).xpath('//*[@role="alert"]')[0].text_content()
    assert "Der Einmalcode ist ungültig, abgelaufen oder wurde bereits verwendet." in alert

    c_form_reset = app.test_client()
    redeem_form_reset = c_form_reset.post(
        "/login",
        data={
            "csrf_token": _csrf(c_form_reset),
            "purpose": "reset_local",
            "code": preexisting_code,
            "new_password": USER_PASS_2,
            "confirmation": USER_PASS_2,
        },
    )
    assert redeem_form_reset.status_code == 400
    assert preexisting_code not in redeem_form_reset.get_data(as_text=True)
    with c_form_reset.session_transaction() as state:
        assert "_user_id" not in state

    # 6) Direct /change_password endpoint with a user session is refused (403 generic or 401/302).
    direct_sess = fixture_login(uid)
    pw_change_json = direct_sess.post(
        "/change_password",
        json={
            "current_password": USER_PASS_1,
            "new_password": USER_PASS_2,
            "confirm_password": USER_PASS_2,
        },
        headers={"X-CSRFToken": _csrf(direct_sess), "Accept": "application/json"},
    )
    assert pw_change_json.status_code == 403
    assert pw_change_json.json == {
        "code": "local_password_not_permitted",
        "error": "Kein lokaler Passwortwechsel möglich.",
    }

    # 7) Removed/legacy direct endpoints and disabled hard-delete endpoint give no bypass.
    legacy_probe = app.test_client()
    for method, path in (
        ("GET", "/auth/sso/login"),
        ("GET", "/auth/sso/callback"),
        ("POST", "/auth/sso/link"),
        ("POST", "/auth/sso/unlink"),
        ("GET", "/api/v1/sso/login"),
        ("POST", "/api/v1/sso/login"),
        ("GET", "/forgot-password"),
        ("POST", "/forgot-password"),
        ("POST", "/reset-password"),
        ("POST", "/register"),
    ):
        resp = legacy_probe.open(path, method=method)
        assert resp.status_code == 404, (method, path, resp.status_code)

    # Disabled admin hard-delete route stays blocked.
    del_resp = admin_client.delete(
        f"/admin/users/{uid}",
        headers={"X-CSRFToken": _csrf(admin_client)},
    )
    assert del_resp.status_code == 403
    assert del_resp.json["code"] == "clinic_feature_disabled"

    # State assertion: no reactivation, no policy change, no new password, no new recovery codes.
    with app.app_context():
        user = db.session.get(User, uid, populate_existing=True)
        policy = db.session.get(identity.ClinicAccountPolicy, uid, populate_existing=True)
        assert (policy.status, policy.login_policy, policy.version) == (status, login_policy, initial_version)
        assert user.password == pw_hash
        assert identity.ClinicLocalRecovery.query.filter_by(user_id=uid).count() == 1
        rec_row = identity.ClinicLocalRecovery.query.filter_by(user_id=uid).one()
        assert rec_row.consumed_at is None
