"""
Authentication and user management routes.

This blueprint handles login, logout, account management, and password
changes.
"""

import os
import mimetypes
from time import time
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session, current_app, make_response, after_this_request
from flask_login import login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired

from src.database import db
from src.clinic import identity
from src.clinic.error_pages import _safe_login_next, wants_json
from src.models import User, SystemSetting, GroupMembership
from src.utils import is_safe_url
from src.services import audit, login_lock
from src.utils.localization import format_file_size, format_number, translate, api_error, request_language, default_language, LazyTranslation
# Create blueprint
auth_bp = Blueprint('auth', __name__)


@auth_bp.context_processor
def inject_page_translation():
    """Server-side text for the authentication pages.

    These pages are plain forms that work without JavaScript, so their text
    is translated here rather than by i18n.js: ``t('key', name=value)`` in
    the user's interface language when signed in, or German before sign-in.
    ``page_language`` provides the matching <html lang>.
    """
    language = request_language() if current_user.is_authenticated else default_language()
    return {
        't': lambda key, **params: translate(key, language, **params),
        'page_language': language,
    }

# Import these from app after initialization
bcrypt = None
csrf = None
limiter = None

def init_auth_extensions(_bcrypt, _csrf, _limiter):
    """Initialize extensions after app creation."""
    global bcrypt, csrf, limiter
    bcrypt = _bcrypt
    csrf = _csrf
    limiter = _limiter


def rate_limit(limit_string):
    """Decorator that applies a per-endpoint Flask-Limiter limit.

    The limiter is injected via init_auth_extensions AFTER this module is
    imported (and after the routes below are decorated), so we can't wrap the
    view with limiter.limit() at decoration time. Instead we apply and cache
    it lazily on the first request. Previously this decorator was a no-op that
    only stashed the limit string, so login and password change ran with
    only the loose global default — a brute-force exposure.
    """
    def decorator(f):
        from functools import wraps
        state = {'limited': None}

        @wraps(f)
        def wrapper(*args, **kwargs):
            if limiter is not None and getattr(limiter, 'enabled', True):
                if state['limited'] is None:
                    state['limited'] = limiter.limit(limit_string)(f)
                return state['limited'](*args, **kwargs)
            return f(*args, **kwargs)

        wrapper._rate_limit = limit_string
        return wrapper
    return decorator


# --- Forms ---

class ClinicLoginForm(FlaskForm):
    email = StringField('Loginname oder E-Mail')
    password = PasswordField('Passwort', validators=[
        DataRequired(message=LazyTranslation('server.form.required', language=default_language())),
    ])
    submit = SubmitField('Anmelden')


# --- Helper Functions ---

def _admin_disabled_setting(key, default=False):
    """Whether a global admin switch is on, normalising the strings
    SystemSetting stores for boolean rows."""
    value = SystemSetting.get_setting(key, default)
    return value if isinstance(value, bool) else str(value).lower() == 'true'


# --- Routes ---

@auth_bp.route('/api/user/timezone', methods=['POST'])
@login_required
def record_timezone():
    """Save the browser's timezone for a user in 'auto' mode (#412).

    Sent by static/js/timezone-sync.js once per browser session. A user who
    chose a zone in Account settings keeps it.
    """
    from src.utils.timezones import record_browser_timezone, user_timezone, MODE_AUTO
    data = request.get_json(silent=True) or {}
    if record_browser_timezone(current_user, data.get('timezone')):
        db.session.commit()
    return jsonify({
        'timezone': user_timezone(current_user),
        'mode': current_user.timezone_mode or MODE_AUTO,
    })


def _audit_login_failed(user, reason):
    """One row per minute per address and account. The typed address is never stored."""
    audit.record('auth.login.failed', outcome='failed',
                 target_user_id=user.id if user is not None else None,
                 details={'reason': reason, 'method': 'password'}, dedup=audit.DEDUP_LOGIN_FAILED)


def clinic_session_matches(policy):
    return (session.get('_user_id') == current_user.get_id()
            and session.get('clinic_security_version') == policy.security_version
            and session.get('clinic_provider') == 'local')


