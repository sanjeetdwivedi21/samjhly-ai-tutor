## Status
Stage 2 (3D/3E): smoke_ask all checks OK (7 topics without the caption topic, covered answers with verified quotes, 3 out-of-scope
refusals, injection ignored). pytest 63 passed + 1 failed (clean_answer left "light.," for "S1, S2"); check_chat failed once with
ai_bad_output (model flakiness: same prompt worked in smoke_ask).
Fix: ai/structured.py (3 attempts, strict=False JSON, trailing-comma fallback, safe warning log with error kind and position, repair
message tells the model how to fix it), ask.py (id groups like "S1, S2" removed together, answer always ends with sentence punctuation,
prompt: single quotes inside the answer), tests (+4; expect 68).
Answer quality notes: English answer quotes are real but can support only part of the answer; Hindi answers can lack punctuation
(model limit). Compare a larger chat model in Phase 8 via debug_chat/check_chat --model.
Next: commit, then Stage 3 (Phase 4).