# English (`en`)

General American English pronunciation dictionary, in IPA. Built for `paraphone` word/non-word
benchmarks, not as a general-purpose lexicon.

Build: `paraphone-languages build en --source celex_en=/path/to/CELEX2/english`

## Sources

| source | role | where it comes from | licence |
|--------|------|---------------------|---------|
| CMU Pronouncing Dictionary | primary (most words) | downloaded from [cmusphinx/cmudict](https://github.com/cmusphinx/cmudict) (`cmudict.dict`, master) | public domain |
| CELEX2 English | fills gaps + adds syllabification, POS, orthographic syllabification | licensed; you supply the local `CELEX2/english` directory (`epw/`, `eow/`, `esl/`) | licensed (LDC) — never redistributed |

CMU is fetched automatically (cached under `data/cache/`). CELEX is licensed, so it is not in the
repo; pass it at build time with `--source celex_en=…` or set `$CELEX_EN_PATH`.

Recipe order is priority: CMU wins where it has a word, CELEX fills the rest. CMU is General
American. For a British pack, put CELEX first in `recipes/en.yaml`.

## What's in `dict.csv`

About 173,000 words. Columns (tab-separated): `word`, `phonetic`, `syllabic`, `ortho_syllabic`,
`pos`.

- **`phonetic`** — space-separated IPA. From CMU (ARPABET folded to IPA via
  `data/foldings/en/cmu.csv`) for CMU words, otherwise from CELEX.
- **`syllabic`** — syllables joined by `-`, phonemes by space (`b-aʊ-t`). Comes from CELEX. **CMU
  carries no syllabification, and a word's phonemes and syllabification come from the same source,
  so every word CMU has gets an empty `syllabic` field, even when CELEX syllabifies it** (`house`,
  `table`): about 126,000 of the 173,000 entries. The build logs them (`strict_syllables` is off for
  this recipe).
- **`pos`** — one Universal POS tag, from CELEX `esl.cd` word class (the lemma of the CELEX row that
  gave the word, its most frequent wordform; was: joined by word, most frequent
  lemma wins). Nouns, verbs, adjectives etc.; no proper-noun class in CELEX (paraphone fills PROPN
  from a spaCy model, `en_core_web_sm`).
- **`ortho_syllabic`** — hyphen-syllabified spelling, from CELEX `eow.cd`.

Everything is folded to one IPA alphabet. The vowel inventory (syllable nuclei) is in
`data/vowels/en.txt`.

## Notes

- Rhotic (GenAm): CELEX's linking `r*` → `ɹ`, and `ɹ` is used throughout. (Until December 2026
  `r*` → `ə ɹ`, which doubled the schwa of every `@r*`: `moaner` `m oʊ n ə ə ɹ`, 2,735 entries.)
- CELEX `E@` (eə) → `ɛ` (`care`). It used to be split into `ɛ` + `ə`.
- CELEX's centring diphthongs are folded as two vowels (`I@` → `iː ə`, `U@` → `ʊ ə`) to fit the
  GenAm inventory, but CELEX syllabifies them as one nucleus, so ~1,900 CELEX-only entries have a
  syllable with two vowels (`abjured` `ə b-dʒ ʊ ə d`). The build logs them.
- `dict.csv` is wordform-level — inflected forms are separate entries.

