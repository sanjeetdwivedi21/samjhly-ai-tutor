import json
import logging
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.services.ai.base import AIProviderError, ChatProvider

logger = logging.getLogger("samjhly")

T = TypeVar("T", bound=BaseModel)

MAX_ATTEMPTS = 3

# Added to every system prompt. Unescaped double quotes inside strings are the most common way a model breaks JSON.
JSON_RULES = (
    "\n\nJSON rules: reply with exactly one valid JSON object. Keep every string value on a single line. "
    "Never use double quotation marks inside a string value; use single quotes instead."
)

THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
CODE_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)
TRAILING_COMMA = re.compile(r",\s*([}\]])")


def _escape_inner_quotes(text: str) -> str:
    """Escape double quotes that sit inside a JSON string value (a common model mistake).

    A quote closes a string only when the next non-space character is , } ] or : (or the text ends);
    any other quote inside a string is escaped.
    """
    out: list[str] = []
    in_string = False
    i = 0
    length = len(text)
    while i < length:
        char = text[i]
        if in_string:
            if char == "\\" and i + 1 < length:
                out.append(char)
                out.append(text[i + 1])
                i += 2
                continue
            if char == '"':
                j = i + 1
                while j < length and text[j] in " \t\r\n":
                    j += 1
                if j >= length or text[j] in ",}]:":
                    in_string = False
                    out.append(char)
                else:
                    out.append('\\"')
            else:
                out.append(char)
        else:
            if char == '"':
                in_string = True
            out.append(char)
        i += 1
    return "".join(out)


def _decode(text: str):
    """Decode the first JSON value in text, forgiving common model mistakes.

    strict=False allows raw line breaks inside strings. If decoding still fails, trailing commas and
    unescaped inner quotes are repaired. The error of the first attempt is reported if nothing works.
    """
    decoder = json.JSONDecoder(strict=False)
    candidates = (
        text,
        TRAILING_COMMA.sub(r"\1", text),
        TRAILING_COMMA.sub(r"\1", _escape_inner_quotes(text)),
    )
    first_error: json.JSONDecodeError | None = None
    for candidate in candidates:
        try:
            value, _end = decoder.raw_decode(candidate)
            return value
        except json.JSONDecodeError as error:
            first_error = first_error or error
    assert first_error is not None
    raise first_error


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
    system = system + JSON_RULES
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
                "use single quotes instead of double quotes inside strings, and write nothing before or after the JSON."
            )
    raise AIProviderError("ai_bad_output", "The AI replied in an unexpected format. Please try again.")