"""Argument and status logic for the staging smoke tool. No network.

The browser is replaced by a fake. A real Chromium run belongs to the tool,
not to this test.
"""

import json
from pathlib import Path

import pytest

from scripts import staging_smoke as smoke


def test_missing_credentials_file_is_not_ok(tmp_path: Path) -> None:
    args = smoke.parse_args(["--out", str(tmp_path / "out"), str(tmp_path / "missing.txt")])
    summary = smoke.run(args, browser_factory=lambda: pytest.fail("browser must not start"))
    assert summary["status"] == "failed"
    assert summary["credentials"] == "failed"
    assert summary["login"] == "failed"
    assert "fehlt" in summary["error"]


def test_credentials_without_password_are_rejected(tmp_path: Path) -> None:
    path = tmp_path / "creds.txt"
    path.write_text("username: nur-name\n", encoding="utf-8")
    with pytest.raises(smoke.SmokeError, match="Passwort"):
        smoke.read_credentials(path)


def test_credentials_accept_colon_and_equals_without_echo(tmp_path: Path, capsys) -> None:
    path = tmp_path / "creds.txt"
    path.write_text("username: p-sicht\nemail: p-sicht@example.invalid\npassword: geheim\n", encoding="utf-8")
    values = smoke.read_credentials(path)
    assert values["username"] == "p-sicht"
    assert values["password"] == "geheim"
    other = tmp_path / "equals.txt"
    other.write_text("username=konto\npassword=anderes\n", encoding="utf-8")
    assert smoke.read_credentials(other)["username"] == "konto"
    assert "geheim" not in capsys.readouterr().out


def test_bad_base_url_fails_before_the_browser(tmp_path: Path) -> None:
    path = tmp_path / "creds.txt"
    path.write_text("username: konto\npassword: geheim\n", encoding="utf-8")
    args = smoke.parse_args(["--out", str(tmp_path / "out"), "--base-url", "not a url", str(path)])
    summary = smoke.run(args, browser_factory=lambda: pytest.fail("browser must not start"))
    assert summary["status"] == "failed"
    assert summary["credentials"] == "ok"
    assert summary["browser"] == "failed"


def test_browser_start_failure_is_not_ok(tmp_path: Path) -> None:
    path = tmp_path / "creds.txt"
    path.write_text("username: konto\npassword: geheim\n", encoding="utf-8")
    args = smoke.parse_args(["--out", str(tmp_path / "out"), str(path)])

    def boom():
        raise RuntimeError("no display")

    summary = smoke.run(args, browser_factory=boom)
    assert summary["status"] == "failed"
    assert summary["browser"] == "failed"
    assert summary["login"] == "failed"
    assert "RuntimeError" in summary["error"]
    assert "geheim" not in json.dumps(summary)


class _Locator:
    def __init__(self, page: "FakePage", visible: bool = True, box: dict | None = None) -> None:
        self.page = page
        self.visible = visible
        self._box = {"width": 48, "height": 48} if box is None else box

    def count(self) -> int:
        return 1 if self.visible else 0

    @property
    def first(self) -> "_Locator":
        return self

    def is_visible(self) -> bool:
        return self.visible

    def bounding_box(self) -> dict | None:
        return self._box

    def fill(self, value: str) -> None:
        self.page.filled.append(value)

    def click(self) -> None:
        self.page.clicked = True
        self.page.url = self.page.base.rstrip("/") + "/"

    def wait_for(self, **_kwargs) -> None:
        return None


