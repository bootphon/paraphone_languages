import typing as t
from pathlib import Path

import polars as pl

from ..phon import DictEntry

# Lexique encodes one phoneme per character; syllable boundaries are "-".

# Lexique `cgram` (base category before any ":") -> Universal POS. Lexique has no PROPN
# (proper nouns surface as NOM); PROPN is left to the spaCy map. CON is not split into
# coordinating/subordinating, mapped to CCONJ.
_CGRAM_TO_UPOS: dict[str, str] = {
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
        cgram: str | None = row["cgram"]
        pos = _CGRAM_TO_UPOS.get(cgram.split(":")[0]) if cgram else None
        yield DictEntry(
            word=row["ortho"], phonemes=phonemes, syllabic=syllabic, pos=pos
        )
