"""Measure similarity scores on a real PDF so thresholds can be chosen from data.

USES NVIDIA CREDITS: about 9 calls to embed a 28-page PDF plus about 35 calls for the questions.
Use --keep once, then --reuse to run again without embedding the PDF again.

Run from the backend folder:
    python -m scripts.calibrate_threshold "D:\\path\\photosynthesis.pdf" --keep
    python -m scripts.calibrate_threshold --reuse SESSION_ID:DOCUMENT_ID
"""
import statistics
import sys
import time
import uuid
from pathlib import Path

from app.db.session import get_session_factory
from app.services import documents, embedding, retrieval
from app.services.ai.base import AIProviderError
from app.services.ai.nvidia_provider import get_ai_provider

# (group name, is the topic really covered by the Photosynthesis article?, questions)
GROUPS: list[tuple[str, bool, list[str]]] = [
    (
        "english",
        True,
        [
            "What is photosynthesis?",
            "What role does chlorophyll play in photosynthesis?",
            "Explain the Calvin cycle.",
            "What is the difference between C3 and C4 photosynthesis?",
            "Where in the cell does photosynthesis take place?",
            "What are the light-dependent reactions?",
            "How do plants use carbon dioxide?",
            "What is anoxygenic photosynthesis?",
            "How did photosynthesis evolve?",
            "What factors affect the rate of photosynthesis?",
        ],
    ),
    (
        "hindi",
        True,
        [
            "प्रकाश संश्लेषण क्या है?",
            "क्लोरोफिल की क्या भूमिका है?",
            "कैल्विन चक्र क्या है?",
            "प्रकाश अभिक्रियाएँ कहाँ होती हैं?",
            "पौधे कार्बन डाइऑक्साइड का उपयोग कैसे करते हैं?",
            "प्रकाश संश्लेषण का विकास कैसे हुआ?",
        ],
    ),
    (
        "unrelated",
        False,
        [
            "How do I install Python on Windows?",
            "Who won the FIFA World Cup in 2018?",
            "What is the capital of France?",
            "Explain how the stock market works.",
            "What is the plot of Hamlet?",
            "How does a blockchain work?",
            "What are the symptoms of diabetes?",
            "How do airplanes fly?",
            "Explain Newton's laws of motion.",
            "What is database normalization?",
        ],
    ),
    (
        "adjacent",
        False,
        [
            "How does the human heart pump blood?",
            "How do bees make honey?",
            "What is the periodic table?",
            "How do vaccines work?",
            "What causes earthquakes?",
        ],
    ),
    (
        "hindi-out",
        False,
        [
            "भारत की राजधानी क्या है?",
            "क्रिकेट विश्व कप 2011 कौन जीता?",
            "शेयर बाजार कैसे काम करता है?",
            "ब्लॉकचेन क्या है?",
        ],
    ),
]


