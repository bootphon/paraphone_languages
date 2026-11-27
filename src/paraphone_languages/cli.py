import argparse
from pathlib import Path

from .build import build_language


def _parse_overrides(pairs: list[str]) -> dict[str, Path]:
    overrides: dict[str, Path] = {}
    for pair in pairs:
        if "=" not in pair:
            raise SystemExit(f"--source expects NAME=PATH, got {pair!r}")
        name, path = pair.split("=", 1)
        overrides[name] = Path(path)
    return overrides


def main() -> None:
    parser = argparse.ArgumentParser("paraphone-languages")
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_parser = subparsers.add_parser("build", help="Build a language pack")
    build_parser.add_argument("lang", help="Language code (must have a recipes/<lang>.yaml)")
    build_parser.add_argument(
        "--source",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help="Local source override for a licensed/local source (repeatable)",
    )
    build_parser.add_argument("--out", type=Path, default=Path("build"), help="Output root")
    build_parser.add_argument("--repo-root", type=Path, default=Path("."), help="Repo root")

    args = parser.parse_args()
    if args.command == "build":
        out_dir, _ = build_language(
            args.lang, args.repo_root, args.out, _parse_overrides(args.source)
        )
        print(f"Built {out_dir}")


if __name__ == "__main__":
    main()
