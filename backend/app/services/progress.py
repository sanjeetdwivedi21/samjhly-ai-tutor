import logging
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.tables import Attempt, Question, Topic
from app.schemas.progress import (
    GapOut,
    OverallProgressOut,
    ProgressOut,
    RecentAttemptOut,
    TopicProgressOut,
    WeakTopicsOut,
)
from app.services import documents
from app.services.grounding import normalize

logger = logging.getLogger("samjhly")

WEIGHT_DECAY = 0.7  # each older attempt counts 0.7 times as much as the one after it
WEAK_BELOW = 50.0
STRONG_AT_LEAST = 75.0
TREND_DELTA = 10.0
MAX_GAPS = 5
GAP_ATTEMPTS = 3  # gaps come from the last 3 attempts only
HISTORY_LIMIT = 10
RECENT_ATTEMPTS_LIMIT = 10

SNAPSHOT_SQL = text(
    """
    insert into topic_progress
      (document_id, topic_id, attempts_count, average_score, recent_score, weighted_score, trend, status, updated_at)
    values
      (:document_id, :topic_id, :attempts, :average, :recent, :weighted, :trend, :status, now())
    on conflict (document_id, topic_id) do update set
      attempts_count = excluded.attempts_count,
      average_score = excluded.average_score,
      recent_score = excluded.recent_score,
      weighted_score = excluded.weighted_score,
      trend = excluded.trend,
      status = excluded.status,
      updated_at = now()
    """
)


@dataclass(frozen=True)
class AttemptRow:
    score: int | None
    verdict: str | None
    created_at: datetime
    missing: list
    misconceptions: list


def _round(value: float | None) -> float | None:
    return None if value is None else round(value, 1)


def _status(scored_count: int, weighted: float | None) -> str:
    if scored_count == 0 or weighted is None:
        return "not_started"
    if scored_count == 1:
        return "provisional"  # one answer is never enough to call a topic weak
    if weighted < WEAK_BELOW:
        return "weak"
    if weighted < STRONG_AT_LEAST:
        return "developing"
    return "strong"


def _gaps(rows: list[AttemptRow]) -> list[GapOut]:
    """Ideas the student got wrong or left out, newest attempt first, misconceptions before missing points."""
    gaps: list[GapOut] = []
    seen: set[str] = set()
    for row in reversed(rows[-GAP_ATTEMPTS:]):
        for kind, items in (("misconception", row.misconceptions), ("missing", row.missing)):
            for item in items or []:
                if not isinstance(item, dict):
                    continue
                text_value = str(item.get("text") or "").strip()
                if not text_value:
                    continue
                key = normalize(text_value)
                if key in seen:
                    continue
                seen.add(key)
                citation = item.get("citation") if isinstance(item.get("citation"), dict) else {}
                gaps.append(
                    GapOut(
                        kind=kind,
                        text=text_value,
                        correction=(item.get("correction") or None),
                        page_number=citation.get("page_number"),
                    )
                )
                if len(gaps) >= MAX_GAPS:
                    return gaps
    return gaps


def suggested_action(status: str, gaps: list[GapOut], weighted: float | None) -> str:
    focus = "; ".join(gap.text.rstrip(" .") for gap in gaps[:2])
    if status == "not_started":
        return "Try a few questions on this topic to see where you stand."
    if status == "provisional":
        if weighted is not None and weighted < WEAK_BELOW:
            return (
                "Your first answer scored low, but one answer is not enough to call this topic weak. "
                "Try one or two more."
            )
        return "You have answered only one question here. Answer one or two more to see how you are really doing."
    if status == "weak":
        return f"Practice this topic. Focus on: {focus}." if focus else "Practice more questions on this topic."
    if status == "developing":
        if focus:
            return f"You are getting there. Review: {focus}."
        return "You are getting there. A few more questions will make this topic solid."
    return "Strong topic. Come back to it later to keep it fresh."


def compute_topic_stats(topic_id: UUID, topic_name: str, rows: list[AttemptRow]) -> TopicProgressOut:
    """All statistics of one topic from its attempts. Pure function: no database, no network."""
    ordered = sorted(rows, key=lambda row: row.created_at)
    scored = [row for row in ordered if row.score is not None]
    scores = [int(row.score) for row in scored]
    count = len(scores)

    weighted: float | None = None
    average: float | None = None
    if count:
        weights = [WEIGHT_DECAY ** (count - 1 - index) for index in range(count)]
        weighted = round(sum(w * s for w, s in zip(weights, scores)) / sum(weights), 6)
        average = sum(scores) / count

    trend = None
    if count >= 2:
        delta = scores[-1] - sum(scores[:-1]) / (count - 1)
        if delta >= TREND_DELTA:
            trend = "improving"
        elif delta <= -TREND_DELTA:
            trend = "declining"
        else:
            trend = "steady"

    status = _status(count, weighted)
    gaps = _gaps(ordered)
    return TopicProgressOut(
        topic_id=topic_id,
        topic_name=topic_name,
        status=status,
        attempts=count,
        average_score=_round(average),
        weighted_score=_round(weighted),
        recent_score=scores[-1] if scores else None,
        best_score=max(scores) if scores else None,
        trend=trend,
        correct_count=sum(1 for row in scored if row.verdict == "correct"),
        partial_count=sum(1 for row in scored if row.verdict == "partial"),
        incorrect_count=sum(1 for row in scored if row.verdict in ("incorrect", "irrelevant")),
        last_attempt_at=ordered[-1].created_at if ordered else None,
        score_history=scores[-HISTORY_LIMIT:],
        gaps=gaps,
        suggested_action=suggested_action(status, gaps, weighted),
    )


