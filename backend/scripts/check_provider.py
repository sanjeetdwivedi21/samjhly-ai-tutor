"""Check the real NVIDIA embedding provider (uses about 25 embeddings).

Run from the backend folder:
    python -m scripts.check_provider
"""
import math
import sys
import time

from app.services.ai.base import AIProviderError
from app.services.ai.nvidia_provider import get_ai_provider

failures: list[str] = []


def check(name: str, condition: bool) -> None:
    print(f"   {'OK  ' if condition else 'FAIL'} {name}")
    if not condition:
        failures.append(name)


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        provider = get_ai_provider()

        print("1) Passages and a query")
        passages = [
            "Photosynthesis is how plants make food using sunlight, water and carbon dioxide.",
            "प्रकाश संश्लेषण वह प्रक्रिया है जिससे पौधे सूर्य के प्रकाश से भोजन बनाते हैं।",
            "The stock market closed lower on Friday after weak jobs data.",
        ]
        vectors = provider.embed_passages(passages)
        query = provider.embed_query("How do plants make food?")
        check("one vector per passage", len(vectors) == 3)
        check(f"dimension is {provider.dimension}", all(len(v) == provider.dimension for v in vectors + [query]))

        print("2) Similarity (higher means closer in meaning)")
        english, hindi, unrelated = (cosine(query, v) for v in vectors)
        print(f"        query vs English passage : {english:.3f}")
        print(f"        query vs Hindi passage   : {hindi:.3f}")
        print(f"        query vs unrelated       : {unrelated:.3f}")
        check("English passage scores above unrelated", english > unrelated + 0.15)
        check("Hindi passage scores above unrelated", hindi > unrelated + 0.15)

        print("3) Batching (20 texts = 2 calls)")
        start = time.time()
        batch_vectors = provider.embed_passages([f"Sample sentence number {i} about cells." for i in range(20)])
        print(f"        took {time.time() - start:.1f} seconds")
        check("20 vectors returned", len(batch_vectors) == 20)
        check("order is preserved (same text gives same vector)", cosine(
            provider.embed_passages(["Sample sentence number 7 about cells."])[0], batch_vectors[7]
        ) > 0.99)
    except AIProviderError as error:
        print(f"   FAILED [{error.code}]: {error.message}")
        sys.exit(1)

    print()
    if failures:
        print(f"{len(failures)} check(s) FAILED")
        sys.exit(1)
    print("NVIDIA embedding provider works. Ready for Batch 3B.")


if __name__ == "__main__":
    main()