def clinic_recent_auth(policy):
    authenticated_at = session.get('clinic_reauth_at')
    return (clinic_session_matches(policy) and isinstance(authenticated_at, (float, int))
            and 0 <= time() - authenticated_at <= 300)


@auth_bp.post('/api/user/media-activity')
@login_required
def media_activity():
    from src.services.session_policy import record_media_activity

    csrf.protect()
    record_media_activity()
    return _no_store(make_response('', 204, {'Content-Type': 'application/json'}))


def _clinic_sign_in(user, security_version):
    from src.clinic.browser_session import revoke_current
    from src.services.session_policy import LAST_ACTIVITY_KEY

    revoke_current()
    session.clear()
    session['_remember'] = 'clear'
    login_user(user, remember=False)
    now = time()
    session.update(clinic_provider='local', clinic_security_version=security_version, clinic_reauth_at=now)
    session[LAST_ACTIVITY_KEY] = now


def _clear_clinic_session():
    from src.clinic.browser_session import revoke_current
    from src.clinic.keycloak_session import forget_current

    revoke_current()
    forget_current()
    logout_user()
    session.clear()
    session['_remember'] = 'clear'


def _clinic_password_error(exc):
    if isinstance(exc, identity.HashBusy):
        return 'hash_busy', 'Bitte später erneut versuchen.', 503
    if isinstance(exc, identity.PasswordPolicyError):
        return exc.code, 'Das Passwort muss 15–128 Zeichen lang sein und darf nicht auf der Sperrliste stehen.', 400
    return 'invalid_recovery_code', 'Der Einmalcode ist ungültig, abgelaufen oder wurde bereits verwendet.', 400


def _clinic_recovery_failed(code):
    """Audit a failed redemption and count it against the account the code belongs to, if any."""
    owner = None
    if isinstance(code, str) and 20 <= len(code) <= 128:
        row = identity.ClinicLocalRecovery.query.filter_by(token_hash=identity._hash_code(code)).first()
        owner = row.user_id if row else None
    audit.record('auth.login.failed', outcome='failed', target_user_id=owner,
                 details={'reason': 'bad_recovery_code', 'method': 'recovery'}, dedup=audit.DEDUP_LOGIN_FAILED)
    if owner is not None and not identity.account_locked(owner):
        identity.record_account_failure(owner)


def _clinic_redeem(data):
    password = data.get('new_password')
    if not password or password != data.get('confirmation', data.get('confirm_password')):
        return jsonify(code='password_mismatch', error='Bitte das neue Passwort eingeben und bestätigen.'), 400
    try:
        identity.complete_recovery(data.get('code'), password, purpose=data.get('purpose'))
    except identity.IdentityError as exc:
        db.session.rollback()
        if isinstance(exc, identity.InvalidRecoveryCode):
            _clinic_recovery_failed(data.get('code'))
        code, message, status = _clinic_password_error(exc)
        return jsonify(code=code, error=message), status
    _clear_clinic_session()
    response = make_response('', 204)
    return _mark_signed_out(response)


def _no_store(response):
    response.headers['Cache-Control'] = 'no-store'
    return response