class FakePage:
    def __init__(self, base: str) -> None:
        self.base = base
        self.url = base.rstrip("/") + "/login"
        self.filled: list[str] = []
        self.clicked = False
        self.shots: list[str] = []
        self.viewport = {"width": 1440, "height": 900}
        self.handlers: dict[str, list] = {}
        self.fail_login = False
        self.console_error = False
        self.http_error = False
        self.unstyled = False
        self.overflow = False
        self.hide_primary: set[tuple[str, bool]] = set()
        self.typist = False
        self.loading_stuck = False
        self.wait_calls: list[dict] = []

    def goto(self, url: str, **_kwargs) -> object:
        self.url = url
        status = 500 if self.http_error and "/login" not in url else 200
        if self.http_error and "/login" not in url:
            self._emit("response", type("R", (), {"status": status, "url": url})())
        if self.console_error and "/login" not in url:
            self._emit("console", type("M", (), {"type": "error", "text": "script failed"})())
        return type("Resp", (), {"status": 200 if "/login" in url else status})()

    def on(self, event: str, handler) -> None:
        self.handlers.setdefault(event, []).append(handler)

    def _emit(self, event: str, payload) -> None:
        for handler in self.handlers.get(event, []):
            handler(payload)

    def wait_for_function(self, expression="", *, arg=None, **kwargs) -> None:
        # Playwright accepts the predicate argument only as arg=, same as the installed Page.
        watched = str(expression) + " " + str(arg)
        self.wait_calls.append({"watched": watched, "timeout": kwargs.get("timeout")})
        if self.loading_stuck and "Aufnahmen werden geladen" in watched and '[aria-busy="true"]' in watched:
            raise TimeoutError("loading")
        if self.fail_login:
            raise smoke.SmokeError("Anmeldung fehlgeschlagen")

    def set_viewport_size(self, size: dict) -> None:
        self.viewport = size

    def evaluate(self, script: str):
        if "fontFamily" in script:
            if self.unstyled:
                return {"font": "times new roman", "color": "rgb(0, 0, 0)", "sheets": 0}
            return {"font": "source sans 3", "color": "rgb(33, 37, 41)", "sheets": 2}
        return bool(self.overflow)

    def screenshot(self, path: str, **_kwargs) -> None:
        Path(path).write_bytes(b"png")
        self.shots.append(path)

    def get_by_role(self, role: str, name: str, exact: bool = False) -> _Locator:
        phone = self.viewport["width"] < 768
        route = "#" + self.url.split("#", 1)[-1] if "#" in self.url else ""
        if role == "button" and name == smoke.LOGIN_BUTTON:
            return _Locator(self)
        if role == "button" and name == smoke.CLINIC_LOGIN_BUTTON:
            return _Locator(self, visible=False, box={"width": 0, "height": 0})
        if name == "Zur Aufnahme":
            show = phone and route == "#/aufnahmen"
            return _Locator(self, visible=show)
        if name == ("Aufnahme starten" if route == "#/neu" else "Neue Aufnahme"):
            hidden = (route, phone) in self.hide_primary
            return _Locator(self, visible=not hidden and not (route == "#/arbeitsliste" and self.typist))
        if name == "Aufnahmen" and role == "button":
            return _Locator(self, visible=route == "#/arbeitsliste" and self.typist)
        if role == "heading" and name == smoke.DESKTOP_HINT_TEXT:
            return _Locator(self, visible=phone and route == "#/aufnahmen")
        return _Locator(self, visible=False, box={"width": 0, "height": 0})

    def get_by_label(self, _name: str, exact: bool = False) -> _Locator:
        return _Locator(self)

    def locator(self, selector: str) -> _Locator:
        if selector == "#password":
            return _Locator(self)
        phone = self.viewport["width"] < 768
        route = "#" + self.url.split("#", 1)[-1] if "#" in self.url else ""
        if "clinic-desktop-only-header" in selector:
            return _Locator(self, visible=phone and route == "#/aufnahmen")
        testid = selector.split("data-testid=", 1)[-1].rstrip("]")
        expected = smoke.PHONE_DESKTOP_HINT.get(route) if phone and route in smoke.PHONE_DESKTOP_HINT else smoke.VIEWS.get(route)
        return _Locator(self, visible=testid == expected)

    def get_by_text(self, _text: str, exact: bool = False) -> _Locator:
        return _Locator(self, visible=False, box={"width": 0, "height": 0})


class FakeBrowser:
    def __init__(self, page: FakePage) -> None:
        self.page = page
        self.closed = False

    def new_context(self, **_kwargs) -> "FakeBrowser":
        return self

    def new_page(self) -> FakePage:
        self.page.base = self.page.base
        return self.page

    def close(self) -> None:
        self.closed = True


def _args(tmp_path: Path, creds: Path, **extra: str) -> object:
    argv = ["--out", str(tmp_path / "out"), str(creds)]
    for key, value in extra.items():
        flag = "--" + key.replace("_", "-")
        argv[1:1] = [flag, value] if value != "true" else [flag]
    return smoke.parse_args(argv)


def _creds(tmp_path: Path) -> Path:
    path = tmp_path / "creds.txt"
    path.write_text("username: konto\npassword: geheim\n", encoding="utf-8")
    return path


def test_login_failure_is_not_ok(tmp_path: Path) -> None:
    page = FakePage("https://speakr.joelduss.xyz")
    page.fail_login = True
    browser = FakeBrowser(page)
    summary = smoke.run(_args(tmp_path, _creds(tmp_path)), browser_factory=lambda: browser)
    assert summary["status"] == "failed"
    assert summary["login"] == "failed"
    assert summary["browser"] == "ok"
    assert summary["checks"] == []
    assert browser.closed


def test_five_views_pass_and_phone_recordings_expect_the_desktop_hint(tmp_path: Path) -> None:
    page = FakePage("https://speakr.joelduss.xyz")
    browser = FakeBrowser(page)
    summary = smoke.run(_args(tmp_path, _creds(tmp_path)), browser_factory=lambda: browser)
    assert summary["status"] == "ok"
    assert [(item["viewport"], item["route"], item["status"]) for item in summary["checks"]] == [
        ("desktop", "#/aufnahmen", "ok"),
        ("desktop", "#/arbeitsliste", "ok"),
        ("desktop", "#/neu", "ok"),
        ("phone", "#/neu", "ok"),
        ("phone", "#/aufnahmen", "ok"),
    ]
    assert all(item["primary_action"] == "ok" for item in summary["checks"])
    assert all(item["horizontal_overflow"] is False for item in summary["checks"])
    assert len(page.shots) == 5
    assert "geheim" not in json.dumps(summary)