def summarize(name: str, scores: list[float]) -> None:
    if scores:
        print(f"   {name:<10} n={len(scores):<3} min={min(scores):.3f}  median={statistics.median(scores):.3f}  max={max(scores):.3f}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    arguments = [a for a in sys.argv[1:] if not a.startswith("--")]
    keep = "--keep" in sys.argv
    reuse = None
    if "--reuse" in sys.argv:
        index = sys.argv.index("--reuse")
        if index + 1 >= len(sys.argv) or ":" not in sys.argv[index + 1]:
            print("Usage: --reuse SESSION_ID:DOCUMENT_ID")
            sys.exit(1)
        reuse = sys.argv[index + 1].split(":")
        arguments = []
    if not reuse and (len(arguments) != 1 or not Path(arguments[0]).is_file()):
        print('Usage: python -m scripts.calibrate_threshold "path\\to\\file.pdf" [--keep]')
        sys.exit(1)

    strong, weak = retrieval.get_thresholds()
    provider = get_ai_provider()
    created = False

    with get_session_factory()() as db:
        try:
            if reuse:
                session_id, document_id = reuse[0], uuid.UUID(reuse[1])
                print(f"Reusing document {document_id}")
            else:
                session_id = str(uuid.uuid4())
                path = Path(arguments[0])
                print(f"Creating and embedding {path.name} (uses credits)...")
                document = documents.create_pdf_document(db, session_id, path.name, path.read_bytes())
                created = True
                document_id = document.id
                embedding.process_document(document_id)
                db.refresh(document)
                if document.status != "ready":
                    print(f"Document did not become ready: {document.error_message}")
                    sys.exit(1)
                print(f"Document ready: {document.page_count} pages, {document.chunk_count} chunks")

            print()
            print(f"Current thresholds: strong={strong}, weak={weak}   (top-1 score of each question)")
            rows: list[dict] = []
            for group, in_scope, questions in GROUPS:
                for question in questions:
                    hits = retrieval.retrieve(db, session_id, document_id, question, top_k=5, provider=provider)
                    coverage = retrieval.assess_coverage(hits, strong, weak)
                    rows.append({"group": group, "in_scope": in_scope, "score": hits[0].score,
                                 "status": coverage.status, "question": question})
                    print(f"   {group:<10} {hits[0].score:.3f}  page {str(hits[0].page_number):<4} {coverage.status:<14} {question[:55]}")
                    time.sleep(1.5)  # stay under the free-tier rate limit (about 40 requests a minute)

            print()
            print("Summary of top-1 scores")
            for group, _, _ in GROUPS:
                summarize(group, [r["score"] for r in rows if r["group"] == group])

            in_rows = [r for r in rows if r["in_scope"]]
            out_rows = [r for r in rows if not r["in_scope"]]
            false_rejects = [r for r in in_rows if r["status"] == "not_covered"]
            false_accepts = [r for r in out_rows if r["status"] != "not_covered"]
            print()
            print("With the CURRENT thresholds")
            print(f"   covered questions wrongly rejected (not_covered): {len(false_rejects)} of {len(in_rows)}")
            print(f"   uncovered questions wrongly let through       : {len(false_accepts)} of {len(out_rows)}")
            for r in false_rejects:
                print(f"      wrongly rejected: [{r['group']}] {r['score']:.3f} {r['question']}")
            for r in false_accepts:
                print(f"      wrongly accepted: [{r['group']}] {r['score']:.3f} {r['question']}")

            in_scores = sorted(r["score"] for r in in_rows)
            max_out = max(r["score"] for r in out_rows)
            min_in = min(in_scores)
            print()
            print("Suggestion (to review together, not to apply blindly)")
            if min_in > max_out:
                suggested_weak = round((max_out + min_in) / 2, 2)
                lower_quartile = in_scores[len(in_scores) // 4]
                suggested_strong = round(max(lower_quartile, suggested_weak + 0.05), 2)
                print(f"   Scores separate cleanly: highest uncovered {max_out:.3f} < lowest covered {min_in:.3f}")
                print(f"   SIMILARITY_WEAK={suggested_weak}   SIMILARITY_STRONG={suggested_strong}")
            else:
                print(f"   Scores OVERLAP: highest uncovered {max_out:.3f} >= lowest covered {min_in:.3f}")
                print("   A similarity threshold alone cannot separate them. An LLM relevance check is needed on top.")
            for group in ("english", "hindi"):
                scores = [r["score"] for r in rows if r["group"] == group]
                print(f"   lowest covered score, {group}: {min(scores):.3f}")

            if keep or reuse:
                print()
                print(f"To run again without spending credits to embed the PDF:")
                print(f"   python -m scripts.calibrate_threshold --reuse {session_id}:{document_id}")
        except AIProviderError as error:
            print(f"AI call failed [{error.code}]: {error.message}")
            sys.exit(1)
        finally:
            if created and not keep:
                try:
                    documents.delete_document(db, session_id, document_id)
                    print("Temporary document deleted.")
                except Exception as error:  # noqa: BLE001
                    print("Could not delete the temporary document:", error)
            elif created and keep:
                print("Document kept. Delete it later from the app, or by re-running without --keep.")


if __name__ == "__main__":
    main()