from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_session_id
from app.db.session import get_db
from app.schemas.progress import PracticeIn, PracticeOut, ProgressOut, WeakTopicsOut
from app.services import practice, progress

router = APIRouter(prefix="/api", tags=["progress"])


@router.get("/documents/{document_id}/progress", response_model=ProgressOut)
def get_progress(
    document_id: UUID,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    return progress.refresh_progress(db, session_id, document_id)


@router.get("/documents/{document_id}/weak-topics", response_model=WeakTopicsOut)
def get_weak_topics(
    document_id: UUID,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    return progress.weak_topics(db, session_id, document_id)


@router.post("/practice/weak-topic", response_model=PracticeOut)
def practice_weak_topic(
    payload: PracticeIn,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    return practice.practice_weak_topic(
        db,
        session_id,
        payload.document_id,
        payload.topic_id,
        payload.count,
        payload.difficulty,
        payload.language,
    )