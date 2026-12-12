import logging
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.tables import Document, DocumentChunk
from app.services import storage
from app.services.ingestion.chunking import TextChunk, chunk_pages
from app.services.ingestion.pdf_extractor import ExtractionError, extract_pdf_pages
from app.services.ingestion.text_cleaning import plain_text_to_pages

logger = logging.getLogger("samjhly")

MAX_DOCUMENTS_PER_SESSION = 20
STALE_AFTER = timedelta(minutes=10)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_capacity(db: Session, session_id: str) -> None:
    count = db.scalar(
        select(func.count()).select_from(Document).where(Document.owner_session_id == session_id)
    )
    if count is not None and count >= MAX_DOCUMENTS_PER_SESSION:
        raise AppError(
            409,
            "document_limit",
            f"You can keep up to {MAX_DOCUMENTS_PER_SESSION} documents. Delete one to add another.",
        )


def _chunk_rows(document_id: uuid.UUID, chunks: list[TextChunk]) -> list[DocumentChunk]:
    return [
        DocumentChunk(
            document_id=document_id,
            chunk_index=chunk.chunk_index,
            page_number=chunk.page_number,
            chunk_text=chunk.text,
        )
        for chunk in chunks
    ]


def _safe_file_name(file_name: str) -> str:
    """Drop any folder part (Windows or Unix) and limit the length."""
    name = Path(file_name.replace("\\", "/")).name.strip()
    return (name or "document.pdf")[:255]


def _remove_file_quietly(path: str) -> None:
    try:
        storage.delete_file(path)
    except storage.StorageError:
        logger.warning("Could not remove orphaned file from storage")


def _fail_if_stale(db: Session, document: Document) -> None:
    """A document stuck in 'processing' (for example after a server restart) becomes 'failed',
    so the user can retry instead of waiting forever."""
    if document.status != "processing":
        return
    started = document.processing_started_at or document.created_at
    if started is None or _utcnow() - started <= STALE_AFTER:
        return
    db.execute(
        update(Document)
        .where(Document.id == document.id, Document.status == "processing")
        .values(status="failed", error_message="Processing took too long. Please try again.")
    )
    db.commit()
    db.refresh(document)


def create_pdf_document(db: Session, session_id: str, file_name: str, data: bytes) -> Document:
    """Extract, chunk and store a PDF. Chunks are embedded afterwards in the background."""
    _ensure_capacity(db, session_id)
    if not data:
        raise AppError(400, "empty_file", "The uploaded file is empty.")

    try:
        extraction = extract_pdf_pages(data)
    except ExtractionError as error:
        raise AppError(422, error.code, error.message) from error

    chunks = chunk_pages(extraction.pages)
    if not chunks:
        raise AppError(422, "no_text", "No readable text was found in this PDF.")

    document_id = uuid.uuid4()
    storage_path = storage.build_storage_path(session_id, document_id)
    try:
        storage.upload_pdf(storage_path, data)
    except storage.StorageError as error:
        raise AppError(502, "storage_error", str(error)) from error

    safe_name = _safe_file_name(file_name)
    document = Document(
        id=document_id,
        owner_session_id=session_id,
        title=(Path(safe_name).stem or "Untitled")[:200],
        file_name=safe_name,
        file_type="pdf",
        storage_path=storage_path,
        status="processing",
        processing_started_at=_utcnow(),
        page_count=extraction.page_count,
        chunk_count=len(chunks),
    )
    try:
        db.add(document)
        db.add_all(_chunk_rows(document_id, chunks))
        db.commit()
    except Exception:
        db.rollback()
        _remove_file_quietly(storage_path)  # do not leave a file without a database row
        raise

    db.refresh(document)
    logger.info("PDF document created id=%s pages=%s chunks=%s", document_id, extraction.page_count, len(chunks))
    return document


def create_text_document(db: Session, session_id: str, title: str, text: str) -> Document:
    _ensure_capacity(db, session_id)

    chunks = chunk_pages(plain_text_to_pages(text))
    if not chunks:
        raise AppError(422, "text_too_short", "Please paste a little more text so there is something to study.")

    document_id = uuid.uuid4()
    document = Document(
        id=document_id,
        owner_session_id=session_id,
        title=title[:200],
        file_type="text",
        status="processing",
        processing_started_at=_utcnow(),
        chunk_count=len(chunks),
    )
    try:
        db.add(document)
        db.add_all(_chunk_rows(document_id, chunks))
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(document)
    logger.info("Text document created id=%s chunks=%s", document_id, len(chunks))
    return document


def list_documents(db: Session, session_id: str) -> list[Document]:
    statement = (
        select(Document)
        .where(Document.owner_session_id == session_id)
        .order_by(Document.created_at.desc())
    )
    documents = list(db.scalars(statement))
    for document in documents:
        _fail_if_stale(db, document)
    return documents


def get_document(db: Session, session_id: str, document_id: uuid.UUID) -> Document:
    """Return the document only if this session owns it. Not-owned looks the same as not-found."""
    document = db.scalar(
        select(Document).where(Document.id == document_id, Document.owner_session_id == session_id)
    )
    if document is None:
        raise AppError(404, "document_not_found", "Document not found.")
    _fail_if_stale(db, document)
    return document


def reprocess_document(db: Session, session_id: str, document_id: uuid.UUID) -> Document:
    """Put a failed document back to 'processing'. The caller starts the background task."""
    document = get_document(db, session_id, document_id)
    if document.status != "failed":
        raise AppError(409, "not_failed", "Only documents that failed can be processed again.")
    db.execute(
        update(Document)
        .where(Document.id == document.id, Document.status == "failed")
        .values(status="processing", error_message=None, processing_started_at=_utcnow())
    )
    db.commit()
    db.refresh(document)
    return document


def delete_document(db: Session, session_id: str, document_id: uuid.UUID) -> None:
    document = get_document(db, session_id, document_id)

    # Storage first: if it fails nothing has been removed and the user can retry.
    if document.storage_path:
        try:
            storage.delete_file(document.storage_path)
        except storage.StorageError as error:
            raise AppError(
                502,
                "storage_error",
                "The file could not be deleted. Nothing was removed, please try again.",
            ) from error

    # Chunks, topics, questions, attempts and progress go with it (ON DELETE CASCADE).
    db.delete(document)
    db.commit()
    logger.info("Document deleted id=%s", document_id)