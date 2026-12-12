"""Check the retrieval SQL with fake vectors (no NVIDIA credits are used).

Run from the backend folder:
    python -m scripts.check_retrieval
"""
import sys
import uuid

from app.core.config import get_settings
from app.core.errors import AppError
from app.db.session import get_session_factory
from app.models.tables import Document, DocumentChunk
from app.services import retrieval
from app.services.ai.base import EmbeddingProvider

DIM = get_settings().embed_dim
failures: list[str] = []


def unit(index: int) -> list[float]:
    vector = [0.0] * DIM
    vector[index] = 1.0
    return vector


# Mostly chunk 1, a little of chunk 0, nothing of chunk 2
QUERY_VECTOR = [0.0] * DIM
QUERY_VECTOR[1] = 0.9
QUERY_VECTOR[0] = 0.1


class FixedProvider(EmbeddingProvider):
    dimension = DIM

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return [QUERY_VECTOR for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return QUERY_VECTOR


def check(name: str, condition: bool, detail: str = "") -> None:
    print(f"   {'OK  ' if condition else 'FAIL'} {name}" + (f"   [{detail}]" if detail and not condition else ""))
    if not condition:
        failures.append(name)


def raises(call, code: str) -> bool:
    try:
        call()
    except AppError as error:
        return error.code == code
    return False


def make_document(db, session_id: str, status: str, with_chunks: bool) -> Document:
    document = Document(
        owner_session_id=session_id,
        title="retrieval check",
        file_type="text",
        status=status,
        chunk_count=4 if with_chunks else 0,
    )
    db.add(document)
    db.flush()
    if with_chunks:
        # chunk 3 has no embedding on purpose: it must never be returned
        for index, page, vector in [(0, 1, unit(0)), (1, 2, unit(1)), (2, 3, unit(2)), (3, 4, None)]:
            db.add(
                DocumentChunk(
                    document_id=document.id,
                    chunk_index=index,
                    page_number=page,
                    chunk_text=f"chunk {index} text",
                    embedding=vector,
                )
            )
    db.commit()
    db.refresh(document)
    return document


def main() -> None:
    session_a = str(uuid.uuid4())
    session_b = str(uuid.uuid4())
    provider = FixedProvider()
    created: list[uuid.UUID] = []

    with get_session_factory()() as db:
        try:
            ready = make_document(db, session_a, "ready", with_chunks=True)
            processing = make_document(db, session_a, "processing", with_chunks=False)
            created += [ready.id, processing.id]

            print("1) Ranking")
            hits = retrieval.retrieve(db, session_a, ready.id, "any question", top_k=5, provider=provider)
            check("chunks without embedding are skipped (3 hits, not 4)", len(hits) == 3, f"got {len(hits)}")
            check("best match first, then by similarity", [h.chunk_index for h in hits] == [1, 0, 2], str([h.chunk_index for h in hits]))
            if len(hits) == 3:
                check("top score is about 0.994", abs(hits[0].score - 0.9939) < 0.001, f"{hits[0].score:.4f}")
                check("second score is about 0.110", abs(hits[1].score - 0.1104) < 0.001, f"{hits[1].score:.4f}")
                check("unrelated chunk scores about 0", abs(hits[2].score) < 0.001, f"{hits[2].score:.4f}")
                check("page numbers and text come with each hit", [h.page_number for h in hits] == [2, 1, 3] and hits[0].text == "chunk 1 text")
            check("top_k=1 returns one hit", len(retrieval.retrieve(db, session_a, ready.id, "q", top_k=1, provider=provider)) == 1)

            print("2) Coverage decision on these hits")
            strong, weak = retrieval.get_thresholds()
            check("strong match is covered", retrieval.assess_coverage(hits, strong, weak).status == "covered")
            check("only the unrelated chunk is not_covered", retrieval.assess_coverage(hits[2:], strong, weak).status == "not_covered")

            print("3) Safety rules")
            check("other session -> document_not_found", raises(lambda: retrieval.retrieve(db, session_b, ready.id, "q", provider=provider), "document_not_found"))
            check("document still processing -> document_not_ready", raises(lambda: retrieval.retrieve(db, session_a, processing.id, "q", provider=provider), "document_not_ready"))
            check("empty question -> empty_query", raises(lambda: retrieval.retrieve(db, session_a, ready.id, "   ", provider=provider), "empty_query"))
            check("unknown document -> document_not_found", raises(lambda: retrieval.retrieve(db, session_a, uuid.uuid4(), "q", provider=provider), "document_not_found"))
        finally:
            db.rollback()
            for document_id in created:
                document = db.get(Document, document_id)
                if document is not None:
                    db.delete(document)
            db.commit()

    print()
    if failures:
        print(f"{len(failures)} check(s) FAILED")
        sys.exit(1)
    print("Retrieval works. Next: run scripts.calibrate_threshold to choose real thresholds.")


if __name__ == "__main__":
    main()