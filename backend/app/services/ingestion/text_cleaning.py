import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

TERMINAL_PUNCTUATION = (".", "!", "?", ":", ";", "।", "॥")

LIGATURES = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
}

CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
BULLET_START = re.compile(r"^\s*(?:[•●▪◦‣\-\*–]|\d{1,3}[.)]|\(?[a-zA-Z]\)|[a-zA-Z][.)])\s+")


@dataclass(frozen=True)
class PageText:
    """Cleaned text of one page. page_number is None for pasted text."""

    page_number: int | None
    text: str


def clean_text(raw: str) -> str:
    """Make extracted text readable without changing its meaning."""
    text = unicodedata.normalize("NFC", raw)
    for ligature, replacement in LIGATURES.items():
        text = text.replace(ligature, replacement)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00a0", " ").replace("\u00ad", "")
    text = CONTROL_CHARACTERS.sub("", text)
    # "inter-\nnational" -> "international"
    text = re.sub(r"([a-z])-\n(?=[a-z])", r"\1", text)

    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    merged = _merge_wrapped_lines(lines)
    result = "\n".join(merged)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result.strip()


def _merge_wrapped_lines(lines: list[str]) -> list[str]:
    merged: list[str] = []
    for line in lines:
        if not line:
            merged.append("")
            continue
        if merged and merged[-1] and _continues(merged[-1], line):
            merged[-1] = f"{merged[-1]} {line}"
        else:
            merged.append(line)
    return merged


def _continues(previous: str, current: str) -> bool:
    """A long line without final punctuation is a wrapped line, not a heading."""
    return (
        len(previous) >= 40
        and not previous.endswith(TERMINAL_PUNCTUATION)
        and not BULLET_START.match(current)
    )


def _signature(line: str) -> str:
    # \s also matches the special non-breaking spaces browsers put in dates like "5:51 AM"
    return re.sub(r"\d+", "#", re.sub(r"\s+", " ", line).strip().lower())


def strip_repeated_page_furniture(
    pages: list[str], min_pages: int = 4, ratio: float = 0.6
) -> list[str]:
    """Remove running headers, footers and page numbers.

    Only the first and last three lines of each page are considered, and only when
    the same line (digits ignored) repeats on most pages.
    """
    if len(pages) < min_pages:
        return pages

    counter: Counter[str] = Counter()
    for page in pages:
        lines = [line for line in page.split("\n") if line.strip()]
        edge_lines = lines[:3] + lines[-3:]
        signatures = {_signature(line) for line in edge_lines if len(line.strip()) <= 80}
        counter.update(signatures)

    threshold = max(2, int(len(pages) * ratio))
    repeated = {signature for signature, count in counter.items() if signature and count >= threshold}
    if not repeated:
        return pages

    cleaned_pages: list[str] = []
    for page in pages:
        lines = page.split("\n")
        non_empty = [index for index, line in enumerate(lines) if line.strip()]
        edge_indexes = set(non_empty[:3] + non_empty[-3:])
        kept = [
            line
            for index, line in enumerate(lines)
            if not (index in edge_indexes and _signature(line) in repeated)
        ]
        cleaned_pages.append("\n".join(kept))
    return cleaned_pages


def plain_text_to_pages(text: str) -> list[PageText]:
    """Pasted notes become a single 'page' without a page number."""
    cleaned = clean_text(text)
    return [PageText(page_number=None, text=cleaned)] if cleaned else []