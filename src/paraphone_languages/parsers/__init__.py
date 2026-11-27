import typing as t
from pathlib import Path

from ..phon import DictEntry
from . import celex, cmu, insee, lexique

# Each parser takes a mapping of resolved source files (by role) and yields dict entries.
Parser = t.Callable[[dict[str, Path]], t.Iterator[DictEntry]]

PARSERS: dict[str, Parser] = {
    "cmu": cmu.parse,
    "celex": celex.parse,
    "lexique": lexique.parse,
    "insee": insee.parse,
}
