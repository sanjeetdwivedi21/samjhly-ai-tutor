# PROJECT_WORKBOOK.md: SAMJHLY

Last updated: end of Phase 6 (frontend complete; Batch 6D delivered, verification pending).

## 1. Overview
SAMJHLY - AI-Powered Learning & Understanding Platform. Tagline: "Don't just read. Understand."
Hackathon problem: "Turn any study material into a tutor that checks real understanding."
A student uploads a PDF or pastes notes; SAMJHLY finds topics, asks understanding-based questions, grades free-text answers against the
material with real quotes + page numbers, tracks weak topics, and refuses to answer what the material does not cover.
Dev environment: Claude normal chat (NOT Claude Code), Windows PowerShell, project at D:\VAIBHAV\SAMJHLY (frontend\, backend\, .venv at root).
Name rule: only "SAMJHLY" (never GroundNote / PARAKH).

## 2. Stack
- Frontend: React 19, Vite 8, TypeScript (~7.0), Tailwind CSS v4 (@tailwindcss/vite, theme tokens in src/index.css), react-router-dom 7, lucide-react, axios.
  Deploy target: Vercel (root: frontend, build: npm run build, output: dist, env: VITE_API_BASE_URL).
  tsconfig has erasableSyntaxOnly + verbatimModuleSyntax + noUnusedLocals: no enums, no constructor parameter properties, use `import type`.
- Backend: Python 3.14, FastAPI (v0.6.0), Pydantic, SQLAlchemy, PyMuPDF, pytest. Deploy target: Render (root: backend).
- DB: PostgreSQL + pgvector (Supabase planned); SQL migrations in backend/sql/ (001..004; 004 = progress).
- AI: NVIDIA provider through the OpenAI SDK (services/ai/nvidia_provider.py), interface in services/ai/base.py.
- Auth: none. Anonymous session: frontend sends X-Session-Id (UUID) header; backend scopes every document to it. NOT user login.

## 3. Backend structure
app/main.py, app/api/deps.py (get_session_id), app/api/routes/{health,documents,topics,ask,learning,progress}.py, app/core/{config,errors}.py,
app/db/session.py, app/models/tables.py, app/schemas/{documents,study,learning,progress}.py,
app/services/{documents,embedding,retrieval,topics,ask,questions,evaluation,progress,practice}.py, app/services/ai/{base,nvidia_provider}.py,
scripts/ (calibrate_threshold.py, check_provider, debug_questions.py, smoke_progress.py), tests/ (133 tests pass).
CORS: headers Content-Type + X-Session-Id; methods GET, POST, DELETE, OPTIONS. Run from backend\: uvicorn app.main:app --reload --port 8000.

## 4. API (session header required except /health)
- GET /health
- POST /api/documents/upload (multipart "file", PDF only, 201) | POST /api/documents/text {title,text} (201)
- GET /api/documents | GET /api/documents/{id} | POST /api/documents/{id}/reprocess (202) | DELETE /api/documents/{id} (204)
- GET /api/documents/{id}/topics (saved only) | POST /api/documents/{id}/topics (generate/return saved; document must be READY)
- POST /api/ask {document_id, question, language} -> status covered|partial|not_covered|insufficient_evidence, answer, citations[], message
- POST /api/questions/generate {document_id, topic_id?, difficulty, count 1-5, language} -> {questions[]}
- POST /api/answers/evaluate {question_id, answer, language} -> verdict, score (null = not gradable), points with citations, confidence
- GET /api/documents/{id}/progress | GET /api/documents/{id}/weak-topics | POST /api/practice/weak-topic {document_id, topic_id, count, difficulty?, language}
- NOT IMPLEMENTED: POST /api/documents/url (URL ingestion). UI keeps the "Web page" tab disabled with "Coming soon".
- Error format: {"error": {"code", "message", "details"?}}. 400 missing_session/invalid_session, 404 not_found, 409 document_not_ready,
  413 file_too_large, 415 unsupported_file_type, 422 validation_error, 429 ai_rate_limited, 503 ai_* config errors, 500 internal_error.
- Documents are processed in the background: processing -> ready/failed (frontend polls).

## 5. Key backend rules
- Retrieval score = 1 - cosine distance; coverage = covered / partial / not_covered / insufficient_evidence via SIMILARITY_STRONG / SIMILARITY_WEAK
  (defaults 0.40 / 0.25 were PROVISIONAL; it is NOT confirmed that scripts/calibrate_threshold.py was run on a real PDF).
