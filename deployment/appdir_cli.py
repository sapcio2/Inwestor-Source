from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.services.appdir_builder import (
    AppDirBuilder,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Buduje AppDir dla Inwestora 5.0."
        )
    )
    parser.add_argument(
        "--release-dir",
        type=Path,
        default=Path(
            "dist/Inwestor_5_Release"
        ),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("dist"),
    )
    parser.add_argument(
        "--python",
        type=Path,
        default=Path(sys.executable),
    )
    parser.add_argument(
        "--site-packages",
        type=Path,
    )
    parser.add_argument(
        "--json",
        action="store_true",
    )
    return parser


def main(
    argv: list[str] | None = None,
) -> int:
    args = build_parser().parse_args(argv)

    try:
        result = AppDirBuilder(
            args.release_dir,
            output_dir=args.output_dir,
            python_executable=args.python,
            source_site_packages=(
                args.site_packages
            ),
        ).build()
    except Exception as exc:
        print(
            f"BŁĄD: {exc}",
            file=sys.stderr,
        )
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
        print("APPDIR OK")
        print(
            f"Wersja: {result.version}"
        )
        print(
            "Architektura: "
            f"{result.architecture}"
        )
        print(
            f"Katalog: {result.appdir_path}"
        )
        print(
            f"Python: {result.python_path}"
        )
        print(
            "Site-packages: "
            f"{result.site_packages_path}"
        )
        print(
            f"Pliki: {result.file_count}"
        )
        print(
            "Rozmiar: "
            f"{result.total_size_bytes} B"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
