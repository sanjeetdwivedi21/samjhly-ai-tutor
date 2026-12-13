"""Check that the configured chat model answers, returns valid JSON, and writes Hindi.

Run from the backend folder:
    python -m scripts.check_chat
"""
import sys

from app.core.config import get_settings
from app.services.ai.base import AIProviderError
from app.services.ai.nvidia_provider import get_chat_provider
from app.services.ai.structured import extract_json


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    settings = get_settings()
    print(f"Chat provider: {settings.chat_provider}")
    try:
        chat = get_chat_provider()

        print("\n1) JSON reply")
        reply = chat.complete(
            "You reply with JSON only, no other text.",
            'Return exactly this object: {"ok": true, "word": "photosynthesis"}',
            200,
        )
        print("   raw:", reply.strip()[:200])
        try:
            print("   parsed:", extract_json(reply))
            print("   OK   valid JSON")
        except Exception as error:  # noqa: BLE001 - diagnostic script
            print(f"   FAIL could not parse JSON: {type(error).__name__}: {str(error)[:120]}")

        print("\n2) Hindi reply")
        hindi = chat.complete(
            "You are a helpful tutor.",
            "Explain photosynthesis in one short sentence, in Hindi.",
            300,
        )
        print("  ", hindi.strip()[:300])
    except AIProviderError as error:
        print(f"\nFAIL [{error.code}] {error.message}")
        print("Look at the uvicorn-style ERROR line above for the 'detail=' text.")
        sys.exit(1)

    print("\nChat provider works.")


if __name__ == "__main__":
    main()