import typing as t
from pathlib import Path

import polars as pl

from ..phon import DictEntry

# Lexique encodes one phoneme per character; syllable boundaries are "-".


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """Parse Lexique383.tsv, taking ortho/phon/syll (phonemes = single characters)."""
    df = pl.read_csv(sources["main"], separator="\t", columns=["ortho", "phon", "syll"])
    for row in df.iter_rows(named=True):
        phon: str | None = row["phon"]
        if not phon:
            continue
        phonemes = list(phon)
        syll: str | None = row["syll"]
        syllabic = [list(syllable) for syllable in syll.split("-")] if syll else None
        yield row["ortho"], phonemes, syllabic
