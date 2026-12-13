"""Compare the chat model with default thinking and with thinking switched off. Prints no secrets."""
import time

from openai import OpenAI

from app.core.config import get_settings

SYSTEM = 'Reply with ONLY one JSON object: {"answerable": true, "answer": "one short sentence"}'
USER = "Question: What do plants need for photosynthesis?"


def run(label: str, extra_body: dict | None) -> None:
    settings = get_settings()
    client = OpenAI(
        base_url=settings.nvidia_base_url, api_key=settings.nvidia_api_key, timeout=120, max_retries=0
    )
    started = time.monotonic()
    try:
        response = client.chat.completions.create(
            model=settings.nvidia_llm_model,
            messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": USER}],
            temperature=0,
            max_tokens=800,
            extra_body=extra_body or {},
        )
    except Exception as error:  # noqa: BLE001
        print(f"[{label}] FAILED after {time.monotonic() - started:.1f}s: {type(error).__name__} {getattr(error, 'body', '')}")
        return
    choice = response.choices[0]
    content = (choice.message.content or "").strip()
    print(f"[{label}] {time.monotonic() - started:.1f}s finish_reason={choice.finish_reason} usage={response.usage}")
    print(f"[{label}] reply: {content[:200] if content else '(EMPTY)'}")


if __name__ == "__main__":
    run("default", None)
    run("thinking_off", {"chat_template_kwargs": {"enable_thinking": False}})