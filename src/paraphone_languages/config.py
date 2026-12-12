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
    parser: t.Literal["cmu", "celex", "lexique", "insee"]
    source: str
    folding: str | None = None  # path under data/foldings, e.g. "en/cmu.csv"

    @property
    def phonetic(self) -> bool:
        """Whether this dict contributes phonetic forms (insee is word-only, no phonemes)."""
        return self.parser != "insee"


class OrthographicVowels(pydantic.BaseModel):
    """Grapheme nucleus patterns, ordered longest-first; may contain regex lookarounds."""

    digraphs: list[str] = pydantic.Field(default_factory=list)
    accented: list[str] = pydantic.Field(default_factory=list)
    single: list[str]


class OrthographicSpec(pydantic.BaseModel):
    source: str  # a source yielding word -> syllabified spelling (celex eow)
    vowels: OrthographicVowels
    wuggy_transform: str = "pre_transform"


class SynthSpec(pydantic.BaseModel):
    tts_alphabet: str = "ipa"  # canonical -> Google TTS SSML <phoneme alphabet=...>


class Recipe(pydantic.BaseModel):
    lang: str
    canonical: str = "ipa"  # the internal phoneme alphabet all foldings target
    no_pos: bool = False  # the dict ships no POS; POS must come from `extras pos-map`
    pos_model: str | None = (
        None  # POS model id (spaCy name or HF repo id) for `extras pos-map`
    )
    pos_model_source: t.Literal["spacy", "huggingface"] = "spacy"
    pos_source: str | None = (
        None  # a source yielding word -> UPOS, joined onto the dict by word
    )
    dictionaries: list[DictSpec]
    phonemizer_folding: str | None = None  # path under data/foldings
    vowels: str  # key under data/vowels, e.g. "en" -> data/vowels/en.txt
    wuggy_transform: str = "onc_by_vowel"  # phonetic wuggy segmentation strategy
    synth: SynthSpec = pydantic.Field(default_factory=SynthSpec)
    orthographic: OrthographicSpec | None = None


def load_sources(path: Path) -> dict[str, SourceSpec]:
    raw = yaml.safe_load(path.read_text())
    return {name: SourceSpec.model_validate(spec) for name, spec in raw.items()}


def load_recipe(path: Path) -> Recipe:
    return Recipe.model_validate(yaml.safe_load(path.read_text()))
