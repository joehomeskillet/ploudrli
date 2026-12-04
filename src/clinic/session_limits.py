"""Clinic rules for how long a browser session lasts and what counts as activity.

src/services/session_policy.py applies them in its request hook.
"""

# A clinic sign-in ends after eight hours, whatever the activity.
ABSOLUTE_TIMEOUT_SECONDS = 8 * 60 * 60
# Requests that transfer audio; a successful one renews the idle window when it completes.
UPLOAD_ENDPOINTS = frozenset({
    'recordings.upload_file', 'recording_sessions.upload_chunk',
    'recording_sessions.finalize_session', 'recording_sessions.finalize_sliced_upload',
})


def absolute_limit_reached(authenticated_at, now) -> bool:
    return isinstance(authenticated_at, (int, float)) and now - authenticated_at >= ABSOLUTE_TIMEOUT_SECONDS


def defers_activity(request) -> bool:
    """True for requests that must not count as activity on arrival."""
    if request.endpoint == 'auth.media_activity':
        return True  # the view renews only after CSRF validation
    return bool(request.endpoint == 'clinic_history.review_lease' and request.view_args
                and request.view_args.get('operation') == 'renew')
