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
  carries no syllabification, so words only CMU knows have an empty `syllabic` field** — this is a
  large share of the dictionary (e.g. the apostrophe-forms `'bout`, `'cause`).
- **`pos`** — one Universal POS tag, from CELEX `esl.cd` word class (joined by word, most frequent
  lemma wins). Nouns, verbs, adjectives etc.; no proper-noun class in CELEX (paraphone fills PROPN
  from a spaCy model, `en_core_web_sm`).
- **`ortho_syllabic`** — hyphen-syllabified spelling, from CELEX `eow.cd`.

Everything is folded to one IPA alphabet. The vowel inventory (syllable nuclei) is in
`data/vowels/en.txt`.

## Notes

- Rhotic (GenAm): `r*` → `ə ɹ`, and `ɹ` is used throughout.
- `dict.csv` is wordform-level — inflected forms are separate entries.