@auth_bp.route('/login', methods=['GET', 'POST'])
@rate_limit("10 per minute")
def login():
    activating = request.args.get('activate') == '1'
    if activating and request.method in ('GET', 'HEAD'):
        after_this_request(_no_store)
    if request.method == 'POST':
        # This is a browser entry point, even if API credentials were also sent.
        csrf.protect()
        data = request.get_json(silent=True) if request.is_json else request.form
        if data is not None and hasattr(data, 'get') and data.get('purpose') in ('activate_local', 'reset_local'):
            after_this_request(_no_store)
            activation_form = data.get('purpose') == 'activate_local' and activating and not wants_json()
            if current_user.is_authenticated:
                if activation_form:
                    return redirect(url_for('recordings.index'), code=303)
                return jsonify(code='sign_out_first', error='Bitte zuerst abmelden.'), 409
            response = make_response(_clinic_redeem(data))
            if not activation_form:
                return response
            next_page = _safe_login_next(request.args.get('next'))
            if response.status_code == 204:
                flash('Ihr Konto ist aktiviert. Melden Sie sich jetzt mit Ihrem neuen Passwort an.', 'success')
                return _mark_signed_out(redirect(url_for('auth.login', next=next_page), code=303))
            error = response.get_json()
            message = ('Die Passwörter stimmen nicht überein. Geben Sie dasselbe Passwort zweimal ein.'
                       if error['code'] == 'password_mismatch' else error['error'])
            flash(message, 'danger')
            # The shared error handler replaces 4xx/5xx bodies. Return to the
            # form with the specific message and without resubmitting secrets.
            return redirect(url_for('auth.login', activate=1, next=next_page), code=303)
    if current_user.is_authenticated:
        return redirect(url_for('recordings.index'))
    stale_session = '_user_id' in session
    if stale_session:
        _clear_clinic_session()

    form = ClinicLoginForm()
    if form.validate_on_submit():
        login_id = request.form.get('login_id', form.email.data or '').strip()
        candidate = identity.find_login_user(login_id)
        maximum, _ = login_lock.lock_settings()
        has_password = candidate is not None and bool(candidate.password)
        locked = has_password and identity.account_locked(candidate.id)
        try:
            result = identity.authenticate_local(login_id, form.password.data)
        except identity.AuthenticationFailed:
            db.session.rollback()
            if has_password and not locked:
                identity.record_account_failure(candidate.id)
            result = None
        except identity.HashBusy:
            return jsonify(code='hash_busy', error='Bitte später erneut versuchen.'), 503
        if result is not None and not locked and not result.must_change_password:
            if maximum:
                identity.clear_account_failures(result.user_id)
                db.session.commit()
            user = db.session.get(User, result.user_id, populate_existing=True)
            policy = db.session.get(identity.ClinicAccountPolicy, result.user_id, populate_existing=True)
            if user and policy and policy.security_version == result.security_version:
                from src.clinic import opencloud_identity
                if not opencloud_identity.local_login_permitted(user.id):
                    # Keep this browser anonymous until its own directory identity is admitted.
                    from src.clinic.routes_keycloak_login import login_continuation
                    return login_continuation(user.id)
                _clinic_sign_in(user, result.security_version)
                audit.record('auth.login.succeeded', actor_kind='session', actor_user_id=user.id,
                             details={'method': 'password', 'remember': False})
                next_page = request.args.get('next')
                response = redirect(next_page if next_page and is_safe_url(next_page) else url_for('recordings.index'))
                response.set_cookie('clinic_last_login', user.username, max_age=30 * 86400,
                                    path=url_for(request.endpoint), httponly=True,
                                    secure=request.is_secure, samesite='Lax')
                return response
        if candidate is None:
            reason = 'unknown_account'
        elif not has_password:
            reason = 'no_local_password'
        else:
            reason = 'locked' if locked else 'bad_password'
        _audit_login_failed(candidate, reason)
        flash('Anmeldung fehlgeschlagen.', 'danger')

    from src.clinic.opencloud_identity import configured as keycloak_configured
    response = make_response(render_template('login.html', title='Anmelden', form=form,
                                             keycloak_enabled=keycloak_configured()))
    return _mark_signed_out(response) if stale_session else response


SIGNED_OUT_COOKIE = 'speakr_signed_out'


def signed_out_redirect():
    """The answer to a sign-out: the sign-in page, with a mark for its script.

    The cookie speakr_signed_out tells static/js/service-worker-client.js on
    the page that follows to clear what the account left in the browser
    (sessionStorage, the IndexedDB stores with recordings, Cache Storage).
    It holds no data, is readable by scripts on purpose, and is removed by
    that script; without it, it ends with the browser session.
    """
    return _mark_signed_out(redirect(url_for('auth.login')))


def _mark_signed_out(response):
    response.set_cookie(SIGNED_OUT_COOKIE, '1', secure=request.is_secure, httponly=False,
                        samesite='Lax', path='/')
    return response


