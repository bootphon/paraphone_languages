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


def write_dict(
    path: Path,
    entries: t.Iterable[DictEntry],
    ortho: dict[str, str],
    pos_map: dict[str, str],
) -> int:
    """Write a `word\\tphonetic\\tsyllabic\\tortho_syllabic\\tpos` TSV; ortho/pos joined by word.

    A source that supplies POS inline (Lexique) wins; otherwise `pos_map` (CELEX) fills it.
    """
    rows = [
        {
            "word": word,
            "phonetic": " ".join(phonemes),
            "syllabic": fmt_syllabic(syllables) if syllables else "",
            "ortho_syllabic": ortho.get(word, ""),
            "pos": pos or pos_map.get(word, ""),
        }
        for word, phonemes, syllables, pos in entries
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows, schema=DICT_SCHEMA).write_csv(path, separator="\t")
    return len(rows)
