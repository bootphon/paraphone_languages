import typing as t
from pathlib import Path

import polars as pl

from .phon import DictEntry, fmt_syllabic

DICT_SCHEMA = pl.Schema(
    {"word": pl.String, "phonetic": pl.String, "syllabic": pl.String}
)


def write_dict(path: Path, entries: t.Iterable[DictEntry]) -> int:
    """Write dictionary entries as a `word\\tphonetic\\tsyllabic` TSV; return the row count."""
    rows = [
        {
            "word": word,
            "phonetic": " ".join(phonemes),
            "syllabic": fmt_syllabic(syllables) if syllables else "",
        }
        for word, phonemes, syllables in entries
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows, schema=DICT_SCHEMA).write_csv(path, separator="\t")
    return len(rows)
