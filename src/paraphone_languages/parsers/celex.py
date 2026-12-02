import re
import typing as t
from pathlib import Path

from ..phon import DictEntry
from ..utils import logger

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
    # syllabic consonants: CELEX marks them with a trailing comma; the fold expands
    # them to schwa+consonant (e.g. "n," -> "ə n"), so they must survive as tokens.
    "N,",
    "n,",
    "m,",
    "l,",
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
    """Parse a CELEX2 epw `.cd` file (backslash-separated; col 1 word, col 8 bracketed phon form).

    CELEX marks syllabic consonants with a trailing comma (`n,` `l,` `m,` `N,`); these are kept so
    the folding expands them to schwa+consonant (`n,` -> `ə n`). An entry whose phonetic form can't
    be segmented is skipped with a warning rather than aborting the build.
    """
    text = sources["main"].read_text(encoding="utf-8", errors="replace")
    for raw_line in text.splitlines():
        row = raw_line.strip().split("\\")
        if len(row) <= 8:
            continue
        groups = _PHON_GROUP_RE.findall(row[8])
        try:
            syllables = [_segment(group) for group in groups]
        except ValueError as err:
            logger.warning(f"skipping {row[1]!r}: {err}")
            continue
        phonemes = [pho for syllable in syllables for pho in syllable]
        yield row[1], phonemes, syllables
