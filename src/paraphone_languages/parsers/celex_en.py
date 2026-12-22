import re
import typing as t
from pathlib import Path

from ..phon import DictEntry
from ..utils import logger
from ._celex import CLASSNUM_TO_UPOS, segment

# CELEX2 (english epw) DISC phoneme inventory, used to segment the bracketed phonemic form.
_PHONEMES = {
    "3:",
    "@",
    "@U",
    "A:",
    "A~:",
    "D",
    "E",
    "E@",  # eə (`care` [kE@r*]); without it the parser split it into E + @, two vowels
    "I",
    "I@",
    "N",
    "O:",
    "OI",
    "O~:",
    "O",
    "S",
    "T",
    "U",
    "U@",
    "&",
    "&~:",
    "&~",
    "V",
    "Z",
    "aI",
    "aU",
    "b",
    "d",
    "dZ",
    "eI",
    "f",
    "g",
    "h",
    "i:",
    "j",
    "k",
    "l",
    "m",
    "n",
    "p",
    "r",
    "r*",
    "s",
    "t",
    "tS",
    "u:",
    "v",
    "w",
    "x",
    "z",
    # syllabic consonants: CELEX marks them with a trailing comma; the fold expands
    # them to schwa+consonant (e.g. "n," -> "ə n"), so they must survive as tokens.
    "N,",
    "n,",
    "m,",
    "l,",
}
_PHONEME_SIZES = sorted({len(pho) for pho in _PHONEMES}, reverse=True)
_PHON_GROUP_RE = re.compile(r"\[(.+?)\]")


def _phonetic(
    path: Path,
) -> t.Iterator[tuple[str, int, str, list[str], list[list[str]]]]:
    """(word, Cob frequency, lemma IdNum, phonemes, syllables) from epw.cd.

    Columns: 1 word, 2 Cob, 3 IdNumLemma, 8 bracketed phonemic form (first pronunciation).
    """
    text = path.read_text(encoding="utf-8", errors="replace")
    for raw_line in text.splitlines():
        row = raw_line.strip().split("\\")
        if len(row) <= 8:
            continue
        groups = _PHON_GROUP_RE.findall(row[8])
        try:
            syllables = [segment(group, _PHONEMES, _PHONEME_SIZES) for group in groups]
        except ValueError as err:
            logger.warning(f"skipping {row[1]!r}: {err}")
            continue
        cob = int(row[2]) if row[2].isdigit() else 0
        yield row[1], cob, row[3], [pho for syl in syllables for pho in syl], syllables


def _ortho_map(path: Path) -> dict[str, str]:
    """word -> hyphen-syllabified spelling from eow.cd (first spelling wins)."""
    ortho: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        row = raw_line.split("\\")
        if len(row) <= 8:
            continue
        ortho.setdefault(row[1].lower(), row[8].lower())
    return ortho


def _lemma_classes(syntax_path: Path) -> dict[str, str]:
    """Lemma IdNum -> ClassNum from esl.cd."""
    lemma_class: dict[str, str] = {}
    for line in syntax_path.read_text(encoding="utf-8", errors="replace").splitlines():
        row = line.split("\\")
        if len(row) > 3:
            lemma_class[row[0]] = row[3]
    return lemma_class


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """CELEX English -> rich entries (phonetic from epw; ortho + POS joined by word from eow/esl).

    Rows are sorted by their COBUILD frequency, so a spelling with several wordforms (`lead` the
    verb and the metal) keeps its most frequent one (the first entry of a word wins). The POS is
    that row's lemma class, so pronunciation and POS come from the same wordform.
    """
    ortho = _ortho_map(sources["orthographic"])
    lemma_class = _lemma_classes(sources["syntax"])
    rows = sorted(
        _phonetic(sources["phonetic"]), key=lambda row: row[1], reverse=True
    )  # stable: equal frequencies keep the file order
    for word, _, lemma, phonemes, syllables in rows:
        key = word.lower()
        yield DictEntry(
            word=word,
            phonemes=phonemes,
            syllabic=syllables,
            ortho_syllabic=ortho.get(key),
            pos=CLASSNUM_TO_UPOS.get(lemma_class.get(lemma, "")),
        )
