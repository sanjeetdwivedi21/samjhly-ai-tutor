# HANDOFF.md: SAMJHLY

## State (2026-12-13, evening)
Backend Phases 0-5 complete. `pytest -q tests`: 133 passed (seen by the user after the Phase 7 edits). Frontend Phase 6 delivered.
Code is pushed to GitHub (https://github.com/sanjeetdwivedi21/samjhly-ai-tutor, branch main, last push 72bdac9..3a954e4). `.env` is NOT tracked (git ls-files shows only the two .env.example files).
Seen working in the user's own output: upload to Ready (28-page photosynthesis PDF, 134 chunks), 8 topics, question generation, evaluation with quotes + pages, /api/ask with 4 coverage statuses.
The user reported in chat (no screenshot seen) that in the browser a correct answer gets a score and a wrong answer gets "irrelevant". A wrong answer on the right topic ("Plants absorb oxygen to make food") should ideally be "incorrect" with a misconception, not "irrelevant": exact verdict not verified.
NOT shown yet (unverified): Progress page flow (Too early to tell, then Needs practice), Practice before/after, Hindi toggle, mobile layout, npm run build, anything on a deployed URL.
NOTHING IS DEPLOYED. URL ingestion missing. Landing page English only.
Deadline: the user said hackathon time ends at 9 PM on 2026-12-13. Priority: deploy, production test, README. No nice-to-haves.

## Local test IDs (valid only while the local browser/database session is kept)
SESSION_ID 43b0e1ab-360b-4310-8a5c-fbd3504091c8, DOCUMENT_ID 221b8172-d7e0-471f-a524-45cfc7a97fd1 (photosynthesis, 28 pages).
Session ID in browser: F12 > Console > localStorage.getItem('samjhly_session_id'). A deployed frontend has its own origin and therefore a NEW session: the PDF must be uploaded again there.

## Environment (local)
Windows PowerShell, D:\VAIBHAV\SAMJHLY (frontend\, backend\, docs\, .venv at root). Python 3.14.6. The .env is in backend\.
Backend: cd backend; uvicorn app.main:app --reload --port 8000. Frontend: cd frontend; npm run dev (http://localhost:5173); type check/build: npm run build.
npm only in frontend\; uvicorn, pytest, scripts only in backend\ (python -m scripts.<name>). Run tests as: pytest -q tests (scripts\ must not contain test_*.py files).
User is a student, Claude normal chat, confused by placeholders: give one-line commands with real values, say which window, never two commands pasted together. Never ask the user to paste API keys or database passwords.
Hinglish explanations, English code, complete files with exact paths, wait for confirmation.
LESSONS: (1) a small "insert after this line" edit once broke indentation (_chat_once left the class, every chat call returned internal_error): for provider/core files give the COMPLETE file.
(2) PowerShell wraps long lines, so Select-String output cannot be used to judge indentation. (3) Do not name helper scripts test_*.py.

## AI providers
- Chat: NVIDIA via the openai SDK (services/ai/nvidia_provider.py), CHAT_PROVIDER=nvidia, NVIDIA_LLM_MODEL=nvidia/nemotron-3-ultra-550b-a55b (user's real .env).
- THINKING: NVIDIA docs say reasoning is toggled with chat_template_kwargs enable_thinking. The hosted endpoint honours enable_thinking=False (reasoning_tokens=0; scripts/check_thinking.py).
  nvidia_provider.py: CHAT_THINKING_ENABLED = False, sent as extra_body on every chat call (embeddings unaffected). Effect: "How do plants use carbon dioxide?" 148s + empty reply -> 13.5s; the 22-question run had no timeouts.
  RISK: quality of question generation and evaluation with thinking off is only lightly checked (user said correct answers score well). Flip the constant to True to go back (timeouts may return). NVIDIA docs also mention thinking_token_budget / reasoning_budget (not tried).
- Retry behaviour: openai APITimeoutError subclasses APIConnectionError, so timeouts are retried (client timeout 120s, up to 4 attempts, plus 3 structured attempts, plus budget doubling to 6000). REASONING_HEADROOM_TOKENS=2000 is added to every chat max_tokens (the test asserts 50 + 2000).
- _chat_once reads finish_reason with getattr. Logs: "AI chat call took Xs budget=... finish_reason=... usage=...", in ask.py "Ask LLM result: answerable=... quotes=... top_score=..." and "Ask quote rejected: ...".
- Optional Gemini provider exists (CHAT_PROVIDER=gemini), not in use. Embeddings: always NVIDIA 1024-dim, model nvidia/nemotron-3.5-embed-1b (real .env). NEVER use the model named in backend/.env.example (nvidia/llama-3.2-nv-embedqa-1b-v2); never switch without re-embedding everything.
- Thresholds: the real .env has NO SIMILARITY_* lines, so the config.py defaults apply: SIMILARITY_STRONG=0.40, SIMILARITY_WEAK=0.27. (.env.example says WEAK=0.25: out of date, fix it.) Setting nothing on Render gives the same values.

## Scripts (python -m scripts.<name> from backend\)
check_provider, check_chat, check_thinking (default vs thinking off), calibrate_threshold (--reuse SESSION_ID:DOCUMENT_ID), run_ask_cases SESSION_ID DOCUMENT_ID (22 questions, status labels only), probe_questions, run_scope_cases, debug_questions.

## Phase 7 results (real outputs the user showed)
- Calibration: 0 of 16 covered wrongly rejected, 0 of 19 uncovered wrongly accepted at 0.40/0.27. Near-miss similarity (0.248-0.495) overlaps covered scores, so the second LLM gate decides them.
- ask.py: similarity gate -> LLM returns answerable true/false (false = not_covered) -> quotes verified in code via grounding.find_support (named source first, then others; fuzzy sentence match; the text shown is always real source text; page numbers from the DB).
  The answer TEXT is not verified, only the quotes; covered vs partial comes from similarity only; mixed questions can get "covered".
- Fix this session: ask.py used an exact-only quote check, so "What factors affect the rate of photosynthesis?" gave insufficient_evidence although the PDF covers it. Now find_support is used: that question is covered (page 15). Its answer said "four main factors" while its one citation lists five, and the evolution answer said "oxygen catastrophe", which is not in its three quotes (answer text not verified; whether the PDF contains that phrase was not checked).
- Solar-panel decoy: covered with 3 page-9 citations (plants 3-6%, solar panels 6-20%); the citation text shows the PDF really says it. Not a hallucination.
- 22-question run (latest): 13 of 15 in-scope covered, 4/4 out-of-scope not_covered with the exact message, Mars and tomato not_covered.
  Q11 ReadError in that run, but alone it was covered (3 citations, pages 3, 4, 5): one-off, cause unknown. Q14 "How did photosynthesis evolve?" gave not_covered once and covered (3 citations, page 10) on a re-run, so the LLM answerable decision is not fully repeatable at temperature 0 (cause unknown). PDF Ctrl+F: "evolution" 16 matches, "evolve" 9.
- Console output showed "6â20%": probably a PowerShell encoding artefact (run_ask_cases printed it correctly); confirm in the browser UI.
- Earlier: one mixed-answer evaluation had a reused quote and a garbled equation quote.

## Deployment findings (docs checked this session; nothing deployed yet)
- Backend: Render web service, Root Directory backend, Build `pip install -r requirements.txt`, Start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, Health Check Path /health. There is no render.yaml in the repo. requirements.txt has no pinned versions (risk: newer versions than local).
- Render docs: PYTHON_VERSION env var takes a fully qualified version; set 3.14.6 (local). Render's default version depends on service creation date; do not rely on it.
- Database: the user's local DATABASE_URL is the Supabase DIRECT host (db.htcbkgevarlftaoacgdx.supabase.co:5432). Supabase docs: direct = IPv6 unless the paid IPv4 add-on; Render's article says Render has no outbound IPv6, so the direct string fails from Render. Use the Supabase SESSION POOLER string (host aws-...pooler.supabase.com, port 5432, user postgres.<project-ref>) as DATABASE_URL on Render.
- Storage: PDFs go to Supabase Storage (services/storage.py), bucket "documents". Render needs SUPABASE_URL, SUPABASE_SERVICE_KEY, SUPABASE_BUCKET.
- Render environment variables: PYTHON_VERSION=3.14.6, ENVIRONMENT=production (effect on main.py not checked), ALLOWED_ORIGINS (localhost first, then add the exact Vercel URL, no trailing slash), MAX_UPLOAD_MB=20, CHAT_PROVIDER=nvidia, NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1, NVIDIA_LLM_MODEL=nvidia/nemotron-3-ultra-550b-a55b, NVIDIA_EMBED_MODEL=nvidia/nemotron-3.5-embed-1b, EMBED_DIM=1024, NVIDIA_API_KEY, DATABASE_URL (session pooler), SUPABASE_URL, SUPABASE_SERVICE_KEY, SUPABASE_BUCKET=documents. The user copies secret values from backend\.env themselves.
- Frontend: Vercel, Root Directory frontend, Build npm run build, Output dist, env VITE_API_BASE_URL = the Render URL without a trailing slash (baked in at build time: redeploy after changing it). Check frontend\vercel.json has the SPA rewrite (not checked yet).
- Account status told by the user: Supabase project exists and is in use, Vercel account exists, GitHub repo exists and is pushed. Render account was NOT created yet. The Render plan screen (limits, sleeping) was not seen: do not assume anything about the free plan.

## Things the next Claude MUST know
- API contract and rules: PROJECT_WORKBOOK.md sections 4-5. Types mirror the backend in src/types/api.ts.
- Error shape {"error": {code, message, details?}}; frontend uses getErrorMessage()/ApiError from api/client.ts.
- Documents process in the background; topics need POST /topics after ready. /api/ask has 4 statuses. Anonymous session via the X-Session-Id header (not user login).
- Evaluation score can be null: show "could not be graded", never 0. Provisional progress is not "weak".
- New UI text goes into BOTH dictionaries in src/i18n/LanguageContext.tsx.
- TypeScript: erasableSyntaxOnly, verbatimModuleSyntax, noUnusedLocals; use `import type`; no enums.
- Tailwind v4 colours: bg-ivory, bg-surface, text-navy-900, bg-navy-700, text-saffron, text-saffron-dark, text-muted.
- No fake stats, no dead buttons; loading/error/empty states everywhere. Do not replace working code without a reason.
- Do not claim a test passed or a deployment worked unless the user showed it. Ask for files you do not have; never guess model ids, limits or prices.

## Known issues
- Nothing deployed; Render and Vercel steps unverified.
- Covered questions can occasionally come back not_covered (seen once, Q14); cause unknown.
- Answer text can contain claims not backed by the citations (only quotes are verified); mixed questions can leak outside knowledge into the answer text.
- A wrong-but-on-topic answer may be labelled "irrelevant" instead of "incorrect" (reported by the user, not verified).
- Evaluation can reuse one quote for two points; equation quotes look garbled; citation page numbers not yet compared with the PDF viewer.
- JSON retries in question generation; URL ingestion missing (UI tab says "Coming soon"); score_history order assumed; requirements.txt unpinned; .env.example out of date (embed model, WEAK threshold).
- docs/EVALUATION.md was modified locally and pushed; its contents were not seen by Claude.

## Pending (in order)
1. cd frontend; npm run build must pass; check frontend\vercel.json for the SPA rewrite.
2. Create the Render web service (settings above), then GET https://<render-url>/health. If the build or start fails, read the log tail the user sends.
3. Deploy the frontend on Vercel with VITE_API_BASE_URL, then set ALLOWED_ORIGINS on Render to include the exact Vercel URL (Render redeploys).
4. Production test on the Vercel URL: upload PDF to Ready, topics, 3 questions, one wrong and one correct answer with citations, an out-of-scope AskBox question, two weak answers then Progress and Practice, Hindi toggle, delete the document. Record only what the user shows in docs/EVALUATION.md.
5. README with verified claims only, screenshots, final git add/commit/push. Nice-to-have only if time remains: Hindi checks, mobile 375px, unseen 10-20 page PDF.

## Continuation prompt (paste into a new chat together with the master prompt, PROJECT_WORKBOOK.md and HANDOFF.md)
See the separate continuation prompt block below this file in the previous chat, or use: "Continue SAMJHLY from HANDOFF.md, Phase 9 deployment, starting at Pending item 1."