def expire_clinic_session():
    from src.clinic.case_handoff import is_handoff_request

    _clear_clinic_session()
    after_this_request(_mark_signed_out)
    if wants_json():
        return current_app.login_manager.unauthorized()
    flash('Bitte melde dich erneut an.', 'info')
    if ((request.endpoint == 'auth.login' and request.method in ('GET', 'HEAD'))
            or is_handoff_request()):
        return None
    return redirect(url_for('auth.login'))


@auth_bp.route('/logout', methods=['POST'])
def logout():
    # POST-only so the global CSRF check applies: a cross-site GET (e.g.
    # <img src="/logout">) can no longer force-log-out a victim. The menu
    # "Sign out" controls are CSRF-token-carrying POST forms.
    csrf.protect()
    return logout_session()


def logout_session():
    if current_user.is_authenticated:
        audit.record('auth.logout')
    _clear_clinic_session()
    return signed_out_redirect()


def _storage_usage(user):
    try:
        from src.services.storage_quota import usage
        return usage(user)
    except Exception as e:
        current_app.logger.warning(f"Could not read storage usage for user {user.id}: {e}")
        return None


def _usage_limits(user):
    """Transcription minutes this month and storage, each against its limit
    when one is set, for the Account page (#413). The numbers are in the
    interface language's notation (#481). AI token usage is not shown
    (ACC-02)."""

    def row(key, label_key, icon, used, limit, fmt):
        pct = round(used / limit * 100, 1) if limit else None
        return {'key': key, 'label_key': label_key, 'icon': icon, 'used': fmt(used),
                'limit': fmt(limit) if limit else None, 'percentage': pct}

    rows = []
    try:
        from src.services.transcription_tracking import transcription_tracker
        seconds = int(transcription_tracker.get_monthly_usage(user.id) or 0)
        budget = user.monthly_transcription_budget
        rows.append(row('transcription', 'account.transcriptionMonth', 'fa-microphone',
                        seconds // 60, (budget // 60) if budget else None,
                        lambda n: translate('adminDashboard.statsPage.minutesShort', count=format_number(int(n)))))
    except Exception as e:
        current_app.logger.warning(f"Could not read transcription usage for user {user.id}: {e}")
    storage = _storage_usage(user)
    if storage:
        rows.append(row('storage', 'account.storage', 'fa-hdd', storage['used_bytes'], storage['quota_bytes'], format_file_size))
    return rows


@auth_bp.route('/api/account/storage', methods=['GET'])
@login_required
def account_storage():
    """The signed-in user's storage use and quota (#413)."""
    from src.services.storage_quota import usage
    return jsonify(usage(current_user))


