from __future__ import annotations

import argparse
from dataclasses import replace
import json
import sys

import uvicorn

from app.backend.config import (
    BackendSettings,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Uruchamia backend webowy "
            "Inwestora 5.0."
        )
    )
    parser.add_argument(
        "--host",
        help=(
            "Adres nasłuchiwania. Domyślnie 127.0.0.1. "
            "Do prostego dostępu LAN użyj --lan."
        ),
    )
    parser.add_argument(
        "--lan",
        action="store_true",
        help=(
            "Udostępnij backend urządzeniom w sieci lokalnej "
            "przez host 0.0.0.0."
        ),
    )
    parser.add_argument(
        "--port",
        type=int,
    )
    parser.add_argument(
        "--reload",
        action="store_true",
    )
    parser.add_argument(
        "--log-level",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=(
            "Sprawdź konfigurację bez "
            "uruchamiania serwera."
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
        environment = (
            BackendSettings.from_environment()
        )
        if args.lan and args.host is not None:
            raise ValueError(
                "Opcji --lan i --host nie można używać jednocześnie."
            )

        resolved_host = (
            "0.0.0.0"
            if args.lan
            else (
                args.host
                if args.host is not None
                else environment.host
            )
        )

        settings = replace(
            environment,
            host=resolved_host,
            port=(
                args.port
                if args.port is not None
                else environment.port
            ),
            reload=(
                args.reload
                or environment.reload
            ),
            log_level=(
                args.log_level
                if args.log_level is not None
                else environment.log_level
            ),
        )
        settings.validate()
    except Exception as exc:
        print(
            f"BŁĄD: {exc}",
            file=sys.stderr,
        )
        return 1

    if args.check:
        if args.json:
            print(
                json.dumps(
                    settings.to_dict(),
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            print(
                "BACKEND CONFIGURATION OK"
            )
            print(
                f"Host: {settings.host}"
            )
            print(
                f"Port: {settings.port}"
            )
            print(
                f"Reload: {settings.reload}"
            )
            print(
                "Log level: "
                f"{settings.log_level}"
            )
            if settings.host == "0.0.0.0":
                print("Tryb dostępu: LAN")
                print(
                    "Adres z innego urządzenia: "
                    f"http://<adres-ip-komputera>:{settings.port}"
                )
            else:
                print("Tryb dostępu: tylko lokalny")
                print(
                    "Adres: "
                    f"http://{settings.host}:{settings.port}"
                )

        return 0

    uvicorn.run(
        "app.backend.application:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level=settings.log_level,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
