"""Verify database, pgvector, tables, storage bucket and a test row.

Run from the backend folder:
    python -m scripts.check_db
"""
import sys

from sqlalchemy import text
from supabase import create_client

from app.core.config import get_settings
from app.db.session import get_engine, get_session_factory
from app.models.tables import Document

EXPECTED_TABLES = {
    "documents",
    "document_chunks",
    "topics",
    "questions",
    "attempts",
    "topic_progress",
}


def fail(message: str) -> None:
    print("   FAILED:", message)
    sys.exit(1)


def bucket_name(bucket) -> str | None:
    if isinstance(bucket, dict):
        return bucket.get("name")
    return getattr(bucket, "name", None)


def bucket_is_public(bucket) -> bool | None:
    if isinstance(bucket, dict):
        return bucket.get("public")
    return getattr(bucket, "public", None)


def main() -> None:
    settings = get_settings()

    print("1) Database connection")
    try:
        with get_engine().connect() as connection:
            version = connection.execute(text("select version()")).scalar() or ""
            vector_count = connection.execute(
                text("select count(*) from pg_extension where extname = 'vector'")
            ).scalar()
            tables = set(
                connection.execute(
                    text("select table_name from information_schema.tables where table_schema = 'public'")
                ).scalars()
            )
    except Exception as error:  # noqa: BLE001 - diagnostic script
        fail(f"{type(error).__name__}: {error}")
    print("   OK:", version[:45])

    print("2) pgvector extension")
    if not vector_count:
        fail("vector extension missing. Run backend/sql/001_schema.sql in the Supabase SQL Editor.")
    print("   OK")

    print("3) Tables")
    missing = EXPECTED_TABLES - tables
    if missing:
        fail(f"missing tables: {sorted(missing)}. Run backend/sql/001_schema.sql in the Supabase SQL Editor.")
    print(f"   OK ({len(EXPECTED_TABLES)} tables found)")

    print(f"4) Storage bucket '{settings.supabase_bucket}'")
    if not settings.supabase_url or not settings.supabase_service_key:
        fail("SUPABASE_URL or SUPABASE_SERVICE_KEY is empty in backend/.env")
    try:
        client = create_client(settings.supabase_url, settings.supabase_service_key)
        buckets = client.storage.list_buckets()
    except Exception as error:  # noqa: BLE001
        fail(f"{type(error).__name__}: {error}")
    match = [b for b in buckets if bucket_name(b) == settings.supabase_bucket]
    if not match:
        fail(f"bucket not found. Existing buckets: {[bucket_name(b) for b in buckets]}")
    if bucket_is_public(match[0]):
        print("   WARNING: bucket is PUBLIC. Make it private in Supabase Storage.")
    else:
        print("   OK (private)")

    print("5) Insert and delete a test row")
    session = get_session_factory()()
    try:
        document = Document(owner_session_id="check-script", title="check", file_type="text")
        session.add(document)
        session.commit()
        session.delete(document)
        session.commit()
    except Exception as error:  # noqa: BLE001
        session.rollback()
        fail(f"{type(error).__name__}: {error}")
    finally:
        session.close()
    print("   OK")

    print()
    print("All checks passed. Ready for Batch 2B.")


if __name__ == "__main__":
    main()