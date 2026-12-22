"""`<lang>.yaml` — the ENTIRE pack config (paraphone's only file besides dict.csv).

Holds every task's resources inline — vowels, pre-computed onsets, the phonemizer folding
(espeak→IPA), wuggy + synth settings — plus provenance and the dict checksum at the
bottom. Only `phonetic` is emitted now; `orthographic` is added with paraphone's
wuggy/orthographic stage.
"""

from pathlib import Path

import pydantic
import yaml

LANG_CONFIG_VERSION = 1


class WuggyFormConfig(pydantic.BaseModel):
    """How paraphone's generic plugin segments this form for wuggy.

    "onc_by_vowel": split a syllable's space-separated phonemes into onset/nucleus/coda at
    the vowel (nuclei = the form's `vowels`). Handles multi-char IPA tokens (eɪ, dʒ).
    """

    transform: str = "onc_by_vowel"


class PhoneticForm(pydantic.BaseModel):
    vowels: list[
        str
    ]  # canonical (IPA) nuclei; shared by syllabify AND the wuggy nucleus
    dictionary: str  # pack-relative merged canonical-IPA dict (dict.csv)
    onsets: list[str]  # pre-computed onset clusters (space-joined phonemes); syllabify
    phonemizer_folding: dict[str, str] = pydantic.Field(
        default_factory=dict
    )  # espeak->IPA
    wuggy: WuggyFormConfig = pydantic.Field(default_factory=WuggyFormConfig)


class OrthographicVowels(pydantic.BaseModel):
    digraphs: list[str] = pydantic.Field(default_factory=list)
    accented: list[str] = pydantic.Field(default_factory=list)
    single: list[str]


class OrthographicForm(pydantic.BaseModel):
    vowels: OrthographicVowels
    dictionary: str  # same dict.csv; orthographic syllabification is the `ortho_syllabic` column
    wuggy: WuggyFormConfig = pydantic.Field(
        default_factory=lambda: WuggyFormConfig(transform="pre_transform")
    )


class TokenizerConfig(pydantic.BaseModel):
    engine: str = "regex"
    non_letters: str | None = None


class SynthConfig(pydantic.BaseModel):
    tts_alphabet: str = "ipa"
    language_code: str | None = None
    voices: dict[str, list[str]] = pydantic.Field(default_factory=dict)
    folding: dict[str, str] = pydantic.Field(default_factory=dict)
    supported: list[str] = pydantic.Field(default_factory=list)


class SourceProvenance(pydantic.BaseModel):
    version: str | None = None
    folded: bool = False
    redistributable: bool = True


class Provenance(pydantic.BaseModel):
    built_at: str
    generator: str
    redistributable: bool  # the pack is redistributable only if every source is
    sources: dict[str, SourceProvenance]


class LanguagePack(pydantic.BaseModel):
    """`<lang>.yaml`: the complete configuration of a built pack."""

    format_version: int = LANG_CONFIG_VERSION
    lang: str
    canonical: str = "ipa"
    no_pos: bool = False
    pos_model: str | None = None
    pos_model_source: str = "spacy"
    phonetic: PhoneticForm
    tokenizer: TokenizerConfig = pydantic.Field(default_factory=TokenizerConfig)
    synth: SynthConfig = pydantic.Field(default_factory=SynthConfig)
    extras: dict[str, list[str]] = pydantic.Field(default_factory=dict)
    provenance: Provenance
    orthographic: OrthographicForm | None = None
    checksums: dict[str, str] = pydantic.Field(default_factory=dict)


def write_language_pack(path: Path, pack: LanguagePack) -> None:
    """Write `<lang>.yaml`. allow_unicode keeps IPA readable instead of \\uXXXX-escaped."""
    path.write_text(
        yaml.safe_dump(pack.model_dump(), sort_keys=False, allow_unicode=True)
    )
