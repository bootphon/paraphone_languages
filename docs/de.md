# German (`de`)

Standard German pronunciation dictionary, in IPA. Built for `paraphone` word/non-word benchmarks,
not as a general-purpose lexicon. This is the largest pack, because CELEX German is wordform-level
(every inflected form is its own entry).

Build: `paraphone-languages build de --source celex_de=/path/to/CELEX2/german`

## Source

| source | role | where it comes from | licence |
|--------|------|---------------------|---------|
| CELEX2 German | only source: phonology, syllabification, POS, orthographic syllabification | licensed; you supply the local `CELEX2/german` directory (`gpw/`, `gow/`, `gsl/`) | licensed (LDC) — never redistributed |

CELEX is licensed, so it is not in the repo; pass it with `--source celex_de=…` or set
`$CELEX_DE_PATH`.

Single source, so pronunciation, syllabification and POS always come from the same CELEX row.
Rows are sorted by their Mannheim frequency, so a spelling with several readings keeps its most
frequent one (`kosten` → `k ɔ s t ə n`, "to cost", not "to taste").

**Post-1996 spellings.** CELEX spells pre-reform (`daß`, `muß`, `Schluß`). For each word whose `ß`
follows a short vowel, the parser also adds the reformed spelling with the same phonology, POS and
syllabification (`dass`, `muss`, `schluss`; about 2,800 words). Long vowels and diphthongs keep
`ß` (`Fuß`, `Straße`, `heißen`). The vowel is read from the phonology, not guessed from the
spelling; checked against WikiPron's modern spellings: none of the generated forms is one WikiPron
spells with `ß`.

WikiPron (`data/sources/wikipron_deu_latn_broad_filtered.tsv`) is still in the repo but no longer
merged: its entries had no syllabification or POS.

## How CELEX German is read

CELEX German splits across three files, which the `celex_de` parser joins:

- **`gpw/gpw.cd`** (phonology wordforms) — the pronunciation, in CELEX's DISC alphabet, with stress
  (`'`) and syllable (`-`) marks. This is the source of `phonetic` and `syllabic`.
- **`gow/gow.cd`** (orthography wordforms) — the *real* spelling, with umlauts and ß. This matters:
  gpw's own spelling writes umlauts as `ae/oe/ue`, which is ambiguous (`ueber` = über, but the `ue`
  in `aktuell` is two separate sounds). gow encodes them unambiguously (`"a`=ä, `"o`=ö, `"u`=ü,
  `$`=ß), and gpw and gow line up row for row, so the word is taken from gow and the pronunciation
  from gpw.
- **`gsl/gsl.cd`** (syntax lemmas) — the word class, giving `pos`.

## What's in `dict.csv`

About 314,000 words. Columns (tab-separated): `word`, `phonetic`, `syllabic`, `ortho_syllabic`,
`pos`.

- **`phonetic`** — space-separated IPA, folded from CELEX DISC (`data/foldings/de/celex.csv`).
  Example: *über* → `yː b ə ʁ`.
- **`syllabic`** — syllables joined by `-`. From CELEX; every entry has one (`strict_syllables`
  drops the 6 forms of *royal*, whose CELEX syllable `j` has no vowel).
- **`pos`** — one Universal POS tag from CELEX `gsl.cd` word class, for the row's own lemma.
- **`ortho_syllabic`** — hyphen-syllabified spelling, from CELEX `gow.cd` (*über* → `ü-ber`).

Vowel inventory (syllable nuclei): `data/vowels/de.txt`.

## Phonology decisions worth knowing

These are choices made in the foldings so wuggy has clean nuclei (the WikiPron points describe `de/wikipron.csv`, kept for the old two-source recipe):

- **r** is `ʁ` everywhere, including coda/vocalised r — WikiPron's `ɐ̯` (as in *Uhr*) is folded to
  `ʁ` to match CELEX.
- **Affricates** are single tokens, no tie bars: `ts`, `pf`, `tʃ`, `dʒ`.
- **Diphthongs** are single tokens: `aɪ`, `aʊ`, `ɔʏ`. WikiPron writes them as two symbols
  (`a ɪ̯` …); the folding recombines them.
- **Syllabic consonants** are written as schwa + consonant (`ə n`, `ə l` …), matching how CELEX
  spells them.
- **Glottal stop** (`ʔ`) is dropped (CELEX doesn't mark it).
- WikiPron's Swiss/Austrian/dialectal allophones (`ç`/`x` variants, aspirated stops, etc.) are
  folded to the nearest Standard German phoneme.

## Known limitations

- **Multi-word units are dropped** — CELEX includes separable-prefix verb forms whose pronunciation
  holds the parts separately (e.g. *baut ab*). There are ~44,000 of these; they're skipped because
  the joined spelling can't match a single corpus token, and their components are already in the
  dictionary on their own.
- The **espeak folding** (`de/phonemizer.csv`) and the **orthographic grapheme config** in
  `recipes/de.yaml` are reasonable first drafts, not yet checked against real output. They only
  matter if you use paraphone's `--fallback` (espeak) path or build the orthographic benchmark;
  verify them first if you do.
- The **POS lemma join** has no frequency tiebreak (CELEX German gives no frequency in `gow`), so a
  homograph resolves to whichever lemma is seen first. Fine for coarse word class.