def test_console_http_and_missing_primary_fail_the_page(tmp_path: Path) -> None:
    page = FakePage("https://speakr.joelduss.xyz")
    page.console_error = True
    page.http_error = True
    page.unstyled = True
    page.overflow = True
    page.hide_primary.add(("#/neu", False))
    summary = smoke.run(_args(tmp_path, _creds(tmp_path)), browser_factory=lambda: FakeBrowser(page))
    assert summary["status"] == "failed"
    desktop_neu = next(item for item in summary["checks"] if item["route"] == "#/neu" and item["viewport"] == "desktop")
    assert desktop_neu["status"] == "failed"
    assert "Konsolenfehler" in desktop_neu["problems"]
    assert "HTTP-Fehler" in desktop_neu["problems"]
    assert "Stylesheets nicht angewendet" in desktop_neu["problems"]
    assert "Hauptaktion nicht sichtbar" in desktop_neu["problems"]
    assert "horizontale Überlänge" in desktop_neu["problems"]


def test_typist_worklist_uses_the_recordings_link(tmp_path: Path) -> None:
    page = FakePage("https://speakr.joelduss.xyz")
    page.typist = True
    summary = smoke.run(_args(tmp_path, _creds(tmp_path)), browser_factory=lambda: FakeBrowser(page))
    worklist = next(item for item in summary["checks"] if item["route"] == "#/arbeitsliste")
    assert worklist["status"] == "ok"
    assert worklist["primary_action"] == "ok"
    assert summary["status"] == "ok"


def test_compare_asset_reports_size_mismatch(tmp_path: Path) -> None:
    sizes = {
        "https://speakr.joelduss.xyz/static/js/clinic/compose-recording.js": 10,
        "http://127.0.0.1:8899/static/js/clinic/compose-recording.js": 11,
    }
    args = smoke.parse_args(["--out", str(tmp_path / "out"), "--compare-asset", str(_creds(tmp_path))])
    summary = smoke.run(args, browser_factory=lambda: FakeBrowser(FakePage("https://speakr.joelduss.xyz")), asset_opener=sizes.get)
    asset = summary["checks"][-1]
    assert asset["name"] == "compare-asset"
    assert asset["status"] == "failed"
    assert summary["status"] == "failed"


def test_compare_asset_matches(tmp_path: Path) -> None:
    args = smoke.parse_args(["--out", str(tmp_path / "out"), "--compare-asset", "--base-url", "https://example.test", str(_creds(tmp_path))])
    summary = smoke.run(
        args,
        browser_factory=lambda: FakeBrowser(FakePage("https://example.test")),
        asset_opener=lambda _url: 20,
    )
    assert summary["checks"][-1]["status"] == "ok"
    assert summary["status"] == "ok"


def test_a_loading_hint_that_stays_is_not_ok(tmp_path: Path) -> None:
    page = FakePage("https://speakr.joelduss.xyz")
    page.loading_stuck = True
    summary = smoke.run(_args(tmp_path, _creds(tmp_path)), browser_factory=lambda: FakeBrowser(page))
    assert summary["status"] == "failed"
    assert summary["login"] == "ok"
    assert summary["browser"] == "ok"
    assert len(page.shots) == 5
    assert len(summary["checks"]) == 5
    for item in summary["checks"]:
        assert item["status"] == "failed"
        assert item["problems"] == ["Ladehinweis bleibt sichtbar"]
    loading = [call for call in page.wait_calls if "Aufnahmen werden geladen" in call["watched"] and '[aria-busy="true"]' in call["watched"]]
    assert len(loading) == 5
    assert all(call["timeout"] == 20000 for call in loading)
    watched = loading[0]["watched"]
    for hint in (
        "Wird geladen …",
        "Berechtigung wird geprüft …",
        "Offene Aufnahmen werden geladen …",
        "Mikrofon wird geprüft …",
        "Berechtigungen werden geprüft …",
    ):
        assert hint in watched
    assert "geheim" not in json.dumps(summary)


def test_cli_writes_summary_and_exits_nonzero_without_credentials(tmp_path: Path, capsys) -> None:
    code = smoke.main(["--out", str(tmp_path / "out"), str(tmp_path / "nope.txt")])
    assert code == 1
    written = json.loads((tmp_path / "out" / "summary.json").read_text(encoding="utf-8"))
    assert written["status"] == "failed"
    printed = json.loads(capsys.readouterr().out)
    assert printed["status"] == "failed"
