from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, StringConstraints

Language = Literal["en", "hi"]
CoverageStatusOut = Literal["covered", "partial", "not_covered", "insufficient_evidence"]


class TopicOut(BaseModel):
    id: UUID
    name: str
    description: str | None
    pages: list[int]


class TopicListOut(BaseModel):
    topics: list[TopicOut]


class AskIn(BaseModel):
    document_id: UUID
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
    language: Language = "en"


class CitationOut(BaseModel):
    chunk_id: UUID
    page_number: int | None
    quote: str
    document_title: str


class AskOut(BaseModel):
    status: CoverageStatusOut
    message: str | None = None
    answer: str | None = None
    language: Language = "en"
    citations: list[CitationOut] = []
    top_score: float | None = None