import logging
import time
from collections.abc import Callable
from functools import lru_cache
from typing import TypeVar

from openai import APIConnectionError, OpenAI

from app.core.config import get_settings
from app.services.ai.base import AIProviderError, ChatProvider, EmbeddingProvider

logger = logging.getLogger("samjhly")

T = TypeVar("T")

RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504}
MAX_ATTEMPTS = 4
BASE_DELAY_SECONDS = 2.0
MAX_RETRY_AFTER_SECONDS = 30.0
EMBED_BATCH_SIZE = 16
MAX_INPUT_CHARS = 4000  # chunks are about 1000 characters; this only guards against accidents

# The chat model thinks before it answers, and thinking counts against max_tokens.
# Extra room keeps the visible answer from being squeezed out; if it still is, the budget is doubled.
REASONING_HEADROOM_TOKENS = 2000
MAX_TOKEN_BUDGET = 6000

# Chat only: thinking is switched off because it made some answers take minutes. Set to True to turn it back on.
CHAT_THINKING_ENABLED = False


def _retry_delay(error: Exception, attempt: int) -> float:
    delay = BASE_DELAY_SECONDS * 2 ** (attempt - 1)
    headers = getattr(getattr(error, "response", None), "headers", None)
    if headers:
        try:
            delay = max(delay, min(float(headers.get("retry-after", 0)), MAX_RETRY_AFTER_SECONDS))
        except (TypeError, ValueError):
            pass
    return delay


def _to_provider_error(error: Exception) -> AIProviderError:
    status = getattr(error, "status_code", None)
    if status in (401, 403):
        return AIProviderError(
            "ai_auth_error", "The AI service rejected our credentials, or the free credits are used up."
        )
    if status in (404, 410):
        return AIProviderError("ai_model_unavailable", "The configured AI model is no longer available.")
    if status == 429:
        return AIProviderError("ai_rate_limited", "The AI service is busy right now. Please try again in a minute.")
    return AIProviderError("ai_unavailable", "The AI service is not responding. Please try again.")


class NvidiaProvider(EmbeddingProvider, ChatProvider):
    def __init__(self, client: OpenAI | None = None, sleep: Callable[[float], None] = time.sleep):
        settings = get_settings()
        if client is None:
            if not settings.nvidia_api_key:
                raise AIProviderError("ai_not_configured", "The AI service is not configured.")
            # max_retries=0: we do our own retrying below, so attempts are counted in one place
            client = OpenAI(
                base_url=settings.nvidia_base_url,
                api_key=settings.nvidia_api_key,
                timeout=120,
                max_retries=0,
            )
        self._client = client
        self._sleep = sleep
        self._embed_model = settings.nvidia_embed_model
        self._chat_model = settings.nvidia_llm_model
        self.dimension = settings.embed_dim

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
                    "AI call failed (status=%s). Retry %s of %s in %.0fs",
                    status,
                    attempt,
                    MAX_ATTEMPTS - 1,
                    delay,
                )
                self._sleep(delay)
        assert last_error is not None
        logger.error(
            "AI call failed for good (status=%s) detail=%s",
            getattr(last_error, "status_code", None),
            getattr(last_error, "body", None) or getattr(last_error, "message", None),
        )
        raise _to_provider_error(last_error) from last_error

    # ---------- embeddings ----------

    def _embed(self, texts: list[str], input_type: str) -> list[list[float]]:
        def call() -> list[list[float]]:
            response = self._client.embeddings.create(
                model=self._embed_model,
                input=texts,
                extra_body={"input_type": input_type, "truncate": "END", "dimensions": self.dimension},
            )
            ordered = sorted(response.data, key=lambda item: getattr(item, "index", 0))
            return [item.embedding for item in ordered]

        vectors = self._with_retry(call)
        if len(vectors) != len(texts):
            raise AIProviderError("ai_bad_response", "The AI service returned an unexpected response.")
        if any(len(vector) != self.dimension for vector in vectors):
            raise AIProviderError("ai_bad_response", "The AI service returned vectors of an unexpected size.")
        return vectors

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), EMBED_BATCH_SIZE):
            batch = [text[:MAX_INPUT_CHARS] for text in texts[start : start + EMBED_BATCH_SIZE]]
            vectors.extend(self._embed(batch, "passage"))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text[:MAX_INPUT_CHARS]], "query")[0]

    # ---------- chat ----------

    def _chat_once(self, system: str, user: str, token_budget: int) -> tuple[str, str | None]:
        """One chat call. Returns (reply text, finish_reason); the text is empty if the model said nothing."""

        def call() -> tuple[str, str | None]:
            started = time.monotonic()
            try:
                response = self._client.chat.completions.create(
                    model=self._chat_model,
                    messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                    temperature=0,
                    max_tokens=token_budget,
                    extra_body={"chat_template_kwargs": {"enable_thinking": CHAT_THINKING_ENABLED}},
                )
            except Exception as error:  # noqa: BLE001 - logged, then re-raised unchanged
                logger.warning(
                    "AI chat call failed after %.1fs: %s", time.monotonic() - started, type(error).__name__
                )
                raise
            choice = response.choices[0]
            content = choice.message.content or ""
            finish_reason = getattr(choice, "finish_reason", None)
            usage = getattr(response, "usage", None)
            logger.info(
                "AI chat call took %.1fs budget=%s finish_reason=%s usage=%s",
                time.monotonic() - started,
                token_budget,
                finish_reason,
                usage,
            )
            if not content.strip():
                logger.error("AI returned an empty reply: finish_reason=%s usage=%s", finish_reason, usage)
                return "", finish_reason
            return content, finish_reason

        return self._with_retry(call)

    def complete(self, system: str, user: str, max_tokens: int = 1500) -> str:
        budget = max_tokens + REASONING_HEADROOM_TOKENS
        while True:
            content, finish_reason = self._chat_once(system, user, budget)
            if content:
                return content
            if finish_reason == "length" and budget < MAX_TOKEN_BUDGET:
                budget = min(budget * 2, MAX_TOKEN_BUDGET)
                logger.warning("Reply was cut off before any text. Retrying with max_tokens=%s", budget)
                continue
            raise AIProviderError("ai_bad_response", "The AI service returned an empty reply.")


@lru_cache
def _provider() -> NvidiaProvider:
    return NvidiaProvider()


def get_ai_provider() -> EmbeddingProvider:
    return _provider()


def get_chat_provider() -> ChatProvider:
    if get_settings().chat_provider.strip().lower() == "gemini":
        from app.services.ai.gemini_provider import get_gemini_provider

        return get_gemini_provider()
    return _provider()