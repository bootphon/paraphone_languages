# German (`de`)

Standard German pronunciation dictionary, in IPA. Built for `paraphone` word/non-word benchmarks,
not as a general-purpose lexicon. This is the largest pack, because CELEX German is wordform-level
(every inflected form is its own entry).

Build: `paraphone-languages build de --source celex_de=/path/to/CELEX2/german`

## Sources

| source | role | where it comes from | licence |
|--------|------|---------------------|---------|
| CELEX2 German | primary; phonology, syllabification, POS, orthographic syllabification | licensed; you supply the local `CELEX2/german` directory (`gpw/`, `gow/`, `gsl/`) | licensed (LDC) — never redistributed |
| WikiPron (German) | fills gaps — post-1996-reform spellings, newer loanwords | committed (`data/sources/wikipron_deu_latn_broad_filtered.tsv`); scraped from Wiktionary by the [CUNY-CL wikipron](https://github.com/CUNY-CL/wikipron) project | CC-BY-SA (Wiktionary) |

CELEX is licensed, so it is not in the repo; pass it with `--source celex_de=…` or set
`$CELEX_DE_PATH`. WikiPron is committed.

Recipe order is priority: CELEX wins, WikiPron only fills words CELEX lacks (about 26,000 of them).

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

About 337,000 words. Columns (tab-separated): `word`, `phonetic`, `syllabic`, `ortho_syllabic`,
`pos`.

- **`phonetic`** — space-separated IPA, folded from CELEX DISC (`data/foldings/de/celex.csv`) or
  from WikiPron (`de/wikipron.csv`). Example: *über* → `yː b ə ʁ`.
- **`syllabic`** — syllables joined by `-`. From CELEX.
- **`pos`** — one Universal POS tag from CELEX `gsl.cd` word class. paraphone fills gaps with a
  spaCy model (`de_core_news_sm`).
- **`ortho_syllabic`** — hyphen-syllabified spelling, from CELEX `gow.cd` (*über* → `ü-ber`).

Vowel inventory (syllable nuclei): `data/vowels/de.txt`.

## Phonology decisions worth knowing

These are choices made in the foldings so the two sources agree and so wuggy has clean nuclei:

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

One source divergence to be aware of: for `-er` endings CELEX keeps the underlying `ə ʁ`, while
WikiPron vocalises to `ɐ`. CELEX is primary, so most entries use the `ə ʁ` form.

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
