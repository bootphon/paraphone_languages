import csv
import hashlib
from pathlib import Path

from .config import Recipe, SourceSpec
from .dictionary import write_dict
from .folding import Folding, compute_onsets
from .langpack import (
    LanguagePack,
    OrthographicForm,
    OrthographicVowels,
    PhoneticForm,
    Provenance,
    SourceProvenance,
    SynthConfig,
    WuggyFormConfig,
    write_language_pack,
)
from .parsers import PARSERS
from .parsers.celex import parse_orthographic, parse_pos
from .phon import DictEntry, Phoneme
from .utils import logger


def _load_vowels(path: Path) -> list[Phoneme]:
    """Load the vowel inventory, preserving file order."""
    return path.read_text().split()


def _fold_entries(entries: list[DictEntry], folding: Folding) -> list[DictEntry]:
    """Fold phonemes AND the syllabic structure (both are in source-dialect phonemes)."""
    folded: list[DictEntry] = []
    for word, phonemes, syllabic, pos in entries:
        try:
            folded_phonemes = folding.fold(phonemes)
            folded_syllabic = (
                None if syllabic is None else [folding.fold(syl) for syl in syllabic]
            )
        except ValueError as err:
            logger.warning(f"skipping {word!r}: {err}")
            continue
        folded.append((word, folded_phonemes, folded_syllabic, pos))
    return folded


def _load_ortho(
    recipe: Recipe,
    sources: dict[str, SourceSpec],
    resolved: dict[str, dict[str, Path]],
) -> tuple[dict[str, str], dict[str, SourceProvenance]]:
    """Parse the orthographic source into a {word: syllabified-spelling} map (first wins)."""
    if recipe.orthographic is None:
        return {}, {}
    src = recipe.orthographic.source
    ortho: dict[str, str] = {}
    for word, syllabic in parse_orthographic(resolved[src]):
        key = word.lower()
        if key not in ortho:
            ortho[key] = syllabic.lower()
    logger.info(f"orthographic: {len(ortho)} words")
    provenance = {
        src: SourceProvenance(
            version=sources[src].version,
            folded=False,
            redistributable=sources[src].redistributable,
        )
    }
    return ortho, provenance


def _load_pos(recipe: Recipe, resolved: dict[str, dict[str, Path]]) -> dict[str, str]:
    """word -> UPOS from the recipe's `pos_source` (empty if none)."""
    if recipe.pos_source is None:
        return {}
    pos = parse_pos(resolved[recipe.pos_source])
    logger.info(f"pos: {len(pos)} words")
    return pos


def _merge_dicts(
    recipe: Recipe,
    sources: dict[str, SourceSpec],
    resolved: dict[str, dict[str, Path]],
    data_dir: Path,
) -> tuple[list[DictEntry], dict[str, SourceProvenance]]:
    """Fold every phonetic source to IPA and merge into one dict; first source (recipe
    order) to contain a lowercased word wins."""
    merged: dict[str, DictEntry] = {}
    provenance: dict[str, SourceProvenance] = {}
    for spec in recipe.dictionaries:
        if not spec.phonetic:
            continue
        entries = list(PARSERS[spec.parser](resolved[spec.source]))
        if spec.folding is not None:
            entries = _fold_entries(
                entries, Folding.from_csv(data_dir / "foldings" / spec.folding)
            )
        added = 0
        for word, phonemes, syllabic, pos in entries:
            key = word.lower()
            if key not in merged:
                merged[key] = (key, phonemes, syllabic, pos)
                added += 1
        logger.info(f"{spec.name}: +{added} words")
        provenance[spec.name] = SourceProvenance(
            version=sources[spec.source].version,
            folded=spec.folding is not None,
            redistributable=sources[spec.source].redistributable,
        )
    return [merged[word] for word in sorted(merged)], provenance


def _onset_list(onsets: set[tuple[Phoneme, ...]]) -> list[str]:
    """Flatten onset clusters to sorted space-joined strings for inlining."""
    return sorted(" ".join(onset) for onset in onsets)


def _load_folding_map(path: Path) -> dict[str, str]:
    """Read a folding CSV (header + `orig,ipa` rows) into an inlinable {orig: ipa} map."""
    with path.open(newline="") as folding_file:
        rows = list(csv.reader(folding_file))
    return {row[0]: row[1] for row in rows[1:] if len(row) >= 2}


def _sha256(path: Path) -> str:
    return f"sha256:{hashlib.sha256(path.read_bytes()).hexdigest()}"


def build_pack(
    recipe: Recipe,
    sources: dict[str, SourceSpec],
    resolved: dict[str, dict[str, Path]],
    data_dir: Path,
    out_dir: Path,
    generator: str,
    built_at: str,
) -> LanguagePack:
    """Assemble a two-file pack (`<lang>.yaml` + `dict.csv`) under `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    vowels = _load_vowels(data_dir / "vowels" / f"{recipe.vowels}.txt")

    merged, source_provenance = _merge_dicts(recipe, sources, resolved, data_dir)
    ortho_map, ortho_provenance = _load_ortho(recipe, sources, resolved)
    source_provenance.update(ortho_provenance)
    pos_map = _load_pos(recipe, resolved)
    dict_path = out_dir / "dict.csv"
    write_dict(dict_path, merged, ortho_map, pos_map)
    logger.info(f"merged dict: {len(merged)} words")

    phonemizer_folding = (
        _load_folding_map(data_dir / "foldings" / recipe.phonemizer_folding)
        if recipe.phonemizer_folding is not None
        else {}
    )

    orthographic = None
    if recipe.orthographic is not None:
        orthographic = OrthographicForm(
            vowels=OrthographicVowels(**recipe.orthographic.vowels.model_dump()),
            dictionary=dict_path.name,
            wuggy=WuggyFormConfig(transform=recipe.orthographic.wuggy_transform),
        )

    pack = LanguagePack(
        lang=recipe.lang,
        canonical=recipe.canonical,
        no_pos=recipe.no_pos,
        pos_model=recipe.pos_model,
        pos_model_source=recipe.pos_model_source,
        phonetic=PhoneticForm(
            vowels=vowels,
            dictionary=dict_path.name,
            onsets=_onset_list(compute_onsets(merged, set(vowels))),
            phonemizer_folding=phonemizer_folding,
            wuggy=WuggyFormConfig(transform=recipe.wuggy_transform),
        ),
        orthographic=orthographic,
        synth=SynthConfig(tts_alphabet=recipe.synth.tts_alphabet),
        provenance=Provenance(
            built_at=built_at,
            generator=generator,
            redistributable=all(p.redistributable for p in source_provenance.values()),
            sources=source_provenance,
        ),
        checksums={dict_path.name: _sha256(dict_path)},
    )
    write_language_pack(out_dir / f"{recipe.lang}.yaml", pack)
    return pack
