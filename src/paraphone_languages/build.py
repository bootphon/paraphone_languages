from datetime import datetime
from pathlib import Path

from . import __version__
from .acquire import resolve_source, source_dir
from .config import load_recipe, load_sources
from .langpack import LanguagePack
from .pack import build_pack
from .utils import logger


def build_language(
    lang: str,
    repo_root: Path,
    out_root: Path,
    local_overrides: dict[str, Path],
) -> tuple[Path, LanguagePack]:
    """Build the pack for `lang` from `recipes/<lang>.yaml` into `out_root/<lang>/`."""
    recipe = load_recipe(repo_root / "recipes" / f"{lang}.yaml")
    sources = load_sources(repo_root / "sources.yaml")
    data_dir = repo_root / "data"
    cache_dir = data_dir / "cache"

    needed = {spec.source for spec in recipe.dictionaries}
    resolved = {
        name: resolve_source(name, sources[name], data_dir, cache_dir, local_overrides)
        for name in sorted(needed)
    }

    extras_resolved = {
        bundle: [
            source_dir(
                spec.source, sources[spec.source], data_dir, cache_dir, local_overrides
            )
            / rel
            for rel in spec.files
        ]
        for bundle, spec in recipe.extras.items()
    }

    out_dir = out_root / lang
    logger.info(f"building {lang} pack -> {out_dir}")
    pack = build_pack(
        recipe=recipe,
        sources=sources,
        resolved=resolved,
        data_dir=data_dir,
        out_dir=out_dir,
        extras_resolved=extras_resolved,
        generator=f"paraphone_languages=={__version__}",
        built_at=datetime.now().isoformat(timespec="seconds"),
    )
    logger.info(f"done: {out_dir} ({len(pack.provenance.sources)} sources)")
    return out_dir, pack
