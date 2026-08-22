from __future__ import annotations

from pathlib import Path
import ast
import json
import sys


REQUIRED_PATHS = (
    "app",
    "app/startup_launcher.py",
    "data",
    "desktop/inwestor.svg",
    "config.json",
    "main.py",
    "requirements.txt",
    "start_release.sh",
    "install_release.sh",
    "deployment/backend_cli.py",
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

    startup_path = root / "app/startup_launcher.py"
    if startup_path.exists():
        try:
            ast.parse(
                startup_path.read_text(encoding="utf-8")
            )
        except SyntaxError as exc:
            errors.append(
                f"Błąd składni app/startup_launcher.py: {exc}"
            )

    backend_cli_path = root / "deployment/backend_cli.py"
    if backend_cli_path.exists():
        try:
            ast.parse(
                backend_cli_path.read_text(encoding="utf-8")
            )
        except SyntaxError as exc:
            errors.append(
                f"Błąd składni deployment/backend_cli.py: {exc}"
            )

    start_release_path = root / "start_release.sh"
    if start_release_path.exists():
        launcher_text = start_release_path.read_text(
            encoding="utf-8"
        )
        if "-m app.startup_launcher" not in launcher_text:
            errors.append(
                "start_release.sh nie używa "
                "kanonicznego app.startup_launcher"
            )

    return errors


def main() -> int:
    root = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path("dist/Inwestor_5_Release")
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
