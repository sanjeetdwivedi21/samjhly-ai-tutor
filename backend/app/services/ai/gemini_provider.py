import logging
import time
from collections.abc import Callable
from functools import lru_cache
from typing import TypeVar

from openai import APIConnectionError, OpenAI

from app.core.config import get_settings
from app.services.ai.base import AIProviderError, ChatProvider
from app.services.ai.nvidia_provider import (
    MAX_ATTEMPTS,
    RETRYABLE_STATUS,
    _retry_delay,
    _to_provider_error,
)

logger = logging.getLogger("samjhly")

T = TypeVar("T")

# Gemini 3 models "think" before answering, and that can use part of max_tokens.
# This extra room keeps the visible JSON from being cut off.
THINKING_HEADROOM_TOKENS = 1024


class GeminiProvider(ChatProvider):
    def __init__(self, client: OpenAI | None = None, sleep: Callable[[float], None] = time.sleep):
        settings = get_settings()
        if client is None:
            if not settings.gemini_api_key or not settings.gemini_model:
                raise AIProviderError("ai_not_configured", "The AI service is not configured.")
            client = OpenAI(
                base_url=settings.gemini_base_url,
                api_key=settings.gemini_api_key,
                timeout=90,
                max_retries=0,
            )
        self._client = client
        self._sleep = sleep
        self._model = settings.gemini_model

    def _with_retry(self, call: Callable[[], T]) -> T:
        last_error: Exception | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                return call()
            except Exception as error:  # noqa: BLE001 - classified right below
                status = getattr(error, "status_code", None)
                if status is None and not isinstance(error, APIConnectionError):
                    raise  # a bug in our own code, not a problem with the AI service
                last_error = error
                retryable = status is None or status in RETRYABLE_STATUS
                if not retryable or attempt == MAX_ATTEMPTS:
                    break
                delay = _retry_delay(error, attempt)
                logger.warning(
                    "Gemini call failed (status=%s). Retry %s of %s in %.0fs",
                    status,
                    attempt,
                    MAX_ATTEMPTS - 1,
                    delay,
                )
                self._sleep(delay)
        assert last_error is not None
        logger.error(
            "Gemini call failed for good (status=%s) detail=%s",
            getattr(last_error, "status_code", None),
            getattr(last_error, "body", None) or getattr(last_error, "message", None),
        )
        raise _to_provider_error(last_error) from last_error

    def complete(self, system: str, user: str, max_tokens: int = 1500) -> str:
        def call() -> str:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                max_tokens=max_tokens + THINKING_HEADROOM_TOKENS,
                reasoning_effort="low",
            )
            content = response.choices[0].message.content
            if not content or not content.strip():
                raise AIProviderError("ai_bad_response", "The AI service returned an empty reply.")
            return content

        return self._with_retry(call)


@lru_cache
def get_gemini_provider() -> GeminiProvider:
    return GeminiProvider()