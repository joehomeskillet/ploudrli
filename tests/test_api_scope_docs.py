"""The documented scopes match the routes (mailr spec G1, section 3.7).

The API reference and OpenAPI describe each route's token scopes or its
browser session requirement.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app import app

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_norm = lambda path: re.sub(r'<[^>]+>|\{[^}]+\}', '{}', path.split('?')[0].rstrip('/'))


def _marked_routes(marker):
    """(method, path) of routes with the given authentication marker."""
    found = set()
    for rule in app.url_map.iter_rules():
        if getattr(app.view_functions.get(rule.endpoint), marker, False):
            found |= {(m, _norm(rule.rule)) for m in rule.methods - {'HEAD', 'OPTIONS'}}
    return found


def _route_scopes():
    table = {}
    for rule in app.url_map.iter_rules():
        scopes = getattr(app.view_functions.get(rule.endpoint), '_required_scopes', None)
        if scopes is None or not rule.rule.startswith('/api/v1'):
            continue
        for method in rule.methods - {'HEAD', 'OPTIONS'}:
            table[(method, _norm(rule.rule))] = sorted(scopes)
    return table


def test_every_documented_request_states_its_scope():
    routes = _route_scopes()
    public = _marked_routes('_public_route')
    session = _marked_routes('_session_only_route')
    text = open(os.path.join(ROOT, 'docs/user-guide/api-reference.md'), encoding='utf-8').read()
    blocks = re.findall(r'```http\n(GET|POST|PUT|PATCH|DELETE) (/api/v1\S*)\n```\n\n(\*\*Scope:\*\* [^\n]*)?', text)
    # Keep checking the full set of examples that survived the v1 retirement.
    assert len(blocks) >= 39
    problems = []
    for method, path, line in blocks:
        route = (method, _norm(path))
        scopes = routes.get(route)
        if route in session:
            expected = 'browser session required'
        elif scopes is None:
            problems.append(f'{method} {path}: no such route')
            continue
        else:
            expected = ('none (no authentication' if route in public
                        else 'none (any valid token' if not scopes else ', '.join(f'`{s}`' for s in scopes))
        if not line or expected not in line:
            problems.append(f'{method} {path}: documented {line!r}, expected {expected!r}')
    assert not problems, '\n'.join(problems)


def test_openapi_operations_carry_their_scopes():
    routes = _route_scopes()
    session = _marked_routes('_session_only_route')
    with app.test_request_context():
        from src.api.api_v1 import _openapi_with_scopes
        spec = _openapi_with_scopes()
    schemes = spec['components']['securitySchemes']
    assert 'insufficient_scope' in schemes['bearerAuth']['description']
    assert schemes['sessionCookie'] == {'type': 'apiKey', 'in': 'cookie', 'name': app.config['SESSION_COOKIE_NAME']}
    for path, operations in spec['paths'].items():
        for method, operation in operations.items():
            route = (method.upper(), _norm('/api/v1' + path))
            if route in session:
                assert 'x-required-scopes' not in operation, (method, path)
                assert operation['security'] == [{'sessionCookie': []}], (method, path)
                assert '401' in operation['responses'], (method, path)
                continue
            expected = routes.get(route)
            assert expected is not None, f'{method} {path} is documented but has no route'
            assert operation.get('x-required-scopes') == expected, (method, path)
