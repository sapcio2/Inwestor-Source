from __future__ import annotations

import argparse
from pathlib import Path
import sys

from app.services.systemd_backend_service import (
    SystemdBackendServiceConfig,
    render_systemd_backend_service,
    write_systemd_backend_service,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generuje jednostkę systemd backendu LAN Inwestora 5.0."
    )
    parser.add_argument(
        "--user",
        default="inwestor",
        help="Użytkownik Debiana uruchamiający backend.",
    )
    parser.add_argument(
        "--home",
        type=Path,
        help="HOME użytkownika. Domyślnie /home/<user>.",
    )
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--appdir",
        type=Path,
        default=Path("/opt/inwestor/AppDir"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Zapisz jednostkę do pliku. Bez tej opcji treść trafia na stdout.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Sprawdź konfigurację bez zapisywania pliku.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        config = SystemdBackendServiceConfig(
            user=args.user,
            home=args.home,
            port=args.port,
            appdir=args.appdir,
        )
        content = render_systemd_backend_service(config)

        if args.check:
            print("SYSTEMD BACKEND SERVICE CONFIGURATION OK")
            print(f"User: {config.user}")
            print(f"Home: {config.resolved_home()}")
            print(f"Port: {config.port}")
            print(f"AppDir: {config.appdir}")
            return 0

        if args.output is None:
            print(content, end="")
            return 0

        path = write_systemd_backend_service(args.output, config)
        print("SYSTEMD BACKEND SERVICE OK")
        print(f"Plik: {path}")
        return 0
    except Exception as exc:
        print(f"BŁĄD: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
