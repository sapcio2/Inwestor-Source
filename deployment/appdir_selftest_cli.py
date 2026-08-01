from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.services.appdir_runtime_validator import (
    AppDirRuntimeValidator,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Wykonuje self-test AppDir "
            "Inwestora 4.0."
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
        "--json",
        action="store_true",
    )
    parser.add_argument(
        "--strict-warnings",
        action="store_true",
    )
    return parser


def main(
    argv: list[str] | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    report = AppDirRuntimeValidator(
        args.appdir
    ).validate()

    if args.json:
        print(
            json.dumps(
                report.to_dict(),
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print("===== APPDIR RUNTIME SELF-TEST =====")

        for check in report.checks:
            if check.ok:
                status = "OK"
            elif check.severity == "warning":
                status = "OSTRZEŻENIE"
            else:
                status = "BŁĄD"

            print(
                f"[{status}] "
                f"{check.name}: "
                f"{check.detail}"
            )

        print()
        print(
            "Wynik: "
            + (
                "OK"
                if report.ok
                else "FAILED"
            )
        )
        print(
            f"Błędy: {len(report.errors)}"
        )
        print(
            f"Ostrzeżenia: "
            f"{len(report.warnings)}"
        )

    if not report.ok:
        return 1

    if (
        args.strict_warnings
        and report.warnings
    ):
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
