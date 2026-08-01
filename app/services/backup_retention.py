from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

from app.config import USER_CONFIG_PATH


DEFAULT_AUTOMATIC_BACKUP_LIMIT = 20
MIN_AUTOMATIC_BACKUP_LIMIT = 1
MAX_AUTOMATIC_BACKUP_LIMIT = 200


@dataclass(frozen=True, slots=True)
class RetentionResult:
    limit: int
    total_before: int
    total_after: int
    deleted: tuple[Path, ...]
    protected: tuple[Path, ...]


def normalize_retention_limit(value: Any, default: int = DEFAULT_AUTOMATIC_BACKUP_LIMIT) -> int:
    try:
        value = int(value)
    except (TypeError, ValueError):
        value = int(default)
    return max(MIN_AUTOMATIC_BACKUP_LIMIT, min(MAX_AUTOMATIC_BACKUP_LIMIT, value))


def load_retention_limit(config_path: Path = USER_CONFIG_PATH) -> int:
    path = Path(config_path)
    if not path.exists():
        return DEFAULT_AUTOMATIC_BACKUP_LIMIT

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return DEFAULT_AUTOMATIC_BACKUP_LIMIT

    if not isinstance(data, dict):
        return DEFAULT_AUTOMATIC_BACKUP_LIMIT

    section = data.get("backup", {})
    if not isinstance(section, dict):
        return DEFAULT_AUTOMATIC_BACKUP_LIMIT

    return normalize_retention_limit(section.get("automatic_retention_limit"))


def save_retention_limit(limit: int, config_path: Path = USER_CONFIG_PATH) -> int:
    path = Path(config_path)
    normalized = normalize_retention_limit(limit)
    data = {}

    if path.exists():
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            loaded = {}
        if isinstance(loaded, dict):
            data = loaded

    section = data.get("backup", {})
    if not isinstance(section, dict):
        section = {}

    section["automatic_retention_limit"] = normalized
    data["backup"] = section

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return normalized


def _automatic_backup_files(directory: Path) -> list[Path]:
    root = Path(directory)
    if not root.exists():
        return []

    files = [path for path in root.glob("*.inv") if path.is_file()]
    files.sort(
        key=lambda item: (item.stat().st_mtime, item.name),
        reverse=True,
    )
    return files


def _protected_backups(files: list[Path]) -> set[Path]:
    protected = set()

    if files:
        protected.add(files[0])

    before_import = [
        path
        for path in files
        if path.name.startswith("profile_before_import_")
    ]
    if before_import:
        protected.add(before_import[0])

    return protected


def apply_backup_retention(
    directory: Path,
    *,
    limit: int | None = None,
    config_path: Path = USER_CONFIG_PATH,
) -> RetentionResult:
    normalized_limit = (
        load_retention_limit(config_path)
        if limit is None
        else normalize_retention_limit(limit)
    )

    files = _automatic_backup_files(directory)
    protected = _protected_backups(files)
    kept = []
    deleted = []

    for path in files:
        if path in protected:
            kept.append(path)
            continue

        if len(kept) < normalized_limit:
            kept.append(path)
            continue

        path.unlink()
        deleted.append(path)

    return RetentionResult(
        limit=normalized_limit,
        total_before=len(files),
        total_after=len(files) - len(deleted),
        deleted=tuple(deleted),
        protected=tuple(sorted(protected, key=lambda item: item.name)),
    )
