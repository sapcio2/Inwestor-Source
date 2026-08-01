from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.services.installer_service import (
    InstallMode,
    installer_report,
    require_system_privileges,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Diagnostyka i przygotowanie "
            "instalacji Inwestora 4.0."
        )
    )
    parser.add_argument(
        "--mode",
        choices=[
            InstallMode.USER.value,
            InstallMode.SYSTEM.value,
        ],
        default=InstallMode.USER.value,
    )
    parser.add_argument(
        "--json",
        action="store_true",
    )
    parser.add_argument(
        "--home",
        type=Path,
        default=None,
        help=argparse.SUPPRESS,
    )
    return parser


def main(
    argv: list[str] | None = None,
) -> int:
    args = build_parser().parse_args(argv)

    try:
        require_system_privileges(
            args.mode
        )
        report = installer_report(
            args.mode,
            home=args.home,
        )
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
        return 0 if report.ready else 2

    print("===== INSTALLER DIAGNOSTICS =====")
    print(f"Tryb: {report.mode}")
    print(
        "System: "
        f"{report.distribution}"
    )
    print(
        "Python: "
        f"{report.python_version}"
    )
    print()

    for check in report.checks:
        status = "OK" if check.ok else "BRAK"
        requirement = (
            "wymagane"
            if check.required
            else "opcjonalne"
        )
        print(
            f"{check.name:28} "
            f"{status:6} "
            f"({requirement}) "
            f"{check.details}"
        )

    print()
    print(
        "Katalog programu: "
        f"{report.paths.application_dir}"
    )
    print(
        "Launcher: "
        f"{report.paths.launcher_path}"
    )
    print(
        "Desktop: "
        f"{report.paths.desktop_path}"
    )
    print(
        "Ikona: "
        f"{report.paths.icon_path}"
    )
    print()
    print(
        "READY: "
        + ("YES" if report.ready else "NO")
    )
    return 0 if report.ready else 2


if __name__ == "__main__":
    raise SystemExit(main())
