from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, Response, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_session_id
from app.core.config import get_settings
from app.core.errors import AppError
from app.db.session import get_db
from app.schemas.documents import DocumentListOut, DocumentOut, TextDocumentIn
from app.services import documents, embedding

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentOut, status_code=201)
def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    file_name = file.filename or ""
    if not file_name.lower().endswith(".pdf"):
        raise AppError(415, "unsupported_file_type", "Only PDF files can be uploaded.")

    max_bytes = get_settings().max_upload_mb * 1024 * 1024
    data = file.file.read(max_bytes + 1)  # never read more than the limit plus one byte
    if len(data) > max_bytes:
        raise AppError(
            413, "file_too_large", f"The file is larger than the {get_settings().max_upload_mb} MB limit."
        )

    document = documents.create_pdf_document(db, session_id, file_name, data)
    background_tasks.add_task(embedding.process_document, document.id)
    return document


@router.post("/text", response_model=DocumentOut, status_code=201)
def create_text_document(
    payload: TextDocumentIn,
    background_tasks: BackgroundTasks,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    document = documents.create_text_document(db, session_id, payload.title, payload.text)
    background_tasks.add_task(embedding.process_document, document.id)
    return document


@router.get("", response_model=DocumentListOut)
def list_documents(
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    return {"documents": documents.list_documents(db, session_id)}


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: UUID,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    return documents.get_document(db, session_id, document_id)


@router.post("/{document_id}/reprocess", response_model=DocumentOut, status_code=202)
def reprocess_document(
    document_id: UUID,
    background_tasks: BackgroundTasks,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    document = documents.reprocess_document(db, session_id, document_id)
    background_tasks.add_task(embedding.process_document, document.id)
    return document


@router.delete("/{document_id}", status_code=204)
def delete_document(
    document_id: UUID,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    documents.delete_document(db, session_id, document_id)
    return Response(status_code=204)