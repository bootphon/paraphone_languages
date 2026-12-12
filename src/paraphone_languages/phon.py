import typing as t

Phoneme = str
Syllable = list[Phoneme]


class DictEntry(t.NamedTuple):
    """One source's data for a word.

    Phonetic sources fill `phonemes` (+ `syllabic`, a syllabification OF those phonemes). Any
    source may also carry the word-level `ortho_syllabic` (hyphen-syllabified spelling) and `pos`
    (UPOS). Fields the source doesn't provide are None.
    """

    word: str
    phonemes: list[Phoneme] | None = None
    syllabic: list[Syllable] | None = None
    ortho_syllabic: str | None = None
    pos: str | None = None


def fmt_syllabic(syllables: list[Syllable]) -> str:
    """Join per-syllable phoneme lists into an "a b-k t" string."""
    return "-".join(" ".join(pho) for pho in syllables)
