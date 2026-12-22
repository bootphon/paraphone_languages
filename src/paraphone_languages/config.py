import typing as t
from pathlib import Path

import pydantic
import yaml


class SourceSpec(pydantic.BaseModel):
    """How to obtain one raw source.

    kind:
      - "url"   : downloadable (must be redistributable). `url` for a single file, or `files`
                  for a role->url mapping (e.g. insee firstnames/lastnames).
      - "data"  : committed in this repo under `data/` at `path`.
      - "local" : provided at build time (licensed data); resolved from a --source override or `env`.
    """

    kind: t.Literal["url", "data", "local"]
    redistributable: bool = False
    url: str | None = None
    files: dict[str, str] | None = None
    path: str | None = None
    env: str | None = None
    version: str | None = None
    note: str | None = None


class DictSpec(pydantic.BaseModel):
    name: str
    parser: t.Literal[
        "cmu", "celex_en", "celex_de", "lexique", "lexique4", "insee", "unidic"
    ]
    source: str
    folding: str | None = None  # path under data/foldings, e.g. "en/cmu.csv"


class OrthographicVowels(pydantic.BaseModel):
    """Grapheme nucleus patterns, ordered longest-first; may contain regex lookarounds."""

    digraphs: list[str] = pydantic.Field(default_factory=list)
    accented: list[str] = pydantic.Field(default_factory=list)
    single: list[str]


class OrthographicSpec(pydantic.BaseModel):
    vowels: OrthographicVowels
    wuggy_transform: str = "pre_transform"


class TokenizerSpec(pydantic.BaseModel):
    engine: str = "regex"  # "regex" (default) | "mecab" (Japanese, fugashi)
    non_letters: str | None = (
        None  # regex of chars to split raw text on; None → Unicode default
    )


class SynthSpec(pydantic.BaseModel):
    tts_alphabet: str = "ipa"
    language_code: str | None = None
    voices: dict[str, list[str]] = pydantic.Field(default_factory=dict)
    folding: dict[str, str] = pydantic.Field(
        default_factory=dict
    )  # canonical IPA token -> the TTS's accepted token (applied at synth, before the SSML)
    supported: list[str] = pydantic.Field(
        default_factory=list
    )  # the TTS's documented phoneme set for this language (compatibility check)


class ExtraSpec(pydantic.BaseModel):
    """A bundle of files copied verbatim into the pack at `extras/<name>/`.

    For runtime resources beyond dict.csv (e.g. a tokenizer dictionary). `source` is a declared
    source; `files` are paths relative to that source's directory.
    """

    source: str
    files: list[str]


class Recipe(pydantic.BaseModel):
    lang: str
    canonical: str = "ipa"  # the internal phoneme alphabet all foldings target
    no_pos: bool = False  # the dict ships no POS; POS must come from `extras pos-map`
    pos_model: str | None = (
        None  # POS model id (spaCy name or HF repo id) for `extras pos-map`
    )
    pos_model_source: t.Literal["spacy", "huggingface"] = "spacy"
    dictionaries: list[DictSpec]
    # Name of the dictionary that decides which words exist and gives their syllabification, POS and
    # spelling; the other dictionaries only give the phonemes, onto which its syllable boundaries are
    # projected. Words without phonemes elsewhere, or that can't be aligned, are dropped.
    syllables_from: str | None = None
    phonemizer_folding: str | None = None  # path under data/foldings
    vowels: str  # key under data/vowels, e.g. "en" -> data/vowels/en.txt
    # Drop entries without a syllabification, with a syllable that doesn't have exactly one vowel,
    # or whose syllables don't spell the phonetic form. Off: the same checks only log a summary.
    strict_syllables: bool = False
    wuggy_transform: str = "onc_by_vowel"  # phonetic wuggy segmentation strategy
    tokenizer: TokenizerSpec = pydantic.Field(default_factory=TokenizerSpec)
    synth: SynthSpec = pydantic.Field(default_factory=SynthSpec)
    extras: dict[str, ExtraSpec] = pydantic.Field(default_factory=dict)
    orthographic: OrthographicSpec | None = None


def load_sources(path: Path) -> dict[str, SourceSpec]:
    raw = yaml.safe_load(path.read_text())
    return {name: SourceSpec.model_validate(spec) for name, spec in raw.items()}


def load_recipe(path: Path) -> Recipe:
    return Recipe.model_validate(yaml.safe_load(path.read_text()))
