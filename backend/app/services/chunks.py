import random
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tables import DocumentChunk
from app.services.retrieval import RetrievedChunk

# Chunks loaded here were not found by a similarity search, so their score is a fixed 1.0 (not a measurement).
_COLUMNS = (DocumentChunk.id, DocumentChunk.chunk_index, DocumentChunk.page_number, DocumentChunk.chunk_text)


def _to_chunk(row) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=row.id, chunk_index=row.chunk_index, page_number=row.page_number, text=row.chunk_text, score=1.0
    )


def chunks_by_ids(db: Session, chunk_ids: list[UUID]) -> list[RetrievedChunk]:
    if not chunk_ids:
        return []
    rows = db.execute(
        select(*_COLUMNS).where(DocumentChunk.id.in_(chunk_ids)).order_by(DocumentChunk.chunk_index)
    ).all()
    return [_to_chunk(row) for row in rows]


def sample_chunks(db: Session, document_id: UUID, n: int, rng: random.Random | None = None) -> list[RetrievedChunk]:
    """n chunks spread across the whole document, with a random position inside each part."""
    rows = db.execute(
        select(*_COLUMNS).where(DocumentChunk.document_id == document_id).order_by(DocumentChunk.chunk_index)
    ).all()
    if len(rows) <= n:
        return [_to_chunk(row) for row in rows]
    rng = rng or random.Random()
    step = len(rows) / n
    return [_to_chunk(rows[min(len(rows) - 1, int(i * step + rng.random() * step))]) for i in range(n)]


def pages_of(db: Session, chunk_ids: list[UUID]) -> dict[UUID, int | None]:
    if not chunk_ids:
        return {}
    rows = db.execute(
        select(DocumentChunk.id, DocumentChunk.page_number).where(DocumentChunk.id.in_(set(chunk_ids)))
    ).all()
    return {row.id: row.page_number for row in rows}