from dataclasses import dataclass

import pymupdf

from app.services.ingestion.text_cleaning import (
    BULLET_START,
    PageText,
    clean_text,
    strip_repeated_page_furniture,
)

MAX_PAGES = 300
MIN_TOTAL_CHARS = 100
MARGIN_RATIO = 0.08  # top/bottom 8% of a page is treated as header/footer area


class ExtractionError(Exception):
    """A problem with the uploaded file. The message is safe to show to the user."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class PdfExtraction:
    pages: list[PageText]  # only pages that contain text; page numbers start at 1
    page_count: int  # total pages in the file


def _block_to_paragraph(text: str) -> str:
    """Join the lines of one PDF text block into a paragraph."""
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    paragraph = ""
    for line in lines:
        if not paragraph:
            paragraph = line
        elif BULLET_START.match(line) or paragraph.endswith("-"):
            # keep list items separate; line-end hyphens are handled by clean_text
            paragraph += "\n" + line
        else:
            paragraph += " " + line
    return paragraph


def _page_text(page: pymupdf.Page) -> str:
    """Text of one page in the PDF's own reading order.

    Blocks keep the order stored in the PDF, so a two-column page is read column by
    column (not line by line across both columns). Blocks in the top and bottom margin
    are moved to the page edges so repeated headers and footers can be detected.
    """
    height = page.rect.height
    top: list[str] = []
    body: list[str] = []
    bottom: list[str] = []

    for block in page.get_text("blocks"):
        _x0, y0, _x1, y1, text, _number, block_type = block[:7]
        if block_type != 0:  # skip images
            continue
        paragraph = _block_to_paragraph(text)
        if not paragraph:
            continue
        center = (y0 + y1) / 2
        if center < height * MARGIN_RATIO:
            top.append(paragraph)
        elif center > height * (1 - MARGIN_RATIO):
            bottom.append(paragraph)
        else:
            body.append(paragraph)

    return "\n\n".join(top + body + bottom)


def extract_pdf_pages(data: bytes, max_pages: int = MAX_PAGES) -> PdfExtraction:
    if not data.startswith(b"%PDF-"):
        raise ExtractionError("not_pdf", "This file is not a valid PDF.")

    try:
        document = pymupdf.open(stream=data, filetype="pdf")
    except Exception as error:  # noqa: BLE001 - PyMuPDF raises several error types
        raise ExtractionError("corrupt_pdf", "This PDF could not be opened. The file may be damaged.") from error

    try:
        if document.needs_pass:
            raise ExtractionError("encrypted_pdf", "This PDF is password protected. Please upload an unlocked copy.")
        page_count = document.page_count
        if page_count > max_pages:
            raise ExtractionError(
                "too_many_pages", f"This PDF has {page_count} pages. The limit is {max_pages} pages."
            )
        raw_pages = [_page_text(page) for page in document]
    except ExtractionError:
        raise
    except Exception as error:  # noqa: BLE001
        raise ExtractionError("corrupt_pdf", "Text could not be read from this PDF.") from error
    finally:
        document.close()

    cleaned = [clean_text(text) for text in strip_repeated_page_furniture(raw_pages)]
    pages = [PageText(page_number=index + 1, text=text) for index, text in enumerate(cleaned) if text]

    if sum(len(page.text) for page in pages) < MIN_TOTAL_CHARS:
        raise ExtractionError(
            "no_text",
            "No readable text was found. This PDF may be scanned images. OCR is not supported yet.",
        )
    return PdfExtraction(pages=pages, page_count=page_count)