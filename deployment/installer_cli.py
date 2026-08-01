from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.services.installer_service import (
    InstallAction,
    InstallMode,
    InstallerService,
    installer_report,
    require_system_privileges,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Instalacja i diagnostyka "
            "Inwestora 4.0."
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
        "--action",
        choices=[
            item.value
            for item in InstallAction
        ],
        default=None,
        help=(
            "Akcja instalatora. Bez tego argumentu "
            "uruchamiana jest diagnostyka zgodna "
            "z wcześniejszą wersją CLI."
        ),
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=Path.cwd(),
    )
    parser.add_argument(
        "--application-dir",
        type=Path,
        default=None,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--home",
        type=Path,
        default=None,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--skip-dependencies",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--diagnostics-only",
        action="store_true",
    )
    parser.add_argument(
        "--desktop-integration",
        action="store_true",
        help=(
            "Instaluje launcher, ikonę i wpis "
            "w menu po instalacji aplikacji."
        ),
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
        require_system_privileges(
            args.mode
        )

        if (
            args.diagnostics_only
            or args.action is None
        ):
            report = installer_report(
                args.mode,
                home=args.home,
            )

            if args.json:
                print(
                    json.dumps(
                        report.to_dict(),
                        ensure_ascii=False,
                        indent=2,
                    )
                )
            else:
                print(
                    "READY: "
                    + (
                        "YES"
                        if report.ready
                        else "NO"
                    )
                )

            return 0 if report.ready else 2

        service = InstallerService(
            args.source,
            mode=args.mode,
            home=args.home,
            application_dir=(
                args.application_dir
            ),
        )
        result = service.install(
            args.action,
            install_dependencies=(
                not args.skip_dependencies
            ),
        )

        desktop_result = None
        if (
            args.desktop_integration
            and result.validation.ok
        ):
            desktop_result = (
                service.install_desktop_integration()
            )
    except Exception as exc:
        print(
            f"BŁĄD: {exc}",
            file=sys.stderr,
        )
        return 1

    if args.json:
        payload = result.to_dict()
        if desktop_result is not None:
            payload["desktop_integration"] = (
                desktop_result.to_dict()
            )
        print(
            json.dumps(
                payload,
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print("INSTALLATION OK")
        print(
            f"Akcja: {result.action}"
        )
        print(
            "Katalog programu: "
            f"{result.application_dir}"
        )
        print(
            "Walidacja: "
            + (
                "OK"
                if result.validation.ok
                else "BŁĄD"
            )
        )
        if desktop_result is not None:
            print("Desktop Integration: OK")
            print(
                "Launcher: "
                f"{desktop_result.launcher_path}"
            )
            print(
                "Menu: "
                f"{desktop_result.desktop_path}"
            )
            print(
                "Ikona: "
                f"{desktop_result.icon_path}"
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
