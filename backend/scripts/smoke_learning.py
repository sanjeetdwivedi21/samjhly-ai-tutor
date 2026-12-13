"""End-to-end check of question generation and answer evaluation with the REAL NVIDIA models (uses credits).

Run from the backend folder:
    python -m scripts.smoke_learning "D:\\path\\photosynthesis.pdf"
    python -m scripts.smoke_learning --reuse SESSION_ID:DOCUMENT_ID
"""
import re
import sys
import time
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db.session import get_session_factory
from app.main import app

failures: list[str] = []
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
SOURCE_ID = re.compile(r"(?<!\w)S\d+(?!\w)")


def check(name: str, condition: bool, detail: str = "") -> None:
    print(f"   {'OK  ' if condition else 'FAIL'} {name}" + (f"   [{detail}]" if detail and not condition else ""))
    if not condition:
        failures.append(name)


def scalar(query: str, **params):
    with get_session_factory()() as session:
        return session.execute(text(query), params).scalar()


def wait_ready(client: TestClient, headers: dict, document_id: str, timeout: int = 600) -> dict:
    data: dict = {}
    start = time.time()
    while time.time() - start < timeout:
        data = client.get(f"/api/documents/{document_id}", headers=headers).json()
        if data.get("status") in {"ready", "failed"}:
            return data
        time.sleep(2)
    return data


