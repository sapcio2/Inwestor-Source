from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.services.debian_package_builder import (
    DebianPackageBuilder,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Buduje strukturę pakietu Debian "
            "dla Inwestora 4.0."
        )
    )
    parser.add_argument(
        "--release-dir",
        type=Path,
        default=Path(
            "dist/Inwestor_4_Release"
        ),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(
            "dist/debian"
        ),
    )
    parser.add_argument(
        "--architecture",
        default="amd64",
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
        result = DebianPackageBuilder(
            args.release_dir,
            output_dir=args.output_dir,
            architecture=args.architecture,
        ).build_structure()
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
        print("DEBIAN PACKAGE STRUCTURE OK")
        print(
            f"Pakiet: {result.package_name}"
        )
        print(
            f"Wersja: {result.version}"
        )
        print(
            "Architektura: "
            f"{result.architecture}"
        )
        print(
            "Katalog: "
            f"{result.package_root}"
        )
        print(
            "Installed-Size: "
            f"{result.installed_size_kib} KiB"
        )
        print(
            f"Pliki: {result.file_count}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
