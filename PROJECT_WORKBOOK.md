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