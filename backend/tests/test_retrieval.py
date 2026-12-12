from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services import retrieval
from app.services.retrieval import RetrievedChunk, assess_coverage, get_thresholds

STRONG, WEAK = 0.40, 0.25


def hit(score: float) -> RetrievedChunk:
    return RetrievedChunk(chunk_id=uuid4(), chunk_index=0, page_number=1, text="text", score=score)


def test_no_hits_means_insufficient_evidence():
    coverage = assess_coverage([], STRONG, WEAK)
    assert coverage.status == "insufficient_evidence"
    assert coverage.top_score is None


def test_high_score_is_covered():
    assert assess_coverage([hit(0.62), hit(0.30)], STRONG, WEAK).status == "covered"


def test_middle_score_is_partial():
    assert assess_coverage([hit(0.33)], STRONG, WEAK).status == "partial"


def test_low_score_is_not_covered():
    coverage = assess_coverage([hit(0.08), hit(0.05)], STRONG, WEAK)
    assert coverage.status == "not_covered"
    assert coverage.top_score == pytest.approx(0.08)


def test_thresholds_are_inclusive():
    assert assess_coverage([hit(STRONG)], STRONG, WEAK).status == "covered"
    assert assess_coverage([hit(WEAK)], STRONG, WEAK).status == "partial"


def test_best_score_wins_regardless_of_order():
    assert assess_coverage([hit(0.05), hit(0.55), hit(0.10)], STRONG, WEAK).status == "covered"


def test_invalid_thresholds_are_rejected(monkeypatch):
    monkeypatch.setattr(
        retrieval, "get_settings", lambda: SimpleNamespace(similarity_strong=0.2, similarity_weak=0.3)
    )
    with pytest.raises(ValueError):
        get_thresholds()