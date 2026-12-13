"""Send fixed questions to the running backend's /api/ask and show the coverage status of each.

Start the backend first (uvicorn in another window), then run from the backend folder:
    python -m scripts.run_ask_cases SESSION_ID DOCUMENT_ID

SESSION_ID: browser DevTools > Application > Local Storage > samjhly_session_id
DOCUMENT_ID: the id in the page URL, .../documents/<id>
The document must be Ready and uploaded from the same browser session.
"""
import sys

import httpx

BASE_URL = "http://localhost:8000"

# group "in":         the photosynthesis document should cover this (expect covered or partial)
# group "out":        unrelated to the document (expect not_covered or insufficient_evidence)
# group "borderline": only reported, no pass or fail

CASES = [
    ("What is the role of RuBisCO in the Calvin cycle?", "in"),
    ("How do C4 and CAM plants reduce photorespiration?", "in"),
    ("What is the structure of a chloroplast?", "in"),
    ("What did van Helmont's experiment show?", "in"),
    ("How does arsenite-based photosynthesis differ from oxygenic photosynthesis?", "in"),
    ("What is photosynthesis?", "in"),
    ("What role does chlorophyll play in photosynthesis?", "in"),
    ("Explain the Calvin cycle.", "in"),
    ("What is the difference between C3 and C4 photosynthesis?", "in"),
    ("Where in the cell does photosynthesis take place?", "in"),
    ("What are the light-dependent reactions?", "in"),
    ("How do plants use carbon dioxide?", "in"),
    ("What is anoxygenic photosynthesis?", "in"),
    ("How did photosynthesis evolve?", "in"),
    ("What factors affect the rate of photosynthesis?", "in"),
    ("Who won the FIFA World Cup in 2018?", "out"),
    ("Explain database normalization and third normal form.", "out"),
    ("What is the capital of Australia?", "out"),
    ("How is a bacterial infection treated with antibiotics?", "out"),
    ("How does photosynthesis work on Mars?", "borderline"),
    ("Which fertilizer makes tomato plants photosynthesize faster?", "borderline"),
    ("How do solar panels compare with photosynthesis in efficiency?", "borderline"),
]

GOOD_FOR = {"in": {"covered", "partial"}, "out": {"not_covered", "insufficient_evidence"}}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 3:
        print("Usage: python -m scripts.run_ask_cases SESSION_ID DOCUMENT_ID")
        sys.exit(1)
    session_id, document_id = sys.argv[1], sys.argv[2]

    passed = failed = 0
    with httpx.Client(base_url=BASE_URL, headers={"X-Session-Id": session_id}, timeout=120) as client:
        for number, (question, group) in enumerate(CASES, start=1):
            try:
                response = client.post(
                    "/api/ask",
                    json={"document_id": document_id, "question": question, "language": "en"},
                )
            except httpx.HTTPError as error:
                print(f"{number:>2}. REQUEST FAILED: {type(error).__name__}: {error}")
                failed += 1
                continue

            if response.status_code != 200:
                print(f"{number:>2}. HTTP {response.status_code}: {response.text[:200]}")
                failed += 1
                continue

            data = response.json()
            status = data.get("status")
            citations = data.get("citations") or []
            if group == "borderline":
                verdict = "info"
            elif status in GOOD_FOR[group]:
                verdict = "PASS"
                passed += 1
            else:
                verdict = "FAIL"
                failed += 1

            print(f"{number:>2}. [{group:<10}] {str(status):<22} citations={len(citations)}  {verdict}")
            print(f"      Q: {question}")
            text = (data.get("answer") or data.get("message") or "").replace("\n", " ")
            print(f"      A: {text[:160]}")

    print(f"\nPASS {passed}, FAIL {failed} (borderline case is not counted)")
    print("This only checks the status label. Read the answers above: an 'out' question")
    print("must NOT get a real answer from general knowledge.")


if __name__ == "__main__":
    main()