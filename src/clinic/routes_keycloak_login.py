"""Optional Keycloak sign-in and deliberate authorization of the user's own OpenCloud."""
from time import time

import click
from flask import Blueprint, abort, jsonify, make_response, redirect, render_template, request, session, url_for
from flask_login import current_user
from werkzeug.exceptions import HTTPException

from src.clinic import opencloud_connection as connection, opencloud_identity as identity, opencloud_identity_oidc as oidc

blueprint = Blueprint("clinic_keycloak", __name__, cli_group=None)
LOGIN = "/api/clinic/v1/oidc/keycloak"
CONNECT = "/api/clinic/v1/opencloud/connection"


@blueprint.cli.command("opencloud-bind")
@click.option("--user-id", type=click.IntRange(min=1), required=True)
@click.option("--object-guid", required=True)
def bind(user_id, object_guid):
    """Bind one existing local user to an operator-verified directory object."""
    try:
        identity.bind_user(user_id, object_guid)
    except ValueError as exc:
        raise click.ClickException(str(exc)) from None
    click.echo("Die Identitätsbindung ist eingerichtet.")


def _no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


blueprint.after_request(_no_cache)


def login_continuation(local_user_id=None):
    # A cross-origin 303 after a same-origin form POST violates the clinic CSP in Chromium.
    # This page completes the POST. Its link starts a separate top-level navigation.
    url = oidc.authorize("login", local_user_id)
    return _no_cache(make_response(render_template("keycloak_login_continue.html", authorization_url=url)))


def _signed_in():
    if not current_user.is_authenticated or session.get("_user_id") != current_user.get_id():
        abort(401)
    return current_user.id


@blueprint.post(LOGIN + "/login")
def login_start():
    if not identity.configured():
        abort(404)
    if current_user.is_authenticated:
        abort(409)
    return login_continuation()


@blueprint.get(LOGIN + "/callback")
def login_callback():
    if not identity.configured():
        abort(404)
    browser = session.get("keycloak_browser")
    pending = identity.consume(request.args.get("state"), "login")
    if request.args.get("error") or current_user.is_authenticated:
        abort(403)
    user_claims, refresh = oidc.exchange(pending, request.args.get("code"))
    row = identity.resolve_binding(user_claims, expected_user=pending.user_id)
    user, policy = identity.eligible(row.user_id)
    if pending.account_version is not None and pending.account_version != policy.security_version:
        abort(403)
    from src.clinic import keycloak_mappings
    decision = keycloak_mappings.reconcile(user.id, user_claims["sub"])["reason"]
    if decision != "ok":
        abort(503 if decision == "directory_unavailable" else 403)
    from src.clinic.keycloak_session import remember
    remember(row, refresh, browser)
    from src.api.auth import _clinic_sign_in
    _clinic_sign_in(user, policy.security_version)
    session["clinic_provider"] = "local" if pending.user_id is not None else "keycloak"
    session["keycloak_browser"] = browser
    session["keycloak_admitted_uid"] = user.get_id()
    session["keycloak_admitted_issuer"] = row.issuer
    session["keycloak_admitted_until"] = min(user_claims["exp"], int(time())+300)
    return redirect(url_for("recordings.index"), code=303)


@blueprint.get(CONNECT)
def connection_status():
    return jsonify(connection.status())


@blueprint.post(CONNECT)
def connection_start():
    from src.clinic import opencloud_settings
    uid = _signed_in()
    if not opencloud_settings.enabled():
        abort(403)
    if request.get_json(silent=True) not in (None, {}):
        abort(400)
    return jsonify(authorization_url=oidc.authorize("connection", uid))


@blueprint.get(CONNECT + "/callback")
def connection_callback():
    try:
        _complete_connection()
    except HTTPException as error:
        return render_template("opencloud_connection_result.html", connected=False), error.code
    return render_template("opencloud_connection_result.html", connected=True)


def _complete_connection():
    uid = _signed_in()
    pending = identity.consume(request.args.get("state"), "connection")
    if request.args.get("error") or pending.user_id != uid or pending.account_version != identity.eligible(uid)[1].security_version:
        abort(403)
    from src.clinic import opencloud_settings
    if not opencloud_settings.enabled():
        abort(403)
    claims, grant = oidc.exchange(pending, request.args.get("code"))
    identity.resolve_binding(claims, expected_user=uid)
    connection.connect(pending, grant)


@blueprint.delete(CONNECT)
def connection_disconnect():
    _signed_in()
    connection.disconnect()
    return "", 204
