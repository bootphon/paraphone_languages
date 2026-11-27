import re
import typing as t
from pathlib import Path

from ..phon import DictEntry

# CELEX2 (english epw) DISC phoneme inventory, used to segment the bracketed phonemic form.
_PHONEMES = {
    "3:",
    "@",
    "@U",
    "A:",
    "A~:",
    "D",
    "E",
    "I",
    "I@",
    "N",
    "O:",
    "OI",
    "O~:",
    "O",
    "S",
    "T",
    "U",
    "U@",
    "&",
    "&~:",
    "&~",
    "V",
    "Z",
    "aI",
    "aU",
    "b",
    "d",
    "dZ",
    "eI",
    "f",
    "g",
    "h",
    "i:",
    "j",
    "k",
    "l",
    "m",
    "n",
    "p",
    "r",
    "r*",
    "s",
    "t",
    "tS",
    "u:",
    "v",
    "w",
    "x",
    "z",
}
_PHONEME_SIZES = sorted({len(pho) for pho in _PHONEMES}, reverse=True)
_PHON_GROUP_RE = re.compile(r"\[(.+?)\]")


def _segment(form: str) -> list[str]:
    """Greedy longest-match segmentation of a concatenated phonemic form into DISC phonemes.

    Raises:
        ValueError: if a prefix matches no known phoneme.
    """
    original = form
    phonemes: list[str] = []
    while form:
        for size in _PHONEME_SIZES:
            head = form[:size]
            if head in _PHONEMES:
                phonemes.append(head)
                form = form[size:]
                break
        else:
            raise ValueError(
                f"cannot segment CELEX phones in {original!r}, stuck at {form!r}"
            )
    return phonemes


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """Parse a CELEX2 epw `.cd` file (backslash-separated; col 1 word, col 8 bracketed phon form)."""
    text = sources["main"].read_text(encoding="utf-8", errors="replace")
    for raw_line in text.splitlines():
        row = raw_line.strip().split("\\")
        if len(row) <= 8:
            continue
        syllabic_form = row[8].replace(",", "")
        groups = _PHON_GROUP_RE.findall(syllabic_form)
        syllables = [_segment(group) for group in groups]
        phonemes = [pho for syllable in syllables for pho in syllable]
        yield row[1], phonemes, syllables
