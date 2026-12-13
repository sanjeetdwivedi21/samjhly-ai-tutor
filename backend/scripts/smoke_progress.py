"""Check progress, weak topics and practice with synthetic data and a FAKE AI (no credits are used).

Run from the backend folder:
    python -m scripts.smoke_progress
"""
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import get_session_factory
from app.main import app
from app.models.tables import Attempt, Document, DocumentChunk, Question, Topic
from app.services import questions as questions_service
from app.services import retrieval
from app.services.ai.base import ChatProvider, EmbeddingProvider

DIM = get_settings().embed_dim
failures: list[str] = []

SENTENCES = [
    "Chlorophyll absorbs red and blue light inside the chloroplasts of plant cells.",
    "The Calvin cycle uses carbon dioxide to build sugars after the light reactions.",
    "Cellular respiration releases the energy stored in sugars to fuel the cell.",
]
GAP_A = "Chlorophyll absorbs red and blue light"
GAP_C = "Respiration releases energy from sugars"
GAP_M = "Plants make sugar from oxygen"
Q1 = "Explain how chlorophyll captures light inside plant cells and why this matters for the plant."
Q2 = "Describe what the Calvin cycle does with carbon dioxide after the light reactions have finished."
Q3 = "Why does a cell need cellular respiration once sugars have been built by the plant?"
Q4 = "Compare how the light reactions and the Calvin cycle depend on each other in a growing leaf."


def unit(index: int) -> list[float]:
    vector = [0.0] * DIM
    vector[index] = 1.0
    return vector


QUERY_VECTOR = [0.0] * DIM
QUERY_VECTOR[0], QUERY_VECTOR[1], QUERY_VECTOR[2] = 0.7, 0.7, 0.5  # close to all three chunks


