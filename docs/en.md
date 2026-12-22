# English (`en`)

General American English pronunciation dictionary, in IPA. Built for `paraphone` word/non-word
benchmarks, not as a general-purpose lexicon.

Build: `paraphone-languages build en --source celex_en=/path/to/CELEX2/english`

## Sources

| source | role | where it comes from | licence |
|--------|------|---------------------|---------|
| CMU Pronouncing Dictionary | phonemes | downloaded from [cmusphinx/cmudict](https://github.com/cmusphinx/cmudict) (`cmudict.dict`, master) | public domain |
| CELEX2 English | which words exist, syllable boundaries, POS, orthographic syllabification | licensed; you supply the local `CELEX2/english` directory (`epw/`, `eow/`, `esl/`) | licensed (LDC) — never redistributed |

CMU is fetched automatically (cached under `data/cache/`). CELEX is licensed, so it is not in the
repo; pass it at build time with `--source celex_en=…` or set `$CELEX_EN_PATH`.

**Only words both dictionaries have are kept.** CMU has no syllabification or POS, and CELEX's
pronunciations are British (`card` `k ɑː d`, no r), so neither can supply a full American entry alone.
What is lost: names and contractions (CMU only), British spellings and rare or hyphenated words
(CELEX only).

## Syllable boundaries

The recipe's `syllables_from: celex_en` projects CELEX's boundaries onto CMU's phonemes
(`src/paraphone_languages/project.py`):

- The k-th CMU vowel is the nucleus of the k-th CELEX syllable. Consonants between two vowels are cut
  where both sides are closest to CELEX's, keeping only onsets CELEX uses: `party` CELEX `p ɑ-t ɪ`, CMU
  `p ɑ ɹ t iː` → `p ɑ ɹ-t iː`.
- A CELEX centring diphthong (ɪə, ʊə) may match two CMU vowels, which get a syllable each: `serious` →
  `s ɪ-ɹ iː-ə s`.
- If CMU's first pronunciation has another number of vowels, its secondary ones are tried
  (`different`: `different(2)`, 241 words). If none fits, the word is dropped (780, e.g. `evening`,
  `immediately`).

## What's in `dict.csv`

About 41,000 words. Columns (tab-separated): `word`, `phonetic`, `syllabic`, `ortho_syllabic`, `pos`.

- **`phonetic`** — space-separated IPA, from CMU (ARPABET folded via `data/foldings/en/cmu.csv`).
- **`syllabic`** — syllables joined by `-`, phonemes by space (`p ɑ ɹ-t iː`). Every entry has one.
- **`pos`** — one Universal POS tag, from CELEX `esl.cd` word class: the lemma of the word's most
  frequent wordform. No proper-noun class in CELEX.
- **`ortho_syllabic`** — hyphen-syllabified spelling, from CELEX `eow.cd`.

The vowel inventory (syllable nuclei) is in `data/vowels/en.txt`.

## Notes

- Rhotic (GenAm), but stressed `ER` is the single vowel `ɜː`, with no `ɹ` (`first` `f ɜː s t`);
  unstressed `ER0` is `ə ɹ`.
- Homographs: the pronunciation is CMU's first one that fits and the POS is CELEX's most frequent one,
  so they can belong to different readings.
- `data/foldings/en/celex.csv` (CELEX folded to the GenAm inventory) is only used to compare consonants
  during the projection.
- `dict.csv` is wordform-level — inflected forms are separate entries.
