from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from app.services.offline_dependency_bundle import OfflineDependencyBundle


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Buduje zależności offline Inwestora.")
    parser.add_argument("--requirements", type=Path, default=Path("requirements.txt"))
    parser.add_argument("--wheelhouse", type=Path, default=Path("dist/offline_wheels"))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = OfflineDependencyBundle(args.requirements, wheelhouse_dir=args.wheelhouse).build()
    except Exception as exc:
        print(f"BŁĄD: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print("OFFLINE WHEELHOUSE OK")
        print(f"Katalog: {result.wheelhouse_dir}")
        print(f"Python: {result.python_version}")
        print(f"Tag: {result.python_tag}")
        print(f"Koła: {result.wheel_count}")
        print(f"Rozmiar: {result.total_size_bytes} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
