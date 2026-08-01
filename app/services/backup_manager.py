from __future__ import annotations

from pathlib import Path
import os
import subprocess
from typing import Iterable


BACKUP_KIND_MANUAL = "manual"
BACKUP_KIND_AUTOMATIC = "automatic"


def backup_kind_label(kind: str) -> str:
    return (
        "Automatyczny"
        if str(kind).strip().lower() == BACKUP_KIND_AUTOMATIC
        else "Ręczny"
    )


def detect_backup_kind(path: Path, *, automatic_directory: Path) -> str:
    source = Path(path).resolve()
    root = Path(automatic_directory).resolve()
    try:
        source.relative_to(root)
    except ValueError:
        return BACKUP_KIND_MANUAL
    return BACKUP_KIND_AUTOMATIC


def is_managed_backup(path: Path, directories: Iterable[Path]) -> bool:
    source = Path(path).resolve()
    if not source.is_file() or source.suffix.lower() != ".inv":
        return False

    for directory in directories:
        try:
            source.relative_to(Path(directory).resolve())
            return True
        except ValueError:
            continue
    return False


def delete_managed_backup(path: Path, *, directories: Iterable[Path]) -> Path:
    source = Path(path)
    if not is_managed_backup(source, directories):
        raise ValueError("Plik nie jest zarządzanym backupem Inwestora.")
    resolved = source.resolve()
    resolved.unlink()
    return resolved


def open_directory(path: Path) -> None:
    directory = Path(path).resolve()
    if not directory.is_dir():
        raise FileNotFoundError(f"Katalog nie istnieje: {directory}")

    if os.name == "nt":
        os.startfile(directory)  # type: ignore[attr-defined]
        return

    subprocess.Popen(
        ["xdg-open", str(directory)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
