## AI provider module (ADD)
app/services/ai/base.py: AIProviderError(code, message), EmbeddingProvider (embed_passages, embed_query, dimension).
app/services/ai/nvidia_provider.py: NvidiaProvider via OpenAI SDK, get_ai_provider() cached.
- Embeddings: batches of 16, extra_body input_type=passage|query, truncate=END, dimensions=EMBED_DIM.
- Retry (own logic, SDK max_retries=0): 408/409/429/5xx and connection errors, 4 attempts, delays 2/4/8s (honors Retry-After, max 30s).
  401/403, 404/410 fail immediately. Errors without status code that are not connection errors are re-raised (bugs are not hidden).
- Error codes: ai_not_configured, ai_auth_error, ai_model_unavailable, ai_rate_limited, ai_unavailable, ai_bad_response.
- Response vectors are validated for count and dimension.

## Status
Phase 3 Batch 3A delivered, awaiting pytest (31 expected) and scripts.check_provider results.
Next: 3B (embed chunks after upload: status processing -> ready/failed, background processing, reprocess endpoint, retrieval + threshold calibration).

## Retrieval and coverage (ADD)
app/services/retrieval.py: retrieve(db, session_id, document_id, query, top_k=5, provider=None) -> list[RetrievedChunk(chunk_id,
chunk_index, page_number, text, score)]. Score = 1 - cosine_distance (pgvector). Only embedded chunks of a READY document owned by
the session (404 otherwise, 409 document_not_ready, 422 empty_query). Query capped at 2000 chars.
assess_coverage(hits, strong, weak) -> covered (top>=strong) | partial (weak<=top<strong) | not_covered (top<weak) |
insufficient_evidence (no hits). get_thresholds() reads SIMILARITY_STRONG / SIMILARITY_WEAK (validated 0<weak<strong<=1).
PROVISIONAL defaults: strong 0.40, weak 0.25 until scripts/calibrate_threshold.py has been run on a real PDF.
The similarity gate is only the first stage; Phase 4 adds an LLM relevance/answerability check on the retrieved evidence.
Calibration set: 10 English + 6 Hindi covered questions; 10 unrelated, 5 adjacent, 4 Hindi uncovered questions (Photosynthesis PDF).

## Status
Phase 3 Batches 3A, 3B, 3C delivered, awaiting verification (38 tests expected) and calibration output.
Out-of-scope detection is NOT considered done until thresholds are calibrated from real scores.
Next: 3D coverage-aware topic extraction (LLM, JSON, Pydantic, grounded in chunks) and /api/ask + topics endpoints.

## 7. Frontend structure (current)
src/api/client.ts, src/types/api.ts, src/i18n/LanguageContext.tsx (EN/HI; add keys to BOTH en and hi),
src/components/{ui,DocumentCard,EvaluationResult(+CitationBlock),QuestionSession,AskBox}.tsx, src/hooks/useDocuments.ts,
src/layouts/AppLayout.tsx, src/pages/{LandingPage,DashboardPage,UploadPage,DocumentPage,DevCheck(TEMPORARY)}.tsx, src/App.tsx.
Routes: / ; inside AppLayout: /dashboard, /upload, /documents/:documentId, /dev-check.
DocumentPage (ready docs): POST /topics (generateTopics, idempotent) -> topic cards; controls topic/difficulty/count/language -> generateQuestions ->
QuestionSession (one question at a time, evaluateAnswer, EvaluationResult with citations, summary with real average, null score = not graded).
AskBox: /api/ask with 4 coverage states; not_covered shows only the fixed "not covered" sentence, never an answer.
Content language = global UI language (setLang from the study page).

## 8. Phase status
- Phase 0-5 DONE (133 backend tests). 6A verified. 6B delivered (verification pending). 6C delivered (verification pending).
- 6D: weak topics page, practice workspace, progress on dashboard (GET progress per document), landing CTA to /dashboard, responsive check, remove DevCheck.
- Phases 7-10 pending.