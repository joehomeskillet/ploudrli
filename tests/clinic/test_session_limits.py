"""Clinic session limits live under src/clinic and the core hook applies them."""

from types import SimpleNamespace

from src.clinic import session_limits
from src.services import session_policy


def test_the_core_hook_uses_the_clinic_session_rules():
    assert session_limits.ABSOLUTE_TIMEOUT_SECONDS == 8 * 60 * 60
    assert session_policy.UPLOAD_ENDPOINTS is session_limits.UPLOAD_ENDPOINTS
    assert session_policy.absolute_limit_reached is session_limits.absolute_limit_reached
    assert session_policy.defers_activity is session_limits.defers_activity


def test_absolute_limit_and_deferred_activity():
    reached = session_limits.absolute_limit_reached
    assert not reached(None, 10 ** 9)
    assert not reached(1000, 1000 + 8 * 60 * 60 - 1)
    assert reached(1000, 1000 + 8 * 60 * 60)

    def defers(endpoint, **view_args):
        return session_limits.defers_activity(SimpleNamespace(endpoint=endpoint, view_args=view_args))

    assert defers("auth.media_activity")
    assert defers("clinic_history.review_lease", operation="renew")
    assert not defers("clinic_history.review_lease", operation="acquire")
    assert not defers("recordings.index")
