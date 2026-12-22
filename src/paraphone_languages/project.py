"""Project one dictionary's syllable boundaries onto another's phonemes (en: CELEX onto CMU)."""

import itertools
import typing as t

from .phon import DictEntry, Phoneme, Syllable


def _split_at_vowels(
    phonemes: list[Phoneme], vowels: set[Phoneme]
) -> tuple[list[Phoneme], list[list[Phoneme]]]:
    """(vowels, consonant clusters around them): `len(clusters) == len(vowels) + 1`."""
    nuclei: list[Phoneme] = []
    clusters: list[list[Phoneme]] = [[]]
    for pho in phonemes:
        if pho in vowels:
            nuclei.append(pho)
            clusters.append([])
        else:
            clusters[-1].append(pho)
    return nuclei, clusters


def _edit_distance(a: list[Phoneme], b: list[Phoneme]) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        diagonal, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            diagonal, row[j] = (
                row[j],
                min(row[j] + 1, row[j - 1] + 1, diagonal + (x != y)),
            )
    return row[-1]


def _margins(
    syllable: Syllable, vowels: set[Phoneme]
) -> tuple[Syllable, int, Syllable]:
    """(onset, number of vowels, coda) of a syllable."""
    nuclei, clusters = _split_at_vowels(syllable, vowels)
    return clusters[0], len(nuclei), clusters[-1]


def syllable_onsets(
    entries: t.Iterable[DictEntry], vowels: set[Phoneme]
) -> set[tuple[Phoneme, ...]]:
    """Every onset (including the empty one) used by the syllables of `entries`."""
    onsets: set[tuple[Phoneme, ...]] = {()}
    for entry in entries:
        for syllable in entry.syllabic or []:
            onsets.add(tuple(_margins(syllable, vowels)[0]))
    return onsets


def project_syllables(
    phonemes: list[Phoneme],
    reference: list[Syllable],
    vowels: set[Phoneme],
    onsets: set[tuple[Phoneme, ...]],
) -> list[Syllable] | None:
    """Syllabify `phonemes` like `reference`, another transcription of the same word.

    The k-th vowel of `phonemes` is the k-th nucleus of `reference`. Each consonant cluster between
    two vowels is cut where the two halves are closest (edit distance) to the reference's coda and
    onset, among the cuts that leave a known onset; ties give the longest onset. So a consonant the
    reference lacks goes where it can: `p ɑ ɹ t iː` + `p ɑ-t ɪ` -> `p ɑ ɹ-t iː`.

    A reference syllable with two vowels is a centring diphthong (CELEX ɪə, ʊə). It matches one
    vowel, or two adjacent ones, which then get a syllable each: `s ɪ ɹ iː ə s` + `s iː ə-ɹ iː ə s`
    -> `s ɪ-ɹ iː-ə s`.

    Returns None if the vowels can't be matched one to one.
    """
    nuclei, clusters = _split_at_vowels(phonemes, vowels)
    margins = [_margins(syllable, vowels) for syllable in reference]
    if not nuclei or any(count == 0 for _, count, _ in margins):
        return None
    diphthongs = [i for i, (_, count, _) in enumerate(margins) if count == 2]
    missing = len(nuclei) - len(margins)
    if missing < 0 or missing > len(diphthongs):
        return None

    best: tuple[int, list[Syllable]] | None = None
    for split in itertools.combinations(diphthongs, missing):
        # (coda, onset) of the reference at each boundary; None inside a split diphthong
        boundaries: list[tuple[Syllable, Syllable] | None] = []
        for i, (onset, _, _) in enumerate(margins):
            if i:
                boundaries.append((margins[i - 1][2], onset))
            if i in split:
                boundaries.append(None)
        cost = 0
        syllables: list[Syllable] = [[*clusters[0], nuclei[0]]]
        for boundary, cluster, nucleus in zip(boundaries, clusters[1:-1], nuclei[1:]):
            if boundary is None:
                if cluster:
                    break  # not a hiatus: this diphthong isn't the one to split
                cut = 0
            else:
                coda, onset = boundary
                distance, cut = min(
                    (
                        _edit_distance(coda, cluster[:k])
                        + _edit_distance(onset, cluster[k:]),
                        k,
                    )
                    for k in range(len(cluster) + 1)
                    if tuple(cluster[k:]) in onsets
                )
                cost += distance
            syllables[-1].extend(cluster[:cut])
            syllables.append([*cluster[cut:], nucleus])
        else:
            syllables[-1].extend(clusters[-1])
            if best is None or cost < best[0]:
                best = cost, syllables
    return None if best is None else best[1]
