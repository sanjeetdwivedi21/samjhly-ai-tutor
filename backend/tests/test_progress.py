from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.services.practice import suggest_difficulty
from app.services.progress import MAX_GAPS, AttemptRow, build_overall, compute_topic_stats

BASE = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def row(score, minute=0, verdict=None, missing=None, misconceptions=None) -> AttemptRow:
    return AttemptRow(
        score=score,
        verdict=verdict,
        created_at=BASE + timedelta(minutes=minute),
        missing=missing or [],
        misconceptions=misconceptions or [],
    )


def stats(*scores):
    return compute_topic_stats(uuid4(), "Topic", [row(score, minute) for minute, score in enumerate(scores)])


def point(text, page=1, correction=None):
    return {"text": text, "correction": correction, "citation": {"page_number": page}}


def test_no_attempts_means_not_started():
    result = compute_topic_stats(uuid4(), "Topic", [])
    assert result.status == "not_started"
    assert result.attempts == 0
    assert result.average_score is None and result.weighted_score is None
    assert result.recent_score is None and result.trend is None and result.last_attempt_at is None
    assert result.score_history == []
    assert result.suggested_action


def test_one_attempt_is_only_provisional():
    result = stats(30)
    assert result.status == "provisional"
    assert result.attempts == 1
    assert result.weighted_score == 30.0
    assert result.recent_score == 30 and result.best_score == 30
    assert result.trend is None


def test_two_poor_attempts_make_a_weak_topic():
    result = stats(30, 40)
    assert result.status == "weak"
    assert result.average_score == 35.0
    assert result.weighted_score == pytest.approx(35.9, abs=0.05)


def test_two_good_attempts_make_a_strong_topic():
    result = stats(80, 90)
    assert result.status == "strong"
    assert result.weighted_score == pytest.approx(85.9, abs=0.05)


def test_middle_scores_are_developing():
    result = stats(60, 60)
    assert result.status == "developing"
    assert result.weighted_score == 60.0


def test_recent_attempts_count_more_than_old_ones():
    improving = stats(20, 90)
    declining = stats(90, 20)
    assert improving.average_score == declining.average_score == 55.0
    assert improving.status == "developing" and improving.weighted_score == pytest.approx(61.2, abs=0.05)
    assert declining.status == "weak" and declining.weighted_score == pytest.approx(48.8, abs=0.05)


@pytest.mark.parametrize(
    "scores, expected",
    [
        ((49, 49), "weak"),
        ((50, 50), "developing"),
        ((74, 74), "developing"),
        ((75, 75), "strong"),
        ((100, 100), "strong"),
    ],
)
def test_status_boundaries(scores, expected):
    assert stats(*scores).status == expected


@pytest.mark.parametrize(
    "scores, expected",
    [((30, 60), "improving"), ((70, 40), "declining"), ((50, 55), "steady")],
)
def test_trend(scores, expected):
    assert stats(*scores).trend == expected


def test_attempts_without_a_score_are_ignored():
    rows = [row(None, 0, "insufficient_evidence"), row(40, 1, "partial")]
    result = compute_topic_stats(uuid4(), "Topic", rows)
    assert result.attempts == 1
    assert result.status == "provisional"
    assert result.recent_score == 40
    assert result.last_attempt_at == BASE + timedelta(minutes=1)


def test_verdict_counts():
    rows = [
        row(90, 0, "correct"),
        row(60, 1, "partial"),
        row(10, 2, "incorrect"),
        row(0, 3, "irrelevant"),
        row(None, 4, "insufficient_evidence"),
    ]
    result = compute_topic_stats(uuid4(), "Topic", rows)
    assert result.attempts == 4
    assert (result.correct_count, result.partial_count, result.incorrect_count) == (1, 1, 2)


def test_gaps_come_from_recent_attempts_misconceptions_first_without_duplicates():
    rows = [
        row(30, 0, missing=[point("Old gap about chlorophyll", 1)]),
        row(20, 1, misconceptions=[point("Plants make sugar from oxygen", 2, "They use carbon dioxide.")]),
        row(10, 2, missing=[point("old gap about chlorophyll", 1), point("Respiration releases energy", 3)]),
    ]
    result = compute_topic_stats(uuid4(), "Topic", rows)
    assert [gap.text for gap in result.gaps] == [
        "old gap about chlorophyll",
        "Respiration releases energy",
        "Plants make sugar from oxygen",
    ]
    assert [gap.kind for gap in result.gaps] == ["missing", "missing", "misconception"]
    assert [gap.page_number for gap in result.gaps] == [1, 3, 2]
    assert result.gaps[2].correction == "They use carbon dioxide."


def test_gaps_only_use_the_last_three_attempts():
    rows = [row(10, 0, missing=[point("Ancient gap")]), row(20, 1), row(30, 2), row(40, 3)]
    assert compute_topic_stats(uuid4(), "Topic", rows).gaps == []


def test_the_gap_list_is_limited():
    rows = [row(10, 0, missing=[point(f"Gap number {index}") for index in range(8)])]
    assert len(compute_topic_stats(uuid4(), "Topic", rows).gaps) == MAX_GAPS


def test_suggested_action_for_a_weak_topic_names_the_gaps():
    rows = [row(20, 0), row(30, 1, missing=[point("The Calvin cycle uses carbon dioxide.")])]
    result = compute_topic_stats(uuid4(), "Topic", rows)
    assert result.status == "weak"
    assert "Practice" in result.suggested_action
    assert "The Calvin cycle uses carbon dioxide" in result.suggested_action


def test_a_low_first_answer_is_not_called_weak():
    result = stats(30)
    assert result.status != "weak"
    assert "not enough" in result.suggested_action


def test_score_history_keeps_the_last_ten_scores():
    result = stats(*range(1, 13))
    assert result.attempts == 12
    assert result.score_history == list(range(3, 13))


def test_overall_summary():
    weak_rows = [row(10, 0), row(20, 1)]
    strong_rows = [row(90, 0), row(95, 1)]
    provisional_rows = [row(30, 0)]
    topic_stats = [
        compute_topic_stats(uuid4(), "Weak", weak_rows),
        compute_topic_stats(uuid4(), "Strong", strong_rows),
        compute_topic_stats(uuid4(), "Provisional", provisional_rows),
        compute_topic_stats(uuid4(), "Untouched", []),
    ]
    all_rows = weak_rows + strong_rows + provisional_rows + [row(None, 5, "insufficient_evidence")]
    overall = build_overall(topic_stats, all_rows)
    assert overall.attempts == 5 and overall.unscored_attempts == 1
    assert overall.average_score == 49.0
    assert overall.topics_total == 4 and overall.topics_started == 3
    assert (overall.weak_count, overall.developing_count, overall.strong_count, overall.provisional_count) == (1, 0, 1, 1)


@pytest.mark.parametrize(
    "weighted, expected",
    [(None, "medium"), (0, "easy"), (34.9, "easy"), (35, "medium"), (69.9, "medium"), (70, "hard")],
)
def test_suggest_difficulty(weighted, expected):
    assert suggest_difficulty(weighted) == expected