def build_overall(stats: list[TopicProgressOut], rows: list[AttemptRow]) -> OverallProgressOut:
    scored = [row.score for row in rows if row.score is not None]

    def count(status: str) -> int:
        return sum(1 for item in stats if item.status == status)

    return OverallProgressOut(
        attempts=len(scored),
        unscored_attempts=len(rows) - len(scored),
        average_score=_round(sum(scored) / len(scored)) if scored else None,
        topics_total=len(stats),
        topics_started=sum(1 for item in stats if item.attempts > 0),
        weak_count=count("weak"),
        developing_count=count("developing"),
        strong_count=count("strong"),
        provisional_count=count("provisional"),
    )


def _save_snapshot(db: Session, document_id: UUID, stats: list[TopicProgressOut]) -> None:
    """Keep the topic_progress table in step with the attempts. A failure here never breaks the response."""
    if not stats:
        return
    try:
        db.execute(
            SNAPSHOT_SQL,
            [
                {
                    "document_id": document_id,
                    "topic_id": item.topic_id,
                    "attempts": item.attempts,
                    "average": item.average_score,
                    "recent": item.recent_score,
                    "weighted": item.weighted_score,
                    "trend": item.trend,
                    "status": item.status,
                }
                for item in stats
            ],
        )
        db.commit()
    except Exception:  # noqa: BLE001 - the numbers above are computed from attempts, so the response stays correct
        db.rollback()
        logger.warning("Could not save the progress snapshot", exc_info=True)


def _recent_attempts(db: Session, document_id: UUID, topic_names: dict[UUID, str]) -> list[RecentAttemptOut]:
    rows = db.execute(
        select(
            Attempt.id,
            Attempt.score,
            Attempt.verdict,
            Attempt.created_at,
            Question.question_text,
            Question.topic_id,
        )
        .select_from(Attempt)
        .join(Question, Question.id == Attempt.question_id)
        .where(Question.document_id == document_id)
        .order_by(Attempt.created_at.desc())
        .limit(RECENT_ATTEMPTS_LIMIT)
    ).all()
    return [
        RecentAttemptOut(
            attempt_id=row.id,
            question_text=row.question_text,
            topic_id=row.topic_id,
            topic_name=topic_names.get(row.topic_id) if row.topic_id else None,
            score=row.score,
            verdict=row.verdict,
            created_at=row.created_at,
        )
        for row in rows
    ]


def refresh_progress(db: Session, session_id: str, document_id: UUID) -> ProgressOut:
    """Recompute the progress of a document from its attempts (404 when the session does not own it)."""
    document = documents.get_document(db, session_id, document_id)
    topics = list(db.scalars(select(Topic).where(Topic.document_id == document.id).order_by(Topic.topic_name)))
    topic_names = {topic.id: topic.topic_name for topic in topics}

    rows = db.execute(
        select(
            Question.topic_id,
            Attempt.score,
            Attempt.verdict,
            Attempt.created_at,
            Attempt.missing_points,
            Attempt.misconceptions,
        )
        .select_from(Attempt)
        .join(Question, Question.id == Attempt.question_id)
        .where(Question.document_id == document.id)
        .order_by(Attempt.created_at)
    ).all()

    all_rows: list[AttemptRow] = []
    by_topic: dict[UUID | None, list[AttemptRow]] = {}
    for row in rows:
        attempt_row = AttemptRow(
            score=row.score,
            verdict=row.verdict,
            created_at=row.created_at,
            missing=row.missing_points or [],
            misconceptions=row.misconceptions or [],
        )
        all_rows.append(attempt_row)
        by_topic.setdefault(row.topic_id, []).append(attempt_row)

    stats = [compute_topic_stats(topic.id, topic.topic_name, by_topic.get(topic.id, [])) for topic in topics]
    overall = build_overall(stats, all_rows)
    recent = _recent_attempts(db, document.id, topic_names)
    _save_snapshot(db, document.id, stats)
    return ProgressOut(overall=overall, topics=stats, recent_attempts=recent)


def weak_topics(db: Session, session_id: str, document_id: UUID) -> WeakTopicsOut:
    progress = refresh_progress(db, session_id, document_id)
    weak = sorted((item for item in progress.topics if item.status == "weak"), key=lambda item: item.weighted_score or 0)
    provisional = sorted(
        (
            item
            for item in progress.topics
            if item.status == "provisional" and (item.weighted_score or 0) < WEAK_BELOW
        ),
        key=lambda item: item.weighted_score or 0,
    )
    return WeakTopicsOut(weak_topics=weak, provisional_topics=provisional)