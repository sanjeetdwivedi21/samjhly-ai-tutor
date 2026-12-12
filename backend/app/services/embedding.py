import logging
import uuid

from sqlalchemy import select, update

from app.db.session import get_session_factory
from app.models.tables import Document, DocumentChunk
from app.services.ai.base import AIProviderError
from app.services.ai.nvidia_provider import get_ai_provider

logger = logging.getLogger("samjhly")

EMBED_COMMIT_EVERY = 32  # chunks embedded and saved per round
MAX_ROUNDS = 200  # safety net against an endless loop (200 x 32 = 6400 chunks)


def _finish(document_id: uuid.UUID, status: str, error_message: str | None = None) -> None:
    """Set the final status. Only touches documents that are still 'processing',
    so a document deleted or already handled in the meantime is left alone."""
    with get_session_factory()() as db:
        db.execute(
            update(Document)
            .where(Document.id == document_id, Document.status == "processing")
            .values(status=status, error_message=error_message)
        )
        db.commit()


def process_document(document_id: uuid.UUID) -> None:
    """Embed every chunk of a document that has no embedding yet.

    Runs in the background with its own database session. It never raises: any problem
    ends with status 'failed' and a safe message. Chunks that already have an embedding
    are skipped, so a retry continues where the last attempt stopped.
    """
    try:
        embedded_total = 0
        with get_session_factory()() as db:
            status = db.scalar(select(Document.status).where(Document.id == document_id))
            if status != "processing":
                return

            provider = get_ai_provider()
            for _ in range(MAX_ROUNDS):
                rows = db.execute(
                    select(DocumentChunk.id, DocumentChunk.chunk_text)
                    .where(DocumentChunk.document_id == document_id, DocumentChunk.embedding.is_(None))
                    .order_by(DocumentChunk.chunk_index)
                    .limit(EMBED_COMMIT_EVERY)
                ).all()
                if not rows:
                    break
                vectors = provider.embed_passages([row.chunk_text for row in rows])
                db.execute(
                    update(DocumentChunk),
                    [{"id": row.id, "embedding": vector} for row, vector in zip(rows, vectors)],
                )
                db.commit()
                embedded_total += len(rows)
            else:
                raise RuntimeError("Too many embedding rounds")

        _finish(document_id, "ready")
        logger.info("Document ready id=%s chunks_embedded_now=%s", document_id, embedded_total)
    except AIProviderError as error:
        logger.warning("Embedding failed id=%s code=%s", document_id, error.code)
        _finish(document_id, "failed", error.message)
    except Exception:  # noqa: BLE001 - a background task must never crash silently
        logger.exception("Unexpected error while processing document id=%s", document_id)
        _finish(document_id, "failed", "Processing failed unexpectedly. Please try again.")