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


def _phonetic(path: Path) -> t.Iterator[tuple[str, list[str], list[list[str]]]]:
    """(word, phonemes, syllables) from epw.cd (col 1 word, col 8 bracketed phon form)."""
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
        yield row[1], [pho for syl in syllables for pho in syl], syllables


def _ortho_map(path: Path) -> dict[str, str]:
    """word -> hyphen-syllabified spelling from eow.cd (first spelling wins)."""
    ortho: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        row = raw_line.split("\\")
        if len(row) <= 8:
            continue
        ortho.setdefault(row[1].lower(), row[8].lower())
    return ortho


def _pos_map(syntax_path: Path, ortho_path: Path) -> dict[str, str]:
    """word -> UPOS: esl.cd (IdNum -> ClassNum) joined to eow.cd (word -> IdNumLemma, max Cob)."""
    lemma_class: dict[str, str] = {}
    for line in syntax_path.read_text(encoding="utf-8", errors="replace").splitlines():
        row = line.split("\\")
        if len(row) > 3:
            lemma_class[row[0]] = row[3]
    best: dict[str, tuple[int, str]] = {}
    for line in ortho_path.read_text(encoding="utf-8", errors="replace").splitlines():
        row = line.split("\\")
        if len(row) <= 3:
            continue
        word, cob, lemma = row[1].lower(), row[2], row[3]
        classnum = lemma_class.get(lemma)
        if classnum is None:
            continue
        cob_value = int(cob) if cob.isdigit() else 0
        if word not in best or cob_value > best[word][0]:
            best[word] = (cob_value, classnum)
    return {
        word: CLASSNUM_TO_UPOS[classnum]
        for word, (_, classnum) in best.items()
        if classnum in CLASSNUM_TO_UPOS
    }


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """CELEX English -> rich entries (phonetic from epw; ortho + POS joined by word from eow/esl)."""
    ortho = _ortho_map(sources["orthographic"])
    pos = _pos_map(sources["syntax"], sources["orthographic"])
    for word, phonemes, syllables in _phonetic(sources["phonetic"]):
        key = word.lower()
        yield DictEntry(
            word=word,
            phonemes=phonemes,
            syllabic=syllables,
            ortho_syllabic=ortho.get(key),
            pos=pos.get(key),
        )
