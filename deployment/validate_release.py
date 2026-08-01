from __future__ import annotations

from pathlib import Path
import ast
import json
import sys


REQUIRED_PATHS = (
    "app",
    "data",
    "desktop/inwestor.svg",
    "config.json",
    "main.py",
    "requirements.txt",
    "start_release.sh",
    "install_release.sh",
    "release_info.json",
)

FORBIDDEN_NAMES = {
    ".git",
    ".venv",
    ".venv_from_3_10_backup",
    "tests",
    "tools",
    "__pycache__",
}


def validate_release(root: Path) -> list[str]:
    errors: list[str] = []
    root = Path(root)

    if not root.is_dir():
        return [f"Katalog wydania nie istnieje: {root}"]

    for relative in REQUIRED_PATHS:
        if not (root / relative).exists():
            errors.append(
                f"Brak wymaganego elementu: {relative}"
            )

    for path in root.rglob("*"):
        if path.name in FORBIDDEN_NAMES:
            errors.append(
                f"Zabroniony element w wydaniu: {path}"
            )

        if path.is_file() and (
            path.suffix in {".pyc", ".pyo", ".bak"}
            or ".bak_" in path.name
        ):
            errors.append(
                f"Zabroniony plik w wydaniu: {path}"
            )

    info_path = root / "release_info.json"
    if info_path.exists():
        try:
            info = json.loads(
                info_path.read_text(encoding="utf-8")
            )
        except Exception as exc:
            errors.append(
                f"Nieprawidłowy release_info.json: {exc}"
            )
        else:
            if info.get("format") != "inwestor-release":
                errors.append(
                    "Nieprawidłowy format release_info.json"
                )
            if not info.get("version"):
                errors.append(
                    "Brak wersji w release_info.json"
                )

    main_path = root / "main.py"
    if main_path.exists():
        try:
            ast.parse(
                main_path.read_text(encoding="utf-8")
            )
        except SyntaxError as exc:
            errors.append(
                f"Błąd składni main.py: {exc}"
            )

    return errors


def main() -> int:
    root = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path("dist/Inwestor_4_Release")
    )

    errors = validate_release(root)

    if errors:
        print("WALIDACJA NIEUDANA")
        for error in errors:
            print(f"- {error}")
        return 1

    print("WALIDACJA OK")
    print(f"Katalog: {root.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
