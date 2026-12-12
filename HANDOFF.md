## State
3A (NVIDIA embedding provider), 3B (background embedding, processing/failed/reprocess, stale handling), 3C (retrieval, coverage,
calibration) delivered; user will verify them together. New in 3C: app/services/retrieval.py, tests/test_retrieval.py (7 tests),
scripts/check_retrieval.py (fake vectors, free), scripts/calibrate_threshold.py (real NVIDIA, --keep / --reuse SESSION:DOC),
config.py (+similarity_strong 0.40, similarity_weak 0.25, provisional), .env.example (+SIMILARITY_STRONG/WEAK).
Expected: pytest 38 passed.
## Next step
Read the calibration output (per-question scores, summary, false rejects/accepts, suggestion). Decide thresholds (maybe separate
Hindi handling or an LLM relevance gate), set them in config defaults and backend/.env. Then 3D: services/ai chat completion
(JSON mode, retries, Pydantic validation), topic extraction from chunks with source_chunk_ids stored in topics table,
GET /api/documents/{id}/topics, POST /api/ask returning coverage + evidence chunks. Chat model: nvidia/nemotron-3.5-bolt-e4b.