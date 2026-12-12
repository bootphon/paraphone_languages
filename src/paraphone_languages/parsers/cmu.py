import re
import typing as t
from pathlib import Path

from ..phon import DictEntry

_SECONDARY_RE = re.compile(r"\([0-9]+\)$")
_COMMENT_RE = re.compile(r" *#.*")


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """Parse a CMU-style pronunciation dict (`WORD  P1 P2 ...`), dropping secondary pronunciations."""
    text = sources["main"].read_text(encoding="utf-8", errors="replace")
    for raw_line in text.splitlines():
        line = _COMMENT_RE.sub("", raw_line.strip("-")).strip()
        if not line:
            continue
        word, *phonemes = line.split()
        if _SECONDARY_RE.search(word):
            continue
        yield DictEntry(word=word.lower(), phonemes=phonemes)
