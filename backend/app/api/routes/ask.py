from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_session_id
from app.db.session import get_db
from app.schemas.study import AskIn, AskOut
from app.services import ask

router = APIRouter(prefix="/api", tags=["ask"])


@router.post("/ask", response_model=AskOut)
def ask_question(
    payload: AskIn,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    return ask.ask_question(db, session_id, payload.document_id, payload.question, payload.language)