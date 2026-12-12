import typing as t
from pathlib import Path

import polars as pl

from ..phon import DictEntry

# Role -> (column name). INSEE name lists have no phonetic form; they contribute words only.
_FILES: list[tuple[str, str]] = [("lastnames", "patronyme"), ("firstnames", "prenom")]


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """Parse INSEE first/last name lists (CSV: name,count) into deduplicated, phonetic-less entries."""
    seen: set[str] = set()
    for role, column in _FILES:
        path = sources.get(role)
        if path is None:
            continue
        df = pl.read_csv(path, has_header=False, new_columns=[column, "count"])
        for row in df.iter_rows(named=True):
            word = str(row[column]).lower()
            if word in seen:
                continue
            seen.add(word)
            yield word, [], None, None
