## Near-miss questions (scripts/probe_questions.py and run_ask_cases.py, 2026-12-13)

Same-subject questions that the photosynthesis PDF does not really explain. "Topic words" counts come from a regex over stored chunks.

| Question | Similarity | Gate status | Topic words in PDF | Final /api/ask status |
|----------|-----------|-------------|--------------------|------------------------|
| Cellular respiration produces ATP in mitochondria? | 0.427 | covered | "respiration" in 13 chunks; "mitochondri" not found | not_covered |
| What is the Krebs cycle? | 0.341 | partial | 1 chunk (page 2, "reverse Krebs cycle", passing mention) | not_covered |
| How do plant roots absorb water and minerals? | 0.276 | partial | 0 chunks | not_covered |
| What is the structure of DNA? | 0.264 | not_covered | 2 chunks ("plastidial DNA" in a figure legend) | not_covered |
| Mitosis vs meiosis? | 0.248 | not_covered | 0 chunks | not_covered |
| Photosynthesis and climate change? | 0.495 | covered | 2 chunks (page 15: "radiation climate", not climate change); page 27 not read | not_covered |

Finding: the similarity score alone cannot separate these (0.248 to 0.495 overlaps covered questions at 0.381 to 0.626).
All six final answers were "not covered"; whether a second AI check produced that is not yet confirmed (ask.py not yet reviewed).
Thresholds left at 0.40 / 0.27.