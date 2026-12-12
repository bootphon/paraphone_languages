import csv
import typing as t
from pathlib import Path

from .phon import DictEntry, Phoneme

FoldingMap = dict[tuple[Phoneme, ...], tuple[Phoneme, ...]]


class Folding:
    """Phoneme folding: greedy longest-match rewrite of a phoneme sequence to a common inventory.

    Build-time counterpart of paraphone's runtime `FoldingCSV.fold` (duplicated to keep the repos
    independent).
    """

    def __init__(self, mapping: FoldingMap) -> None:
        self._mapping = mapping
        by_len: dict[int, set[tuple[Phoneme, ...]]] = {}
        for key in mapping:
            by_len.setdefault(len(key), set()).add(key)
        # longest candidates first
        self._by_len = sorted(by_len.items(), key=lambda kv: kv[0], reverse=True)

    @classmethod
    def from_csv(cls, path: Path) -> "Folding":
        """Load folding rules from a headerless CSV of `orig_phones,ipa_phones` (space-separated)."""
        mapping: FoldingMap = {}
        with path.open(newline="") as folding_file:
            reader = csv.reader(folding_file)
            next(reader, None)  # header: phon_<src>,phon_ipa
            for row in reader:
                if len(row) < 2:
                    continue
                orig = tuple(row[0].split(" "))
                ipa = tuple(pho for pho in row[1].split(" ") if pho != "")
                mapping[orig] = ipa
        return cls(mapping)

    def fold(self, phones: list[Phoneme]) -> list[Phoneme]:
        """Fold a phoneme sequence.

        Raises:
            ValueError: if a prefix of the sequence matches no folding rule.
        """
        remaining = list(phones)
        folded: list[Phoneme] = []
        while remaining:
            for size, candidates in self._by_len:
                head = tuple(remaining[:size])
                if head in candidates:
                    folded.extend(self._mapping[head])
                    remaining = remaining[size:]
                    break
            else:
                raise ValueError(f"cannot fold {phones}, stuck at {remaining}")
        return folded


def compute_onsets(
    entries: t.Iterable[DictEntry], vowels: set[Phoneme]
) -> set[tuple[Phoneme, ...]]:
    """Collect syllable onsets: every leading consonant cluster plus each consonant on its own."""
    onsets: set[tuple[Phoneme, ...]] = set()
    consonants: set[Phoneme] = set()
    for entry in entries:
        phonemes = entry.phonemes or []
        consonants.update(pho for pho in phonemes if pho not in vowels)
        onset: list[Phoneme] = []
        for pho in phonemes:
            if pho in vowels:
                break
            onset.append(pho)
        if onset:
            onsets.add(tuple(onset))
    onsets.update((consonant,) for consonant in consonants)
    return onsets
