import os
import urllib.request
from pathlib import Path

from .config import SourceSpec
from .utils import logger


def _download(url: str, dest: Path) -> Path:
    if dest.exists():
        logger.debug(f"cached {url} -> {dest}")
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    logger.info(f"downloading {url}")
    urllib.request.urlretrieve(url, dest)
    return dest


def source_dir(
    name: str,
    spec: SourceSpec,
    data_dir: Path,
    cache_dir: Path,
    local_overrides: dict[str, Path],
) -> Path:
    """Base directory of a source, for resolving `extras` files.

    Raises:
        FileNotFoundError: a local source directory is missing.
    """
    match spec.kind:
        case "local":
            path = local_overrides.get(name)
            if path is None and spec.env:
                env_value = os.environ.get(spec.env)
                path = Path(env_value) if env_value else None
            if path is None or not path.is_dir():
                raise FileNotFoundError(
                    f"source {name!r} dir not found; pass --source {name}=<dir> or set ${spec.env}"
                )
            return path
        case "data":
            return data_dir  # files are given relative to data/, e.g. "sources/foo"
        case "url":
            return cache_dir / name


def resolve_source(
    name: str,
    spec: SourceSpec,
    data_dir: Path,
    cache_dir: Path,
    local_overrides: dict[str, Path],
) -> dict[str, Path]:
    """Resolve a source to a role->path mapping (role "main" for single-file sources).

    Raises:
        FileNotFoundError: a local/data source is missing.
        ValueError: a url source is not redistributable or has no url/files.
    """
    match spec.kind:
        case "data":
            if spec.files:
                roles = {role: data_dir / rel for role, rel in spec.files.items()}
                for role, path in roles.items():
                    if not path.exists():
                        raise FileNotFoundError(
                            f"committed source {name!r} role {role!r} not found at {path}"
                        )
                return roles
            if spec.path is None:
                raise ValueError(f"source {name!r} is 'data' but has no path/files")
            path = data_dir / spec.path
            if not path.exists():
                raise FileNotFoundError(
                    f"committed source {name!r} not found at {path}"
                )
            return {"main": path}

        case "local":
            path = local_overrides.get(name)
            if path is None and spec.env:
                env_value = os.environ.get(spec.env)
                path = Path(env_value) if env_value else None
            if path is None or not path.exists():
                raise FileNotFoundError(
                    f"source {name!r} is local; pass --source {name}=<path> "
                    f"or set ${spec.env}. {spec.note or ''}"
                )
            if spec.files:
                roles = {role: path / rel for role, rel in spec.files.items()}
                for role, file_path in roles.items():
                    if not file_path.exists():
                        raise FileNotFoundError(
                            f"source {name!r} role {role!r} not found at {file_path}"
                        )
                return roles

            return {"main": path}

        case "url":
            if not spec.redistributable:
                raise ValueError(
                    f"source {name!r} is url but not marked redistributable"
                )
            if spec.files:
                return {
                    role: _download(url, cache_dir / name / Path(url).name)
                    for role, url in spec.files.items()
                }
            if spec.url:
                return {
                    "main": _download(spec.url, cache_dir / name / Path(spec.url).name)
                }
            raise ValueError(f"source {name!r} is url but has no url/files")
