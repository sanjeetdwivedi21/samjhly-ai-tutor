import logging
import uuid
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.tables import Document, DocumentChunk
from app.services import storage
from app.services.ingestion.chunking import TextChunk, chunk_pages
from app.services.ingestion.pdf_extractor import ExtractionError, extract_pdf_pages
from app.services.ingestion.text_cleaning import plain_text_to_pages

logger = logging.getLogger("samjhly")

MAX_DOCUMENTS_PER_SESSION = 20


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


def create_pdf_document(db: Session, session_id: str, file_name: str, data: bytes) -> Document:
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
        status="ready",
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
        status="ready",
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
    return list(db.scalars(statement))


def get_document(db: Session, session_id: str, document_id: uuid.UUID) -> Document:
    """Return the document only if this session owns it. Not-owned looks the same as not-found."""
    document = db.scalar(
        select(Document).where(Document.id == document_id, Document.owner_session_id == session_id)
    )
    if document is None:
        raise AppError(404, "document_not_found", "Document not found.")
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