@auth_bp.route('/account', methods=['GET', 'POST'])
@login_required
def account():
    # Import here to avoid circular imports
    from flask import current_app

    if request.method == 'POST':
        # Only update fields that are present in the form submission
        # This prevents clearing data when switching between tabs

        # Check if this is the account information form (has user_name field)
        if 'user_name' in request.form:
            # Handle personal information updates only -- language preferences
            # have moved to the Preferences tab and are handled below.
            user_name = request.form.get('user_name')
            current_user.name = user_name if user_name else None
            # The account page no longer shows job title and organisation
            # (owner Q-ACCOUNT-SIMPLE); a form without them leaves them alone.
            if 'user_job_title' in request.form:
                current_user.job_title = request.form.get('user_job_title') or None
            if 'user_company' in request.form:
                current_user.company = request.form.get('user_company') or None

        # Check if this is the preferences form (UI/display + language settings)
        elif 'preferences_form' in request.form:
            current_user.show_timestamps_simple_view = 'show_timestamps_simple_view' in request.form
            current_user.editor_autosave = 'editor_autosave' in request.form
            # Keyboard shortcuts: only when the form rendered the checkbox, so a
            # form without it cannot turn them off.
            if 'keyboard_shortcuts_shown' in request.form:
                current_user.keyboard_shortcuts = 'keyboard_shortcuts' in request.form
            # Auto-translation: only when the section rendered, and only if
            # the administrator allows it globally. The account page hides the
            # checkbox otherwise, so an absent field must not clear a value the
            # user set while the feature was available.
            if 'auto_translation_shown' in request.form:
                current_user.auto_translation = (
                    'auto_translation' in request.form
                    and not _admin_disabled_setting('disable_auto_translation', True)
                )
            # Audio player position — only update if the field is
            # actually present in the submission. The Preferences tab
            # (which doesn't expose the radio) submits without this
            # key and must not clobber the value the user set from the
            # Display tab. Only 'top' / 'bottom' are accepted; anything
            # else falls back to the default 'bottom'.
            if 'audio_player_position' in request.form:
                pos = request.form.get('audio_player_position', 'bottom')
                current_user.audio_player_position = pos if pos in ('bottom', 'top') else 'bottom'
            # Default recording sort: same "only if submitted" rule as above. Anything
            # other than the two known sorts is stored as NULL, which means 'created_at'.
            if 'default_recording_sort' in request.form:
                sort = request.form.get('default_recording_sort')
                current_user.default_recording_sort = sort if sort in ('created_at', 'meeting_date') else None

            # The account page no longer shows the language lists (owner
            # Q-ACCOUNT-SIMPLE): each language is only changed when its field
            # is posted, so a form without it leaves the saved value alone.
            ui_lang = request.form.get('ui_language')
            transcription_lang = request.form.get('transcription_language')
            output_lang = request.form.get('output_language')
            if 'ui_language' in request.form:
                current_user.ui_language = ui_lang if ui_lang else default_language()
            # Normalize transcription_language so legacy display-name values
            # ("Français", "Deutsch", ...) can't reach the ASR call (issue #256).
            from src.utils.language import normalize_language_code
            normalized_lang = normalize_language_code(transcription_lang)
            # A stored value outside the list posted back unchanged is kept
            # (#613); only a different choice replaces it.
            if 'transcription_language' in request.form and not (
                    normalized_lang is None and transcription_lang
                    and transcription_lang == current_user.transcription_language):
                current_user.transcription_language = normalized_lang
            if 'output_language' in request.form:
                current_user.output_language = output_lang if output_lang else None

            # Timezone for generated titles (#412). Gated on the field being
            # present so tabs that submit 'preferences_form' without it leave the
            # setting alone. 'auto' keeps the detected zone and resumes updating
            # it from the browser; a zone name fixes it.
            if 'timezone' in request.form:
                from src.utils.timezones import is_valid_timezone, MODE_AUTO, MODE_FIXED
                tz_value = (request.form.get('timezone') or '').strip()
                if tz_value == MODE_AUTO or not tz_value:
                    current_user.timezone_mode = MODE_AUTO
                    detected = (request.form.get('detected_timezone') or '').strip()
                    if is_valid_timezone(detected):
                        current_user.timezone = detected
                elif is_valid_timezone(tz_value):
                    current_user.timezone_mode = MODE_FIXED
                    current_user.timezone = tz_value

            # Filename date parsing (#342). Gated on the select being present
            # so other tabs that submit 'preferences_form' without this
            # section cannot clobber the settings (same reasoning as
            # audio_player_position above).
            if 'filename_date_pattern' in request.form:
                from src.utils.filename_dates import VALID_PATTERN_KEYS, validate_custom_regex
                pattern = request.form.get('filename_date_pattern', 'auto')
                if pattern not in VALID_PATTERN_KEYS:
                    pattern = 'auto'
                custom_regex = (request.form.get('filename_date_regex') or '').strip() or None
                if pattern == 'custom':
                    regex_error = validate_custom_regex(custom_regex or '')
                    if regex_error:
                        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.accept_mimetypes.best == 'application/json':
                            return jsonify({'success': False, 'error': regex_error}), 400
                        flash(regex_error, 'error')
                        return redirect(url_for('auth.account'))
                current_user.parse_filename_dates = 'parse_filename_dates' in request.form
                current_user.filename_date_pattern = pattern
                current_user.filename_date_regex = custom_regex

        # Check if this is the custom prompts form (has summary_prompt field)
        elif 'summary_prompt' in request.form:
            # Handle custom prompt updates
            summary_prompt_text = request.form.get('summary_prompt')
            current_user.summary_prompt = summary_prompt_text if summary_prompt_text else None
            # Gated on its own field so a form without it cannot clear it (#400).
            if 'title_prompt' in request.form:
                title_prompt_text = (request.form.get('title_prompt') or '').strip()
                current_user.title_prompt = title_prompt_text or None
            # Handle transcription hints
            hotwords = request.form.get('transcription_hotwords')
            current_user.transcription_hotwords = hotwords if hotwords else None
            initial_prompt = request.form.get('transcription_initial_prompt')
            current_user.transcription_initial_prompt = initial_prompt if initial_prompt else None

            # Per-feature transcript timestamp settings (#304). A template id is
            # only accepted if it belongs to the user; otherwise fall back to the
            # built-in default format (None).
            def _ts_template_id(field):
                raw = (request.form.get(field) or '').strip()
                if not raw.isdigit():
                    return None
                from src.models import TranscriptTemplate
                tpl = TranscriptTemplate.query.filter_by(id=int(raw), user_id=current_user.id).first()
                return tpl.id if tpl else None

            current_user.summary_include_timestamps = 'summary_include_timestamps' in request.form
            # Gated on its marker field so another form cannot clear it (#440)
            if 'summary_notes_section' in request.form:
                current_user.summary_include_notes = 'summary_include_notes' in request.form
            current_user.summary_timestamp_template_id = _ts_template_id('summary_timestamp_template_id')

        db.session.commit()

        # Return JSON response for AJAX requests
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.accept_mimetypes.best == 'application/json':
            return jsonify({'success': True, 'message': translate('server.apiMessage.accountUpdated')})

        # Regular form submission with redirect
        flash(translate('server.flash.accountUpdated'), 'success')

        # Preserve the active tab when redirecting
        if 'summary_prompt' in request.form:
            return redirect(url_for('auth.account') + '#prompts')
        else:
            return redirect(url_for('auth.account'))

    from src.models import SystemSetting
    # Get admin default prompt from system settings
    from src.clinic.prompts import admin_summary_prompt, shipped_summary_prompt
    admin_default_prompt = admin_summary_prompt(SystemSetting.get_setting('admin_default_summary_prompt', None))
    if admin_default_prompt:
        default_summary_prompt_text = admin_default_prompt
    else:
        # Fallback to the shipped default if admin hasn't set one.
        default_summary_prompt_text = shipped_summary_prompt()

    # The title instructions a user gets when they leave their own blank.
    from src.services.titling import user_title_instructions
    default_title_prompt_text = user_title_instructions(None)[0]

    USE_ASR_ENDPOINT = os.environ.get('USE_ASR_ENDPOINT', 'false').lower() == 'true'
    USE_NEW_TRANSCRIPTION_ARCHITECTURE = os.environ.get('USE_NEW_TRANSCRIPTION_ARCHITECTURE', 'true').lower() == 'true'
    ENABLE_AUTO_DELETION = bool(SystemSetting.get_setting('enable_auto_deletion', os.environ.get('ENABLE_AUTO_DELETION', 'false').lower() == 'true'))
    ASR_RETURN_SPEAKER_EMBEDDINGS = os.environ.get('ASR_RETURN_SPEAKER_EMBEDDINGS', 'false').lower() == 'true'

    # Get connector capabilities (new architecture)
    connector_supports_diarization = USE_ASR_ENDPOINT  # Default to USE_ASR_ENDPOINT for backwards compat
    connector_supports_hotwords = USE_ASR_ENDPOINT
    connector_supports_initial_prompt = USE_ASR_ENDPOINT
    connector_supports_speaker_embeddings = ASR_RETURN_SPEAKER_EMBEDDINGS
    if USE_NEW_TRANSCRIPTION_ARCHITECTURE:
        try:
            from src.services.transcription import get_registry
            from src.services.transcription.base import TranscriptionCapability
            registry = get_registry()
            connector = registry.get_active_connector()
            if connector:
                connector_supports_diarization = connector.supports_diarization
                connector_supports_hotwords = connector.supports_hotwords
                connector_supports_initial_prompt = connector.supports_initial_prompt
                # Query the live instance: the asr_endpoint connector adds the
                # SPEAKER_EMBEDDINGS capability conditionally (only when its env
                # flag is on), so the class-level set would be wrong.
                connector_supports_speaker_embeddings = connector.supports(
                    TranscriptionCapability.SPEAKER_EMBEDDINGS
                )
        except Exception as e:
            current_app.logger.warning(f"Could not get connector capabilities: {e}")

    # Speaker auto-labelling comes in two flavours. When the connector returns
    # voice embeddings, matching is biometric and tuned by a confidence
    # threshold. When it diarizes but returns no embeddings, we fall back to a
    # contextual LLM match; the toggle should still be offered in that case (the
    # threshold does not apply). Surfacing both lets the account page show the
    # toggle for embedding-less connectors, where it used to be hidden.
    contextual_labelling_available = (
        connector_supports_diarization and not connector_supports_speaker_embeddings
    )

    # Check if user is a team admin and get their admin groups
    admin_memberships = GroupMembership.query.filter_by(
        user_id=current_user.id,
        role='admin'
    ).all()

    is_team_admin = len(admin_memberships) > 0

    # Build list of groups where user is admin (for tag assignment)
    user_admin_groups = []
    for membership in admin_memberships:
        if membership.group:
            user_admin_groups.append({
                'id': membership.group.id,
                'name': membership.group.name
            })

    policy = db.session.get(identity.ClinicAccountPolicy, current_user.id)

    # Check if admin has globally disabled auto-summarization or auto-translation
    admin_disabled_auto_summarization = _admin_disabled_setting('disable_auto_summarization', False)
    auto_translation_available = not _admin_disabled_setting('disable_auto_translation', True)
    from src.models import SystemSetting as _SS
    r=_SS.query.filter_by(key='disable_auto_translation').first()
    from src.models.system import _SYSTEM_SETTING_CACHE_GENERATION

    # Get user's UI language preference
    user_language = current_user.ui_language if current_user.ui_language else default_language()

    # Standard-Sekretariat (owner Q-ACCOUNT-SIMPLE): the staff pools a report from
    # the author's pool can go to. Saved through /api/clinic/v1/preferences/recipient-default.
    from src.clinic import app_wiring, pools as clinic_pools
    author_pool_id = app_wiring.choose_author_pool(current_user.id)
    secretariat_options = [
        {'id': pool.id, 'name': pool.name}
        for pool in (clinic_pools.routable_staff_pools(author_pool_id) if author_pool_id else [])
        if pool.name
    ]

    return render_template('account.html',
                           title='Account',
                           secretariat_options=secretariat_options,
                           storage_usage=_storage_usage(current_user),
                           usage_limits=_usage_limits(current_user),
                           default_summary_prompt_text=default_summary_prompt_text,
                           default_title_prompt_text=default_title_prompt_text,
                           use_asr_endpoint=USE_ASR_ENDPOINT,
                           connector_supports_diarization=connector_supports_diarization,
                           connector_supports_hotwords=connector_supports_hotwords,
                           connector_supports_initial_prompt=connector_supports_initial_prompt,
                           enable_auto_deletion=ENABLE_AUTO_DELETION,
                           user_admin_groups=user_admin_groups,
                           is_team_admin=is_team_admin,
                           can_change_password=identity._local_eligible(policy, current_user),
                           password_min_chars=identity.PASSWORD_MIN_CHARS,
                           password_max_chars=identity.PASSWORD_MAX_CHARS,
                           speaker_embeddings_enabled=connector_supports_speaker_embeddings,
                           email_notifications_available=False,
                           contextual_labelling_available=contextual_labelling_available,
                           auto_speaker_labelling=current_user.auto_speaker_labelling,
                           auto_speaker_labelling_threshold=current_user.auto_speaker_labelling_threshold or 'medium',
                           admin_disabled_auto_summarization=admin_disabled_auto_summarization,
                           auto_translation_available=auto_translation_available,
                           auto_summarization=current_user.auto_summarization if current_user.auto_summarization is not None else True,
                           user_language=user_language,
                           enable_auto_processing=os.environ.get('ENABLE_AUTO_PROCESSING', 'false').lower() == 'true')


