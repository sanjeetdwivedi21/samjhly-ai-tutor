"""Check the NVIDIA API key, chat model and find a working embedding model.

Run from the backend folder:
    python -m scripts.check_nvidia
"""
import math
import sys

from openai import APIStatusError, OpenAI

from app.core.config import get_settings

# Tried in order. The model from .env is tried first.
FALLBACK_EMBED_MODELS = [
    "nvidia/llama-nemotron-embed-1b-v2",
    "nvidia/nemotron-3.5-embed-1b",
    "nvidia/nemotron-3.5-embed-8b",
]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)


def embed(
    client: OpenAI,
    model: str,
    text: str,
    input_type: str | None = None,
    dimensions: int | None = None,
) -> list[float]:
    extra_body: dict = {}
    if input_type:
        extra_body["input_type"] = input_type
        extra_body["truncate"] = "END"
    if dimensions:
        extra_body["dimensions"] = dimensions
    response = client.embeddings.create(
        model=model, input=[text], extra_body=extra_body or None
    )
    return response.data[0].embedding


def find_working_embed_model(client: OpenAI, preferred: str):
    """Return (model_name, uses_input_type, vector) for the first model that works."""
    candidates = [preferred] + [m for m in FALLBACK_EMBED_MODELS if m != preferred]
    for model in candidates:
        for use_input_type in (True, False):
            try:
                vector = embed(client, model, "photosynthesis", "passage" if use_input_type else None)
                return model, use_input_type, vector
            except APIStatusError as error:
                print(f"   {model} (input_type={use_input_type}) -> HTTP {error.status_code}")
                if error.status_code not in (400, 422):
                    break  # 404 / 410 / 401 etc: no point retrying the same model
            except Exception as error:  # noqa: BLE001 - diagnostic script
                print(f"   {model} -> {type(error).__name__}: {error}")
                break
    return None


def main() -> None:
    settings = get_settings()
    if not settings.nvidia_api_key:
        print("NVIDIA_API_KEY is empty. Add it to backend/.env first.")
        sys.exit(1)

    client = OpenAI(base_url=settings.nvidia_base_url, api_key=settings.nvidia_api_key)

    print(f"1) Chat test with model: {settings.nvidia_llm_model}")
    chat = client.chat.completions.create(
        model=settings.nvidia_llm_model,
        messages=[{"role": "user", "content": "Reply with exactly: SAMJHLY OK"}],
        max_tokens=20,
        temperature=0,
    )
    print("   Reply:", chat.choices[0].message.content)

    print("2) Looking for a working embedding model")
    found = find_working_embed_model(client, settings.nvidia_embed_model)
    if not found:
        print("   No embedding model worked. Send me the lines above.")
        sys.exit(1)
    model, uses_input_type, default_vector = found
    print(f"   WORKING MODEL: {model}")
    print(f"   Needs input_type: {uses_input_type}")
    print(f"   Default embedding dimension: {len(default_vector)}")

    print(f"3) Trying dimensions={settings.embed_dim}")
    dims = None
    try:
        vector = embed(client, model, "photosynthesis", "passage" if uses_input_type else None, settings.embed_dim)
        print("   Returned dimension:", len(vector))
        dims = settings.embed_dim if len(vector) == settings.embed_dim else None
    except Exception as error:  # noqa: BLE001
        print("   dimensions parameter not supported:", error)

    print("4) Multilingual check (higher similarity = closer meaning)")
    q_type = "query" if uses_input_type else None
    p_type = "passage" if uses_input_type else None
    query = embed(client, model, "What is photosynthesis?", q_type, dims)
    english = embed(client, model, "Photosynthesis is how plants make food using sunlight.", p_type, dims)
    hindi = embed(client, model, "प्रकाश संश्लेषण वह प्रक्रिया है जिससे पौधे सूर्य के प्रकाश से भोजन बनाते हैं।", p_type, dims)
    unrelated = embed(client, model, "The stock market closed lower on Friday.", p_type, dims)
    print("   query vs English passage :", round(cosine(query, english), 3))
    print("   query vs Hindi passage   :", round(cosine(query, hindi), 3))
    print("   query vs unrelated       :", round(cosine(query, unrelated), 3))

    print()
    print("Put these in backend/.env:")
    print(f"NVIDIA_EMBED_MODEL={model}")
    print(f"EMBED_DIM={dims or len(default_vector)}")


if __name__ == "__main__":
    main()