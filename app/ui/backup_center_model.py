from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from app.services.backup_manager import (
    backup_kind_label,
    detect_backup_kind,
)


@dataclass(frozen=True)
class BackupRecord:
    path: Path
    size_bytes: int
    modified_at: datetime
    kind: str = "manual"

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def kind_label(self) -> str:
        return backup_kind_label(self.kind)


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
    automatic_directory: Path | None = None,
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
                    kind=(
                        detect_backup_kind(
                            path,
                            automatic_directory=automatic_directory,
                        )
                        if automatic_directory is not None
                        else "manual"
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
@dataclass(frozen=True)
class BackupInspection:
    path: Path
    status: str
    status_label: str
    compatible: bool
    migration_required: bool
    app_version: str
    schema_version: int | None
    target_schema_version: int | None
    created_at: str
    profile_id: str
    file_count: int
    reason: str
    manifest: dict[str, Any]


def inspect_backup_file(
    path: Path,
) -> BackupInspection:
    """Sprawdza manifest i zgodność backupu bez zmiany danych."""

    from app.services.profile_manager import (
        analyze_profile_migration,
        inspect_profile,
    )

    source = Path(path)

    try:
        manifest = inspect_profile(source)
        migration = analyze_profile_migration(
            manifest
        )
    except Exception as exc:
        return BackupInspection(
            path=source,
            status="error",
            status_label="Uszkodzony lub nieprawidłowy",
            compatible=False,
            migration_required=False,
            app_version="—",
            schema_version=None,
            target_schema_version=None,
            created_at="—",
            profile_id="—",
            file_count=0,
            reason=str(exc),
            manifest={},
        )

    compatible = bool(
        migration.get("compatible")
    )
    migration_required = bool(
        migration.get("migration_required")
    )

    if not compatible:
        status = "incompatible"
        label = "Niezgodny z tą wersją"
    elif migration_required:
        status = "migration_required"
        label = "Wymaga migracji"
    else:
        status = "current"
        label = "Zgodny i aktualny"

    raw_schema = manifest.get(
        "database_schema_version"
    )
    try:
        schema_version = int(raw_schema)
    except (TypeError, ValueError):
        schema_version = None

    raw_target = migration.get(
        "target_schema_version"
    )
    try:
        target_schema_version = int(
            raw_target
        )
    except (TypeError, ValueError):
        target_schema_version = None

    raw_count = manifest.get(
        "file_count",
        len(manifest.get("files", ())),
    )
    try:
        file_count = int(raw_count)
    except (TypeError, ValueError):
        file_count = 0

    return BackupInspection(
        path=source,
        status=status,
        status_label=label,
        compatible=compatible,
        migration_required=migration_required,
        app_version=str(
            manifest.get("app_version") or "—"
        ),
        schema_version=schema_version,
        target_schema_version=(
            target_schema_version
        ),
        created_at=str(
            manifest.get("created_at") or "—"
        ),
        profile_id=str(
            manifest.get("profile_id") or "—"
        ),
        file_count=file_count,
        reason=str(
            migration.get("reason") or ""
        ),
        manifest=manifest,
    )
