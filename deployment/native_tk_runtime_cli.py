from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.services.native_tk_runtime import (
    NativeTkRuntimeBundler,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Dołącza natywny runtime Tcl/Tk "
            "do AppDir Inwestora 4.0."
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
        "--validate-only",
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
    bundler = NativeTkRuntimeBundler(
        args.appdir
    )

    try:
        if args.validate_only:
            bundler.validate()
            print("NATIVE TCL/TK VALIDATION OK")
            return 0

        result = bundler.bundle()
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
        print("NATIVE TCL/TK RUNTIME OK")
        print(
            f"AppDir: {result.appdir_path}"
        )
        print(
            "Moduł _tkinter: "
            f"{result.tkinter_extension}"
        )
        print(
            "Biblioteki natywne: "
            f"{len(result.libraries)}"
        )
        print(
            f"Tcl: {result.tcl_library}"
        )
        print(
            f"Tk: {result.tk_library}"
        )
        print(
            f"Metadane: {result.metadata_path}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
