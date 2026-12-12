import re
import typing as t
from pathlib import Path

from ..phon import DictEntry
from ..utils import logger

# CELEX2 (english) DISC phoneme inventory, used to segment the bracketed phonemic form.
_PHONEMES = {
    # ... unchanged from the current file (incl. the "N," "n," "m," "l," syllabic consonants) ...
}
_PHONEME_SIZES = sorted({len(pho) for pho in _PHONEMES}, reverse=True)
_PHON_GROUP_RE = re.compile(r"\[(.+?)\]")

# CELEX English ClassNum -> Universal POS (verified against esl.cd col 4). 11-15 (contracted /
# rare) are left unmapped; CELEX has no proper-noun class, so PROPN comes from the spaCy map.
_CLASSNUM_TO_UPOS: dict[str, str] = {
    "1": "NOUN",
    "2": "ADJ",
    "3": "NUM",
    "4": "VERB",
    "5": "DET",
    "6": "PRON",
    "7": "ADV",
    "8": "ADP",
    "9": "CCONJ",
    "10": "INTJ",
}


def _celex_file(sources: dict[str, Path], filename: str) -> Path:
    """Locate a CELEX `.cd` file by name under the provided english/ dir (any layout)."""
    root = sources["main"]
    matches = sorted(root.rglob(filename))
    if not matches:
        raise FileNotFoundError(f"{filename!r} not found under CELEX dir {root}")
    return matches[0]


def _segment(form: str) -> list[str]:
    """Greedy longest-match segmentation of a concatenated phonemic form into DISC phonemes.

    Raises:
        ValueError: if a prefix matches no known phoneme.
    """
    original = form
    phonemes: list[str] = []
    while form:
        for size in _PHONEME_SIZES:
            head = form[:size]
            if head in _PHONEMES:
                phonemes.append(head)
                form = form[size:]
                break
        else:
            raise ValueError(
                f"cannot segment CELEX phones in {original!r}, stuck at {form!r}"
            )
    return phonemes


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """Phonetic dict from `epw.cd` (backslash-separated; col 1 word, col 8 bracketed phon form).

    Syllabic consonants (`n,` `l,` `m,` `N,`) are kept so the folding expands them to
    schwa+consonant. An entry whose phon form can't be segmented is skipped with a warning.
    """
    text = _celex_file(sources, "epw.cd").read_text(encoding="utf-8", errors="replace")
    for raw_line in text.splitlines():
        row = raw_line.strip().split("\\")
        if len(row) <= 8:
            continue
        groups = _PHON_GROUP_RE.findall(row[8])
        try:
            syllables = [_segment(group) for group in groups]
        except ValueError as err:
            logger.warning(f"skipping {row[1]!r}: {err}")
            continue
        phonemes = [pho for syllable in syllables for pho in syllable]
        yield row[1], phonemes, syllables, None  # POS joined separately (parse_pos)


def parse_orthographic(sources: dict[str, Path]) -> t.Iterator[tuple[str, str]]:
    """word -> hyphen-syllabified spelling from `eow.cd` (col 1 word, col 8 syllabification)."""
    text = _celex_file(sources, "eow.cd").read_text(encoding="utf-8", errors="replace")
    for raw_line in text.splitlines():
        row = raw_line.split("\\")
        if len(row) <= 8:
            continue
        yield row[1], row[8]


def parse_pos(sources: dict[str, Path]) -> dict[str, str]:
    """word -> UPOS: `esl.cd` (IdNum -> ClassNum) joined to `eow.cd` (word -> IdNumLemma).

    A word with several lemma readings takes the class of its highest-frequency (Cob) wordform.
    """
    lemma_class: dict[str, str] = {}
    esl = _celex_file(sources, "esl.cd").read_text(encoding="utf-8", errors="replace")
    for line in esl.splitlines():
        row = line.split("\\")
        if len(row) > 3:
            lemma_class[row[0]] = row[3]  # IdNum -> ClassNum

    best: dict[str, tuple[int, str]] = {}  # word -> (cob, classnum)
    eow = _celex_file(sources, "eow.cd").read_text(encoding="utf-8", errors="replace")
    for line in eow.splitlines():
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
        word: _CLASSNUM_TO_UPOS[classnum]
        for word, (_, classnum) in best.items()
        if classnum in _CLASSNUM_TO_UPOS
    }
