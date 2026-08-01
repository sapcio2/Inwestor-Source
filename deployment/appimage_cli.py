from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.services.appimage_builder import (
    AppImageBuilder,
)
from app.services.appimage_tool_manager import (
    AppImageToolManager,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Buduje AppImage Inwestora 4.0."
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
        "--download-tool",
        action="store_true",
        help=(
            "Pobierz oficjalny appimagetool, "
            "jeżeli nie jest dostępny."
        ),
    )
    parser.add_argument(
        "--force-download-tool",
        action="store_true",
    )
    parser.add_argument(
        "--tool-url",
    )
    parser.add_argument(
        "--prepare-only",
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
    tool_path = args.appimagetool

    try:
        if tool_path is None and (
            args.download_tool
            or args.force_download_tool
        ):
            info = AppImageToolManager(
                source_url=args.tool_url,
            ).ensure(
                force_download=(
                    args.force_download_tool
                )
            )
            tool_path = info.path

        builder = AppImageBuilder(
            args.appdir,
            output_dir=args.output_dir,
            appimagetool_path=tool_path,
        )

        if args.prepare_only:
            plan = builder.prepare()

            if args.json:
                print(
                    json.dumps(
                        plan.to_dict(),
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            else:
                _print_plan(plan)

            return 0 if plan.ready else 2

        result = builder.build()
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
        print("APPIMAGE OK")
        print(
            f"Wersja: {result.version}"
        )
        print(
            "Architektura: "
            f"{result.architecture}"
        )
        print(
            f"Plik: {result.artifact_path}"
        )
        print(
            "Rozmiar: "
            f"{result.artifact_size_bytes} B"
        )
        print(
            f"SHA256: {result.artifact_sha256}"
        )
        print(
            "Plik SHA256: "
            f"{result.checksum_path}"
        )
        print(
            f"Raport: {result.report_path}"
        )
        print(
            "appimagetool: "
            f"{result.appimagetool_path}"
        )
        print(
            "Walidacja: "
            f"{result.validation_output}"
        )
        print(
            "Czas budowy: "
            f"{result.build_seconds:.3f} s"
        )

    return 0


def _print_plan(plan) -> None:
    print("===== APPIMAGE BUILD PLAN =====")
    print(f"Wersja: {plan.version}")
    print(
        "Architektura: "
        f"{plan.architecture}"
    )
    print(f"AppDir: {plan.appdir_path}")
    print(
        "appimagetool: "
        f"{plan.appimagetool_path}"
    )
    print(f"Artefakt: {plan.artifact_path}")
    print(f"Manifest: {plan.manifest_path}")
    print(
        "Gotowość: "
        + ("TAK" if plan.ready else "NIE")
    )

    if plan.errors:
        print("Problemy:")

        for error in plan.errors:
            print(f"- {error}")


if __name__ == "__main__":
    raise SystemExit(main())
