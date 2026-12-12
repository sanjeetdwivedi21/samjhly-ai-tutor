## State
Phase 2 code complete: services/documents.py, api/routes/documents.py, main.py (error handlers + routers),
scripts/smoke_documents.py. Earlier batches: DB schema (001_schema.sql), ORM models, storage service, errors.py, deps.py,
ingestion logic (20 unit tests pass). Bucket "documents": private, application/pdf only, 20 MB.
Run API: cd backend; uvicorn app.main:app --reload --port 8000 ; Swagger at /docs (needs X-Session-Id UUID header).
Verification: smoke_documents result PENDING.
## Next step
Phase 3: services/ai/{base,nvidia_provider}.py (OpenAI SDK; embeddings need input_type passage/query for nemotron-3.5-embed-1b,
dimensions=1024), batch embedding of chunks during upload (status processing -> ready/failed), retrieval service (pgvector
cosine), threshold calibration (smoke test: English 0.56, Hindi 0.427, unrelated 0.03), topic extraction, coverage states
(covered/partial/not_covered/insufficient_evidence), /api/ask. Mind NVIDIA free tier ~40 RPM: batch inputs, add retry/backoff.