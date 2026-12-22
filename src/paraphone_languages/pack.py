import csv
import hashlib
import shutil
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
    TokenizerConfig,
    WuggyFormConfig,
    write_language_pack,
)
from .parsers import PARSERS
from .phon import DictEntry, Phoneme, fmt_syllabic
from .project import project_syllables, syllable_onsets
from .utils import logger


def _load_vowels(path: Path) -> list[Phoneme]:
    """Load the vowel inventory, preserving file order."""
    return path.read_text().split()


def _fold_entries(entries: list[DictEntry], folding: Folding) -> list[DictEntry]:
    """Fold phonemes and their syllabification to IPA; ortho/pos pass through untouched."""
    folded: list[DictEntry] = []
    for entry in entries:
        if entry.phonemes is None:
            folded.append(entry)
            continue
        try:
            phonemes = folding.fold(entry.phonemes)
            syllabic = (
                None
                if entry.syllabic is None
                else [folding.fold(syl) for syl in entry.syllabic]
            )
        except ValueError as err:
            logger.warning(f"skipping {entry.word!r}: {err}")
            continue
        folded.append(entry._replace(phonemes=phonemes, syllabic=syllabic))
    return folded


def _combine(primary: DictEntry, secondary: DictEntry) -> DictEntry:
    """Merge two entries for the same word; `primary` (earlier source) wins per field.

    `phonemes` and `syllabic` move together (one transcription); `ortho_syllabic` and `pos` are
    word-level and fill independently.
    """
    if primary.phonemes is not None:
        phonemes, syllabic = primary.phonemes, primary.syllabic
    else:
        phonemes, syllabic = secondary.phonemes, secondary.syllabic
    return DictEntry(
        word=primary.word,
        phonemes=phonemes,
        syllabic=syllabic,
        ortho_syllabic=primary.ortho_syllabic or secondary.ortho_syllabic,
        pos=primary.pos or secondary.pos,
    )


def _project_reference(
    pronunciations: dict[str, list[list[Phoneme]]],
    reference: dict[str, DictEntry],
    vowels: set[Phoneme],
) -> dict[str, DictEntry]:
    """The words of both: phonemes from `pronunciations`, everything else from `reference`.

    A word keeps its first pronunciation that the reference's syllables can be projected onto.
    """
    onsets = syllable_onsets(reference.values(), vowels)
    projected: dict[str, DictEntry] = {}
    n_secondary = 0
    unaligned: list[str] = []
    for word, entry in reference.items():
        if word not in pronunciations or entry.syllabic is None:
            continue
        for rank, phonemes in enumerate(pronunciations[word]):
            syllabic = project_syllables(phonemes, entry.syllabic, vowels, onsets)
            if syllabic is not None:
                projected[word] = entry._replace(phonemes=phonemes, syllabic=syllabic)
                n_secondary += rank > 0
                break
        else:
            unaligned.append(
                f"{word} [{' '.join(pronunciations[word][0])} / {fmt_syllabic(entry.syllabic)}]"
            )
    shared = len(projected) + len(unaligned)
    logger.info(
        f"syllables projected onto {len(projected)} words ({n_secondary} with a secondary "
        f"pronunciation); dropped {len(reference) - shared} without phonemes in the other "
        f"dictionaries and {len(pronunciations) - shared} missing from the syllabified one"
    )
    if unaligned:
        logger.warning(
            f"{len(unaligned)} entries dropped: vowels don't match the syllables, e.g. {', '.join(unaligned[:5])}"
        )
    return projected


