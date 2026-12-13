# HANDOFF.md: SAMJHLY

## State (2026-12-13, evening)
Backend Phases 0-5 complete. pytest -q tests: 133 passed (seen by the user after the Phase 7 edits). Frontend Phase 6 delivered.
Seen working in the user's own output: upload to Ready (28-page photosynthesis PDF, 134 chunks), 8 topics, question generation, one evaluation with quotes + pages, /api/ask with 4 coverage statuses.
NOT shown yet (unverified): Progress page, weak-topic flow, Practice, Hindi toggle, mobile layout, npm run build, question generation + evaluation quality with thinking off.
Phase 7 in progress. Nothing deployed. URL ingestion missing. Landing page English only.
Deadline: the user said hackathon time ends at 9 PM on 2026-12-13. Priority order: working demo, deployment, README. No nice-to-haves.

## Local test IDs (valid only while the local database is kept)
SESSION_ID 43b0e1ab-360b-4310-8a5c-fbd3504091c8, DOCUMENT_ID 221b8172-d7e0-471f-a524-45cfc7a97fd1 (photosynthesis, 28 pages).
Session ID in browser: F12 > Console > localStorage.getItem('samjhly_session_id').

## Environment
Windows PowerShell, D:\VAIBHAV\SAMJHLY (frontend\, backend\, docs\, .venv at root). The .env is in backend\.
Backend: cd backend; uvicorn app.main:app --reload --port 8000. Frontend: cd frontend; npm run dev (http://localhost:5173); type check: npm run build.
npm only in frontend\; uvicorn, pytest, scripts only in backend\ (python -m scripts.<name>). Run tests as: pytest -q tests (scripts\ must not contain test_*.py files).
User is a student, Claude normal chat, confused by placeholders: give one-line commands with real IDs, say which window, never two commands pasted together.
Hinglish explanations, English code, complete files with exact paths, wait for confirmation.
LESSONS: (1) a small "insert after this line" edit once broke indentation (_chat_once left the class, every chat call returned internal_error): for provider/core files give the COMPLETE file.
(2) PowerShell wraps long lines, so Select-String output cannot be used to judge indentation. (3) Do not name helper scripts test_*.py.

## AI providers
- Chat: NVIDIA via the openai SDK (services/ai/nvidia_provider.py), CHAT_PROVIDER=nvidia, NVIDIA_LLM_MODEL=nvidia/nemotron-3-ultra-550b-a55b (from the user's .env).
- THINKING: NVIDIA docs say reasoning is toggled with chat_template_kwargs enable_thinking. The hosted endpoint honours enable_thinking=False (reasoning_tokens=0, valid JSON; scripts/check_thinking.py).
  nvidia_provider.py: CHAT_THINKING_ENABLED = False, sent as extra_body on every chat call (embeddings unaffected). Effect: "How do plants use carbon dioxide?" 148s + empty reply -> 13.5s; the 22-question run has no timeouts.
  RISK: quality of question generation and evaluation with thinking off is NOT verified. Flip the constant to True to go back. NVIDIA docs also mention thinking_token_budget / reasoning_budget (not tried).
- Retry behaviour: openai APITimeoutError subclasses APIConnectionError, so timeouts are retried (client timeout 120s, up to 4 attempts, plus 3 structured attempts, plus budget doubling to 6000).
- _chat_once reads finish_reason with getattr (tests use fake responses without it). Logs: "AI chat call took Xs budget=... finish_reason=... usage=..." and in ask.py "Ask LLM result: answerable=... quotes=... top_score=..." and "Ask quote rejected: ...".
- Optional Gemini provider exists (CHAT_PROVIDER=gemini), not in use. Embeddings: always NVIDIA 1024-dim (nvidia/nemotron-3.5-embed-1b); never switch without re-embedding.
- Thresholds in use: SIMILARITY_STRONG=0.4, SIMILARITY_WEAK=0.27 (.env decides).

## Scripts (python -m scripts.<name> from backend\)
check_provider, check_chat, check_thinking (default vs thinking off), calibrate_threshold (--reuse SESSION_ID:DOCUMENT_ID), run_ask_cases SESSION_ID DOCUMENT_ID (22 questions, status labels only), probe_questions, debug_questions.

## Phase 7 results (real outputs the user showed)
- Calibration: 0 of 16 covered wrongly rejected, 0 of 19 uncovered wrongly accepted at 0.40/0.27. Near-miss similarity (0.248-0.495) overlaps covered scores, so the second LLM gate decides them.
- ask.py (read, not just assumed): similarity gate -> LLM returns answerable true/false (false = not_covered) -> quotes verified in code via grounding.find_support (named source first, then others; fuzzy sentence match; text shown is always real source text; page from the DB).
  The answer TEXT is not verified, only the quotes; covered vs partial comes from similarity only; mixed questions can get "covered".
- Fix this session: ask.py used the exact-only quote check, so "What factors affect the rate of photosynthesis?" gave insufficient_evidence although the PDF covers it. Now it uses find_support: that question is covered (page 15 citation).
  Side finding: its answer said "four main factors" while the one citation lists five (answer text not verified).
- Solar-panel decoy: covered with 3 page-9 citations (plants 3-6%, solar panels 6-20%); verified in the citation text that the PDF really says it. Not a hallucination.
- 22-question run (latest): 13 of 15 in-scope covered, 4/4 out-of-scope not_covered with the exact message, Mars and tomato not_covered. FAIL: Q11 "What are the light-dependent reactions?" ReadError (connection closed; maybe a uvicorn reload; re-test alone),
  Q14 "How did photosynthesis evolve?" not_covered (top_score 0.531; whether the PDF covers evolution is NOT verified: user must Ctrl+F "evolution"/"evolve").
- Console output showed "6â20%" (probably a PowerShell encoding artefact); check in the browser that the UI shows 6-20%.
- Earlier: mixed-answer evaluation seen once with a reused quote and a garbled equation quote.

## Things the next Claude MUST know
- API contract and rules: PROJECT_WORKBOOK.md sections 4-5. Types mirror the backend in src/types/api.ts.
- Error shape {"error": {code, message, details?}}; frontend uses getErrorMessage()/ApiError from api/client.ts.
- Documents process in the background; topics need POST /topics after ready. /api/ask has 4 statuses.
- Evaluation score can be null: show "could not be graded", never 0. Provisional progress is not "weak".
- New UI text goes into BOTH dictionaries in src/i18n/LanguageContext.tsx.
- TypeScript: erasableSyntaxOnly, verbatimModuleSyntax, noUnusedLocals; use `import type`; no enums.
- Tailwind v4 colours: bg-ivory, bg-surface, text-navy-900, bg-navy-700, text-saffron, text-saffron-dark, text-muted.
- No fake stats, no dead buttons; loading/error/empty states everywhere. Do not replace working code without a reason.
- Do not claim a test passed or a deployment worked unless the user showed it. Ask for files you do not have; never guess model ids, limits or prices.

## Known issues
- Q11 ReadError (re-test) and Q14 evolution (PDF check) open.
- Question generation + evaluation quality with thinking off untested.
- Answer text can contain claims not backed by the citations (only quotes are verified); mixed questions can leak outside knowledge into the answer text.
- Evaluation can reuse one quote for two points; equation quotes look garbled; citation page numbers not yet compared with the PDF viewer.
- JSON retries in question generation; URL ingestion missing; score_history order assumed; nothing deployed.
- docs/EVALUATION.md template given earlier; unknown whether the user saved it.

## Pending (in order)
1. Q11 re-test and PDF Ctrl+F "evolution".
2. Browser quality check (thinking off): generate 3 questions, evaluate one wrong and one correct own-words answer, send results.
3. Verify citations against the real PDF; five mixed answers; unseen 10-20 page PDF; repeated weak topic; deletion. Record real results in docs/EVALUATION.md.
4. Batch 6D checks (Progress, Practice, Hindi toggle, mobile 375px, npm run build).
5. Deploy (Render backend, Vercel frontend, Supabase), then README with only verified claims. If time is short, deploy before the remaining tests.

## Continuation prompt (paste into a new chat with the master prompt, PROJECT_WORKBOOK.md and HANDOFF.md)
Continue SAMJHLY from HANDOFF.md, Phase 7. Read "State", "Phase 7 results", "Known issues", "Pending". Do not change working code, embeddings or thresholds without data.
Normal Claude chat, Windows PowerShell, Hinglish explanations, complete files with exact paths, one-line commands with my real IDs from HANDOFF.md, never two commands together, one batch at a time.
For provider/core files give the whole file. Believe only outputs I paste. Start with pending item 1.