"""Find out why question generation needs retries and why fewer questions come back (4 chat calls, no embeddings).

Run from the backend folder (ids from calibrate_threshold --keep):
    python -m scripts.debug_questions SESSION_ID:DOCUMENT_ID
"""
import sys
import uuid

from app.db.session import get_session_factory
from app.services import chunks as chunk_service
from app.services import questions as q
from app.services.ai.nvidia_provider import get_chat_provider
from app.services.ai.structured import JSON_RULES, extract_json
from app.services.grounding import build_source_block, find_support


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2 or ":" not in sys.argv[1]:
        print("Usage: python -m scripts.debug_questions SESSION_ID:DOCUMENT_ID")
        sys.exit(1)
    document_id = uuid.UUID(sys.argv[1].split(":")[1])
    chat = get_chat_provider()
    with get_session_factory()() as db:
        chunks = chunk_service.sample_chunks(db, document_id, 5)
    block, mapping = build_source_block(chunks)
    system = (
        q.SYSTEM_PROMPT.replace("{count}", "2")
        .replace("{difficulty_guide}", q.DIFFICULTY_GUIDE["medium"])
        .replace("{language_name}", "English")
    ) + JSON_RULES
    user = f"Sources:\n{block}\n\nExisting questions (do not repeat them):\n(none)"

    for attempt in range(1, 5):
        reply = chat.complete(system, user, 1800)
        print(f"--- call {attempt}: {len(reply)} characters, ends with a closing brace: {reply.rstrip().endswith('}')}")
        try:
            drafts = q.LlmQuestions.model_validate(extract_json(reply))
        except Exception as error:  # noqa: BLE001 - diagnostic script
            print(f"   INVALID: {type(error).__name__}: {str(error)[:160]}")
            position = getattr(error, "pos", None)
            start = reply.find("{")
            if position is not None and start != -1:
                text = reply[start:]
                print("   around the error:", repr(text[max(0, position - 90) : position + 60]))
            continue
        print(f"   valid JSON with {len(drafts.questions)} draft(s)")
        for number, draft in enumerate(drafts.questions, start=1):
            found = [bool(find_support(item.source, item.quote, mapping)) for item in draft.evidence]
            print(f"   draft {number}: evidence verified {found} | {draft.question[:90]}")


if __name__ == "__main__":
    main()