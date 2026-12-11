## AI provider decision (UPDATED)
Provider: NVIDIA API (build.nvidia.com), OpenAI-compatible endpoint, used via the `openai` SDK.
LLM: NVIDIA_LLM_MODEL (default meta/llama-3.3-70b-instruct, availability to be verified by user).
Embeddings: nvidia/llama-3.2-nv-embedqa-1b-v2, input_type passage (indexing) / query (search), EMBED_DIM=1024 (verify in Phase 3).
Free tier notes: ~40 RPM and ~1000 starting credits (forum-reported, unofficial); credits exhausted -> auth error.
Gemini is NOT used.

## Env variable names (UPDATED)
Backend: ENVIRONMENT, ALLOWED_ORIGINS, MAX_UPLOAD_MB, NVIDIA_API_KEY, NVIDIA_BASE_URL, NVIDIA_LLM_MODEL,
NVIDIA_EMBED_MODEL, EMBED_DIM, DATABASE_URL, SUPABASE_URL, SUPABASE_SERVICE_KEY, SUPABASE_BUCKET
Frontend: VITE_API_BASE_URL

## Status
Current phase: 1 (Batch A backend skeleton written, awaiting user verification)
Next action: Phase 1 Batch B (NVIDIA smoke test script + frontend Vite setup + landing skeleton)