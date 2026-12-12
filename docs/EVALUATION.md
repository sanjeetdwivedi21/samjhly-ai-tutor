# SAMJHLY Evaluation

Only results that were actually run are listed here.

## Similarity threshold calibration (2026-12-12)

Document: 28-page English Wikipedia article on photosynthesis (134 chunks).
Embedding model: nvidia/nemotron-3.5-embed-1b (1024 dimensions). 35 questions, top-1 cosine similarity.

| Group | Questions | Min | Median | Max |
|---|---|---|---|---|
| English, covered | 10 | 0.452 | 0.524 | 0.626 |
| Hindi, covered | 6 | 0.381 | 0.429 | 0.544 |
| Unrelated English | 10 | 0.084 | 0.152 | 0.193 |
| Adjacent topics, not in document | 5 | 0.141 | 0.155 | 0.191 |
| Unrelated Hindi | 4 | 0.096 | 0.129 | 0.146 |

Highest uncovered score (0.193) is below the lowest covered score (0.381).
Chosen thresholds: weak = 0.27, strong = 0.40.
Result with the earlier provisional thresholds (0.25 / 0.40): 0 of 16 covered questions rejected, 0 of 19 uncovered questions let through.

Limits: one document and a small question set. The thresholds must be re-checked on other documents, including a Hindi document.
The similarity gate is only the first check; a second check by the language model decides whether the retrieved text really answers the question.

## Other tests

Not run yet: judge tests 1-8 (see the project plan).