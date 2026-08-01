from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.services.appdir_cleanup import (
    AppDirCleanup,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Czyści AppDir Inwestora 4.0 "
            "ze zbędnych artefaktów."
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
        "--scan-only",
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

    cleanup = AppDirCleanup(
        args.appdir
    )

    try:
        if args.scan_only:
            candidates = cleanup.scan()
            payload = {
                "appdir_path": str(
                    cleanup.appdir_path
                ),
                "candidate_count": len(
                    candidates
                ),
                "candidates": [
                    candidate.to_dict()
                    for candidate in candidates
                ],
            }

            if args.json:
                print(
                    json.dumps(
                        payload,
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            else:
                print(
                    "Kandydaci do usunięcia: "
                    f"{len(candidates)}"
                )

                for candidate in candidates:
                    print(
                        f"- {candidate.kind}: "
                        f"{candidate.path}"
                    )

            return 0

        report = cleanup.cleanup()
    except Exception as exc:
        print(
            f"BŁĄD: {exc}",
            file=sys.stderr,
        )
        return 1

    if args.json:
        print(
            json.dumps(
                report.to_dict(),
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print("APPDIR CLEANUP OK")
        print(
            f"AppDir: {report.appdir_path}"
        )
        print(
            "Wykryte elementy: "
            f"{report.scanned_count}"
        )
        print(
            "Usunięte elementy: "
            f"{report.removed_count}"
        )
        print(
            "Odzyskane miejsce: "
            f"{report.removed_size_bytes} B"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
