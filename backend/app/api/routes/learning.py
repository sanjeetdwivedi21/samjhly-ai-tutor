from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_session_id
from app.db.session import get_db
from app.schemas.learning import EvaluateIn, EvaluationOut, GenerateQuestionsIn, QuestionListOut
from app.services import evaluation, questions

router = APIRouter(prefix="/api", tags=["learning"])


@router.post("/questions/generate", response_model=QuestionListOut)
def generate_questions(
    payload: GenerateQuestionsIn,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    created = questions.generate_questions(
        db,
        session_id,
        payload.document_id,
        payload.topic_id,
        payload.difficulty,
        payload.count,
        payload.language,
    )
    return {"questions": created}


@router.post("/answers/evaluate", response_model=EvaluationOut)
def evaluate_answer(
    payload: EvaluateIn,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    return evaluation.evaluate_answer(db, session_id, payload.question_id, payload.answer, payload.language)