from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.learning import Difficulty, QuestionOut
from app.schemas.study import Language

ProgressStatus = Literal["not_started", "provisional", "weak", "developing", "strong"]
Trend = Literal["improving", "steady", "declining"]


class GapOut(BaseModel):
    kind: Literal["missing", "misconception"]
    text: str
    correction: str | None = None
    page_number: int | None = None


class TopicProgressOut(BaseModel):
    topic_id: UUID
    topic_name: str
    status: ProgressStatus
    attempts: int  # scored attempts only
    average_score: float | None
    weighted_score: float | None  # recent attempts count more
    recent_score: int | None
    best_score: int | None
    trend: Trend | None
    correct_count: int
    partial_count: int
    incorrect_count: int
    last_attempt_at: datetime | None
    score_history: list[int] = []
    gaps: list[GapOut] = []
    suggested_action: str


class OverallProgressOut(BaseModel):
    attempts: int
    unscored_attempts: int
    average_score: float | None
    topics_total: int
    topics_started: int
    weak_count: int
    developing_count: int
    strong_count: int
    provisional_count: int


class RecentAttemptOut(BaseModel):
    attempt_id: UUID
    question_text: str
    topic_id: UUID | None
    topic_name: str | None
    score: int | None
    verdict: str | None
    created_at: datetime


class ProgressOut(BaseModel):
    overall: OverallProgressOut
    topics: list[TopicProgressOut]
    recent_attempts: list[RecentAttemptOut]


class WeakTopicsOut(BaseModel):
    weak_topics: list[TopicProgressOut]
    provisional_topics: list[TopicProgressOut]


class PracticeIn(BaseModel):
    document_id: UUID
    topic_id: UUID
    count: int = Field(default=3, ge=1, le=5)
    difficulty: Difficulty | None = None
    language: Language = "en"


class PracticeOut(BaseModel):
    topic: TopicProgressOut
    difficulty: Difficulty
    focus: list[str]
    questions: list[QuestionOut]