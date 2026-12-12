import re
from dataclasses import dataclass

from app.services.ingestion.text_cleaning import PageText

DEFAULT_MAX_CHARS = 1000
DEFAULT_OVERLAP_CHARS = 150
MIN_CHUNK_CHARS = 20

# Split after . ! ? or the Devanagari danda, when a new sentence seems to start.
SENTENCE_BOUNDARY = re.compile(r'(?<=[.!?।॥])\s+(?=[A-Z0-9"“(\u0900-\u097F])')


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    page_number: int | None
    text: str


@dataclass(frozen=True)
class _Unit:
    separator: str  # what goes before this unit when joined: newline or space
    text: str


def chunk_pages(
    pages: list[PageText],
    max_chars: int = DEFAULT_MAX_CHARS,
    overlap_chars: int = DEFAULT_OVERLAP_CHARS,
) -> list[TextChunk]:
    """Split pages into overlapping chunks. A chunk never crosses a page boundary,
    so its page number is always exact."""
    if max_chars < 200:
        raise ValueError("max_chars must be at least 200")
    if not 0 <= overlap_chars < max_chars // 2:
        raise ValueError("overlap_chars must be between 0 and max_chars / 2")

    chunks: list[TextChunk] = []
    for page in pages:
        units = _page_units(page.text, max_chars)
        for text in _chunk_units(units, max_chars, overlap_chars):
            if len(text.strip()) < MIN_CHUNK_CHARS:
                continue
            chunks.append(TextChunk(chunk_index=len(chunks), page_number=page.page_number, text=text))
    return chunks


def _page_units(text: str, max_chars: int) -> list[_Unit]:
    units: list[_Unit] = []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        starts_line = True
        for sentence in SENTENCE_BOUNDARY.split(line):
            for piece in _split_long(sentence.strip(), max_chars):
                if not piece:
                    continue
                units.append(_Unit("\n" if starts_line else " ", piece))
                starts_line = False
    return units


def _split_long(text: str, max_chars: int) -> list[str]:
    """Break a very long sentence at spaces (or hard-slice text without spaces)."""
    if len(text) <= max_chars:
        return [text]
    pieces: list[str] = []
    current = ""
    for word in text.split(" "):
        if len(word) > max_chars:
            if current:
                pieces.append(current)
                current = ""
            pieces.extend(word[i : i + max_chars] for i in range(0, len(word), max_chars))
            continue
        candidate = f"{current} {word}" if current else word
        if len(candidate) > max_chars:
            pieces.append(current)
            current = word
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


def _join(units: list[_Unit]) -> str:
    return "".join((unit.separator if index else "") + unit.text for index, unit in enumerate(units))


def _overlap_tail(units: list[_Unit], overlap_chars: int) -> list[_Unit]:
    tail: list[_Unit] = []
    total = 0
    for unit in reversed(units[1:]):  # never repeat the whole chunk
        total += len(unit.text) + len(unit.separator)
        if total > overlap_chars:
            break
        tail.insert(0, unit)
    return tail


def _chunk_units(units: list[_Unit], max_chars: int, overlap_chars: int) -> list[str]:
    chunks: list[str] = []
    current: list[_Unit] = []
    for unit in units:
        if current and len(_join(current + [unit])) > max_chars:
            chunks.append(_join(current))
            current = _overlap_tail(current, overlap_chars)
            while current and len(_join(current + [unit])) > max_chars:
                current = current[1:]
        current.append(unit)
    if current:
        chunks.append(_join(current))
    return chunks