"""Language models without an API key (#403).

With neither a key nor an explicit server address, no model is configured:
no client is created, so nothing (no transcript) is sent to the default
hosted address, and model steps report that no model is configured.

A local server (Ollama, vLLM, llama.cpp) often runs without a key. Every
model call refused to run when TEXT_MODEL_API_KEY was empty, although the
client was built with a placeholder for exactly this case, and the chat
client was never created at all. A dedicated chat model was only used when
it had its own key.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import src.services.llm as llm


class _FakeOpenAI:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setattr(llm, "OpenAI", _FakeOpenAI)
    main = object()
    monkeypatch.setattr(llm, "client", main)

    def configure(text_key=None, text_url="http://llm.lan/v1", chat_key=None, chat_url=None, chat_name=None):
        monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", text_key)
        monkeypatch.setattr(llm, "TEXT_MODEL_BASE_URL", text_url)
        monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "text-model")
        monkeypatch.setattr(llm, "CHAT_MODEL_API_KEY", chat_key)
        monkeypatch.setattr(llm, "CHAT_MODEL_BASE_URL", chat_url)
        monkeypatch.setattr(llm, "CHAT_MODEL_NAME", chat_name)
        return main
    return configure


_PROBE = (
    "import json, src.services.llm as l; "
    "print(json.dumps([l.TEXT_MODEL_CONFIGURED, l.client is not None]))"
)


def _clients(**env):
    import json
    import subprocess
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    clean = {k: v for k, v in os.environ.items()
             if not k.startswith(("TEXT_MODEL_", "CHAT_MODEL_"))}
    clean.update(env)
    out = subprocess.run([sys.executable, "-c", _PROBE], cwd=root, env=clean,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("env,expected", [
    ({}, [False, False]),                                              # nothing set: nothing is sent
    ({"TEXT_MODEL_BASE_URL": "http://llm.lan/v1"}, [True, True]),       # local server, no key
    ({"TEXT_MODEL_API_KEY": "sk-x"}, [True, True]),                     # hosted default with a key
])
def test_a_model_is_configured_only_when_set(env, expected):
    assert _clients(**env) == expected


def test_without_a_model_the_call_says_so(monkeypatch):
    monkeypatch.setattr(llm, "client", None)
    with pytest.raises(ValueError, match="No text model is configured"):
        llm.call_llm_completion([{"role": "user", "content": "hi"}])


@pytest.mark.parametrize('configured,expected', [(True, 'isAutoIdentifying || false'), (False, 'isAutoIdentifying || true')])
def test_identify_from_conversation_is_disabled_without_a_model(monkeypatch, configured, expected):
    """The button reads names from the conversation with the text model; voice
    matches need no model and appear as suggestions anyway."""
    import secrets
    from src.app import app, db
    from src.models import User
    monkeypatch.setattr(llm, 'TEXT_MODEL_CONFIGURED', configured)
    app.config['WTF_CSRF_ENABLED'] = False
    with app.app_context():
        s = secrets.token_hex(4)
        u = User(username=f'idb_{s}', email=f'idb_{s}@local.test', password='x')
        db.session.add(u)
        db.session.commit()
        try:
            client = app.test_client()
            with client.session_transaction() as sess:
                sess['_user_id'] = str(u.id)
            page = client.get('/')
            assert page.status_code == 200
            assert expected in page.get_data(as_text=True)
        finally:
            db.session.delete(u)
            db.session.commit()
