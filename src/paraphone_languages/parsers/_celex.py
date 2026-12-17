# Shared CELEX helpers used by the per-language parsers (celex_en, celex_de).


# CELEX ClassNum -> Universal POS. Verified against col 4 of BOTH English esl.cd and German gsl.cd
# (same legend): 1=NOUN 2=ADJ 3=NUM 4=VERB 5=DET 6=PRON 7=ADV 8=ADP 9=CCONJ 10=INTJ. 11-15
# (contracted / rare) are left unmapped; CELEX has no proper-noun class, so PROPN comes from the
# spaCy map.
CLASSNUM_TO_UPOS: dict[str, str] = {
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


def segment(form: str, phonemes: set[str], sizes: list[int]) -> list[str]:
    """Greedy longest-match segmentation of a concatenated DISC form into phonemes.

    `phonemes`/`sizes` are the caller's per-language DISC inventory (English: multi-char tokens
    like "tS"; German: single-char).

    Raises:
        ValueError: if a prefix matches no known phoneme.
    """
    original = form
    result: list[str] = []
    while form:
        for size in sizes:
            head = form[:size]
            if head in phonemes:
                result.append(head)
                form = form[size:]
                break
        else:
            raise ValueError(
                f"cannot segment CELEX phones in {original!r}, stuck at {form!r}"
            )
    return result
