import typing as t
from pathlib import Path

import polars as pl

from .phon import DictEntry, fmt_syllabic

DICT_SCHEMA = pl.Schema(
    {
        "word": pl.String,
        "phonetic": pl.String,
        "syllabic": pl.String,
        "ortho_syllabic": pl.String,
        "pos": pl.String,
    }
)


def write_dict(path: Path, entries: t.Iterable[DictEntry]) -> int:
    """Write a `word\\tphonetic\\tsyllabic\\tortho_syllabic\\tpos` TSV."""
    rows = [
        {
            "word": entry.word,
            "phonetic": " ".join(entry.phonemes or []),
            "syllabic": fmt_syllabic(entry.syllabic) if entry.syllabic else "",
            "ortho_syllabic": entry.ortho_syllabic or "",
            "pos": entry.pos or "",
        }
        for entry in entries
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows, schema=DICT_SCHEMA).write_csv(path, separator="\t")
    return len(rows)
