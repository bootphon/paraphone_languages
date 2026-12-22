import re
import typing as t
from pathlib import Path

from ..phon import DictEntry

_SECONDARY_RE = re.compile(r"\([0-9]+\)$")
_COMMENT_RE = re.compile(r" *#.*")


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """Parse a CMU-style pronunciation dict (`WORD  P1 P2 ...`).

    Secondary pronunciations (`WORD(2)`) are yielded under the same word, after the main one: merging
    keeps the first, and `syllables_from` tries the next when the first can't be aligned.
    """
    text = sources["main"].read_text(encoding="utf-8", errors="replace")
    for raw_line in text.splitlines():
        line = _COMMENT_RE.sub("", raw_line.strip("-")).strip()
        if not line:
            continue
        word, *phonemes = line.split()
        yield DictEntry(word=_SECONDARY_RE.sub("", word).lower(), phonemes=phonemes)
