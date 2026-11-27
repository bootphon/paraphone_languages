# data/

Redistributable inputs, committed to the repo. (Downloaded + licensed sources do **not** live here —
see `sources.yaml`.)

```
foldings/<lang>/*.csv   # phoneme folding rules  CSV: "orig phones","ipa phones"
                        #   en/: cmu.csv, celex.csv, phonemizer.csv
                        #   fr/: cmu.csv, lexique.csv, phonemizer.csv
vowels/<lang>.txt       # whitespace-separated vowel phonemes (en.txt, fr.txt)
sources/                # small redistributable dicts referenced as kind: data (e.g. cmu_fr.txt)
wuggy/<lang>/           # wuggy resources (consumed at paraphone's wuggy stage)
cache/                  # (gitignored) downloaded url sources
```

Populate `foldings/`, `vowels/`, and `sources/cmu_fr.txt` from paraphone's old
`resources/{foldings,vowels_*.txt,dicts/cmu_fr.txt}` — those files moved here when `dict-setup` became
`import language` (paraphone proposal 07). The build reads them via the paths in `recipes/*.yaml`.
