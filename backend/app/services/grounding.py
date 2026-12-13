import re
import unicodedata

from app.services.retrieval import RetrievedChunk

SOURCE_TAG = re.compile(r"<\s*/?\s*(?:source|document|student_answer)\b[^>]*>", re.IGNORECASE)
MIN_QUOTE_CHARS = 15
MIN_FUZZY_TOKENS = 4
FUZZY_CONTAINMENT = 0.8  # share of the quote's words that must appear in the matched sentence
FUZZY_JACCARD = 0.5  # and the quote and the sentence must be about the same size

# All kinds of double quotation marks and apostrophes become one straight single quote, so a quote the model
# copied (the model sees single quotes only) still matches the original text.
_CHARACTER_MAP = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": "'",
        "\u201d": "'",
        '"': "'",
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
    }
)
# What the model is shown: no double quotes inside the sources, because models copy them into JSON unescaped.
_MODEL_VIEW_MAP = str.maketrans({'"': "'", "\u201c": "'", "\u201d": "'"})
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?\u0964\u0965])\s+|\n+")
_TOKEN = re.compile(r"\w+")


def strip_tags(text: str) -> str:
    """Remove anything that looks like our <source> / <document> / <student_answer> delimiters from untrusted text."""
    return SOURCE_TAG.sub(" ", text)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(_CHARACTER_MAP).casefold()
    text = re.sub(r"\s+", " ", text)
    return text.strip(" .\u2026\"'")


def quote_is_supported(quote: str, chunk_text: str) -> bool:
    """True only if the quote appears in the chunk word for word (ignoring case, spacing and quotation marks)."""
    normalized = normalize(quote)
    return len(normalized) >= MIN_QUOTE_CHARS and normalized in normalize(chunk_text)


def token_set(text: str) -> set[str]:
    return set(_TOKEN.findall(normalize(text)))


def jaccard(a: set[str], b: set[str]) -> float:
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def locate_quote(quote: str, chunk_text: str) -> str | None:
    """Return real text from the chunk that supports the quote, or None.

    An exact (normalized) match returns the quote itself. Otherwise the sentence of the chunk that
    the quote most clearly paraphrases is returned. The text shown to the user is always real
    source text, never the model's rewording.
    """
    if quote_is_supported(quote, chunk_text):
        return quote.strip()
    quote_tokens = token_set(quote)
    if len(quote_tokens) < MIN_FUZZY_TOKENS:
        return None
    best: str | None = None
    best_score = 0.0
    for sentence in _SENTENCE_SPLIT.split(chunk_text):
        sentence = sentence.strip()
        if len(sentence) < MIN_QUOTE_CHARS:
            continue
        sentence_tokens = token_set(sentence)
        containment = len(quote_tokens & sentence_tokens) / len(quote_tokens)
        overlap = jaccard(quote_tokens, sentence_tokens)
        if containment >= FUZZY_CONTAINMENT and overlap >= FUZZY_JACCARD and overlap > best_score:
            best, best_score = sentence, overlap
    return best


def find_support(
    source: str, quote: str, mapping: dict[str, RetrievedChunk]
) -> tuple[RetrievedChunk, str] | None:
    """Find the chunk that really contains the quote. The named source is tried first, then all others."""
    named = mapping.get(source.strip().upper())
    ordered = ([named] if named else []) + [chunk for chunk in mapping.values() if chunk is not named]
    for chunk in ordered:
        located = locate_quote(quote, chunk.text)
        if located:
            return chunk, located
    return None


def build_source_block(chunks: list[RetrievedChunk]) -> tuple[str, dict[str, RetrievedChunk]]:
    """Number the chunks S1, S2, ... The model only ever sees these ids, never database ids.

    The mapping keeps the ORIGINAL chunk text; only the text shown to the model has its double quotes
    replaced by single quotes.
    """
    mapping: dict[str, RetrievedChunk] = {}
    parts: list[str] = []
    for number, chunk in enumerate(chunks, start=1):
        source_id = f"S{number}"
        mapping[source_id] = chunk
        page = chunk.page_number if chunk.page_number is not None else "n/a"
        shown = strip_tags(chunk.text).translate(_MODEL_VIEW_MAP)
        parts.append(f'<source id="{source_id}" page="{page}">\n{shown}\n</source>')
    return "\n\n".join(parts), mapping