"""For near-miss questions, show the retrieval score and what the document really says about the topic.

Uses embeddings only (about 6 calls), no chat model. Run from the backend folder:
    python -m scripts.probe_questions SESSION_ID DOCUMENT_ID
"""
import re
import sys
import time
import uuid

from sqlalchemy import select

from app.db.session import get_session_factory
from app.models.tables import DocumentChunk
from app.services import retrieval
from app.services.ai.nvidia_provider import get_ai_provider

# (question, regex that finds the topic words inside the document text)
PROBES = [
    ("How does cellular respiration produce ATP in mitochondria?", r"(?<!photo)respiration|mitochondri"),
    ("What is the Krebs cycle?", r"Krebs"),
    ("How do plant roots absorb water and minerals from the soil?", r"\broots?\b"),
    ("What is the structure of DNA?", r"\bDNA\b"),
    ("What is the difference between mitosis and meiosis?", r"mitosis|meiosis"),
    ("How is photosynthesis related to climate change?", r"climate"),
]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 3:
        print("Usage: python -m scripts.probe_questions SESSION_ID DOCUMENT_ID")
        sys.exit(1)
    session_id, document_id = sys.argv[1], uuid.UUID(sys.argv[2])

    strong, weak = retrieval.get_thresholds()
    provider = get_ai_provider()

    with get_session_factory()() as db:
        chunks = db.execute(
            select(DocumentChunk.page_number, DocumentChunk.chunk_text).where(DocumentChunk.document_id == document_id)
        ).all()
        print(f"Thresholds: strong={strong}, weak={weak}. Chunks in this document: {len(chunks)}")
        print("(Chunks overlap a little, so counts are approximate.)\n")

        for question, pattern in PROBES:
            hits = retrieval.retrieve(db, session_id, document_id, question, top_k=5, provider=provider)
            coverage = retrieval.assess_coverage(hits, strong, weak)
            best = hits[0]
            print(f"Q: {question}")
            print(f"   best score {best.score:.3f} on page {best.page_number} -> {coverage.status}")
            print(f"   best chunk starts: {best.text[:140]!r}")

            regex = re.compile(pattern, re.IGNORECASE)
            matches = [(page, text) for page, text in chunks if regex.search(text)]
            pages = sorted({page for page, _ in matches if page is not None})
            print(f"   topic words found in {len(matches)} chunk(s), pages {pages}")
            if matches:
                page, text = matches[0]
                found = regex.search(text)
                start = max(0, found.start() - 100)
                print(f"   first mention (page {page}): ...{text[start : found.end() + 100]!r}...")
            print()
            time.sleep(1.5)  # stay under the free-tier rate limit


if __name__ == "__main__":
    main()