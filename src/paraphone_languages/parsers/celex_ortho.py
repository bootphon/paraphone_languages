import typing as t
from pathlib import Path


def parse(sources: dict[str, Path]) -> t.Iterator[tuple[str, str]]:
    """Parse CELEX eow.cd: col 1 = word, col 8 = hyphen-syllabified spelling.

    Backslash-separated. Multi-analysis rows append alternate spellings/
    syllabifications after col 8; the first analysis is kept.
    """
    text = sources["main"].read_text(encoding="utf-8", errors="replace")
    for raw_line in text.splitlines():
        row = raw_line.split("\\")
        if len(row) <= 8:
            continue
        yield row[1], row[8]
