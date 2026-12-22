import re
import typing as t
from pathlib import Path

from ..phon import DictEntry
from ..utils import logger
from ._celex import CLASSNUM_TO_UPOS, segment

# German CELEX (gpw.cd field 5, PhonStrsDISC) uses a single-character DISC inventory — every
# character is one phoneme, so segmentation is char-by-char. This is the set actually attested in
# gpw.cd; anything outside it means a malformed row (the word is skipped and logged).
_PHONEMES_DE = set("@trnsl&IEfmkSigbxp=dUWvoazeBhOuNyY)X|+/jJZq~_0{1$c6#wA2^V43")
_SIZES_DE = [1]

# gow.cd WordDia diacritic encoding (from gow/README):
#   "X -> umlaut (diaeresis),  $ -> ß (Eszett),  #X -> acute accent.
_UMLAUT = {"a": "ä", "o": "ö", "u": "ü", "A": "Ä", "O": "Ö", "U": "Ü"}
_ACUTE = {"a": "á", "e": "é", "i": "í", "o": "ó", "u": "ú", "y": "ý"}


def _decode_dia(word: str) -> str:
    """Decode a gow WordDia/WordSylDia string to UTF-8 German orthography."""
    out: list[str] = []
    i = 0
    while i < len(word):
        char = word[i]
        if char == '"' and i + 1 < len(word):
            out.append(_UMLAUT.get(word[i + 1], word[i + 1]))
            i += 2
        elif char == "#" and i + 1 < len(word):
            out.append(_ACUTE.get(word[i + 1], word[i + 1]))
            i += 2
        elif char == "$":
            out.append("ß")
            i += 1
        else:
            out.append(char)
            i += 1
    return "".join(out)


def _gow_maps(path: Path) -> tuple[dict[str, str], dict[str, str]]:
    """IdNum -> (decoded word, decoded `-`-syllabified spelling) from gow.cd."""
    words: dict[str, str] = {}
    ortho: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        row = raw_line.split("\\")
        if len(row) <= 4:
            continue
        idnum = row[0]
        words[idnum] = _decode_dia(row[1])
        ortho[idnum] = _decode_dia(row[4]).replace("=", "-").lower()
    return words, ortho


def _gsl_map(path: Path) -> dict[str, str]:
    """IdNumLemma -> ClassNum from gsl.cd (col 1 = lemma IdNum, col 4 = ClassNum)."""
    lemma_class: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        row = raw_line.split("\\")
        if len(row) > 3:
            lemma_class[row[0]] = row[3]
    return lemma_class


def _phonetic(
    path: Path,
) -> t.Iterator[tuple[str, str, int, list[str], list[list[str]]]]:
    """(IdNum, IdNumLemma, Mann frequency, phonemes, syllables) from gpw.cd (field 5: PhonStrsDISC)."""
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        row = raw_line.split("\\")
        if len(row) <= 4:
            continue
        disc = row[4].replace("'", "").replace('"', "")
        if " " in disc:
            # Multi-word unit (separable-prefix verbs etc.): the phonology holds the parts
            # space-separated. Its components are standalone wordforms already, and the joined
            # spelling can't match a single corpus token — skip quietly instead of failing
            # segmentation on the space.
            continue
        syls_raw = [syl for syl in disc.split("-") if syl]
        try:
            syllables = [segment(syl, _PHONEMES_DE, _SIZES_DE) for syl in syls_raw]
        except ValueError as err:
            logger.warning(f"skipping {row[1]!r}: {err}")
            continue
        phonemes = [pho for syl in syllables for pho in syl]
        mann = int(row[2]) if row[2].isdigit() else 0
        yield row[0], row[3], mann, phonemes, syllables


# DISC vowels (one character each; see data/foldings/de/celex.csv) and the short ones among them.
# Short: a (`&`, `A`), ɛ, ɪ, ɔ, ʊ, ʏ, œ, ʌ, æ.
_VOWELS_DISC = set("&a#AE)eIiO$oUuYy/|@V{WBX12463q~0^c")
_SHORT_DISC = set("&AEIOUY/V{")
_SPELLED_NUCLEUS_RE = re.compile(r"[aeiouyäöü]+")


def reform_spelling(word: str, phonemes: list[str]) -> str | None:
    """The post-1996 spelling of `word` (`ß` -> `ss` after a short vowel), or None if unchanged.

    The vowel before each `ß` is found by position: the k-th spelled nucleus (run of vowel letters)
    is the k-th vowel phoneme. Words where the two counts differ are left alone, so an alignment
    that can't be trusted never produces a spelling. `daß` -> `dass`, `Schloß` -> `Schloss`,
    `läßt` -> `lässt`; `Fuß`, `Straße`, `heißen` keep their `ß` (long vowel or diphthong).
    """
    if "ß" not in word:
        return None
    vowels = [pho for pho in phonemes if pho in _VOWELS_DISC]
    if len(_SPELLED_NUCLEUS_RE.findall(word.lower())) != len(vowels):
        return None
    out: list[str] = []
    for index, char in enumerate(word):
        if char == "ß":
            nucleus = len(_SPELLED_NUCLEUS_RE.findall(word[:index].lower()))
            if nucleus and vowels[nucleus - 1] in _SHORT_DISC:
                out.append("ss")
                continue
        out.append(char)
    reformed = "".join(out)
    return reformed if reformed != word else None


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """German CELEX -> rich entries, most frequent reading of each spelling first.

    Phonology from gpw.cd; the UTF-8 word and orthographic syllabification from gow.cd (joined by
    IdNum, which is shared row-for-row); POS from gsl.cd (joined by IdNumLemma). Rows are sorted by
    their Mannheim frequency, so a homograph keeps its most frequent reading (first entry wins).

    CELEX spells pre-1996 (`daß`, `muß`). Each word whose `ß` follows a short vowel is also
    yielded with its reformed spelling (`dass`, `muss`) and the same phonology, since the corpora
    use both.
    """
    words, ortho = _gow_maps(sources["orthographic"])
    lemma_class = _gsl_map(sources["syntax"])
    rows = sorted(
        _phonetic(sources["phonetic"]), key=lambda row: row[2], reverse=True
    )  # stable: equal frequencies keep the file order
    reformed_count = 0
    for idnum, lemma, _, phonemes, syllables in rows:
        word = words.get(idnum)
        if word is None:
            continue
        entry = DictEntry(
            word=word,
            phonemes=phonemes,
            syllabic=syllables,
            ortho_syllabic=ortho.get(idnum),
            pos=CLASSNUM_TO_UPOS.get(lemma_class.get(lemma, "")),
        )
        yield entry
        reformed = reform_spelling(word, phonemes)
        if reformed is not None:
            reformed_count += 1
            ortho_syllabic = entry.ortho_syllabic
            yield entry._replace(
                word=reformed,
                ortho_syllabic=(
                    ortho_syllabic.replace("ß", "ss")
                    if ortho_syllabic and "ß" not in reformed
                    else None
                ),
            )
    logger.info(f"celex_de: added {reformed_count} reformed spellings (ß -> ss)")
