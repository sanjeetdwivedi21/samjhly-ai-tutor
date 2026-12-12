"""Preview how a PDF is extracted and chunked.

Run from the backend folder:
    python -m scripts.preview_pdf "D:\\path\\to\\notes.pdf"
"""
import sys
from pathlib import Path

from app.services.ingestion.chunking import chunk_pages
from app.services.ingestion.pdf_extractor import ExtractionError, extract_pdf_pages


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # so Hindi text prints correctly on Windows
    if len(sys.argv) != 2:
        print('Usage: python -m scripts.preview_pdf "path\\to\\file.pdf"')
        sys.exit(1)

    path = Path(sys.argv[1])
    if not path.is_file():
        print("File not found:", path)
        sys.exit(1)

    try:
        extraction = extract_pdf_pages(path.read_bytes())
    except ExtractionError as error:
        print(f"Rejected [{error.code}]: {error.message}")
        sys.exit(1)

    chunks = chunk_pages(extraction.pages)
    total_chars = sum(len(chunk.text) for chunk in chunks)
    print(f"Pages in file     : {extraction.page_count}")
    print(f"Pages with text   : {len(extraction.pages)}")
    print(f"Chunks            : {len(chunks)}")
    if chunks:
        print(f"Average chunk size: {total_chars // len(chunks)} characters")
    print()
    for chunk in chunks[:3]:
        print(f"--- chunk {chunk.chunk_index} | page {chunk.page_number} | {len(chunk.text)} chars ---")
        print(chunk.text[:400])
        print()


if __name__ == "__main__":
    main()