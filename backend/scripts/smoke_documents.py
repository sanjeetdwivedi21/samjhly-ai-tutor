"""End-to-end check of the document API (runs the app in-process, uses the real database and storage).

Run from the backend folder:
    python -m scripts.smoke_documents
    python -m scripts.smoke_documents "D:\\path\\to\\your.pdf"
"""
import sys
import uuid
from pathlib import Path

import pymupdf
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db.session import get_session_factory
from app.main import app
from app.services import storage

failures: list[str] = []
created: list[tuple[str, str]] = []  # (session_id, document_id) for cleanup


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


def count_chunks(document_id: str) -> int:
    with get_session_factory()() as session:
        return session.execute(
            text("select count(*) from document_chunks where document_id = :id"), {"id": document_id}
        ).scalar() or 0


def count_documents(document_id: str) -> int:
    with get_session_factory()() as session:
        return session.execute(
            text("select count(*) from documents where id = :id"), {"id": document_id}
        ).scalar() or 0


def main() -> None:
    pdf_bytes = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else make_pdf()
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

            print("2) Upload a PDF")
            response = client.post(
                "/api/documents/upload",
                headers=headers_a,
                files={"file": ("my notes.pdf", pdf_bytes, "application/pdf")},
            )
            check("upload -> 201", response.status_code == 201, response.text[:200])
            pdf_doc = response.json() if response.status_code == 201 else {}
            if pdf_doc:
                created.append((session_a, pdf_doc["id"]))
            check("status is ready", pdf_doc.get("status") == "ready")
            check("has page_count and chunk_count", bool(pdf_doc.get("page_count")) and pdf_doc.get("chunk_count", 0) > 0)
            check("title comes from file name", pdf_doc.get("title") == "my notes")
            check("private fields are hidden", "storage_path" not in pdf_doc and "owner_session_id" not in pdf_doc)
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
            response = client.post(
                "/api/documents/text",
                headers=headers_a,
                json={"title": "Cell notes", "text": "The cell membrane controls what enters and leaves the cell. " * 6},
            )
            check("text document -> 201", response.status_code == 201, response.text[:200])
            text_doc = response.json() if response.status_code == 201 else {}
            if text_doc:
                created.append((session_a, text_doc["id"]))
            check("text document has type text and no page_count", text_doc.get("file_type") == "text" and text_doc.get("page_count") is None)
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

            print("6) Data really exists")
            if pdf_doc:
                path = storage.build_storage_path(session_a, uuid.UUID(pdf_doc["id"]))
                check("file is in storage", storage.file_exists(path))
                check("chunks are in the database", count_chunks(pdf_doc["id"]) == pdf_doc["chunk_count"])

            print("7) Deletion removes everything")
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
    print("All document API checks passed. Phase 2 is working end to end.")


if __name__ == "__main__":
    main()