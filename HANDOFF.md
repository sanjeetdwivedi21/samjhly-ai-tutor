## Phase 5 (IMPLEMENTED, awaiting verification)
GET /api/documents/{id}/progress -> {overall, topics[], recent_attempts[]}; GET /api/documents/{id}/weak-topics -> {weak_topics[],
provisional_topics[]}; POST /api/practice/weak-topic {document_id, topic_id, count 1-5, difficulty?, language} -> {topic, difficulty, focus[],
questions[]}. All 404 for another session; errors use the common format.
Rules (services/progress.py): progress is computed from attempts (scored only; score null = insufficient evidence is ignored).
Weighted score = recency weighted mean (each older attempt x0.7). Status: 0 scored attempts not_started; 1 provisional (never weak);
weighted < 50 weak; < 75 developing; else strong. Trend from last score vs mean of earlier ones (+/-10). Gaps (max 5) = misconceptions and
missing points of the last 3 attempts, deduplicated, with pages. topic_progress is a snapshot upserted on each progress call
(sql/004 adds weighted_score, trend and allows 'developing'); a snapshot failure only logs a warning.
Practice: difficulty default from weighted score (<35 easy, <70 medium, else hard); focus ideas = top 3 gaps; questions.generate_questions
got a focus parameter (focus chunks are retrieved and put first among the 5 sources; focus ideas are listed in the prompt); repeats are dropped.
Files: sql/004_progress.sql, schemas/progress.py, services/{progress,practice}.py, services/questions.py, routes/progress.py, main.py (0.6.0),
tests/test_progress.py (29 tests; expect 133 total), scripts/smoke_progress.py (fake AI, no credits).
## Status
Phase 4 verified (104 tests). Phase 5 delivered, verification pending. Known: JSON retries in question generation (cause unknown, see
scripts/debug_questions.py). Next: Phase 6 (frontend).