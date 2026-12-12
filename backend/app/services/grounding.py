import re
import unicodedata

from app.services.retrieval import RetrievedChunk

SOURCE_TAG = re.compile(r"<\s*/?\s*(?:source|document)\b[^>]*>", re.IGNORECASE)
MIN_QUOTE_CHARS = 15

_CHARACTER_MAP = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
    }
)


def strip_tags(text: str) -> str:
    """Remove anything that looks like our <source> / <document> delimiters from untrusted text."""
    return SOURCE_TAG.sub(" ", text)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(_CHARACTER_MAP).casefold()
    text = re.sub(r"\s+", " ", text)
    return text.strip(" .…\"'")


def quote_is_supported(quote: str, chunk_text: str) -> bool:
    """True only if the quote appears in the chunk word for word (ignoring case, spacing and curly quotes)."""
    normalized = normalize(quote)
    return len(normalized) >= MIN_QUOTE_CHARS and normalized in normalize(chunk_text)


def build_source_block(chunks: list[RetrievedChunk]) -> tuple[str, dict[str, RetrievedChunk]]:
    """Number the chunks S1, S2, ... The model only ever sees these ids, never database ids."""
    mapping: dict[str, RetrievedChunk] = {}
    parts: list[str] = []
    for number, chunk in enumerate(chunks, start=1):
        source_id = f"S{number}"
        mapping[source_id] = chunk
        page = chunk.page_number if chunk.page_number is not None else "n/a"
        parts.append(f'<source id="{source_id}" page="{page}">\n{strip_tags(chunk.text)}\n</source>')
    return "\n\n".join(parts), mapping