"""Unused browser roles need no login."""

from unittest.mock import Mock, call

import v8_browser_support as support


def test_role_states_login_only_for_requested_roles(monkeypatch):
    login = Mock(side_effect=lambda _browser, _base, email: {"email": email})
    monkeypatch.setattr(support, "login", login)
    browser = object()
    base = "http://browser.test"

    states = support.RoleStates(browser, base)
    assert list(states) == list(support.ROLES)
    assert "admin" in states
    login.assert_not_called()

    assert states["admin"] is states["admin"]
    assert states["author"] == {"email": support.ROLES["author"]}
    assert login.call_args_list == [
        call(browser, base, support.ROLES["admin"]),
        call(browser, base, support.ROLES["author"]),
    ]
