"""Default output language for LLM text (summary, title, chat)."""

from __future__ import annotations

CLINIC_DEFAULT_OUTPUT_LANGUAGE = 'German'


def effective_output_language(user_output_language: str | None) -> str:
    return user_output_language or CLINIC_DEFAULT_OUTPUT_LANGUAGE
