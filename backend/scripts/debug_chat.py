"""Show the RAW reply of the chat model for the grounded-answer prompt (about 1-2 calls).

Run from the backend folder:
    python -m scripts.debug_chat
    python -m scripts.debug_chat --model publisher/model-name
    python -m scripts.debug_chat --no-think
    python -m scripts.debug_chat --list instruct
"""
import sys
from uuid import uuid4

from openai import APIStatusError, OpenAI

from app.core.config import get_settings
from app.services.ask import LANGUAGE_NAMES, SYSTEM_PROMPT
from app.services.ai.structured import extract_json
from app.services.grounding import build_source_block
from app.services.retrieval import RetrievedChunk

CHUNKS = [
    RetrievedChunk(
        chunk_id=uuid4(),
        chunk_index=0,
        page_number=1,
        text=(
            "Photosynthesis is the process by which plants, algae and some bacteria convert light energy into "
            "chemical energy. In plants it takes place mainly in the chloroplasts, where chlorophyll absorbs "
            "red and blue light."
        ),
        score=1.0,
    ),
    RetrievedChunk(
        chunk_id=uuid4(),
        chunk_index=1,
        page_number=2,
        text=(
            "During the light-dependent reactions, water is split and oxygen is released as a by-product. "
            "The Calvin cycle then uses carbon dioxide to build sugars."
        ),
        score=1.0,
    ),
]


def option_value(name: str) -> str | None:
    if name in sys.argv:
        index = sys.argv.index(name)
        if index + 1 < len(sys.argv) and not sys.argv[index + 1].startswith("--"):
            return sys.argv[index + 1]
    return None


def make_client() -> OpenAI:
    settings = get_settings()
    if not settings.nvidia_api_key:
        print("NVIDIA_API_KEY is empty in backend/.env")
        sys.exit(1)
    return OpenAI(base_url=settings.nvidia_base_url, api_key=settings.nvidia_api_key, timeout=120, max_retries=0)


def list_models(client: OpenAI) -> None:
    keyword = (option_value("--list") or "").lower()
    ids = sorted(model.id for model in client.models.list())
    shown = [model_id for model_id in ids if keyword in model_id.lower()]
    print(f"{len(shown)} of {len(ids)} models" + (f" containing '{keyword}'" if keyword else ""))
    for model_id in shown:
        print("  ", model_id)


def call(client: OpenAI, model: str, system: str, user: str, max_tokens: int, no_think: bool) -> None:
    extra_body = {"chat_template_kwargs": {"enable_thinking": False}} if no_think else None
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0,
            max_tokens=max_tokens,
            extra_body=extra_body,
        )
    except APIStatusError as error:
        print(f"   HTTP {error.status_code}: {str(error.message)[:300]}")
        return

    choice = response.choices[0]
    message = choice.message
    content = message.content or ""
    reasoning = getattr(message, "reasoning_content", None) or getattr(message, "reasoning", None)
    usage = getattr(response, "usage", None)
    print(f"   finish_reason     : {choice.finish_reason}   (length = the reply was cut off)")
    print(f"   completion_tokens : {getattr(usage, 'completion_tokens', '?')} of max_tokens={max_tokens}")
    print(f"   content length    : {len(content)} characters")
    print(f"   separate reasoning: {'yes, ' + str(len(str(reasoning))) + ' characters' if reasoning else 'no'}")
    print("   --- raw content (first 1800 characters) ---")
    print(repr(content[:1800]))
    print("   --- our parser ---")
    try:
        parsed = extract_json(content)
        print("   parsed OK. keys:", list(parsed.keys()))
    except Exception as error:  # noqa: BLE001 - diagnostic script
        print(f"   parser FAILED: {error}")
    print(f"   finish_reason == 'length': {choice.finish_reason == 'length'}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    client = make_client()

    if "--list" in sys.argv:
        list_models(client)
        return

    model = option_value("--model") or get_settings().nvidia_llm_model
    no_think = "--no-think" in sys.argv
    block, _mapping = build_source_block(CHUNKS)
    system = SYSTEM_PROMPT.replace("{language_name}", LANGUAGE_NAMES["en"])
    user = f"Sources:\n{block}\n\nQuestion: What does chlorophyll do?"

    print(f"Model: {model}   no_think={no_think}")
    print("Call 1: max_tokens=1200 (what the app uses)")
    call(client, model, system, user, 1200, no_think)
    print()
    print("Call 2: max_tokens=4000 (is the reply only being cut off?)")
    call(client, model, system, user, 4000, no_think)


if __name__ == "__main__":
    main()