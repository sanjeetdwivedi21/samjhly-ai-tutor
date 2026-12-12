"""End-to-end check of the document API (runs the app in-process, uses the real database and storage).

By default a FAKE embedding provider is used, so no NVIDIA credits are spent.

Run from the backend folder:
    python -m scripts.smoke_documents
    python -m scripts.smoke_documents "D:\\path\\to\\your.pdf"
    python -m scripts.smoke_documents "D:\\path\\to\\your.pdf" --real     (real NVIDIA embeddings)
"""
import sys
import time
import uuid
from pathlib import Path

import pymupdf
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import get_session_factory
from app.main import app
from app.services import embedding, storage
from app.services.ai.base import AIProviderError, EmbeddingProvider

DIM = get_settings().embed_dim
failures: list[str] = []
created: list[tuple[str, str]] = []  # (session_id, document_id) for cleanup


# ---------- fake embedding providers (no network, no credits) ----------


class GoodProvider(EmbeddingProvider):
    dimension = DIM

    def __init__(self) -> None:
        self.texts_embedded = 0

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        self.texts_embedded += len(texts)
        return [[0.5] * DIM for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return [0.5] * DIM


class FailingProvider(GoodProvider):
    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        raise AIProviderError("ai_rate_limited", "The AI service is busy right now. Please try again in a minute.")


class FlakyProvider(GoodProvider):
    """Works for the first round, then fails."""

    def __init__(self) -> None:
        super().__init__()
        self.calls = 0

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        if self.calls >= 2:
            raise AIProviderError("ai_unavailable", "The AI service is not responding. Please try again.")
        return super().embed_passages(texts)


# ---------- helpers ----------


def check(name: str, condition: bool, detail: str = "") -> None:
    print(f"   {'OK  ' if condition else 'FAIL'} {name}" + (f"   [{detail}]" if detail and not condition else ""))
    if not condition:
        failures.append(name)


def make_pdf(pages: int = 3, with_text: bool = True) -> bytes:
    document = pymupdf.open()
    for number in range(1, pages + 1):
        page = document.new_page()
        if with_text:
            body = f"Page {number}. Chlorophyll absorbs light and plants convert it into chemical energy. " * 8
            page.insert_textbox(pymupdf.Rect(50, 80, 550, 760), body, fontsize=11)
    data = document.tobytes()
    document.close()
    return data


def sql_count(query: str, document_id: str) -> int:
    with get_session_factory()() as session:
        return session.execute(text(query), {"id": document_id}).scalar() or 0


def count_chunks(document_id: str) -> int:
    return sql_count("select count(*) from document_chunks where document_id = :id", document_id)


def count_embedded(document_id: str) -> int:
    return sql_count(
        "select count(*) from document_chunks where document_id = :id and embedding is not null", document_id
    )


def count_documents(document_id: str) -> int:
    return sql_count("select count(*) from documents where id = :id", document_id)


def wait_for_status(client: TestClient, headers: dict, document_id: str, wanted: set[str], timeout: int = 600) -> dict:
    data: dict = {}
    start = time.time()
    while time.time() - start < timeout:
        data = client.get(f"/api/documents/{document_id}", headers=headers).json()
        if data.get("status") in wanted:
            return data
        time.sleep(1)
    return data


def create_text(client: TestClient, headers: dict, title: str, body: str) -> dict:
    response = client.post("/api/documents/text", headers=headers, json={"title": title, "text": body})
    document = response.json() if response.status_code == 201 else {}
    if document:
        created.append((headers["X-Session-Id"], document["id"]))
    return document


def main() -> None:
    arguments = [argument for argument in sys.argv[1:] if not argument.startswith("--")]
    use_real = "--real" in sys.argv
    pdf_bytes = Path(arguments[0]).read_bytes() if arguments else make_pdf()

    state = {"provider": GoodProvider()}
    if not use_real:
        embedding.get_ai_provider = lambda: state["provider"]  # type: ignore[assignment]
    print("Embedding provider:", "REAL NVIDIA (uses credits)" if use_real else "fake (no credits)")

    session_a = str(uuid.uuid4())
    session_b = str(uuid.uuid4())
    headers_a = {"X-Session-Id": session_a}
    headers_b = {"X-Session-Id": session_b}

    with TestClient(app) as client:
        try:
            print("1) Basics and error format")
            check("health is ok", client.get("/health").status_code == 200)
            response = client.get("/api/documents")
            check("missing session header -> 400", response.status_code == 400)
            check("error body has code", response.json().get("error", {}).get("code") == "missing_session")
            response = client.get("/api/documents", headers={"X-Session-Id": "not-a-uuid"})
            check("invalid session id -> 400", response.status_code == 400)
            response = client.get("/api/nothing-here")
            check("unknown route -> 404 with error format", response.status_code == 404 and "error" in response.json())

            print("2) Upload a PDF (starts as processing, then becomes ready)")
            response = client.post(
                "/api/documents/upload",
                headers=headers_a,
                files={"file": ("my notes.pdf", pdf_bytes, "application/pdf")},
            )
            check("upload -> 201", response.status_code == 201, response.text[:200])
            pdf_doc = response.json() if response.status_code == 201 else {}
            if pdf_doc:
                created.append((session_a, pdf_doc["id"]))
            check("upload response status is processing", pdf_doc.get("status") == "processing")
            check("has page_count and chunk_count", bool(pdf_doc.get("page_count")) and pdf_doc.get("chunk_count", 0) > 0)
            check("title comes from file name", pdf_doc.get("title") == "my notes")
            check("private fields are hidden", "storage_path" not in pdf_doc and "owner_session_id" not in pdf_doc)
            if pdf_doc:
                ready = wait_for_status(client, headers_a, pdf_doc["id"], {"ready", "failed"})
                check("document becomes ready", ready.get("status") == "ready", str(ready.get("error_message")))
                print(f"        pages={pdf_doc.get('page_count')} chunks={pdf_doc.get('chunk_count')}")

            print("3) Bad uploads are rejected safely")
            response = client.post(
                "/api/documents/upload", headers=headers_a, files={"file": ("notes.txt", b"hello", "text/plain")}
            )
            check("wrong extension -> 415", response.status_code == 415)
            response = client.post(
                "/api/documents/upload", headers=headers_a, files={"file": ("fake.pdf", b"hello world", "application/pdf")}
            )
            check("fake pdf -> 422 not_pdf", response.status_code == 422 and response.json()["error"]["code"] == "not_pdf")
            response = client.post(
                "/api/documents/upload", headers=headers_a, files={"file": ("empty.pdf", b"", "application/pdf")}
            )
            check("empty file -> 400", response.status_code == 400)
            response = client.post(
                "/api/documents/upload",
                headers=headers_a,
                files={"file": ("blank.pdf", make_pdf(2, with_text=False), "application/pdf")},
            )
            check("pdf without text -> 422 no_text", response.status_code == 422 and response.json()["error"]["code"] == "no_text")

            print("4) Pasted text")
            text_doc = create_text(
                client, headers_a, "Cell notes", "The cell membrane controls what enters and leaves the cell. " * 6
            )
            check("text document -> 201", bool(text_doc))
            check("text document has type text and no page_count", text_doc.get("file_type") == "text" and text_doc.get("page_count") is None)
            if text_doc:
                ready = wait_for_status(client, headers_a, text_doc["id"], {"ready", "failed"})
                check("text document becomes ready", ready.get("status") == "ready", str(ready.get("error_message")))
            response = client.post("/api/documents/text", headers=headers_a, json={"title": "Tiny", "text": "hi"})
            check("too-short text -> 422", response.status_code == 422 and response.json()["error"]["code"] == "text_too_short")
            response = client.post("/api/documents/text", headers=headers_a, json={"title": "", "text": ""})
            check("empty fields -> 422 validation_error", response.status_code == 422 and response.json()["error"]["code"] == "validation_error")

            print("5) List, get and ownership")
            listed = client.get("/api/documents", headers=headers_a).json().get("documents", [])
            check("session A sees its 2 documents", len(listed) == 2, f"got {len(listed)}")
            check("session B sees none", client.get("/api/documents", headers=headers_b).json().get("documents") == [])
            if pdf_doc:
                check("get own document -> 200", client.get(f"/api/documents/{pdf_doc['id']}", headers=headers_a).status_code == 200)
                check("get other session's document -> 404", client.get(f"/api/documents/{pdf_doc['id']}", headers=headers_b).status_code == 404)
                check("delete other session's document -> 404", client.delete(f"/api/documents/{pdf_doc['id']}", headers=headers_b).status_code == 404)
                check("reprocess other session's document -> 404", client.post(f"/api/documents/{pdf_doc['id']}/reprocess", headers=headers_b).status_code == 404)

            print("6) Data really exists")
            if pdf_doc:
                path = storage.build_storage_path(session_a, uuid.UUID(pdf_doc["id"]))
                check("file is in storage", storage.file_exists(path))
                check("chunks are in the database", count_chunks(pdf_doc["id"]) == pdf_doc["chunk_count"])
                check("every chunk has an embedding", count_embedded(pdf_doc["id"]) == pdf_doc["chunk_count"])

            if use_real:
                print("7) Failure, reprocess, resume and stale handling: skipped with --real (needs the fake provider)")
            else:
                print("7) Failure, reprocess, resume and stale handling")
                state["provider"] = FailingProvider()
                fail_doc = create_text(client, headers_a, "Fail test", "Mitochondria produce energy for the cell. " * 12)
                if fail_doc:
                    failed = wait_for_status(client, headers_a, fail_doc["id"], {"ready", "failed"})
                    check("AI failure -> status failed", failed.get("status") == "failed")
                    check("failed document has a safe message", "busy" in (failed.get("error_message") or ""))
                    check("nothing was embedded", count_embedded(fail_doc["id"]) == 0)

                    state["provider"] = good = GoodProvider()
                    response = client.post(f"/api/documents/{fail_doc['id']}/reprocess", headers=headers_a)
                    check("reprocess -> 202", response.status_code == 202, response.text[:200])
                    check("reprocess returns processing", response.json().get("status") == "processing")
                    ready = wait_for_status(client, headers_a, fail_doc["id"], {"ready", "failed"})
                    check("reprocessed document becomes ready", ready.get("status") == "ready")
                    check("error message is cleared", ready.get("error_message") is None)
                    check("all chunks embedded after reprocess", count_embedded(fail_doc["id"]) == fail_doc["chunk_count"])

                    response = client.post(f"/api/documents/{fail_doc['id']}/reprocess", headers=headers_a)
                    check("reprocess of a ready document -> 409", response.status_code == 409)

                    with get_session_factory()() as session:
                        session.execute(
                            text(
                                "update documents set status = 'processing', error_message = null, "
                                "processing_started_at = now() - interval '1 hour' where id = :id"
                            ),
                            {"id": fail_doc["id"]},
                        )
                        session.commit()
                    stale = client.get(f"/api/documents/{fail_doc['id']}", headers=headers_a).json()
                    check("stuck processing document is shown as failed", stale.get("status") == "failed")
                    check("stale message mentions it took too long", "too long" in (stale.get("error_message") or ""))
                    client.post(f"/api/documents/{fail_doc['id']}/reprocess", headers=headers_a)
                    ready = wait_for_status(client, headers_a, fail_doc["id"], {"ready", "failed"})
                    check("stale document can be reprocessed", ready.get("status") == "ready")

                state["provider"] = flaky = FlakyProvider()
                long_body = " ".join(
                    f"Sentence {i} explains how organelle number {i} supports the cell." for i in range(1500)
                )
                long_doc = create_text(client, headers_a, "Long text", long_body)
                if long_doc:
                    check("long text has more than one embedding round", long_doc["chunk_count"] > 2 * embedding.EMBED_COMMIT_EVERY)
                    failed = wait_for_status(client, headers_a, long_doc["id"], {"ready", "failed"})
                    check("mid-way failure -> status failed", failed.get("status") == "failed")
                    saved = count_embedded(long_doc["id"])
                    check("first round was saved before the failure", saved == embedding.EMBED_COMMIT_EVERY, f"saved={saved}")

                    state["provider"] = good = GoodProvider()
                    client.post(f"/api/documents/{long_doc['id']}/reprocess", headers=headers_a)
                    ready = wait_for_status(client, headers_a, long_doc["id"], {"ready", "failed"})
                    check("resumed document becomes ready", ready.get("status") == "ready")
                    check("all chunks embedded", count_embedded(long_doc["id"]) == long_doc["chunk_count"])
                    check(
                        "only the missing chunks were embedded again (no wasted credits)",
                        good.texts_embedded == long_doc["chunk_count"] - embedding.EMBED_COMMIT_EVERY,
                        f"embedded again={good.texts_embedded}",
                    )
                state["provider"] = GoodProvider()

            print("8) Deletion removes everything")
            if pdf_doc:
                response = client.delete(f"/api/documents/{pdf_doc['id']}", headers=headers_a)
                check("delete -> 204", response.status_code == 204, response.text[:200])
                check("get after delete -> 404", client.get(f"/api/documents/{pdf_doc['id']}", headers=headers_a).status_code == 404)
                check("file is gone from storage", not storage.file_exists(path))
                check("chunks are gone from the database", count_chunks(pdf_doc["id"]) == 0)
                check("document row is gone", count_documents(pdf_doc["id"]) == 0)
                check("second delete -> 404", client.delete(f"/api/documents/{pdf_doc['id']}", headers=headers_a).status_code == 404)
            if text_doc:
                check("delete text document -> 204", client.delete(f"/api/documents/{text_doc['id']}", headers=headers_a).status_code == 204)
        finally:
            for session_id, document_id in created:
                client.delete(f"/api/documents/{document_id}", headers={"X-Session-Id": session_id})

    print()
    if failures:
        print(f"{len(failures)} check(s) FAILED:")
        for name in failures:
            print("  -", name)
        sys.exit(1)
    print("All document API checks passed.")


if __name__ == "__main__":
    main()