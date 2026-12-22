# paraphone_languages

Builds per-language **resource packs** consumed by [paraphone v2](https://github.com/bootphon/paraphone2). A pack is
everything paraphone needs to run a language — a merged pronunciation dictionary plus the
phonological config for its pipeline (phonemize, syllabify, wuggy, synth) — assembled from
public dictionaries and a small per-language recipe.

The repo is independent of paraphone: adding or rebuilding a language never touches
paraphone's code. Each lab builds its own packs (so licensed sources like CELEX stay
local and are never redistributed).

## The pack: two files

`paraphone-languages build <lang>` writes `build/<lang>/`:

```
build/en/
  en.yaml     # all config, inlined (paraphone's single entry point)
  dict.csv    # the merged pronunciation dictionary
```

- **`dict.csv`** — one canonical-IPA dictionary:
  `word <tab> phonetic <tab> syllabic <tab> ortho_syllabic <tab> pos`.
  Merged from every phonetic source in the recipe, folded to IPA, lowercased, deduped,
  and resolved by **priority = recipe order** (the first dict to define a word wins; later
  dicts only fill gaps). Syllabification, POS and orthographic syllabification are kept where a
  source provides them.
- **`<lang>.yaml`** — the complete, self-contained config:

  ```yaml
  format_version: 1
  lang: en
  canonical: ipa
  phonetic:
    vowels: [ə, ʊ, ɛ, iː, ...]          # IPA nuclei (syllabify + wuggy)
    dictionary: dict.csv
    onsets: [b, b l, b ɹ, ...]          # pre-computed syllable onsets
    phonemizer_folding: {ŋ: ŋ, dʒ: dʒ}  # espeak output → IPA (for OOV words)
    wuggy: {transform: onc_by_vowel}
  synth: {tts_alphabet: ipa}            # canonical → Google TTS SSML
  provenance: {built_at: ..., sources: {...}, redistributable: false}
  checksums: {dict.csv: "sha256:..."}
  ```

Everything is **canonical IPA** — every source phoneme set folds to IPA, so the pack has a
single internal alphabet. Nothing derived is duplicated: `dict.csv` is the only large
file; onsets/vowels/foldings are small and inlined in `en.yaml`.

## Install

```sh
uv sync          # Python ≥ 3.12; deps: polars, pydantic, PyYAML
```

## Build

```sh
# English (CELEX is licensed — supply it locally):
paraphone-languages build en --source celex_en=/path/to/CELEX2/english 

# French (Lexique 4.15, CC BY-SA: download lexique.org/databases/Lexique/Lexique415.zip and unzip):
paraphone-languages build fr --source lexique4=/path/to/Lexique4.15.txt

# Deutsche (CELEX is licensed — supply it locally):
paraphone-languages build de --source celex_de=/path/to/CELEX2/german

# Deutsche (CELEX is licensed — supply it locally):
paraphone-languages build jp --source unidic=/path/to/unidic
```

Options: `--source NAME=PATH` (repeatable; for `local` sources), `--out DIR` (default
`build/`), `--repo-root DIR` (default `.`).

## Repository layout

```
recipes/<lang>.yaml   # per-language build recipe (what to build)
docs/<lang>.md        # per-language data sheet (sources, contents, caveats)
sources.yaml          # how to obtain each raw source
data/
  foldings/<lang>/*.csv   # source phoneme set → IPA  (orig,ipa per row)
  vowels/<lang>.txt       # IPA vowel inventory (nuclei)
  sources/                # committed redistributable dicts (kind: data)
  cache/                  # downloaded url sources (gitignored)
src/paraphone_languages/
  config.py   # recipe + source schemas (pydantic)
  acquire.py  # resolve a source → file(s): url (download) / data (committed) / local
  parsers/    # one per source format: cmu, celex, lexique, lexique4, insee, unidic → (word, phonemes, syllables)
  folding.py  # greedy longest-match phoneme folding + onset computation
  dictionary.py  # the dict.csv reader/writer (polars)
  langpack.py # the <lang>.yaml model + writer
  pack.py     # parse → fold → merge → onsets → write the pack
  build.py    # orchestrates acquire + pack for one language
  cli.py      # `paraphone-languages`
```

## Sources (`sources.yaml`)

Each source declares how it's obtained:

- **`url`** — downloaded (must be redistributable); cached under `data/cache/`.
- **`data`** — committed in this repo under `data/sources/` (small/aggregated dicts; a
  `files:` map handles multi-file sources like INSEE).
- **`local`** — licensed, supplied at build time via `--source NAME=PATH` or an env var
  (e.g. CELEX).

## Supported languages

Each pack has a short data sheet under [`docs/`](docs/) — sources, licences, contents and
caveats: [en](docs/en.md) · [fr](docs/fr.md) · [de](docs/de.md).

| lang | phonetic sources | notes |
|------|------------------|-------|
| `en` | CMU (url) + CELEX (local) | General American; CELEX is licensed → `--source celex_en=…`. CMU phonemes; CELEX decides the words and gives syllable boundaries and POS. Every entry syllabified. ~41k wordforms. |
| `fr` | Lexique 4.15 (local) | Single source → `--source lexique4=…/Lexique4.15.txt`. Every entry syllabified. ~171k wordforms. |
| `de` | CELEX (local) | Single source → `--source celex_de=…`. Adds post-1996 spellings (`dass` next to `daß`). Every entry syllabified. ~314k wordforms. |

## Adding a language

Variation is isolated to two things; everything downstream is generic:

1. **Recipe** — `recipes/<lang>.yaml`: list the dictionaries (name, parser, source,
   folding), the `vowels` key, and `phonemizer_folding`. Order = priority. Prefer a single
   source: merged sources mix pronunciations with syllabifications and POS from other entries.
   If two are needed, `syllables_from: <name>` projects one's syllable boundaries onto the other's
   phonemes and keeps only the words both have (`en`).
   Set `strict_syllables: true` to drop entries whose syllables don't each have one vowel
   (with the check off, the build only logs them).
2. **Folding(s)** — `data/foldings/<lang>/*.csv`: map each source's phoneme set → IPA
   (and `phonemizer.csv` for espeak→IPA).
3. **Vowels** — `data/vowels/<lang>.txt`: the IPA vowel inventory.
4. **Parser** — only if the dictionary's file format is new; otherwise reuse an existing
   one in `parsers/`.

Then `paraphone-languages build <lang>`.

## How it works

For each phonetic source in the recipe: **parse** the raw file → `(word, phonemes,
syllables)`, **fold** phonemes (and syllables) to IPA via the source's folding, then
**merge** into one dictionary by recipe priority (within a source too: the first entry of a
word wins, so parsers yield the most frequent reading first), then **check** the
syllabifications (every syllable has one vowel and the syllables spell the phonemes;
`strict_syllables` drops failures, otherwise they are logged). From the merged dict, onsets are
computed and the whole thing is written as `dict.csv` + the inlined `<lang>.yaml`.
No wuggy lexicon is shipped — paraphone builds that at its wuggy stage from the pack's
dictionary plus the target corpus.
