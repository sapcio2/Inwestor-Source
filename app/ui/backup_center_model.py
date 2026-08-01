from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class BackupRecord:
    path: Path
    size_bytes: int
    modified_at: datetime

    @property
    def name(self) -> str:
        return self.path.name


def default_backup_filename(
    now: datetime | None = None,
) -> str:
    moment = now or datetime.now()
    return moment.strftime(
        "Inwestor_%Y-%m-%d_%H-%M-%S.inv"
    )


def collect_backup_records(
    directories: Iterable[Path],
    *,
    limit: int = 10,
) -> list[BackupRecord]:
    records: list[BackupRecord] = []
    seen: set[Path] = set()

    for directory in directories:
        root = Path(directory)

        if not root.exists():
            continue

        for path in root.glob("*.inv"):
            resolved = path.resolve()

            if resolved in seen or not path.is_file():
                continue

            seen.add(resolved)
            stat = path.stat()
            records.append(
                BackupRecord(
                    path=path,
                    size_bytes=stat.st_size,
                    modified_at=datetime.fromtimestamp(
                        stat.st_mtime
                    ),
                )
            )

    records.sort(
        key=lambda item: item.modified_at,
        reverse=True,
    )

    return records[:max(0, int(limit))]


def format_backup_timestamp(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")
