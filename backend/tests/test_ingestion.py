import re

import pymupdf
import pytest

from app.services.ingestion.chunking import chunk_pages
from app.services.ingestion.pdf_extractor import ExtractionError, extract_pdf_pages
from app.services.ingestion.text_cleaning import (
    PageText,
    clean_text,
    plain_text_to_pages,
    strip_repeated_page_furniture,
)


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def make_pdf(pages: list[str]) -> bytes:
    document = pymupdf.open()
    for text in pages:
        page = document.new_page()
        if text:
            page.insert_textbox(pymupdf.Rect(50, 50, 550, 780), text, fontsize=11)
    data = document.tobytes()
    document.close()
    return data


# ---------- text cleaning ----------


def test_clean_text_fixes_ligatures_hyphenation_and_control_characters():
    raw = "The \ufb01nal inter-\nnational result\x00 is clear."
    assert clean_text(raw) == "The final international result is clear."


def test_clean_text_joins_wrapped_lines_but_keeps_headings_and_bullets():
    raw = (
        "Photosynthesis\n"
        "Plants use sunlight, water and carbon dioxide to make food in\n"
        "their leaves. This happens in chloroplasts.\n"
        "\n"
        "- Chlorophyll absorbs light\n"
        "- Oxygen is released"
    )
    cleaned = clean_text(raw)
    assert cleaned.startswith("Photosynthesis\n")
    assert "make food in their leaves." in cleaned
    assert "\n- Oxygen is released" in cleaned


def test_clean_text_collapses_spaces_and_blank_lines():
    assert clean_text("a   b\t\tc\n\n\n\nd") == "a b c\n\nd"


def test_repeated_headers_footers_and_page_numbers_are_removed():
    topics = ["alpha", "beta", "gamma", "delta", "epsilon"]
    pages = [
        f"Course Notes 2026\nUnique content about {topic} and its meaning.\n{index}"
        for index, topic in enumerate(topics, start=1)
    ]
    cleaned = strip_repeated_page_furniture(pages)
    for page, topic in zip(cleaned, topics):
        assert "Course Notes" not in page
        assert topic in page
        assert not re.search(r"^\d+$", page, flags=re.MULTILINE)


def test_short_documents_are_left_unchanged_by_furniture_removal():
    pages = [f"Header\nBody {i}\n{i}" for i in range(3)]
    assert strip_repeated_page_furniture(pages) == pages


def test_plain_text_becomes_one_page_without_page_number():
    assert plain_text_to_pages("   \n  ") == []
    pages = plain_text_to_pages("My notes about cells.")
    assert pages == [PageText(page_number=None, text="My notes about cells.")]


# ---------- chunking ----------

SENTENCE = "Sentence number {} explains an idea about photosynthesis in plants."


def long_text(count: int = 60) -> str:
    return " ".join(SENTENCE.format(i) for i in range(count))


def test_chunks_respect_size_limit_and_keep_page_numbers():
    chunks = chunk_pages([PageText(3, long_text()), PageText(4, long_text())], max_chars=500, overlap_chars=100)
    assert all(len(chunk.text) <= 500 for chunk in chunks)
    assert {chunk.page_number for chunk in chunks} == {3, 4}
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert len(chunks) >= 8


def test_consecutive_chunks_share_overlap():
    chunks = chunk_pages([PageText(1, long_text())], max_chars=500, overlap_chars=100)
    last_sentence = chunks[0].text.split(". ")[-1]
    assert last_sentence in chunks[1].text


def test_chunks_contain_only_text_from_the_source():
    heading_and_body = "Photosynthesis\n" + " ".join(
        f"Fact {i} about chlorophyll and light absorption in leaves." for i in range(40)
    )
    text = clean_text(heading_and_body)
    chunks = chunk_pages([PageText(1, text)], max_chars=400, overlap_chars=80)
    source = normalize(text)
    assert chunks
    for chunk in chunks:
        assert normalize(chunk.text) in source