- Evaluation: score may be null (insufficient evidence); the UI never shows it as 0.
- Progress: scored attempts only; weighted mean (older attempt x0.7); 1 scored attempt = provisional (never weak); <50 weak; <75 developing; else strong.
- Practice: difficulty from weighted score (<35 easy, <70 medium, else hard); focus = top 3 gaps; repeated questions dropped.

## 6. Env variable names
Backend: ENVIRONMENT, APP_NAME, MAX_UPLOAD_MB, EMBED_DIM, SIMILARITY_STRONG, SIMILARITY_WEAK, allowed origins, database URL, NVIDIA API key
(exact names in backend/.env.example). Frontend: VITE_API_BASE_URL (frontend/.env.example, default http://localhost:8000).

## 7. Frontend structure (current)
src/api/client.ts (axios instance, X-Session-Id from localStorage, ApiError, all endpoint functions), src/types/api.ts (mirror of backend schemas),
src/i18n/LanguageContext.tsx (EN/HI dictionary; add every new key to BOTH `en` and `hi`; hi is typed Record<TranslationKey,string>),
src/components/{ui,DocumentCard,EvaluationResult(+CitationBlock),QuestionSession,AskBox,ProgressBits}.tsx,
src/hooks/useDocuments.ts (useDocuments with 3s polling while processing, usePolledDocument, isInProgress),
src/layouts/AppLayout.tsx (navbar + EN/हिं toggle), src/pages/{LandingPage,DashboardPage,UploadPage,DocumentPage,ProgressPage,PracticePage}.tsx, src/App.tsx.
Routes: / (landing, own header, English only) ; inside AppLayout: /dashboard, /upload, /documents/:id, /documents/:id/progress, /documents/:id/practice/:topicId.
localStorage keys: samjhly_session_id, samjhly_language. UI language = content language (one setting).
Behaviour: Upload (PDF drag-drop + progress, pasted notes) -> polling to Ready -> Study page (POST /topics, topic/difficulty/count/language, generate questions)
-> QuestionSession (evaluate, citations with quote + page, null score = "could not be graded") -> Progress page (weak / "Too early to tell" provisional /
developing / strong, gaps, practice button) -> Practice page (before/after). AskBox shows 4 coverage states; not_covered shows only
"This topic is not covered in your uploaded material.". Dashboard aggregates progress of all READY documents. DevCheck page was removed.
Design tokens: ivory, surface, navy-900/700, saffron, saffron-dark, muted.

## 8. Phase status
- Phase 0-5 DONE (133 backend tests passed when last run). Phase 6 frontend delivered; Progress/Practice/Hindi/mobile/npm run build still unverified.
- Phase 7 IN PROGRESS: threshold calibration run (thresholds kept 0.40/0.27), out-of-scope run 17 of 19 status checks matched (2 timeouts), near-miss probe done.
  Open: ask.py review, latency/timeouts, citation check against PDF, mixed answers, unseen PDF, weak topic, deletion, docs/EVALUATION.md.
- Phase 8 (Hindi + judge tests), 9 (deploy), 10 (README, docs, demo): pending.

## 9. Known issues / risks
- Question generation sometimes needs JSON retries (cause unknown; scripts/debug_questions.py).
- URL ingestion missing in the backend (optional feature).
- Similarity threshold calibration unconfirmed; out-of-scope detection is not considered done until verified with real scores.
- score_history order is assumed oldest to newest.
- Landing page is English only. Nothing deployed yet. Hindi quality and judge tests not run yet.
- Chat model is a reasoning model (thinking counts against max_tokens); provider adds 2000 tokens headroom and doubles up to 6000 on empty replies; answers can be slow (timeouts seen).
- Similarity scores of near-miss questions (0.25-0.50) overlap covered scores (0.38-0.63); out-of-scope correctness for near-miss depends on ask.py (unreviewed).
- Solar-panel decoy answered "covered": verify against the PDF.

## 10. Decisions
- One axios instance; every error is normalized to ApiError. UI language and content language share one setting.
- No fake stats anywhere; every screen reads real API data; provisional topics are labelled, never called weak.
- Do not rewrite working files; deliver 3-5 related files per batch; wait for confirmation.

## 11. Next actions
1. User verifies Batch 6D. 2. Phase 7 integration testing (judge scenarios, unseen PDF). 3. Check threshold calibration. 4. Phase 8, 9, 10.
Update this file after every phase.