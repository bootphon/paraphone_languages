import csv
import typing as t
from pathlib import Path

from ..phon import DictEntry
from ..utils import logger

# --- Kana -> phonemic mora tables (Kunrei-style; ported from the tested handoff converter) ---
_VOWELS = "aiueo"
_ROWS: dict[str, str] = {
    "": "アイウエオ",
    "k": "カキクケコ",
    "g": "ガギグゲゴ",
    "s": "サシスセソ",
    "z": "ザジズゼゾ",
    "t": "タチツテト",
    "d": "ダ__デド",
    "n": "ナニヌネノ",
    "h": "ハヒフヘホ",
    "b": "バビブベボ",
    "p": "パピプペポ",
    "m": "マミムメモ",
    "r": "ラリルレロ",
}
_KANA2MORA: dict[str, tuple[str, str]] = {}
for _onset, _row in _ROWS.items():
    for _kana, _vowel in zip(_row, _VOWELS, strict=True):
        if _kana != "_":
            _KANA2MORA[_kana] = (_onset, _vowel)
_KANA2MORA |= {
    "ヤ": ("y", "a"),
    "ユ": ("y", "u"),
    "ヨ": ("y", "o"),
    "ワ": ("w", "a"),
    "ヲ": ("", "o"),
    "ヂ": ("z", "i"),
    "ヅ": ("z", "u"),
}
# Palatalised (yoon): キャ -> ky + a
for _base in "キギシジチヂニヒビピミリ":
    _o = _KANA2MORA[_base][0]
    for _small, _vowel in zip("ャュョ", "auo", strict=True):
        _KANA2MORA[_base + _small] = (_o + "y", _vowel)

_SMALL_KANA = set("ャュョァィゥェォヮ")
_SPECIAL = {"ン": "N", "ッ": "Q", "ー": ":"}

# UniDic pos1 -> Universal POS. Affixes (接頭辞/接尾辞) and 空白 are intentionally unmapped (-> None):
# they are not standalone words and drop out of the content-word filters anyway. Proper nouns are
# pos1=名詞 here (PROPN is a pos2 distinction handled at tokenise time), so they map to NOUN.
_POS1_TO_UPOS: dict[str, str] = {
    "名詞": "NOUN",
    "動詞": "VERB",
    "形容詞": "ADJ",
    "形状詞": "ADJ",
    "副詞": "ADV",
    "連体詞": "DET",
    "代名詞": "PRON",
    "接続詞": "CCONJ",
    "助詞": "ADP",
    "助動詞": "AUX",
    "感動詞": "INTJ",
    "補助記号": "PUNCT",
    "記号": "SYM",
}


class _UnsupportedKanaError(ValueError):
    """Kana outside the native inventory (loanword sounds such as ティ, ファ, ヴ)."""


def _to_morae(pron: str) -> list[str]:
    """Split katakana into morae; small kana (ャ, ィ …) merge with the previous one."""
    morae: list[str] = []
    for char in pron:
        if char in _SMALL_KANA and morae:
            morae[-1] += char
        else:
            morae.append(char)
    return morae


def _syllabify(pron: str) -> list[list[str]]:
    """Katakana `pron` -> syllables, each a phoneme list [onset?, nucleus, coda?].

    Raises:
        _UnsupportedKanaError: loanword-only / unknown kana.
        ValueError: impossible sequences (word-initial ン/ッ/ー, ー after a coda, …).
    """
    sylls: list[tuple[str, str, str]] = []  # (onset, nucleus, coda)
    for mora in _to_morae(pron):
        if mora in _SPECIAL:
            if not sylls:
                raise ValueError(f"{pron!r}: starts with {mora}")
            onset, nucleus, coda = sylls[-1]
            if coda or (_SPECIAL[mora] == ":" and nucleus.endswith(":")):
                raise ValueError(f"{pron!r}: unexpected {mora}")
            if _SPECIAL[mora] == ":":
                sylls[-1] = (onset, nucleus + ":", coda)
            else:
                sylls[-1] = (onset, nucleus, _SPECIAL[mora])
            continue
        if mora not in _KANA2MORA:
            raise _UnsupportedKanaError(f"{pron!r}: unsupported kana {mora!r}")
        onset, vowel = _KANA2MORA[mora]
        sylls.append((onset, vowel, ""))
    return [[tok for tok in syl if tok] for syl in sylls]


def parse(sources: dict[str, Path]) -> t.Iterator[DictEntry]:
    """UniDic lex.csv -> one entry per reading (word = pronBase katakana; phones from kana rules).

    Item identity is the reading (Option A): homophones (橋/端/箸 -> ハシ) collapse to one entry;
    heteronyms (端 -> ハシ vs タン) stay distinct. POS is the first-seen lemma's for that reading.
    """
    seen: set[str] = set()  # keyed by the reading (pronBase)
    emitted = 0
    dropped = 0
    with sources["lexicon"].open(encoding="utf-8", newline="") as handle:
        for row in csv.reader(handle):
            if len(row) < 33:
                continue
            pron_base = row[15]
            if not pron_base or pron_base == "*":
                continue
            if pron_base in seen:
                continue
            seen.add(pron_base)
            try:
                syllables = _syllabify(pron_base)
            except ValueError as err:
                logger.debug(f"unidic: skipping {pron_base!r}: {err}")
                dropped += 1
                continue
            emitted += 1
            yield DictEntry(
                word=pron_base,
                phonemes=[pho for syl in syllables for pho in syl],
                syllabic=syllables,
                pos=_POS1_TO_UPOS.get(row[4]),
            )
    logger.info(
        f"unidic: {emitted} readings, {dropped} dropped (loanword/unsupported kana)"
    )
