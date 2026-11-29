"""Every operation in /api/v1/openapi.json has a unique operationId (#443).

Tools that turn an OpenAPI document into LLM tools, Open WebUI among them,
create a tool only for an operation that has one.
"""

import re

import pytest
from werkzeug.exceptions import NotFound

from src.app import app
from src.api.api_v1 import _openapi_with_operation_ids


RETIRED_ROUTES = (
    ('POST', '/recordings/upload'),
    ('POST', '/integrations/asr-voice-recorder/upload'),
    ('GET POST PUT', '/recordings/1/external-refs'),
    ('DELETE', '/recordings/1/external-refs/1'),
    ('GET POST', '/tags'),
    ('PUT DELETE', '/tags/1'),
    ('POST PUT', '/recordings/1/tags'),
    ('DELETE', '/recordings/1/tags/1'),
    ('GET POST', '/folders'),
    ('GET PATCH PUT DELETE', '/folders/1'),
    ('GET POST', '/speakers'),
    ('PUT DELETE', '/speakers/1'),
    ('POST', '/recordings/1/speakers/identify'),
    ('GET', '/transcription'),
    ('PUT', '/settings/auto-summarization'),
)


def _operations():
    with app.test_request_context():
        spec = _openapi_with_operation_ids()
    return [(method, path, op) for path, ops in spec['paths'].items()
            for method, op in ops.items() if isinstance(op, dict)]


def test_every_operation_has_a_unique_operation_id():
    ops = _operations()
    ids = [op.get('operationId') for _, _, op in ops]
    assert all(ids)
    assert len(ids) == len(set(ids))


def test_operation_ids_come_from_the_view_functions():
    ids = {(m, p): op['operationId'] for m, p, op in _operations()}
    assert ids[('get', '/recordings')] == 'list_recordings'
    assert ids[('get', '/search')] == 'search_recordings_v1'
    assert ids[('get', '/recordings/changes')] == 'list_recording_changes'


def test_every_documented_operation_has_a_live_route() -> None:
    live = {(method.lower(), re.sub(r'<[^>]+>', '{}', rule.rule))
            for rule in app.url_map.iter_rules() for method in rule.methods}
    documented = {(method, '/api/v1' + re.sub(r'\{[^}]+\}', '{}', path))
                  for method, path, _ in _operations()}
    assert not documented - live, sorted(documented - live)


@pytest.mark.parametrize('method,path', [(method, path) for methods, path in RETIRED_ROUTES
                                          for method in methods.split()])
def test_retired_operation_is_not_mounted(method: str, path: str) -> None:
    url = '/api/v1' + path
    with pytest.raises(NotFound):
        app.url_map.bind('localhost').match(url, method=method)
    assert app.test_client().open(url, method=method).status_code == 404
