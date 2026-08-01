from __future__ import annotations

from pathlib import Path
import argparse
import json
import sys

from app.services.release_builder import ReleaseBuilder


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Buduje paczkę wydania Inwestora 4.0.")
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--allow-dirty", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = ReleaseBuilder(args.project_root).build(require_clean_repository=not args.allow_dirty)
    except Exception as exc:
        print(f"BŁĄD: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        return 0
    print("RELEASE OK\n")
    print(f"Wersja: {result.version}")
    print(f"Commit: {result.source_commit}")
    print(f"Python: {result.python_version}")
    print(f"Pliki: {result.file_count}")
    print(f"Archiwum: {result.archive_path}")
    print(f"Rozmiar: {result.archive_size_bytes} B")
    print(f"SHA256: {result.sha256}")
    print(f"Plik SHA256: {result.sha256_path}")
    print(f"Czas budowy: {result.duration_seconds:.3f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
