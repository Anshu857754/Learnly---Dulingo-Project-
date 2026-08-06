"""Thin, provider-agnostic wrapper around OpenRouter's OpenAI-compatible API.

Design points worth calling out in an interview:
- Model IDs are never hardcoded. `MODEL_PRIMARY`/`MODEL_FALLBACKS` come from
  env, so swapping which free-tier model backs the app is a config change,
  not a code change.
- Every call asks for JSON and validates it against a caller-supplied Pydantic
  schema. If parsing fails, we retry the SAME model once with a short "repair"
  message before giving up on it -- LLMs are usually one nudge away from
  valid JSON, and this is much cheaper than jumping straight to a fallback
  model.
- On a hard failure (rate limit, timeout, 5xx), we do NOT retry that model --
  we assume it's unavailable right now and move straight to the next one in
  the chain. Wasting retries against a dead model just adds latency.
- FastAPI endpoints that call into this module are declared as plain `def`
  (not `async def`) so FastAPI runs them in its threadpool -- this avoids
  needing an async LLM client and async SQLAlchemy just to avoid blocking the
  event loop, which would be extra complexity this 3-day build doesn't need.
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import TypeVar

from openai import APIStatusError, APITimeoutError, OpenAI
from pydantic import BaseModel, ValidationError

from app.config import get_settings

settings = get_settings()

T = TypeVar("T", bound=BaseModel)


class LLMAllModelsFailedError(Exception):
    """Raised when every configured model (and its retries) has failed.
    Every call site MUST catch this and degrade gracefully -- never let it
    bubble up as a raw 500 to the user."""


@lru_cache
def _get_client() -> OpenAI:
    return OpenAI(base_url=settings.openrouter_base_url, api_key=settings.openrouter_api_key)


def chat_completion_structured(
    system_prompt: str,
    user_prompt: str,
    response_schema: type[T],
    models: list[str] | None = None,
    max_retries_per_model: int = 2,
    temperature: float = 0.7,
) -> tuple[T, str]:
    """Call the model chain until one returns JSON matching `response_schema`.

    Returns (parsed_object, model_name_that_succeeded).
    Raises LLMAllModelsFailedError if every model/retry is exhausted.
    """
    models = models or settings.all_models
    if not models:
        raise LLMAllModelsFailedError(
            "No models configured. Set MODEL_PRIMARY and/or MODEL_FALLBACKS in the environment."
        )

    client = _get_client()
    schema_hint = json.dumps(response_schema.model_json_schema())
    last_error: Exception | None = None

    for model in models:
        messages: list[dict] = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"{user_prompt}\n\nRespond with ONLY a single JSON object matching this schema:\n{schema_hint}",
            },
        ]

        for _attempt in range(max_retries_per_model):
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    response_format={"type": "json_object"},
                    temperature=temperature,
                )
            except (APITimeoutError, APIStatusError) as exc:
                last_error = exc
                break  # this model is unavailable right now -- don't retry it, move on
            except Exception as exc:  # noqa: BLE001 - genuinely want a catch-all fallback here
                last_error = exc
                break

            content = response.choices[0].message.content or ""
            try:
                parsed = response_schema.model_validate_json(content)
                return parsed, model
            except (ValidationError, json.JSONDecodeError) as exc:
                last_error = exc
                messages.append({"role": "assistant", "content": content})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"That was not valid JSON matching the schema ({exc}). "
                            "Return ONLY the corrected JSON object, nothing else."
                        ),
                    }
                )
                continue  # retry same model with the repair prompt

    raise LLMAllModelsFailedError(f"All models exhausted. Last error: {last_error}")
