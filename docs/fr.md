# French (`fr`)

France French pronunciation dictionary, in IPA. Built for `paraphone` word/non-word benchmarks,
not as a general-purpose lexicon.

Build: `paraphone-languages build fr` (no licensed data; needs network to fetch Lexique)

## Sources

| source | role | where it comes from | licence |
|--------|------|---------------------|---------|
| Lexique 3.83 | primary; carries syllabification and word class | downloaded from [lexique.org](http://www.lexique.org/databases/Lexique383/Lexique383.tsv) | open (CC-BY-SA-like; see lexique.org) |
| cmu_fr | fills gaps (no syllabification) | committed in the repo (`data/sources/cmu_fr.txt`) | redistributable |
| INSEE first/last names | **not currently merged** | committed (`data/sources/insee_*.csv`) | open (INSEE) |

Lexique is fetched automatically (cached under `data/cache/`). The other two are in the repo.

Recipe order is priority: Lexique wins, cmu_fr fills words Lexique lacks. The INSEE name lists are
present but **excluded from the phonetic dictionary** for now — they are word-only (no
pronunciation) and are waiting on a word-list use in paraphone. They do not affect `dict.csv`.

## What's in `dict.csv`

About 146,000 words. Columns (tab-separated): `word`, `phonetic`, `syllabic`, `ortho_syllabic`,
`pos`.

- **`phonetic`** — space-separated IPA. From Lexique (folded via `data/foldings/fr/lexique.csv`),
  cmu_fr (folded via `fr/cmu.csv`) for the rest.
- **`syllabic`** — syllables joined by `-` (`a-k a-p ɛ-l a`). From Lexique. cmu_fr has no
  syllabification, so cmu_fr-only words have an empty `syllabic`.
- **`pos`** — one Universal POS tag, mapped from Lexique's `cgram` category. paraphone fills gaps
  with a spaCy model (`fr_core_news_sm`).
- **`ortho_syllabic`** — empty for French. Neither source ships an orthographic syllabification,
  and the recipe has no orthographic path, so this column is not populated.

Vowel inventory (syllable nuclei): `data/vowels/fr.txt`.

## Notes

- France French, as transcribed by Lexique.
- `dict.csv` is wordform-level — inflected forms are separate entries.
