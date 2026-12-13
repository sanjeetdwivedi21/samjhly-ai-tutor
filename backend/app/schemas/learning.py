from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.study import CitationOut, Language

Difficulty = Literal["easy", "medium", "hard"]
QuestionType = Literal["conceptual", "explain", "application", "compare", "cause_effect", "scenario", "reasoning"]
Verdict = Literal["correct", "partial", "incorrect", "irrelevant", "insufficient_evidence"]
Confidence = Literal["high", "medium", "low"]


class GenerateQuestionsIn(BaseModel):
    document_id: UUID
    topic_id: UUID | None = None
    difficulty: Difficulty = "medium"
    count: int = Field(default=3, ge=1, le=5)
    language: Language = "en"


class QuestionOut(BaseModel):
    id: UUID
    topic_id: UUID | None
    topic_name: str | None
    question_text: str
    question_type: QuestionType
    difficulty: Difficulty
    language: Language
    pages: list[int]


class QuestionListOut(BaseModel):
    questions: list[QuestionOut]


class EvaluateIn(BaseModel):
    question_id: UUID
    answer: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
    language: Language = "en"


class PointOut(BaseModel):
    text: str
    correction: str | None = None
    citation: CitationOut


class EvaluationOut(BaseModel):
    attempt_id: UUID | None = None
    question_id: UUID | None = None
    verdict: Verdict
    score: int | None  # None when the answer could not be graded from the material
    summary: str = ""
    correct_points: list[PointOut] = []
    missing_points: list[PointOut] = []
    misconceptions: list[PointOut] = []
    improvement: str | None = None
    confidence: Confidence
    language: Language
    message: str | None = None