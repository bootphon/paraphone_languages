Phoneme = str
Syllable = list[Phoneme]
# A parsed dictionary entry: word, phonemes, optional syllables, optional UPOS tag
# (syllables None if the source has no syllabic form; pos None if it has no POS).
DictEntry = tuple[str, list[Phoneme], list[Syllable] | None, str | None]


def fmt_syllabic(syllables: list[Syllable]) -> str:
    """Join per-syllable phoneme lists into an "a b-k t" string."""
    return "-".join(" ".join(pho) for pho in syllables)
