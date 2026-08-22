from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.services.embedded_python_builder import (
    EmbeddedPythonBuilder,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Osadza Python runtime w AppDir."
    )
    parser.add_argument(
        "--appdir",
        type=Path,
        default=Path("dist/Inwestor_5.AppDir"),
    )
    parser.add_argument("--stdlib", type=Path)
    parser.add_argument("--libpython", type=Path)
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        result = EmbeddedPythonBuilder(
            args.appdir,
            stdlib_source=args.stdlib,
            libpython_source=args.libpython,
        ).build()
    except Exception as exc:
        print(f"BŁĄD: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(
            json.dumps(
                result.to_dict(),
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print("EMBEDDED PYTHON OK")
        print(f"AppDir: {result.appdir_path}")
        print(f"Python: {result.python_version}")
        print(f"Stdlib: {result.stdlib_destination}")
        print(f"Libpython: {result.libpython_destination}")
        print(f"Pliki: {result.file_count}")
        print(f"Rozmiar: {result.total_size_bytes} B")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