def _merge_sources(
    recipe: Recipe,
    sources: dict[str, SourceSpec],
    resolved: dict[str, dict[str, Path]],
    data_dir: Path,
    vowels: set[Phoneme],
) -> tuple[list[DictEntry], dict[str, SourceProvenance]]:
    """Parse + fold every source and merge into one entry per word (first source wins per field).

    Entries that never acquire a phonetic form (e.g. INSEE names) are dropped. With
    `recipe.syllables_from`, that dictionary is kept apart and projected onto the others' phonemes.
    """
    names = [spec.name for spec in recipe.dictionaries]
    if recipe.syllables_from is not None and recipe.syllables_from not in names:
        raise ValueError(
            f"syllables_from: no dictionary {recipe.syllables_from!r} in {names}"
        )
    merged: dict[str, DictEntry] = {}
    reference: dict[str, DictEntry] = {}
    pronunciations: dict[str, list[list[Phoneme]]] = {}
    provenance: dict[str, SourceProvenance] = {}
    for spec in recipe.dictionaries:
        entries = list(PARSERS[spec.parser](resolved[spec.source]))
        if spec.folding is not None:
            entries = _fold_entries(
                entries, Folding.from_csv(data_dir / "foldings" / spec.folding)
            )
        target = reference if spec.name == recipe.syllables_from else merged
        added = 0
        for entry in entries:
            key = entry.word.lower()
            entry = entry._replace(word=key)
            if target is merged and entry.phonemes is not None:
                pronunciations.setdefault(key, []).append(entry.phonemes)
            if key in target:
                target[key] = _combine(target[key], entry)
            else:
                target[key] = entry
                added += 1
        logger.info(f"{spec.name}: +{added} words")
        provenance[spec.name] = SourceProvenance(
            version=sources[spec.source].version,
            folded=spec.folding is not None,
            redistributable=sources[spec.source].redistributable,
        )
    if recipe.syllables_from is not None:
        merged = _project_reference(pronunciations, reference, vowels)
    final = [
        merged[word] for word in sorted(merged) if merged[word].phonemes is not None
    ]
    return final, provenance


def _syllable_problem(entry: DictEntry, vowels: set[Phoneme]) -> str | None:
    """Why `entry`'s syllabification is unusable, or None if it is fine."""
    if not entry.syllabic:
        return "no syllabification"
    if [pho for syl in entry.syllabic for pho in syl] != entry.phonemes:
        return "syllables don't spell the phonetic form"
    if any(sum(pho in vowels for pho in syl) != 1 for syl in entry.syllabic):
        return "syllable without exactly one vowel"
    return None


def _check_syllables(
    entries: list[DictEntry], vowels: set[Phoneme], strict: bool
) -> list[DictEntry]:
    """Count entries with an unusable syllabification; drop them if `strict`.

    Logs one line per reason with a few examples, so a folding or parser bug shows up at build
    time instead of in paraphone (e.g. a vowel lost by a folding rule leaves a vowelless syllable).
    """
    kept: list[DictEntry] = []
    problems: dict[str, list[str]] = {}
    for entry in entries:
        problem = _syllable_problem(entry, vowels)
        if problem is None:
            kept.append(entry)
            continue
        problems.setdefault(problem, []).append(
            f"{entry.word} [{fmt_syllabic(entry.syllabic or [])}]"
        )
        if not strict:
            kept.append(entry)
    action = "dropped" if strict else "kept (strict_syllables is off)"
    for problem, words in sorted(problems.items(), key=lambda kv: -len(kv[1])):
        logger.warning(
            f"{len(words)} entries {action}: {problem}, e.g. {', '.join(words[:5])}"
        )
    return kept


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
    extras_resolved: dict[str, list[Path]],
    data_dir: Path,
    out_dir: Path,
    generator: str,
    built_at: str,
) -> LanguagePack:
    """Assemble a two-file pack (`<lang>.yaml` + `dict.csv`) under `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    vowels = _load_vowels(data_dir / "vowels" / f"{recipe.vowels}.txt")
    dict_path = out_dir / "dict.csv"

    merged, source_provenance = _merge_sources(
        recipe, sources, resolved, data_dir, set(vowels)
    )
    merged = _check_syllables(merged, set(vowels), recipe.strict_syllables)
    write_dict(dict_path, merged)
    logger.info(f"merged dict: {len(merged)} words")

    extras_manifest: dict[str, list[str]] = {}
    for bundle, paths in extras_resolved.items():
        dest = out_dir / "extras" / bundle
        dest.mkdir(parents=True, exist_ok=True)
        names: list[str] = []
        for src in paths:
            if not src.is_file():
                raise FileNotFoundError(f"extras {bundle!r}: missing {src}")
            shutil.copyfile(src, dest / src.name)
            names.append(src.name)
        extras_manifest[bundle] = sorted(names)
        logger.info(f"extras/{bundle}: copied {len(names)} files")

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
        tokenizer=TokenizerConfig(
            engine=recipe.tokenizer.engine,
            non_letters=recipe.tokenizer.non_letters,
        ),
        synth=SynthConfig(
            tts_alphabet=recipe.synth.tts_alphabet,
            language_code=recipe.synth.language_code,
            voices=recipe.synth.voices,
            folding=recipe.synth.folding,
            supported=recipe.synth.supported,
        ),
        extras=extras_manifest,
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