class FakeEmbedder(EmbeddingProvider):
    dimension = DIM

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return [QUERY_VECTOR for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return QUERY_VECTOR


class FakeChat(ChatProvider):
    def __init__(self) -> None:
        self.replies: list[str] = []
        self.users: list[str] = []

    def complete(self, system: str, user: str, max_tokens: int = 1500) -> str:
        self.users.append(user)
        return self.replies.pop(0)


def reply(*items: tuple[str, str]) -> str:
    return json.dumps(
        {
            "questions": [
                {
                    "question": question,
                    "type": "explain",
                    "key_ideas": ["idea one", "idea two"],
                    "evidence": [{"source": "S1", "quote": quote}],
                }
                for question, quote in items
            ]
        }
    )


def check(name: str, condition: bool, detail: str = "") -> None:
    print(f"   {'OK  ' if condition else 'FAIL'} {name}" + (f"   [{detail}]" if detail and not condition else ""))
    if not condition:
        failures.append(name)


def scalar(query: str, **params):
    with get_session_factory()() as session:
        return session.execute(text(query), params).scalar()


def build_data(session_id: str):
    base = datetime.now(timezone.utc) - timedelta(hours=1)
    chunk_ids = [uuid.uuid4() for _ in SENTENCES]
    document_id = uuid.uuid4()
    topic_ids = {
        name: uuid.uuid4() for name in ("Weak topic", "Strong topic", "Provisional topic", "Untouched topic")
    }

    def point(text_value: str, page: int, correction: str | None = None) -> dict:
        return {
            "text": text_value,
            "correction": correction,
            "citation": {
                "chunk_id": str(chunk_ids[0]),
                "page_number": page,
                "quote": SENTENCES[0][:40],
                "document_title": "Progress check",
            },
        }

    with get_session_factory()() as db:
        db.add(
            Document(
                id=document_id,
                owner_session_id=session_id,
                title="Progress check",
                file_type="text",
                status="ready",
                chunk_count=len(SENTENCES),
            )
        )
        db.flush()
        for index, sentence in enumerate(SENTENCES):
            db.add(
                DocumentChunk(
                    id=chunk_ids[index],
                    document_id=document_id,
                    chunk_index=index,
                    page_number=index + 1,
                    chunk_text=sentence,
                    embedding=unit(index),
                )
            )
        for name, topic_id in topic_ids.items():
            db.add(
                Topic(
                    id=topic_id,
                    document_id=document_id,
                    topic_name=name,
                    description=f"About {name}",
                    source_chunk_ids=chunk_ids,
                )
            )
        db.flush()

        clock = [0]

        def add_attempt(topic_name, score, verdict, missing=None, misconceptions=None):
            question = Question(
                id=uuid.uuid4(),
                document_id=document_id,
                topic_id=topic_ids[topic_name],
                question_text=f"Synthetic question number {clock[0]} about the topic?",
                question_type="explain",
                difficulty="medium",
                language="en",
                expected_concepts=[],
                source_chunk_ids=[chunk_ids[0]],
            )
            db.add(question)
            db.flush()
            db.add(
                Attempt(
                    question_id=question.id,
                    student_answer="synthetic answer",
                    score=score,
                    verdict=verdict,
                    coverage="covered",
                    language="en",
                    feedback="synthetic",
                    correct_points=[],
                    missing_points=missing or [],
                    misconceptions=misconceptions or [],
                    citations=[],
                    created_at=base + timedelta(minutes=clock[0]),
                )
            )
            clock[0] += 1

        add_attempt("Weak topic", 30, "partial", missing=[point(GAP_A, 1)])
        add_attempt("Weak topic", 20, "incorrect", misconceptions=[point(GAP_M, 2, "They use carbon dioxide.")])
        add_attempt("Weak topic", 10, "incorrect", missing=[point(GAP_A, 1), point(GAP_C, 3)])
        add_attempt("Strong topic", 90, "correct")
        add_attempt("Strong topic", None, "insufficient_evidence")
        add_attempt("Strong topic", 95, "correct")
        add_attempt("Provisional topic", 30, "partial", missing=[point(GAP_A, 1)])
        db.commit()
    return document_id, topic_ids


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    session_id = str(uuid.uuid4())
    headers = {"X-Session-Id": session_id}
    other = {"X-Session-Id": str(uuid.uuid4())}
    document_id, topic_ids = build_data(session_id)
    weak_id = str(topic_ids["Weak topic"])

    fake_chat = FakeChat()
    fake_embedder = FakeEmbedder()
    original_embedder = retrieval.get_ai_provider
    original_chat = questions_service.get_chat_provider
    retrieval.get_ai_provider = lambda: fake_embedder  # type: ignore[assignment]
    questions_service.get_chat_provider = lambda: fake_chat  # type: ignore[assignment]

    with TestClient(app) as client:
        try:
            print("1) Progress")
            response = client.get(f"/api/documents/{document_id}/progress", headers=headers)
            check("progress -> 200", response.status_code == 200, response.text[:300])
            data = response.json() if response.status_code == 200 else {"topics": [], "overall": {}, "recent_attempts": []}
            by_name = {item["topic_name"]: item for item in data["topics"]}
            check("four topics", len(by_name) == 4)
            check(
                "statuses are weak / strong / provisional / not_started",
                [by_name.get(n, {}).get("status") for n in ("Weak topic", "Strong topic", "Provisional topic", "Untouched topic")]
                == ["weak", "strong", "provisional", "not_started"],
                str({n: t["status"] for n, t in by_name.items()}),
            )
            weak = by_name.get("Weak topic", {})
            check("weak topic: 3 scored attempts, history 30-20-10", weak.get("attempts") == 3 and weak.get("score_history") == [30, 20, 10])
            check("weak topic: declining, recent 10, best 30", weak.get("trend") == "declining" and weak.get("recent_score") == 10 and weak.get("best_score") == 30)
            strong = by_name.get("Strong topic", {})
            check("strong topic: the unscored attempt is not counted", strong.get("attempts") == 2 and strong.get("score_history") == [90, 95])
            check("provisional topic has one attempt and says so", by_name.get("Provisional topic", {}).get("attempts") == 1)
            check("provisional topic is not called weak", by_name.get("Provisional topic", {}).get("status") != "weak")
            untouched = by_name.get("Untouched topic", {})
            check("untouched topic: no attempts and a suggestion", untouched.get("attempts") == 0 and bool(untouched.get("suggested_action")))
            gaps = weak.get("gaps", [])
            check("weak topic gaps are A, C, M", [g["text"] for g in gaps] == [GAP_A, GAP_C, GAP_M], str([g["text"] for g in gaps]))
            check("gap kinds and pages", [g["kind"] for g in gaps] == ["missing", "missing", "misconception"] and [g["page_number"] for g in gaps] == [1, 3, 2])
            check("misconception keeps its correction", len(gaps) == 3 and gaps[2]["correction"] == "They use carbon dioxide.")
            check("weak topic suggestion names a gap", GAP_A in weak.get("suggested_action", ""))
            overall = data["overall"]
            check("overall: 6 scored, 1 unscored, average 45.8", overall.get("attempts") == 6 and overall.get("unscored_attempts") == 1 and overall.get("average_score") == 45.8, str(overall))
            check("overall: 3 started, 1 weak, 1 strong, 1 provisional", (overall.get("topics_started"), overall.get("weak_count"), overall.get("strong_count"), overall.get("provisional_count")) == (3, 1, 1, 1))
            recent = data["recent_attempts"]
            check("recent attempts: 7, newest first", len(recent) == 7 and recent[0]["topic_name"] == "Provisional topic" and recent[0]["score"] == 30)
            check("progress snapshot saved for all 4 topics", scalar("select count(*) from topic_progress where document_id = :id", id=document_id) == 4)
            check(
                "snapshot statuses match",
                {r for r in [scalar("select string_agg(status, ',' order by status) from topic_progress where document_id = :id", id=document_id)]}
                == {"not_started,provisional,strong,weak"},
            )

            print("2) Weak topics")
            response = client.get(f"/api/documents/{document_id}/weak-topics", headers=headers)
            check("weak-topics -> 200", response.status_code == 200, response.text[:300])
            data = response.json() if response.status_code == 200 else {"weak_topics": [], "provisional_topics": []}
            check("only the weak topic is listed as weak", [t["topic_name"] for t in data["weak_topics"]] == ["Weak topic"])
            check("the low single attempt is listed separately as provisional", [t["topic_name"] for t in data["provisional_topics"]] == ["Provisional topic"])
            check("strong and untouched topics are not listed", all(t["topic_name"] not in ("Strong topic", "Untouched topic") for t in data["weak_topics"] + data["provisional_topics"]))

            print("3) Ownership and validation")
            check("progress of another session -> 404", client.get(f"/api/documents/{document_id}/progress", headers=other).status_code == 404)
            check("weak-topics of another session -> 404", client.get(f"/api/documents/{document_id}/weak-topics", headers=other).status_code == 404)
            body = {"document_id": str(document_id), "topic_id": weak_id, "count": 2}
            check("practice for another session -> 404", client.post("/api/practice/weak-topic", headers=other, json=body).status_code == 404)
            check("practice with unknown topic -> 404", client.post("/api/practice/weak-topic", headers=headers, json={**body, "topic_id": str(uuid.uuid4())}).status_code == 404)
            check("practice with count 6 -> 422", client.post("/api/practice/weak-topic", headers=headers, json={**body, "count": 6}).status_code == 422)
            check("practice with a bad difficulty -> 422", client.post("/api/practice/weak-topic", headers=headers, json={**body, "difficulty": "extreme"}).status_code == 422)
            check("progress without session header -> 400", client.get(f"/api/documents/{document_id}/progress").status_code == 400)

            print("4) Practice for the weak topic (fake AI)")
            fake_chat.replies = [reply((Q1, SENTENCES[0]), (Q2, SENTENCES[1]))]
            response = client.post("/api/practice/weak-topic", headers=headers, json=body)
            check("practice -> 200", response.status_code == 200, response.text[:300])
            data = response.json() if response.status_code == 200 else {}
            questions = data.get("questions", [])
            check("the weakest topics start easy", data.get("difficulty") == "easy")
            check("focus is the student's gaps", data.get("focus") == [GAP_A, GAP_C, GAP_M], str(data.get("focus")))
            check("two new questions with page numbers and the topic name", [q["question_text"] for q in questions] == [Q1, Q2] and all(q["pages"] and q["topic_name"] == "Weak topic" for q in questions))
            check("answer key is not leaked", all("expected_concepts" not in q for q in questions))
            check("the response carries the topic status", data.get("topic", {}).get("status") == "weak")
            check("the model was told what the student found difficult", all(gap in fake_chat.users[-1] for gap in (GAP_A, GAP_C, GAP_M)))
            check("the new questions are saved for the topic", scalar("select count(*) from questions where topic_id = :id", id=weak_id) == 5)

            fake_chat.replies = [reply((Q1, SENTENCES[0]), (Q3, SENTENCES[2]))]
            response = client.post("/api/practice/weak-topic", headers=headers, json=body)
            data = response.json() if response.status_code == 200 else {}
            check("a repeated question is dropped, only the new one is kept", [q["question_text"] for q in data.get("questions", [])] == [Q3], response.text[:300])

            fake_chat.replies = [reply((Q1, SENTENCES[0]), (Q2, SENTENCES[1]))]
            response = client.post("/api/practice/weak-topic", headers=headers, json=body)
            check("only repeats -> 422 no_questions", response.status_code == 422 and response.json()["error"]["code"] == "no_questions")

            fake_chat.replies = [reply((Q4, SENTENCES[1]))]
            response = client.post("/api/practice/weak-topic", headers=headers, json={**body, "count": 1, "difficulty": "hard"})
            data = response.json() if response.status_code == 200 else {}
            check("an explicit difficulty is respected", data.get("difficulty") == "hard" and [q["question_text"] for q in data.get("questions", [])] == [Q4])

            print("5) Progress moves after a new answer")
            practice_question_id = scalar("select id from questions where question_text = :text", text=Q1)
            with get_session_factory()() as db:
                db.add(
                    Attempt(
                        question_id=practice_question_id,
                        student_answer="a much better answer",
                        score=80,
                        verdict="correct",
                        coverage="covered",
                        language="en",
                        feedback="synthetic",
                        correct_points=[],
                        missing_points=[],
                        misconceptions=[],
                        citations=[],
                        created_at=datetime.now(timezone.utc),
                    )
                )
                db.commit()
            response = client.get(f"/api/documents/{document_id}/progress", headers=headers)
            weak = {t["topic_name"]: t for t in response.json()["topics"]}.get("Weak topic", {}) if response.status_code == 200 else {}
            check("4 scored attempts, latest 80", weak.get("attempts") == 4 and weak.get("recent_score") == 80)
            check("trend is now improving", weak.get("trend") == "improving")
            check("history shows the progress", weak.get("score_history") == [30, 20, 10, 80])
            check("still weak: recent attempts count more, but one good answer is not enough", weak.get("status") == "weak", str(weak.get("weighted_score")))
            check("snapshot follows the attempts", scalar("select attempts_count from topic_progress where topic_id = :id", id=weak_id) == 4)

            print("6) Deleting the document removes progress data")
            check("delete -> 204", client.delete(f"/api/documents/{document_id}", headers=headers).status_code == 204)
            check("topic_progress rows are gone", scalar("select count(*) from topic_progress where document_id = :id", id=document_id) == 0)
            check("questions are gone", scalar("select count(*) from questions where document_id = :id", id=document_id) == 0)
            check("attempts are gone", scalar("select count(*) from attempts where question_id = :id", id=practice_question_id) == 0)
        finally:
            retrieval.get_ai_provider = original_embedder  # type: ignore[assignment]
            questions_service.get_chat_provider = original_chat  # type: ignore[assignment]
            client.delete(f"/api/documents/{document_id}", headers=headers)

    print()
    if failures:
        print(f"{len(failures)} check(s) FAILED:")
        for name in failures:
            print("  -", name)
        sys.exit(1)
    print("Progress, weak topics and practice work. No AI credits were used.")


if __name__ == "__main__":
    main()