def test_hindi_text_is_chunked_on_danda():
    sentence = "प्रकाश संश्लेषण वह प्रक्रिया है जिससे पौधे भोजन बनाते हैं।"
    text = " ".join([sentence] * 30)
    chunks = chunk_pages([PageText(None, text)], max_chars=300, overlap_chars=60)
    assert chunks
    assert all(len(chunk.text) <= 300 for chunk in chunks)
    assert all(chunk.page_number is None for chunk in chunks)
    assert "प्रकाश" in chunks[0].text


def test_very_long_sentence_without_punctuation_is_split():
    chunks = chunk_pages([PageText(1, "word " * 500)], max_chars=400, overlap_chars=50)
    assert all(len(chunk.text) <= 400 for chunk in chunks)
    assert len(chunks) >= 6


def test_invalid_chunk_settings_are_rejected():
    with pytest.raises(ValueError):
        chunk_pages([], max_chars=50)


# ---------- PDF extraction ----------


def test_pdf_extraction_keeps_page_numbers_and_skips_blank_pages():
    data = make_pdf(
        [
            "Photosynthesis converts light energy into chemical energy inside the chloroplasts of plant cells.",
            "",
            "Chlorophyll absorbs red and blue light and reflects green light, which is why leaves look green.",
        ]
    )
    result = extract_pdf_pages(data)
    assert result.page_count == 3
    assert [page.page_number for page in result.pages] == [1, 3]
    assert "chemical energy" in result.pages[0].text
    assert "Chlorophyll" in result.pages[1].text


def test_pdf_without_text_is_rejected():
    with pytest.raises(ExtractionError) as error:
        extract_pdf_pages(make_pdf(["", ""]))
    assert error.value.code == "no_text"


def test_non_pdf_bytes_are_rejected():
    with pytest.raises(ExtractionError) as error:
        extract_pdf_pages(b"hello world")
    assert error.value.code == "not_pdf"


def test_corrupt_pdf_is_rejected_safely():
    with pytest.raises(ExtractionError) as error:
        extract_pdf_pages(b"%PDF-1.4\nthis is not a real pdf")
    assert error.value.code in {"corrupt_pdf", "no_text"}


def test_password_protected_pdf_is_rejected():
    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "secret " * 30)
    data = document.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="user")
    document.close()
    with pytest.raises(ExtractionError) as error:
        extract_pdf_pages(data)
    assert error.value.code == "encrypted_pdf"


def test_pdf_with_too_many_pages_is_rejected():
    data = make_pdf(["Some readable text on this page. " * 5] * 3)
    with pytest.raises(ExtractionError) as error:
        extract_pdf_pages(data, max_pages=2)
    assert error.value.code == "too_many_pages"

def test_two_column_page_is_read_column_by_column():
    document = pymupdf.open()
    page = document.new_page()
    left = "Left column sentence about cells and membranes. " * 12
    right = "Right column sentence about atoms and electrons. " * 12
    page.insert_textbox(pymupdf.Rect(50, 100, 280, 700), left, fontsize=11)
    page.insert_textbox(pymupdf.Rect(310, 100, 540, 700), right, fontsize=11)
    data = document.tobytes()
    document.close()

    text = extract_pdf_pages(data).pages[0].text
    # every left-column sentence must come before the first right-column sentence
    assert text.rindex("Left column") < text.index("Right column")


def test_pdf_headers_and_footers_are_removed():
    document = pymupdf.open()
    for number in range(1, 6):
        page = document.new_page()
        page.insert_text((72, 30), "Course Notes 2026", fontsize=9)
        page.insert_textbox(
            pymupdf.Rect(72, 100, 540, 700),
            f"Unique content number {number} about topic {number}. " * 6,
            fontsize=11,
        )
        page.insert_text((300, 825), f"Page {number}", fontsize=9)
    data = document.tobytes()
    document.close()

    result = extract_pdf_pages(data)
    assert len(result.pages) == 5
    for page in result.pages:
        assert "Course Notes" not in page.text
        assert "Page " not in page.text
        assert "Unique content" in page.text