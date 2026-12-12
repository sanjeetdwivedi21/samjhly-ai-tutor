from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_session_id
from app.db.session import get_db
from app.models.tables import Topic
from app.schemas.study import TopicListOut, TopicOut
from app.services import topics

router = APIRouter(prefix="/api/documents", tags=["topics"])


def _to_out(db: Session, items: list[Topic]) -> TopicListOut:
    pages = topics.pages_for(db, items)
    return TopicListOut(
        topics=[
            TopicOut(id=item.id, name=item.topic_name, description=item.description, pages=pages.get(item.id, []))
            for item in items
        ]
    )


@router.get("/{document_id}/topics", response_model=TopicListOut)
def get_topics(
    document_id: UUID,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    """Saved topics (an empty list until they have been generated)."""
    return _to_out(db, topics.list_topics(db, session_id, document_id))


@router.post("/{document_id}/topics", response_model=TopicListOut)
def create_topics(
    document_id: UUID,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    """Identify the topics of a ready document. Returns the saved topics if they already exist."""
    return _to_out(db, topics.generate_topics(db, session_id, document_id))