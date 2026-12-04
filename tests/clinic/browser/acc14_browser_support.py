"""Shared helpers of WP-ACC-14: page requests and the ``/__acc__`` test process hooks.

The ``/__acc__`` routes exist only in the throwaway test processes and change or read server facts.
"""
from __future__ import annotations

# Served in front of Flask: the product's route lockdown stays untouched and refuses unregistered routes.
HOOK = r'''
_product = app.wsgi_app
def _with_hooks(environ, start_response):
    view = dict(HOOKS).get(environ['PATH_INFO'].removeprefix('/__acc__/'))
    if view is None or not environ['PATH_INFO'].startswith('/__acc__/'):
        return _product(environ, start_response)
    with app.request_context(environ):
        return view()(environ, start_response)
app.wsgi_app = _with_hooks
'''


def api(page, path, *, method="GET", body=None, headers=None):
    """Same-origin request from the page itself, with the page's CSRF token."""
    return page.evaluate("""async ({path, method, body, headers}) => {
        const token = document.querySelector('meta[name="csrf-token"]')?.content || '';
        const sent = {'X-CSRF-Token': token, 'X-CSRFToken': token, ...headers};
        if (body !== null) sent['Content-Type'] = 'application/json';
        const response = await fetch(path, {method, headers: sent, cache: 'no-store',
            body: body === null ? undefined : JSON.stringify(body)});
        return {status: response.status, json: await response.json().catch(() => null),
            headers: Object.fromEntries(response.headers)};
    }""", {"path": path, "method": method, "body": body, "headers": headers or {}})


def control(browser, base, path):
    """Change or read server facts outside the browser session under test."""
    context = browser.new_context()
    try:
        response = context.request.get(base + "/__acc__/" + path)
        assert response.ok, response.text()
        return response.json()
    finally:
        context.close()
