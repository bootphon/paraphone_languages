import typing as t
from pathlib import Path

import polars as pl

from ..phon import DictEntry
from .lexique import cgram_to_upos

# Lexique 4 (4.15): same one-character-per-phoneme notation as Lexique 3, new column names.
# `25_SyllPhono` is the syllabified form ("-" between syllables); `2_Phono` is the same without
# the boundaries, except that hyphenated words keep their hyphen there ("diz-\8it"), so the
# phonemes are taken from the syllables. "\" marks an h aspiré ("dix-huit"): not a phoneme.
_COLUMNS = ["1_Mot", "25_SyllPhono", "5_Cgram", "10_FreqMot"]
_NOT_PHONEMES = "\\"


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """Parse Lexique4.15.txt: one entry per word, from its most frequent reading.

    A spelling has one row per reading (`est`: verb /e/, noun /ɛst/). Rows are sorted by
    `10_FreqMot` so the most frequent reading comes first; paraphone_languages keeps the first
    entry of a word, so phonemes, syllabification and POS all come from that reading.
    """
    df = (
        pl.read_csv(
            sources["main"],
            separator="\t",
            columns=_COLUMNS,
            quote_char=None,
            schema_overrides={"10_FreqMot": pl.Float64},
        )
        .with_row_index("_row")
        .sort(["10_FreqMot", "_row"], descending=[True, False], nulls_last=True)
    )
    for row in df.iter_rows(named=True):
        syll: str | None = row["25_SyllPhono"]
        if not syll:
            continue
        syllabic = [
            [pho for pho in syllable if pho not in _NOT_PHONEMES]
            for syllable in syll.split("-")
            if syllable
        ]
        yield DictEntry(
            word=row["1_Mot"],
            phonemes=[pho for syllable in syllabic for pho in syllable],
            syllabic=syllabic,
            pos=cgram_to_upos(row["5_Cgram"]),
        )
