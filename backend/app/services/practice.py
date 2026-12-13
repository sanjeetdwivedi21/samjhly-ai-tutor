from uuid import UUID

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.schemas.progress import PracticeOut
from app.services import progress as progress_service
from app.services import questions as questions_service
from app.services.ai.base import ChatProvider, EmbeddingProvider

FOCUS_IDEAS = 3


def suggest_difficulty(weighted_score: float | None) -> str:
    """A simple rule, not full adaptive difficulty: weaker topics start easier."""
    if weighted_score is None:
        return "medium"
    if weighted_score < 35:
        return "easy"
    if weighted_score < 70:
        return "medium"
    return "hard"


def practice_weak_topic(
    db: Session,
    session_id: str,
    document_id: UUID,
    topic_id: UUID,
    count: int,
    difficulty: str | None,
    language: str,
    embedder: EmbeddingProvider | None = None,
    chat: ChatProvider | None = None,
) -> PracticeOut:
    """New questions for one topic, aimed at the ideas the student missed or got wrong."""
    progress = progress_service.refresh_progress(db, session_id, document_id)  # 404 when not owned
    topic = next((item for item in progress.topics if item.topic_id == topic_id), None)
    if topic is None:
        raise AppError(404, "topic_not_found", "Topic not found.")

    chosen = difficulty or suggest_difficulty(topic.weighted_score)
    focus = [gap.text for gap in topic.gaps][:FOCUS_IDEAS]
    created = questions_service.generate_questions(
        db,
        session_id,
        document_id,
        topic_id,
        chosen,
        count,
        language,
        embedder=embedder,
        chat=chat,
        focus=focus,
    )
    return PracticeOut(topic=topic, difficulty=chosen, focus=focus, questions=created)