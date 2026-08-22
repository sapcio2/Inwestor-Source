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
            "Buduje pakiet Debian z gotowego "
            "AppDir Inwestora 4.0."
        )
    )
    parser.add_argument(
        "--appdir",
        type=Path,
        default=Path(
            "dist/Inwestor_5.AppDir"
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
        "--release-dir",
        type=Path,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--wheelhouse",
        type=Path,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--structure-only",
        action="store_true",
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

    builder = DebianPackageBuilder(
        args.appdir,
        output_dir=args.output_dir,
        architecture=args.architecture,
    )

    try:
        if args.structure_only:
            result = (
                builder.build_structure()
            )

            if args.json:
                print(
                    json.dumps(
                        result.to_dict(),
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            else:
                print(
                    "DEBIAN APPDIR STRUCTURE OK"
                )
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
            return 0

        result = builder.build_deb()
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
        print("DEBIAN APPDIR PACKAGE OK")
        print(
            f"Pakiet: {result.deb_path}"
        )
        print(
            "Wersja: "
            f"{result.package.version}"
        )
        print(
            "Architektura: "
            f"{result.package.architecture}"
        )
        print(
            "Rozmiar: "
            f"{result.archive_size_bytes} B"
        )
        print(
            f"SHA256: {result.sha256}"
        )
        print(
            "Plik SHA256: "
            f"{result.sha256_path}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
