import typing as t
from pathlib import Path

import polars as pl

from ..phon import DictEntry

# Lexique encodes one phoneme per character; syllable boundaries are "-".

# Lexique `cgram` -> Universal POS. The full category is looked up first (`ADJ:num` is a numeral,
# `ADJ:pos`/`dem`/`ind`/`int` are determiners in UD), then its base category before ":". Lexique has
# no PROPN (proper nouns surface as NOM); PROPN is left to the spaCy map. CON is not split into
# coordinating/subordinating, mapped to CCONJ.
_CGRAM_TO_UPOS: dict[str, str] = {
    "ADJ:num": "NUM",
    "ADJ:pos": "DET",
    "ADJ:dem": "DET",
    "ADJ:ind": "DET",
    "ADJ:int": "DET",
    "NOM": "NOUN",
    "VER": "VERB",
    "AUX": "AUX",
    "ADJ": "ADJ",
    "ADV": "ADV",
    "PRE": "ADP",
    "PRO": "PRON",
    "ART": "DET",
    "CON": "CCONJ",
    "ONO": "INTJ",
    "LIA": "X",
}


def cgram_to_upos(cgram: str | None) -> str | None:
    """UPOS for a Lexique `cgram` (full category first, then its base category)."""
    if not cgram:
        return None
    return _CGRAM_TO_UPOS.get(cgram) or _CGRAM_TO_UPOS.get(cgram.split(":")[0])


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """Parse Lexique383.tsv, taking ortho/phon/syll + cgram->UPOS (phonemes = single chars)."""
    df = pl.read_csv(
        sources["main"], separator="\t", columns=["ortho", "phon", "syll", "cgram"]
    )
    for row in df.iter_rows(named=True):
        phon: str | None = row["phon"]
        if not phon:
            continue
        phonemes = list(phon)
        syll: str | None = row["syll"]
        syllabic = [list(syllable) for syllable in syll.split("-")] if syll else None
        pos = cgram_to_upos(row["cgram"])
        yield DictEntry(
            word=row["ortho"], phonemes=phonemes, syllabic=syllabic, pos=pos
        )
