"""The supported API v1 surface requires a signed-in browser session."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app

EXPECTED = {
    "get_openapi_spec", "get_docs", "get_stats", "get_current_user", "list_recordings",
    "search_recordings_v1", "get_recording", "get_transcript", "get_summary", "get_notes",
    "get_recording_status", "get_recording_speakers", "download_audio", "update_recording",
    "replace_notes", "replace_summary", "assign_speakers", "batch_update_recordings",
    "api_regenerate_title", "start_transcription", "start_summarization",
    "batch_transcribe_recordings", "delete_recording", "delete_recording_audio",
    "batch_delete_recordings", "get_capabilities", "list_recording_changes",
}


from src.clinic.config import feature_locked  # noqa: E402
from src.clinic.route_policy import DISABLED, ROUTE_POLICY  # noqa: E402


def _v1_rules():
    return [rule for rule in app.url_map.iter_rules() if rule.endpoint.startswith("api_v1.")]


def test_every_v1_route_requires_a_session(monkeypatch):
    # Isolate session authentication from the independently tested CSRF guard.
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", False)
    client = app.test_client()
    urls = app.url_map.bind("localhost")
    for rule in _v1_rules():
        for method in rule.methods - {"HEAD", "OPTIONS"}:
            url = urls.build(rule.endpoint, dict.fromkeys(rule.arguments, 1), method=method)
            response = client.open(url, method=method, headers={"Accept": "application/json"})
            policy = ROUTE_POLICY[rule.endpoint]
            if policy.kind == DISABLED and feature_locked(policy.feature):
                # The clinic guard refuses a locked feature for everyone, before authentication.
                assert response.status_code == 403, (rule.endpoint, method, response.status_code)
                assert response.get_json()["feature"] == policy.feature, (rule.endpoint, method)
                continue
            assert response.status_code == 401, (rule.endpoint, method, response.status_code)


def test_v1_routes_match_the_supported_surface():
    assert {rule.endpoint.split(".", 1)[1] for rule in _v1_rules()} == EXPECTED
