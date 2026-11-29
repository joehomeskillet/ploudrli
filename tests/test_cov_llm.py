"""
Coverage tests for src/services/llm.py — the LLM client wrapper.

Covers:
- Module config helpers: is_gpt5_model, is_using_openai_api
- call_llm_completion: success, param passthrough,
  GPT-5 branch, error/timeout handling, budget enforcement, token tracking,
  empty-content logging, streaming path
- format_api_error_message: all branches

Strategy: the OpenAI client lives at module level (src.services.llm.client).
We patch that object plus the relevant module-level config constants so no
network is touched and behaviour is deterministic.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

import src.services.llm as llm
from src.services.llm import (
    is_gpt5_model,
    is_using_openai_api,
    call_llm_completion,
    format_api_error_message,
    extract_cache_tokens,
    TokenBudgetExceeded,
)


# ---------------------------------------------------------------------------
# Helpers to build canned completion / chunk objects
# ---------------------------------------------------------------------------

def make_usage(prompt=10, completion=5, total=15, cost=None):
    usage = SimpleNamespace(
        prompt_tokens=prompt,
        completion_tokens=completion,
        total_tokens=total,
    )
    if cost is not None:
        usage.cost = cost
    return usage


def make_message(content="hello", **extra):
    msg = SimpleNamespace(content=content)
    for k, v in extra.items():
        setattr(msg, k, v)
    return msg


def make_choice(content="hello", finish_reason="stop", **msg_extra):
    return SimpleNamespace(
        message=make_message(content, **msg_extra),
        finish_reason=finish_reason,
    )


def make_completion(content="hello", usage=None, finish_reason="stop", **msg_extra):
    return SimpleNamespace(
        choices=[make_choice(content, finish_reason, **msg_extra)],
        usage=usage,
    )





class FakeClient:
    """Stand-in for the OpenAI client exposing chat.completions.create."""

    def __init__(self, return_value=None, side_effect=None):
        self.create = MagicMock(return_value=return_value, side_effect=side_effect)
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self.create)
        )

    def with_options(self, **options):
        return self


def install_client(monkeypatch, **kwargs):
    fake = FakeClient(**kwargs)
    monkeypatch.setattr(llm, "client", fake)
    return fake


# ===========================================================================
# is_gpt5_model
# ===========================================================================

def test_is_gpt5_model_true_prefix():
    assert is_gpt5_model("gpt-5-turbo") is True


def test_is_gpt5_model_true_exact():
    assert is_gpt5_model("gpt-5-mini") is True


def test_is_gpt5_model_case_insensitive():
    assert is_gpt5_model("GPT-5") is True


def test_is_gpt5_model_false():
    assert is_gpt5_model("gpt-4o") is False


def test_is_gpt5_model_none():
    assert is_gpt5_model(None) is False


def test_is_gpt5_model_empty():
    assert is_gpt5_model("") is False


# ===========================================================================
# is_using_openai_api
# ===========================================================================

def test_is_using_openai_api_true(monkeypatch):
    monkeypatch.setattr(llm, "TEXT_MODEL_BASE_URL", "https://api.openai.com/v1")
    assert is_using_openai_api() is True


def test_is_using_openai_api_false(monkeypatch):
    monkeypatch.setattr(llm, "TEXT_MODEL_BASE_URL", "https://openrouter.ai/api/v1")
    assert is_using_openai_api() is False


# ===========================================================================
# get_chat_config
# ===========================================================================

# ===========================================================================
# call_llm_completion — guard clauses
# ===========================================================================

def test_call_llm_completion_no_client(monkeypatch):
    monkeypatch.setattr(llm, "client", None)
    with pytest.raises(ValueError, match="No text model is configured"):
        call_llm_completion([{"role": "user", "content": "hi"}])


def test_call_llm_completion_without_api_key(monkeypatch):
    # A local server needs no key (#403): the call goes through.
    install_client(monkeypatch, return_value=make_completion("local"))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", None)
    resp = call_llm_completion([{"role": "user", "content": "hi"}])
    assert resp.choices[0].message.content == "local"


# ===========================================================================
# call_llm_completion — success / passthrough
# ===========================================================================

def test_call_llm_completion_success_returns_content(monkeypatch):
    fake = install_client(monkeypatch, return_value=make_completion("the answer"))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    resp = call_llm_completion(
        [{"role": "user", "content": "q"}],
        temperature=0.3,
        max_tokens=128,
    )
    assert resp.choices[0].message.content == "the answer"
    kwargs = fake.create.call_args.kwargs
    assert kwargs["model"] == "gpt-4o"
    assert kwargs["temperature"] == 0.3
    assert kwargs["max_tokens"] == 128
    assert kwargs["stream"] is False


def test_call_llm_completion_response_format_passthrough(monkeypatch):
    fake = install_client(monkeypatch, return_value=make_completion("{}"))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    call_llm_completion(
        [{"role": "user", "content": "q"}],
        response_format={"type": "json_object"},
    )
    assert fake.create.call_args.kwargs["response_format"] == {"type": "json_object"}


def test_call_llm_completion_gpt5_branch(monkeypatch):
    fake = install_client(monkeypatch, return_value=make_completion("ok"))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-5")
    monkeypatch.setattr(llm, "TEXT_MODEL_BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("GPT5_REASONING_EFFORT", "high")
    monkeypatch.setenv("GPT5_VERBOSITY", "low")
    call_llm_completion([{"role": "user", "content": "q"}], max_tokens=200)
    kwargs = fake.create.call_args.kwargs
    assert kwargs["reasoning_effort"] == "high"
    assert kwargs["verbosity"] == "low"
    assert kwargs["max_completion_tokens"] == 200
    assert "temperature" not in kwargs
    assert "max_tokens" not in kwargs


def test_call_llm_completion_streaming_adds_stream_options(monkeypatch):
    fake = install_client(monkeypatch, return_value=iter([]))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    monkeypatch.setattr(llm, "ENABLE_STREAM_OPTIONS", True)
    call_llm_completion([{"role": "user", "content": "q"}], stream=True)
    kwargs = fake.create.call_args.kwargs
    assert kwargs["stream"] is True
    assert kwargs["stream_options"] == {"include_usage": True}


def test_call_llm_completion_streaming_no_stream_options(monkeypatch):
    fake = install_client(monkeypatch, return_value=iter([]))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    monkeypatch.setattr(llm, "ENABLE_STREAM_OPTIONS", False)
    call_llm_completion([{"role": "user", "content": "q"}], stream=True)
    assert "stream_options" not in fake.create.call_args.kwargs


def test_call_llm_completion_empty_content_logs(monkeypatch):
    completion = make_completion(content="", refusal="nope", tool_calls=None)
    install_client(monkeypatch, return_value=completion)
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    # Should not raise; just logs warnings about empty content.
    resp = call_llm_completion([{"role": "user", "content": "q"}])
    assert resp.choices[0].message.content == ""


# ===========================================================================
# call_llm_completion — error / timeout handling
# ===========================================================================

def test_call_llm_completion_generic_error_reraised(monkeypatch):
    install_client(monkeypatch, side_effect=RuntimeError("boom"))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    with pytest.raises(RuntimeError, match="boom"):
        call_llm_completion([{"role": "user", "content": "q"}])


def test_call_llm_completion_timeout_reraised(monkeypatch):
    from openai import APITimeoutError
    err = APITimeoutError(request=MagicMock())
    install_client(monkeypatch, side_effect=err)
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    with pytest.raises(APITimeoutError):
        call_llm_completion([{"role": "user", "content": "q"}])


# ===========================================================================
# call_llm_completion — budget + token tracking
# ===========================================================================

def test_call_llm_completion_budget_exceeded(monkeypatch):
    install_client(monkeypatch, return_value=make_completion("ok"))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_tracker = MagicMock()
    fake_tracker.check_budget.return_value = (False, 120.0, "over budget")
    with patch("src.services.token_tracking.token_tracker", fake_tracker):
        with pytest.raises(TokenBudgetExceeded):
            call_llm_completion(
                [{"role": "user", "content": "q"}],
                user_id=99001,
                operation_type="summarization",
            )


def test_call_llm_completion_records_usage(monkeypatch):
    usage = make_usage(prompt=11, completion=7, total=18, cost=0.001)
    install_client(monkeypatch, return_value=make_completion("ok", usage=usage))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_tracker = MagicMock()
    fake_tracker.check_budget.return_value = (True, 50.0, None)
    with patch("src.services.token_tracking.token_tracker", fake_tracker):
        call_llm_completion(
            [{"role": "user", "content": "q"}],
            user_id=99002,
            operation_type="summarization",
        )
    fake_tracker.record_usage.assert_called_once()
    rec_kwargs = fake_tracker.record_usage.call_args.kwargs
    assert rec_kwargs["user_id"] == 99002
    assert rec_kwargs["prompt_tokens"] == 11
    assert rec_kwargs["completion_tokens"] == 7
    assert rec_kwargs["total_tokens"] == 18
    assert rec_kwargs["cost"] == 0.001
    # No cache fields on this usage object → defaults to 0.
    assert rec_kwargs["cached_tokens"] == 0
    assert rec_kwargs["cache_write_tokens"] == 0


def test_call_llm_completion_records_cache_tokens(monkeypatch):
    """When the provider reports prefix-cache reads/writes, they reach the
    tracker so the admin dashboard can show them."""
    usage = make_usage(prompt=8000, completion=20, total=8020)
    usage.prompt_tokens_details = SimpleNamespace(cached_tokens=6000)
    usage.cache_creation_input_tokens = 1500
    install_client(monkeypatch, return_value=make_completion("ok", usage=usage))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_tracker = MagicMock()
    fake_tracker.check_budget.return_value = (True, 50.0, None)
    with patch("src.services.token_tracking.token_tracker", fake_tracker):
        call_llm_completion(
            [{"role": "user", "content": "q"}],
            user_id=99012,
            operation_type="summarization",
        )
    rec_kwargs = fake_tracker.record_usage.call_args.kwargs
    assert rec_kwargs["cached_tokens"] == 6000
    assert rec_kwargs["cache_write_tokens"] == 1500


# ---------------------------------------------------------------------------
# extract_cache_tokens — provider shape probing
# ---------------------------------------------------------------------------

def test_extract_cache_tokens_none_usage():
    assert extract_cache_tokens(None) == (0, 0)


def test_extract_cache_tokens_openai_shape():
    usage = SimpleNamespace(
        prompt_tokens_details=SimpleNamespace(cached_tokens=4096)
    )
    assert extract_cache_tokens(usage) == (4096, 0)


def test_extract_cache_tokens_anthropic_shape():
    usage = SimpleNamespace(
        cache_read_input_tokens=2048,
        cache_creation_input_tokens=512,
    )
    assert extract_cache_tokens(usage) == (2048, 512)


def test_extract_cache_tokens_dict_shape():
    usage = {
        "prompt_tokens_details": {"cached_tokens": 100, "cache_write_tokens": 30},
    }
    assert extract_cache_tokens(usage) == (100, 30)


def test_extract_cache_tokens_missing_fields_default_zero():
    # A usage object with the standard fields but no cache details.
    assert extract_cache_tokens(make_usage()) == (0, 0)


def test_extract_cache_tokens_handles_garbage_values():
    usage = SimpleNamespace(
        prompt_tokens_details=SimpleNamespace(cached_tokens="not-a-number"),
        cache_creation_input_tokens=None,
    )
    assert extract_cache_tokens(usage) == (0, 0)


def test_call_llm_completion_budget_warning_near_limit(monkeypatch):
    install_client(monkeypatch, return_value=make_completion("ok", usage=make_usage()))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_tracker = MagicMock()
    fake_tracker.check_budget.return_value = (True, 85.0, None)
    with patch("src.services.token_tracking.token_tracker", fake_tracker):
        resp = call_llm_completion(
            [{"role": "user", "content": "q"}],
            user_id=99003,
            operation_type="chat",
        )
    assert resp.choices[0].message.content == "ok"


def test_call_llm_completion_budget_check_error_non_blocking(monkeypatch):
    install_client(monkeypatch, return_value=make_completion("ok"))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_tracker = MagicMock()
    fake_tracker.check_budget.side_effect = RuntimeError("db down")
    with patch("src.services.token_tracking.token_tracker", fake_tracker):
        # Budget check failure must not block the call.
        resp = call_llm_completion(
            [{"role": "user", "content": "q"}],
            user_id=99004,
            operation_type="chat",
        )
    assert resp.choices[0].message.content == "ok"


def test_call_llm_completion_record_usage_error_non_blocking(monkeypatch):
    usage = make_usage()
    install_client(monkeypatch, return_value=make_completion("ok", usage=usage))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_tracker = MagicMock()
    fake_tracker.check_budget.return_value = (True, 10.0, None)
    fake_tracker.record_usage.side_effect = RuntimeError("write failed")
    with patch("src.services.token_tracking.token_tracker", fake_tracker):
        resp = call_llm_completion(
            [{"role": "user", "content": "q"}],
            user_id=99005,
            operation_type="chat",
        )
    assert resp.choices[0].message.content == "ok"


# ===========================================================================
# call_chat_completion
# ===========================================================================

# ===========================================================================
# format_api_error_message
# ===========================================================================

def test_format_error_context_length():
    msg = format_api_error_message("This model's maximum context length is 4096 tokens")
    assert "too long" in msg


def test_format_error_rate_limit():
    assert "rate limit" in format_api_error_message("429 Rate limit reached").lower()


def test_format_error_insufficient_funds():
    assert "quota exceeded" in format_api_error_message("insufficient funds on account").lower()


def test_format_error_quota_exceeded():
    assert "quota exceeded" in format_api_error_message("Your quota exceeded").lower()


def test_format_error_timeout():
    assert "timed out" in format_api_error_message("Request timeout occurred").lower()


def test_format_error_generic():
    out = format_api_error_message("some weird error")
    assert "some weird error" in out
    assert out.startswith("[Summary generation failed")


# ===========================================================================
# MUTATION-VERIFIED coverage for budget / token-usage / GPT-5 / stream-options
# logic that no existing test catches.
#
# Each test below is paired with the exact source line + mutation it kills.
# ===========================================================================

def _msgs():
    return [{"role": "user", "content": "q"}]


# --- line 192: budget check only when BOTH user_id and operation_type set ---

def test_call_llm_budget_skipped_with_only_user_id(monkeypatch):
    # user_id set but operation_type None -> budget check AND usage record must
    # both be skipped. Kills line 192 `and operation_type`->`or operation_type`
    # and line 261 `and operation_type`->`or operation_type`.
    install_client(monkeypatch, return_value=make_completion("ok", usage=make_usage()))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_tracker = MagicMock()
    with patch("src.services.token_tracking.token_tracker", fake_tracker):
        call_llm_completion(_msgs(), user_id=42)  # no operation_type
    fake_tracker.check_budget.assert_not_called()
    fake_tracker.record_usage.assert_not_called()


def test_call_llm_budget_skipped_with_only_operation_type(monkeypatch):
    # operation_type set but user_id None -> still skipped. Kills line 192/261
    # `user_id and`->`user_id or` mutations.
    install_client(monkeypatch, return_value=make_completion("ok", usage=make_usage()))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_tracker = MagicMock()
    with patch("src.services.token_tracking.token_tracker", fake_tracker):
        call_llm_completion(_msgs(), operation_type="chat")  # no user_id
    fake_tracker.check_budget.assert_not_called()
    fake_tracker.record_usage.assert_not_called()


# --- line 261: usage recorded only on non-stream response with all conditions ---

def test_call_llm_records_usage_only_when_not_streaming(monkeypatch):
    # stream=True with usage present -> record_usage must NOT fire (the
    # `not stream` guard). Kills line 261 `not stream`->`stream`.
    install_client(monkeypatch, return_value=iter([]))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_tracker = MagicMock()
    fake_tracker.check_budget.return_value = (True, 10.0, None)
    with patch("src.services.token_tracking.token_tracker", fake_tracker):
        call_llm_completion(_msgs(), user_id=1, operation_type="chat", stream=True)
    fake_tracker.record_usage.assert_not_called()


# --- line 198: near-limit WARNING logged at usage_pct >= 80 (exactly) ---

def test_call_llm_budget_warning_logged_at_80(monkeypatch):
    install_client(monkeypatch, return_value=make_completion("ok", usage=make_usage()))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_logger = MagicMock()
    monkeypatch.setattr(llm, "logger", fake_logger)
    fake_tracker = MagicMock()
    fake_tracker.check_budget.return_value = (True, 80.0, None)
    with patch("src.services.token_tracking.token_tracker", fake_tracker):
        call_llm_completion(_msgs(), user_id=7, operation_type="chat")
    assert any("of token budget" in str(c.args[0]) for c in fake_logger.warning.call_args_list)


def test_call_llm_budget_no_warning_below_80(monkeypatch):
    install_client(monkeypatch, return_value=make_completion("ok", usage=make_usage()))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_logger = MagicMock()
    monkeypatch.setattr(llm, "logger", fake_logger)
    fake_tracker = MagicMock()
    fake_tracker.check_budget.return_value = (True, 79.0, None)
    with patch("src.services.token_tracking.token_tracker", fake_tracker):
        call_llm_completion(_msgs(), user_id=7, operation_type="chat")
    assert not any("of token budget" in str(c.args[0]) for c in fake_logger.warning.call_args_list)


# --- line 208: GPT-5 path requires gpt-5 model AND OpenAI API ---

def test_call_llm_gpt5_not_triggered_on_non_openai_api(monkeypatch):
    # gpt-5 model name but a non-OpenAI base URL -> GPT-5 branch must NOT be
    # taken. Kills line 208 `and is_using_openai_api()`->`or is_using_openai_api()`.
    fake = install_client(monkeypatch, return_value=make_completion("ok"))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-5")
    monkeypatch.setattr(llm, "TEXT_MODEL_BASE_URL", "https://openrouter.ai/api/v1")
    call_llm_completion(_msgs(), temperature=0.5, max_tokens=100)
    kwargs = fake.create.call_args.kwargs
    assert "reasoning_effort" not in kwargs
    assert "verbosity" not in kwargs
    assert "max_completion_tokens" not in kwargs
    assert kwargs["temperature"] == 0.5
    assert kwargs["max_tokens"] == 100


# --- line 279: empty-content path logs a warning; non-empty does not ---

def test_call_llm_empty_content_logs_warning(monkeypatch):
    install_client(monkeypatch, return_value=make_completion(content=""))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_logger = MagicMock()
    monkeypatch.setattr(llm, "logger", fake_logger)
    call_llm_completion(_msgs())
    assert any("empty content" in str(c.args[0]).lower() for c in fake_logger.warning.call_args_list)


def test_call_llm_nonempty_content_no_empty_warning(monkeypatch):
    install_client(monkeypatch, return_value=make_completion("hello"))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    fake_logger = MagicMock()
    monkeypatch.setattr(llm, "logger", fake_logger)
    call_llm_completion(_msgs())
    assert not any("empty content" in str(c.args[0]).lower() for c in fake_logger.warning.call_args_list)


# --- line 218: stream_options only added when streaming AND the flag ---

def test_call_llm_no_stream_options_when_not_streaming(monkeypatch):
    # stream=False with flag enabled -> no stream_options. Kills line 218
    # `stream and ENABLE_STREAM_OPTIONS`->`stream or ENABLE_STREAM_OPTIONS`.
    fake = install_client(monkeypatch, return_value=make_completion("ok"))
    monkeypatch.setattr(llm, "TEXT_MODEL_API_KEY", "test-key")
    monkeypatch.setattr(llm, "TEXT_MODEL_NAME", "gpt-4o")
    monkeypatch.setattr(llm, "ENABLE_STREAM_OPTIONS", True)
    call_llm_completion(_msgs())  # stream defaults to False
    assert "stream_options" not in fake.create.call_args.kwargs


# --- line 364: same gating in call_chat_completion ---

# --- lines 335/341/395: budget/usage gating mirrored in call_chat_completion ---

# --- line 68: get_chat_config selects dedicated chat only when BOTH key+name set ---

# --- line 122: separate chat client only when CHAT key set AND differs from TEXT ---

def _load_fresh_llm(monkeypatch, env):
    """Import a fresh, isolated copy of src.services.llm under the given env so
    the module-level chat-client selection (line 122) can be exercised without
    clobbering the shared module instance other tests rely on."""
    import importlib.util
    for k, v in env.items():
        if v is None:
            monkeypatch.delenv(k, raising=False)
        else:
            monkeypatch.setenv(k, v)
    spec = importlib.util.spec_from_file_location("src.services._llm_fresh", llm.__file__)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