@auth_bp.route('/api/user/auto-speaker-labelling', methods=['POST'])
@login_required
def update_auto_speaker_labelling():
    """Update user's auto speaker labelling settings."""
    data = request.get_json()

    if data is None:
        return jsonify({'success': False, **api_error('invalid_json')}), 400

    # Update enabled state
    if 'enabled' in data:
        current_user.auto_speaker_labelling = bool(data['enabled'])

    # Update threshold (validate value)
    if 'threshold' in data:
        threshold = data['threshold']
        if threshold in ('low', 'medium', 'high'):
            current_user.auto_speaker_labelling_threshold = threshold
        else:
            return jsonify({'success': False, **api_error('invalid_threshold')}), 400

    db.session.commit()

    return jsonify({
        'success': True,
        'auto_speaker_labelling': current_user.auto_speaker_labelling,
        'auto_speaker_labelling_threshold': current_user.auto_speaker_labelling_threshold
    })


@auth_bp.route('/api/user/auto-summarization', methods=['POST'])
@login_required
def update_auto_summarization():
    """Update user's auto summarization setting."""
    data = request.get_json()

    if data is None:
        return jsonify({'success': False, **api_error('invalid_json')}), 400

    if 'enabled' in data:
        current_user.auto_summarization = bool(data['enabled'])
        db.session.commit()

    return jsonify({
        'success': True,
        'auto_summarization': current_user.auto_summarization
    })