def post(client: TestClient, path: str, headers: dict, body: dict):
    response = client.post(path, headers=headers, json=body)
    time.sleep(1.5)  # stay under the free-tier rate limit
    return response


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    arguments = [a for a in sys.argv[1:] if not a.startswith("--")]
    reuse = None
    if "--reuse" in sys.argv:
        index = sys.argv.index("--reuse")
        if index + 1 >= len(sys.argv) or ":" not in sys.argv[index + 1]:
            print("Usage: --reuse SESSION_ID:DOCUMENT_ID")
            sys.exit(1)
        reuse = sys.argv[index + 1].split(":")
    elif len(arguments) != 1 or not Path(arguments[0]).is_file():
        print('Usage: python -m scripts.smoke_learning "path\\to\\file.pdf"  or  --reuse SESSION_ID:DOCUMENT_ID')
        sys.exit(1)

    other = {"X-Session-Id": str(uuid.uuid4())}
    to_delete: list[tuple[str, str]] = []

    with TestClient(app) as client:
        try:
            if reuse:
                session_id, document_id = reuse
            else:
                session_id = str(uuid.uuid4())
                path = Path(arguments[0])
                print(f"Uploading {path.name} and waiting for embeddings (uses credits)...")
                response = client.post(
                    "/api/documents/upload",
                    headers={"X-Session-Id": session_id},
                    files={"file": (path.name, path.read_bytes(), "application/pdf")},
                )
                if response.status_code != 201:
                    print("Upload failed:", response.text[:300])
                    sys.exit(1)
                document_id = response.json()["id"]
                to_delete.append((session_id, document_id))
                ready = wait_ready(client, {"X-Session-Id": session_id}, document_id)
                if ready.get("status") != "ready":
                    print("Document did not become ready:", ready.get("error_message"))
                    sys.exit(1)
            headers = {"X-Session-Id": session_id}

            print("1) Topics (needed to ask topic questions)")
            response = post(client, f"/api/documents/{document_id}/topics", headers, {})
            topics = response.json().get("topics", []) if response.status_code == 200 else []
            check("topics are available", len(topics) > 0, response.text[:200])
            if not topics:
                sys.exit(1)
            topic = topics[0]
            print(f"        using topic: {topic['name']}")

            print("2) Generate questions for a topic")
            body = {"document_id": document_id, "topic_id": topic["id"], "difficulty": "medium", "count": 2, "language": "en"}
            response = post(client, "/api/questions/generate", headers, body)
            check("generate -> 200", response.status_code == 200, response.text[:300])
            first = response.json().get("questions", []) if response.status_code == 200 else []
            check("1 or 2 questions came back", 1 <= len(first) <= 2, f"got {len(first)}")
            for q in first:
                print(f"        Q ({q['question_type']}, pages {q['pages']}): {q['question_text']}")
            check(
                "every question has page numbers and the topic name",
                bool(first) and all(q["pages"] and q["topic_name"] == topic["name"] for q in first),
            )
            check("answer key is not leaked", bool(first) and all("expected_concepts" not in q and "key_ideas" not in q for q in first))
            check(
                "difficulty and language are echoed",
                bool(first) and all(q["difficulty"] == "medium" and q["language"] == "en" for q in first),
            )
            check("no source ids in the questions", not any(SOURCE_ID.search(q["question_text"]) for q in first))

            print("3) Generate again: no repeated questions")
            response = post(client, "/api/questions/generate", headers, body)
            second = response.json().get("questions", []) if response.status_code == 200 else []
            check("second generate -> 200", response.status_code == 200, response.text[:300])
            for q in second:
                print(f"        Q: {q['question_text']}")
            old = {" ".join(q["question_text"].lower().split()) for q in first}
            check(
                "no question is repeated word for word",
                bool(second) and all(" ".join(q["question_text"].lower().split()) not in old for q in second),
            )

            print("4) Whole-document Hindi questions")
            response = post(
                client, "/api/questions/generate", headers,
                {"document_id": document_id, "difficulty": "easy", "count": 2, "language": "hi"},
            )
            hindi = response.json().get("questions", []) if response.status_code == 200 else []
            check("hindi generate -> 200", response.status_code == 200, response.text[:300])
            for q in hindi:
                print(f"        Q: {q['question_text']}")
            check("hindi questions are in Devanagari", len(hindi) > 0 and all(DEVANAGARI.search(q["question_text"]) for q in hindi))
            check("whole-document questions have no topic", bool(hindi) and all(q["topic_id"] is None for q in hindi))

            print("5) Evaluate answers")
            if first:
                question_id = first[0]["id"]
                source_text = scalar(
                    "select c.chunk_text from questions q join document_chunks c on c.id = q.source_chunk_ids[1] where q.id = :id",
                    id=question_id,
                ) or ""
                good_answer = " ".join(source_text.split())[:700]
                answers = [
                    ("well-grounded answer (taken from the source)", good_answer, "en"),
                    ("irrelevant answer", "I enjoy playing cricket and eating biryani with my friends.", "en"),
                    ("vague answer", "Plants do something with the sun.", "en"),
                    ("feedback in Hindi", good_answer, "hi"),
                ]
                results = {}
                for label, answer, language in answers:
                    response = post(
                        client, "/api/answers/evaluate", headers,
                        {"question_id": question_id, "answer": answer, "language": language},
                    )
                    check(f"{label}: evaluate -> 200", response.status_code == 200, response.text[:300])
                    data = response.json() if response.status_code == 200 else {}
                    results[label] = data
                    print(f"        [{label}] verdict={data.get('verdict')} score={data.get('score')} confidence={data.get('confidence')}")
                    if data.get("summary"):
                        print(f"        summary: {data['summary'][:240]}")
                    for kind in ("correct_points", "missing_points", "misconceptions"):
                        for point in data.get(kind, []):
                            print(f"        {kind[:-1]}: {point['text'][:100]} (page {point['citation']['page_number']})")
                good = results.get("well-grounded answer (taken from the source)", {})
                irrelevant = results.get("irrelevant answer", {})
                vague = results.get("vague answer", {})
                hindi_feedback = results.get("feedback in Hindi", {})
                check("well-grounded answer scores 50 or more", (good.get("score") or 0) >= 50)
                check(
                    "irrelevant answer is irrelevant or scores 10 or less",
                    irrelevant.get("verdict") == "irrelevant"
                    or (irrelevant.get("score") is not None and irrelevant["score"] <= 10),
                )
                check("good answer scores above the vague one", (good.get("score") or 0) > (vague.get("score") or 0))
                check("Hindi feedback is in Devanagari", bool(DEVANAGARI.search(hindi_feedback.get("summary") or "")))
                all_points = [
                    point for r in results.values() for k in ("correct_points", "missing_points", "misconceptions") for point in r.get(k, [])
                ]
                check("there are cited points to check", len(all_points) > 0)
                check("citations carry a page number", bool(all_points) and all(p["citation"]["page_number"] is not None for p in all_points))
                check(
                    "no feedback text contains an internal source id",
                    not any(SOURCE_ID.search(r.get("summary") or "") or SOURCE_ID.search(r.get("improvement") or "") for r in results.values())
                    and not any(SOURCE_ID.search(p["text"]) for p in all_points),
                )
                check(
                    "every evaluation was saved as an attempt",
                    scalar("select count(*) from attempts where question_id = :id", id=question_id) == len(answers),
                )

                print("6) Request rules")
                body = {"question_id": question_id, "answer": "Plants use light."}
                check("other session -> 404", post(client, "/api/answers/evaluate", other, body).status_code == 404)
                check("unknown question -> 404", post(client, "/api/answers/evaluate", headers, {**body, "question_id": str(uuid.uuid4())}).status_code == 404)
                check("empty answer -> 422", post(client, "/api/answers/evaluate", headers, {**body, "answer": "   "}).status_code == 422)
                check("answer over 5000 characters -> 422", post(client, "/api/answers/evaluate", headers, {**body, "answer": "x" * 5001}).status_code == 422)
                check("unsupported language -> 422", post(client, "/api/answers/evaluate", headers, {**body, "language": "fr"}).status_code == 422)
                check("missing session header -> 400", client.post("/api/answers/evaluate", json=body).status_code == 400)
                check("generate: unknown topic -> 404", post(client, "/api/questions/generate", headers, {"document_id": document_id, "topic_id": str(uuid.uuid4())}).status_code == 404)
                check("generate: count 6 -> 422", post(client, "/api/questions/generate", headers, {"document_id": document_id, "count": 6}).status_code == 422)
                check("generate: bad difficulty -> 422", post(client, "/api/questions/generate", headers, {"document_id": document_id, "difficulty": "extreme"}).status_code == 422)
                check("generate: other session -> 404", post(client, "/api/questions/generate", other, {"document_id": document_id}).status_code == 404)

                if to_delete:
                    print("7) Deleting the document removes its questions and attempts")
                    check("document deleted", client.delete(f"/api/documents/{document_id}", headers=headers).status_code == 204)
                    check("questions are gone", scalar("select count(*) from questions where document_id = :id", id=document_id) == 0)
                    check("attempts are gone", scalar("select count(*) from attempts where question_id = :id", id=question_id) == 0)
                    to_delete.clear()
        finally:
            for owner, doc_id in to_delete:
                client.delete(f"/api/documents/{doc_id}", headers={"X-Session-Id": owner})

    print()
    if failures:
        print(f"{len(failures)} check(s) FAILED:")
        for name in failures:
            print("  -", name)
        sys.exit(1)
    print("Questions and evaluation work end to end. Read the printed questions and gradings yourself.")


if __name__ == "__main__":
    main()