from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.services.appimage_builder import (
    AppImageBuilder,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Przygotowuje plan budowy "
            "AppImage dla Inwestora 4.0."
        )
    )
    parser.add_argument(
        "--appdir",
        type=Path,
        default=Path(
            "dist/Inwestor_4.AppDir"
        ),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("dist"),
    )
    parser.add_argument(
        "--appimagetool",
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
        plan = AppImageBuilder(
            args.appdir,
            output_dir=args.output_dir,
            appimagetool_path=(
                args.appimagetool
            ),
        ).prepare()
    except Exception as exc:
        print(
            f"BŁĄD: {exc}",
            file=sys.stderr,
        )
        return 1

    if args.json:
        print(
            json.dumps(
                plan.to_dict(),
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print("===== APPIMAGE BUILD PLAN =====")
        print(
            f"Wersja: {plan.version}"
        )
        print(
            "Architektura: "
            f"{plan.architecture}"
        )
        print(
            f"AppDir: {plan.appdir_path}"
        )
        print(
            "appimagetool: "
            f"{plan.appimagetool_path}"
        )
        print(
            f"Artefakt: {plan.artifact_path}"
        )
        print(
            f"Manifest: {plan.manifest_path}"
        )
        print(
            "Gotowość: "
            + ("TAK" if plan.ready else "NIE")
        )

        if plan.errors:
            print("Problemy:")

            for error in plan.errors:
                print(f"- {error}")

    return 0 if plan.ready else 2


if __name__ == "__main__":
    raise SystemExit(main())
