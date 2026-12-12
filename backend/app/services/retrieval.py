from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.models.tables import Document, DocumentChunk
from app.services import documents
from app.services.ai.base import EmbeddingProvider
from app.services.ai.nvidia_provider import get_ai_provider

CoverageStatus = Literal["covered", "partial", "not_covered", "insufficient_evidence"]

DEFAULT_TOP_K = 5
MAX_TOP_K = 20
MAX_QUERY_CHARS = 2000


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: UUID
    chunk_index: int
    page_number: int | None
    text: str
    score: float  # cosine similarity: 1 = same meaning, about 0 = unrelated


@dataclass(frozen=True)
class Coverage:
    status: CoverageStatus
    top_score: float | None


def get_thresholds() -> tuple[float, float]:
    """Return (strong, weak). Both come from settings."""
    settings = get_settings()
    strong, weak = settings.similarity_strong, settings.similarity_weak
    if not 0 < weak < strong <= 1:
        raise ValueError("SIMILARITY_WEAK must be above 0 and below SIMILARITY_STRONG (which is at most 1)")
    return strong, weak


def search_by_vector(db: Session, document_id: UUID, vector: list[float], top_k: int) -> list[RetrievedChunk]:
    """Nearest chunks of one document. Skips chunks without an embedding. No ownership check here."""
    top_k = max(1, min(top_k, MAX_TOP_K))
    distance = DocumentChunk.embedding.cosine_distance(vector)
    rows = db.execute(
        select(
            DocumentChunk.id,
            DocumentChunk.chunk_index,
            DocumentChunk.page_number,
            DocumentChunk.chunk_text,
            (1 - distance).label("score"),
        )
        .where(DocumentChunk.document_id == document_id, DocumentChunk.embedding.is_not(None))
        .order_by(distance)
        .limit(top_k)
    ).all()
    return [
        RetrievedChunk(
            chunk_id=row.id,
            chunk_index=row.chunk_index,
            page_number=row.page_number,
            text=row.chunk_text,
            score=float(row.score),
        )
        for row in rows
    ]


def retrieve_for_document(
    db: Session,
    document: Document,
    query: str,
    top_k: int = DEFAULT_TOP_K,
    provider: EmbeddingProvider | None = None,
) -> list[RetrievedChunk]:
    """Search a document the caller has already loaded and checked for ownership."""
    query = query.strip()
    if not query:
        raise AppError(422, "empty_query", "The question is empty.")
    if document.status != "ready":
        raise AppError(409, "document_not_ready", "This document is still being processed or failed to process.")
    vector = (provider or get_ai_provider()).embed_query(query[:MAX_QUERY_CHARS])
    return search_by_vector(db, document.id, vector, top_k)


def retrieve(
    db: Session,
    session_id: str,
    document_id: UUID,
    query: str,
    top_k: int = DEFAULT_TOP_K,
    provider: EmbeddingProvider | None = None,
) -> list[RetrievedChunk]:
    """Chunks of one document closest in meaning to the query, best first.

    Only documents owned by this session are searched (404 otherwise), only chunks that
    already have an embedding, and the document must be ready.
    """
    if not query.strip():
        raise AppError(422, "empty_query", "The question is empty.")
    document = documents.get_document(db, session_id, document_id)
    return retrieve_for_document(db, document, query, top_k, provider)


def assess_coverage(hits: list[RetrievedChunk], strong: float, weak: float) -> Coverage:
    """First gate for out-of-scope detection, based only on similarity.

    insufficient_evidence: nothing could be retrieved (no embedded chunks)
    not_covered:           even the best chunk is below the weak threshold
    partial:               best chunk is between weak and strong
    covered:               best chunk is at or above strong
    """
    if not hits:
        return Coverage("insufficient_evidence", None)
    top = max(hit.score for hit in hits)
    if top >= strong:
        return Coverage("covered", top)
    if top >= weak:
        return Coverage("partial", top)
    return Coverage("not_covered", top)