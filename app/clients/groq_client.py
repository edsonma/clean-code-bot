"""Groq Cloud API client wrapper.

Encapsulates authentication, request building, streaming, and basic
retry logic so callers only deal with messages-in / text-out.
"""

from __future__ import annotations

import sys
from typing import Generator

from groq import Groq, APIError

from config.settings import GROQ_API_KEY, DEFAULT_MODEL, MAX_TOKENS, TEMPERATURE


_MAX_RETRIES = 3


def _build_client() -> Groq:
    """Return an authenticated Groq client instance."""
    return Groq(api_key=GROQ_API_KEY)


def chat_completion(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    stream: bool = False,
) -> str:
    """Send a chat completion request to Groq and return the full response text.

    Args:
        messages: Conversation history in OpenAI-compatible format
            (list of ``{"role": ..., "content": ...}`` dicts).
        model: Model identifier. Falls back to ``DEFAULT_MODEL`` from config.
        stream: When True, tokens are printed to stdout as they arrive
            and the complete text is still returned at the end.

    Returns:
        The assistant's reply as a single string.

    Raises:
        SystemExit: After ``_MAX_RETRIES`` consecutive API failures.
    """
    client = _build_client()
    model = model or DEFAULT_MODEL

    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            if stream:
                return _stream_response(client, messages, model)
            return _batch_response(client, messages, model)
        except APIError as exc:
            if attempt == _MAX_RETRIES:
                print(
                    f"\nGroq API error after {_MAX_RETRIES} attempts: {exc}",
                    file=sys.stderr,
                )
                sys.exit(1)


def _batch_response(
    client: Groq,
    messages: list[dict[str, str]],
    model: str,
) -> str:
    """Perform a non-streaming completion and return the text."""
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=MAX_TOKENS,
        temperature=TEMPERATURE,
    )
    return response.choices[0].message.content


def _stream_response(
    client: Groq,
    messages: list[dict[str, str]],
    model: str,
) -> str:
    """Stream tokens to stdout and return the accumulated text."""
    stream = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=MAX_TOKENS,
        temperature=TEMPERATURE,
        stream=True,
    )

    chunks: list[str] = []
    for chunk in stream:
        token = chunk.choices[0].delta.content or ""
        chunks.append(token)
        print(token, end="", flush=True)

    print()
    return "".join(chunks)