def _password_change_error(code, message, status, *, json_message=None):
    if wants_json():
        return jsonify(code=code, error=json_message or message), status
    flash(message, 'danger')
    return redirect(url_for('auth.account'))


def _local_password_change_denied(message='Dieses Konto meldet sich nicht mit Passwort an.'):
    return _password_change_error('local_password_not_permitted', message, 403,
                                  json_message='Kein lokaler Passwortwechsel möglich.')


@auth_bp.route('/change_password', methods=['POST'])
@login_required
@rate_limit("10 per minute")
def change_password():
    csrf.protect()
    data = request.get_json(silent=True) if request.is_json else request.form
    if request.is_json and not isinstance(data, dict):
        data = {}
    password = data.get('new_password')
    if not password or password != data.get('confirm_password'):
        return _password_change_error('password_mismatch',
                                      'Bitte das neue Passwort eingeben und bestätigen.', 400)
    user = current_user._get_current_object()
    user_id = user.id
    policy = db.session.get(identity.ClinicAccountPolicy, user_id)
    if not identity._local_eligible(policy, user):
        return _local_password_change_denied()
    if not clinic_session_matches(policy):
        return _local_password_change_denied('Bitte melde dich erneut an.')
    try:
        version = identity.change_password(user_id, data.get('current_password'), password,
                                           expected_security_version=policy.security_version)
    except identity.PasswordChangeDenied as exc:
        db.session.rollback()
        if exc.reason == 'session_expired':
            return expire_clinic_session()
        if exc.reason == 'locked':
            return _local_password_change_denied('Zu viele Versuche. Bitte später erneut versuchen.')
        return _local_password_change_denied('Das aktuelle Passwort ist nicht richtig.')
    except identity.AuthenticationFailed:
        db.session.rollback()
        return _local_password_change_denied()
    except identity.IdentityError as exc:
        db.session.rollback()
        code, message, status = _clinic_password_error(exc)
        return _password_change_error(code, message, status)
    user = db.session.get(User, user_id, populate_existing=True)
    policy = db.session.get(identity.ClinicAccountPolicy, user_id, populate_existing=True)
    if not user or not policy or policy.security_version != version:
        return expire_clinic_session()
    _clinic_sign_in(user, version)
    if wants_json():
        return '', 204
    flash('Das Passwort wurde geändert.', 'success')
    return redirect(url_for('auth.account'))
