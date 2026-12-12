## State
Phase 2 complete and verified. Phase 3 Batch 3A delivered: app/services/ai/{__init__,base,nvidia_provider}.py,
tests/test_nvidia_provider.py (11 tests, offline fake client), scripts/check_provider.py (real API, ~25 embeddings).
Results of pytest and check_provider: PENDING.
## Next step
Batch 3B plan: documents are created with status "processing" and a FastAPI BackgroundTask embeds chunks
(services/embedding.py, own DB session, only chunks with embedding NULL so it is resumable), then sets ready/failed
with a safe error_message. POST /api/documents/{id}/reprocess for failed docs. Stale "processing" (>10 min) is shown as failed.
smoke_documents.py must patch embedding.get_ai_provider with a fake provider (no credits) and poll until ready.
Quiet the httpx INFO logs in main.py. Then retrieval (pgvector cosine) and threshold calibration on the real PDF.