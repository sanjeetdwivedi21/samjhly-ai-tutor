import json
import logging
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.services.ai.base import AIProviderError, ChatProvider

logger = logging.getLogger("samjhly")

T = TypeVar("T", bound=BaseModel)

MAX_ATTEMPTS = 3

THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
CODE_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)
TRAILING_COMMA = re.compile(r",\s*([}\]])")


def _decode(text: str):
    """Decode the first JSON value in text, forgiving two common model mistakes.

    strict=False allows raw line breaks inside strings. A trailing comma before } or ] is removed
    only if the first attempt fails.
    """
    decoder = json.JSONDecoder(strict=False)
    try:
        value, _end = decoder.raw_decode(text)
    except json.JSONDecodeError:
        value, _end = decoder.raw_decode(TRAILING_COMMA.sub(r"\1", text))
    return value


def extract_json(raw: str) -> dict:
    """Find the first JSON object in a model reply (ignores <think> blocks, code fences and chatter)."""
    text = THINK_BLOCK.sub("", raw).strip()
    fenced = CODE_FENCE.search(text)
    if fenced:
        text = fenced.group(1).strip()
    start = text.find("{")
    if start == -1:
        raise ValueError("no JSON object found in the reply")
    value = _decode(text[start:])
    if not isinstance(value, dict):
        raise ValueError("the JSON value is not an object")
    return value


def _describe(error: Exception) -> str:
    """A short description that is safe to log: error kinds and positions, never the model's text."""
    if isinstance(error, ValidationError):
        return "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])}: {item['type']}" for item in error.errors()[:5]
        )
    if isinstance(error, json.JSONDecodeError):
        return f"{error.msg} at character {error.pos}"
    return str(error)[:120]


def generate_structured(
    chat: ChatProvider, model: type[T], system: str, user: str, max_tokens: int = 1500
) -> T:
    """Ask for JSON and validate it with Pydantic. Up to 3 attempts, then a safe error."""
    prompt = user
    for attempt in range(1, MAX_ATTEMPTS + 1):
        reply = chat.complete(system, prompt, max_tokens)
        try:
            return model.model_validate(extract_json(reply))
        except (ValueError, ValidationError) as error:
            reason = _describe(error)
            logger.warning("Structured output invalid (attempt %s of %s): %s", attempt, MAX_ATTEMPTS, reason)
            prompt = (
                f"{user}\n\nYour previous reply was not valid ({reason}). "
                "Reply again with ONLY one JSON object. Keep every string on a single line, "
                'escape any double quote inside a string as \\", and write nothing before or after the JSON.'
            )
    raise AIProviderError("ai_bad_output", "The AI replied in an unexpected format. Please try again.")