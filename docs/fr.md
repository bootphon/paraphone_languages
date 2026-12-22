# French (`fr`)

France French pronunciation dictionary, in IPA. Built for `paraphone` word/non-word benchmarks,
not as a general-purpose lexicon.

Build: `paraphone-languages build fr --source lexique4=/path/to/Lexique4.15.txt`

## Source

| source | role | where it comes from | licence |
|--------|------|---------------------|---------|
| Lexique 4.15 | only source: pronunciation, syllabification, word class | [lexique.org](https://www.lexique.org/databases/Lexique/Lexique415.zip) (zip: unpack it and pass `Lexique4.15.txt`, or set `$LEXIQUE4_PATH`) | CC BY-SA 4.0 |

Single source, so pronunciation, syllabification and POS always come from the same Lexique row.
Lexique has one row per reading of a spelling (`est`: the verb /e/ and the noun /ɛst/); the
parser sorts rows by `10_FreqMot`, so each word keeps its most frequent reading.

The old sources are still in the repo but no longer merged: Lexique 3.83 (parser `lexique`),
cmu_fr (no syllabification) and the INSEE name lists (no pronunciation).

## What's in `dict.csv`

About 171,000 words. Columns (tab-separated): `word`, `phonetic`, `syllabic`, `ortho_syllabic`,
`pos`.

- **`phonetic`** — space-separated IPA, folded from Lexique's one-character notation
  (`data/foldings/fr/lexique.csv`).
- **`syllabic`** — syllables joined by `-` (`a-k a-p ɛ-l a`), from Lexique's `25_SyllPhono`.
  Every entry has one; the build drops the few whose syllables don't each have one vowel
  (`strict_syllables`), mostly interjections (`brrr`) and elided letters (`c'`).
- **`pos`** — one Universal POS tag from Lexique's `cgram`: `ADJ:num` → `NUM`,
  `ADJ:pos`/`dem`/`ind`/`int` → `DET`, then the base category (`NOM` → `NOUN`, `PRO` → `PRON`…).
- **`ortho_syllabic`** — empty: Lexique 4 ships no orthographic syllabification.

Vowel inventory (syllable nuclei): `data/vowels/fr.txt`.

## Phonology decisions worth knowing

- `ɥ` (Lexique `8`) is a glide, like `j` and `w`: `lui` → `l ɥ i`, `nuage` → `n ɥ a ʒ`.
  (Before December 2026 the folding turned `8 i` into `ɥ`, dropping the vowel, and `8` before
  other vowels into the vowel `y`.)
- Merged contrasts: `ɔ` → `o`, `œ̃` → `ɛ̃`. `ɲ` is the single phone `nj`, `ŋ` is `n ɡ`, Spanish
  `x` is `ʁ`.
- Rows with symbols outside the folding (a few Lexique typos: `c`, `r`, `K`, `ç`) are skipped
  and logged.

## What Lexique 4 lacks compared with Lexique 3

Lexique 4's word list comes from film subtitles, and some written forms are gone: mostly
literary verb forms (passé simple, imperfect subjunctive: `aperçût`, `demeurâmes`, `manquât`).
On 300 h of MLS + VoxPopuli French transcripts they were 0.11% of tokens. It has no bare `qu`
(only `qu'`).

## Notes

- France French, as transcribed by Lexique.
- `dict.csv` is wordform-level — inflected forms are separate entries.
