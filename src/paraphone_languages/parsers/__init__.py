import typing as t
from pathlib import Path

from ..phon import DictEntry
from . import celex_de, celex_en, cmu, insee, lexique, lexique4, unidic

# Each parser takes a mapping of resolved source files (by role) and yields dict entries.
Parser = t.Callable[[dict[str, Path]], t.Iterator[DictEntry]]

PARSERS: dict[str, Parser] = {
    "cmu": cmu.parse,
    "celex_en": celex_en.parse,
    "celex_de": celex_de.parse,
    "lexique": lexique.parse,
    "lexique4": lexique4.parse,
    "insee": insee.parse,
    "unidic": unidic.parse,
}
