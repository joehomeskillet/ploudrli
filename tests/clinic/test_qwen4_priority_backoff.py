"""Qwen4 priority header and 503 Retry-After backoff for title/summary.

Simulated OpenAI-compatible server: background priority on summarization and
title, no priority on chat, retry after 503+Retry-After, fail cleanly on
connection refused. CLINIC_LLM_MAX_RETRIES stays 0 for other errors.
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import pytest
from openai import APIStatusError, OpenAI

from src.clinic import llm_limits
import src.services.llm as llm


def _ok_body(content='ok'):
    return {
        'id': 'c1', 'object': 'chat.completion', 'created': 0, 'model': 'test',
        'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': content},
                     'finish_reason': 'stop'}],
        'usage': {'prompt_tokens': 1, 'completion_tokens': 1, 'total_tokens': 2},
    }


class ScriptedLLM:
    """Threading HTTP server that records headers and follows a response script."""

    def __init__(self, script):
        self.script = list(script)
        self.calls = []
        self._server = None
        self._thread = None

    def __enter__(self):
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                length = int(self.headers.get('Content-Length') or 0)
                self.rfile.read(length)
                fake.calls.append({
                    'path': self.path,
                    'priority': self.headers.get('X-Qwen4-Priority'),
                })
                if not fake.script:
                    status, headers, body = 500, {}, {'error': 'no script left'}
                else:
                    status, headers, body = fake.script.pop(0)
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                for key, value in headers.items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(data)

        self._server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(5)

    @property
    def url(self):
        host, port = self._server.server_address[:2]
        return f'http://{host}:{port}/v1'


@pytest.fixture
def clinic_timeout(monkeypatch):
    monkeypatch.setenv('CLINIC_LLM_TIMEOUT_SECONDS', '30')
    monkeypatch.setenv('CLINIC_LLM_MAX_RETRIES', '0')
    monkeypatch.setenv('CLINIC_LLM_BUSY_ATTEMPTS', '3')
    monkeypatch.setenv('CLINIC_LLM_BUSY_WAIT_CAP_SECONDS', '5')


def _run(monkeypatch, url, operation_type):
    sleeps = []

    def record_sleep(seconds):
        sleeps.append(seconds)

    client = OpenAI(api_key='synthetic', base_url=url, max_retries=0,
                    timeout=httpx.Timeout(5.0))
    monkeypatch.setattr(llm, 'client', client)
    monkeypatch.setattr(llm, 'TEXT_MODEL_NAME', 'Qwen4-test')
    monkeypatch.setattr(llm, 'TEXT_MODEL_EXTRA_BODY', {})
    monkeypatch.setattr(llm, 'TEXT_MODEL_EXTRA_BODY_ERROR', None)
    # Keep sleep_for_busy budget checks; only skip the real wall-clock wait.
    monkeypatch.setattr(llm_limits.time, 'sleep', record_sleep)
    reply = llm.call_llm_completion(
        [{'role': 'user', 'content': 'neutral'}],
        operation_type=operation_type,
    )
    return reply, sleeps


def test_summary_and_title_send_background_priority(clinic_timeout, monkeypatch):
    with ScriptedLLM([(200, {}, _ok_body('Titel')),
                      (200, {}, _ok_body('Zusammenfassung'))]) as server:
        title, _ = _run(monkeypatch, server.url, 'title_generation')
        summary, _ = _run(monkeypatch, server.url, 'summarization')
    assert title.choices[0].message.content == 'Titel'
    assert summary.choices[0].message.content == 'Zusammenfassung'
    assert [c['priority'] for c in server.calls] == ['background', 'background']


def test_chat_sends_no_priority_header(clinic_timeout, monkeypatch):
    with ScriptedLLM([(200, {}, _ok_body('Hallo'))]) as server:
        reply, _ = _run(monkeypatch, server.url, 'chat')
    assert reply.choices[0].message.content == 'Hallo'
    assert server.calls[0]['priority'] is None


def test_503_with_retry_after_retries_then_succeeds(clinic_timeout, monkeypatch):
    script = [
        (503, {'Retry-After': '2'}, {'error': 'busy'}),
        (503, {'Retry-After': '2'}, {'error': 'busy'}),
        (200, {}, _ok_body('fertig')),
    ]
    with ScriptedLLM(script) as server:
        reply, sleeps = _run(monkeypatch, server.url, 'summarization')
    assert reply.choices[0].message.content == 'fertig'
    assert len(server.calls) == 3
    assert sleeps == [2.0, 2.0]
    assert all(c['priority'] == 'background' for c in server.calls)


def test_503_without_retry_after_does_not_retry(clinic_timeout, monkeypatch):
    with ScriptedLLM([(503, {}, {'error': 'busy'})]) as server:
        with pytest.raises(APIStatusError) as raised:
            _run(monkeypatch, server.url, 'summarization')
    assert raised.value.status_code == 503
    assert len(server.calls) == 1


def test_connection_refused_fails_once(clinic_timeout, monkeypatch):
    # Port with nothing listening: OpenAI raises APIConnectionError.
    from openai import APIConnectionError

    url = 'http://127.0.0.1:1/v1'
    client = OpenAI(api_key='synthetic', base_url=url, max_retries=0,
                    timeout=httpx.Timeout(2.0))
    monkeypatch.setattr(llm, 'client', client)
    monkeypatch.setattr(llm, 'TEXT_MODEL_NAME', 'Qwen4-test')
    monkeypatch.setattr(llm, 'TEXT_MODEL_EXTRA_BODY', {})
    monkeypatch.setattr(llm, 'TEXT_MODEL_EXTRA_BODY_ERROR', None)
    with pytest.raises(APIConnectionError):
        llm.call_llm_completion(
            [{'role': 'user', 'content': 'neutral'}],
            operation_type='summarization',
        )


def test_busy_wait_respects_overall_timeout(clinic_timeout, monkeypatch):
    monkeypatch.setenv('CLINIC_LLM_TIMEOUT_SECONDS', '3')
    script = [(503, {'Retry-After': '120'}, {'error': 'busy'})]
    with ScriptedLLM(script) as server:
        # Cap clamps 120 → 5; remaining budget is under 5 after the first create.
        monkeypatch.setattr(llm_limits, 'busy_deadline', lambda started: started + 0.01)
        with pytest.raises(APIStatusError) as raised:
            _run(monkeypatch, server.url, 'title')
    assert raised.value.status_code == 503
    assert len(server.calls) == 1


def test_priority_helpers():
    assert llm_limits.priority_headers('summarization') == {
        'X-Qwen4-Priority': 'background'}
    assert llm_limits.priority_headers('title_generation') == {
        'X-Qwen4-Priority': 'background'}
    assert llm_limits.priority_headers('title') == {
        'X-Qwen4-Priority': 'background'}
    assert llm_limits.priority_headers('chat') == {}
    assert llm_limits.priority_headers(None) == {}
    assert llm_limits.retry_after_seconds({'Retry-After': '90'}) == 90.0
    assert llm_limits.retry_after_seconds({'Retry-After': '999'}, cap=10) == 10.0
    assert llm_limits.retry_after_seconds({}) is None


def test_other_errors_still_use_clinic_max_retries_zero(clinic_timeout, monkeypatch):
    """A non-503 failure is not retried by the busy loop (SDK max_retries=0)."""
    with ScriptedLLM([(500, {}, {'error': 'boom'})]) as server:
        with pytest.raises(APIStatusError) as raised:
            _run(monkeypatch, server.url, 'summarization')
    assert raised.value.status_code == 500
    assert len(server.calls) == 1
