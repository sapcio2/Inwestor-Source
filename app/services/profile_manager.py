from __future__ import annotations

from datetime import datetime
from pathlib import Path
import hashlib
import json
from pathlib import PurePosixPath
import shutil
import sqlite3
import stat
import tempfile
import uuid
import zipfile
from typing import Any

from app.database.migrations import (
    TARGET_SCHEMA_VERSION,
    migrate,
)

from app.config import (
    APP_NAME,
    VERSION,
    USER_DATA_DIR,
    USER_CONFIG_DIR,
    USER_STATE_DIR,
    DB_PATH,
    REPORTS_DIR,
    BACKUP_DIR,
    XTB_DIR,
    EXPORTS_DIR,
    USER_CONFIG_PATH,
    USER_SCANNER_PATH,
    LEGACY_20_DIR,
    LEGACY_19_DIR,
    ensure_user_directories,
)
from app.services.backup_retention import (
    apply_backup_retention,
)


PROFILE_MANIFEST = "manifest.json"
SUPPORTED_PROFILE_FORMAT_VERSIONS = {1}
MAX_PROFILE_MEMBERS = 50_000
MAX_PROFILE_UNCOMPRESSED_BYTES = 4 * 1024 * 1024 * 1024

EMPTY_PROFILE_TABLES = {
    "schema_migrations",
    "sqlite_sequence",
    "instruments",
    "trades",
    "cash_operations",
    "imports",
    "quotes",
    "fx_rates",
    "watchlist",
    "company_notes",
    "company_metadata",
    "risk_settings",
    "portfolio_history",
    "purchase_plans",
    "calendar_events",
    "scanner_results",
    "scanner_runs",
    "fundamentals",
    "combined_scores",
    "alert_settings",
    "alerts",
    "alert_history",
    "decision_analyses",
    "portfolio_simulations",
    "backtest_runs",
    "generated_reports",
    "automation_runs",
    "automation_tasks",
    "data_quality_issues",
    "automation_settings",
    "ike_settings",
    "app_settings",
}


def migration_steps(
    source_version: int,
    target_version: int,
) -> list[dict[str, int]]:
    """Buduje ciąg kolejnych migracji schematu."""

    source = int(source_version)
    target = int(target_version)

    if source > target:
        raise ValueError(
            "Migracja schematu wstecz nie jest obsługiwana."
        )

    return [
        {
            "from": version,
            "to": version + 1,
        }
        for version in range(source, target)
    ]


def analyze_profile_migration(
    manifest: dict[str, Any],
    *,
    target_schema_version: int = TARGET_SCHEMA_VERSION,
    allow_legacy_zero: bool = False,
) -> dict[str, Any]:
    """Analizuje zgodność schematu profilu z aplikacją."""

    target = int(target_schema_version)
    raw_source = manifest.get(
        "database_schema_version"
    )

    try:
        source = int(raw_source)
    except (TypeError, ValueError):
        return {
            "compatible": False,
            "migration_required": False,
            "direction": "unknown",
            "source_schema_version": None,
            "target_schema_version": target,
            "steps": [],
            "reason": (
                "Profil nie zawiera prawidłowej "
                "wersji schematu bazy."
            ),
        }

    if source < 0 or (
        source == 0
        and not allow_legacy_zero
    ):
        return {
            "compatible": False,
            "migration_required": False,
            "direction": "unknown",
            "source_schema_version": source,
            "target_schema_version": target,
            "steps": [],
            "reason": (
                "Profil nie zawiera obsługiwanej "
                "wersji schematu bazy."
            ),
        }

    if source > target:
        return {
            "compatible": False,
            "migration_required": False,
            "direction": "downgrade",
            "source_schema_version": source,
            "target_schema_version": target,
            "steps": [],
            "reason": (
                "Profil został utworzony przez nowszą wersję "
                "Inwestora i nie może zostać bezpiecznie "
                "otwarty w tej wersji programu."
            ),
        }

    steps = migration_steps(
        source,
        target,
    )

    return {
        "compatible": True,
        "migration_required": bool(steps),
        "direction": (
            "upgrade"
            if steps
            else "current"
        ),
        "source_schema_version": source,
        "target_schema_version": target,
        "steps": steps,
        "reason": (
            "Profil wymaga migracji schematu."
            if steps
            else "Profil używa aktualnego schematu."
        ),
    }


def database_profile_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {
            "exists": False,
            "is_empty": True,
            "size_bytes": 0,
            "business_rows": 0,
            "table_counts": {},
        }

    import sqlite3

    counts: dict[str, int] = {}
    business_rows = 0

    try:
        connection = sqlite3.connect(path)
        connection.row_factory = sqlite3.Row
        tables = [
            row["name"]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type='table'
                  AND name NOT LIKE 'sqlite_%'
                ORDER BY name
                """
            ).fetchall()
        ]

        ignored = {
            "schema_migrations",
            "risk_settings",
            "alert_settings",
            "automation_settings",
            "ike_settings",
            "app_settings",
        }

        for table in tables:
            try:
                count = int(
                    connection.execute(
                        f'SELECT COUNT(*) AS count FROM "{table}"'
                    ).fetchone()["count"]
                )
            except Exception:
                count = 0
            counts[table] = count
            if table not in ignored:
                business_rows += count

        connection.close()
    except Exception:
        return {
            "exists": True,
            "is_empty": False,
            "size_bytes": path.stat().st_size,
            "business_rows": -1,
            "table_counts": {},
            "invalid": True,
        }

    return {
        "exists": True,
        "is_empty": business_rows == 0,
        "size_bytes": path.stat().st_size,
        "business_rows": business_rows,
        "table_counts": counts,
        "invalid": False,
    }


def can_overwrite_database_automatically(path: Path) -> bool:
    state = database_profile_state(path)
    return (not state["exists"]) or bool(state["is_empty"])


def backup_database_file(path: Path, label: str = "before_migration") -> Path | None:
    if not path.exists():
        return None
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    destination = BACKUP_DIR / f"{label}_{stamp}.db"
    shutil.copy2(path, destination)
    return destination


def profile_paths() -> dict[str, str]:
    ensure_user_directories()
    return {
        "data": str(USER_DATA_DIR),
        "config": str(USER_CONFIG_DIR),
        "state": str(USER_STATE_DIR),
        "database": str(DB_PATH),
        "reports": str(REPORTS_DIR),
        "backup": str(BACKUP_DIR),
        "xtb": str(XTB_DIR),
        "exports": str(EXPORTS_DIR),
    }


def _safe_copytree(source: Path, destination: Path) -> None:
    if not source.exists():
        return
    destination.mkdir(parents=True, exist_ok=True)
    for item in source.rglob("*"):
        relative = item.relative_to(source)
        target = destination / relative
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)


def detect_legacy_installations() -> list[dict[str, str]]:
    candidates = []
    for label, path in (
        ("Inwestor 2.0", LEGACY_20_DIR),
        ("Inwestor 1.9", LEGACY_19_DIR),
    ):
        db = path / "data" / "inwestor.db"
        if db.exists():
            candidates.append(
                {
                    "label": label,
                    "path": str(path),
                    "database": str(db),
                }
            )
    return candidates


def migrate_from_legacy(
    legacy_root: Path,
    copy_reports: bool = True,
    copy_backups: bool = True,
    copy_xtb: bool = True,
    overwrite_database: bool = False,
    automatic_empty_overwrite: bool = True,
    create_database_backup: bool = True,
) -> dict[str, Any]:
    ensure_user_directories()

    source_db = legacy_root / "data" / "inwestor.db"
    if not source_db.exists():
        raise FileNotFoundError(
            f"Nie znaleziono bazy: {source_db}"
        )

    migrated = []
    destination_state = database_profile_state(DB_PATH)
    auto_overwrite = (
        automatic_empty_overwrite
        and destination_state["exists"]
        and destination_state["is_empty"]
    )

    if (
        destination_state["exists"]
        and not overwrite_database
        and not auto_overwrite
    ):
        raise FileExistsError(
            "Docelowa baza zawiera dane. Włącz nadpisanie albo wykonaj eksport profilu."
        )

    database_backup = None
    if (
        DB_PATH.exists()
        and not destination_state["is_empty"]
        and create_database_backup
    ):
        database_backup = backup_database_file(
            DB_PATH,
            label="database_before_legacy_migration",
        )

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_db, DB_PATH)
    migrated.append("database")

    legacy_config = legacy_root / "config.json"
    if legacy_config.exists():
        shutil.copy2(legacy_config, USER_CONFIG_PATH)
        migrated.append("config")

    legacy_scanner = legacy_root / "data" / "scanner_universe.csv"
    if legacy_scanner.exists():
        shutil.copy2(legacy_scanner, USER_SCANNER_PATH)
        migrated.append("scanner_universe")

    if copy_reports:
        _safe_copytree(legacy_root / "reports", REPORTS_DIR)
        migrated.append("reports")

    if copy_backups:
        _safe_copytree(legacy_root / "backup", BACKUP_DIR)
        migrated.append("backup")

    if copy_xtb:
        _safe_copytree(legacy_root / "xtb", XTB_DIR)
        migrated.append("xtb")

    return {
        "source": str(legacy_root),
        "destination": str(USER_DATA_DIR),
        "migrated": migrated,
        "automatic_empty_overwrite": auto_overwrite,
        "destination_state_before": destination_state,
        "database_backup": str(database_backup) if database_backup else "",
    }


def _backup_current_profile() -> Path:
    ensure_user_directories()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    destination = BACKUP_DIR / f"profile_before_import_{stamp}.inv"
    export_profile(
        destination,
        include_reports=False,
        include_backups=False,
    )
    apply_backup_retention(BACKUP_DIR)
    return destination


def _database_schema_version(path: Path) -> int:
    if not path.exists():
        return 0
    connection = sqlite3.connect(path)
    try:
        row = connection.execute(
            "SELECT COALESCE(MAX(version), 0) FROM schema_migrations"
        ).fetchone()
        return int(row[0] or 0)
    except sqlite3.Error:
        return 0
    finally:
        connection.close()


def _create_database_snapshot(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    source_connection = sqlite3.connect(f"file:{source}?mode=ro", uri=True)
    destination_connection = sqlite3.connect(destination)
    try:
        source_connection.backup(destination_connection)
        destination_connection.commit()
        integrity = destination_connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]
        if str(integrity).lower() != "ok":
            raise ValueError("Snapshot bazy nie przeszedł kontroli integralności.")
    finally:
        destination_connection.close()
        source_connection.close()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _archive_file_entry(archive, source: Path, archive_path: str):
    archive.write(source, archive_path)
    data = source.read_bytes()
    return {
        "path": archive_path,
        "size_bytes": len(data),
        "sha256": _sha256_bytes(data),
    }


def _archive_tree_entries(archive, source: Path, prefix: str):
    if not source.exists():
        return []
    entries = []
    for item in sorted(source.rglob("*")):
        if item.is_file():
            archive_path = str(Path(prefix) / item.relative_to(source))
            entries.append(_archive_file_entry(archive, item, archive_path))
    return entries


def _validate_created_profile(path: Path) -> None:
    manifest = inspect_profile(path)
    with zipfile.ZipFile(path, "r") as archive:
        names = set(archive.namelist())
        for item in manifest.get("files", ()):
            archive_path = str(item.get("path", ""))
            if archive_path not in names:
                raise ValueError(
                    f"Profil nie zawiera zadeklarowanego pliku: {archive_path}"
                )
            data = archive.read(archive_path)
            if len(data) != int(item.get("size_bytes", -1)):
                raise ValueError(f"Nieprawidłowy rozmiar pliku: {archive_path}")
            if _sha256_bytes(data) != str(item.get("sha256", "")):
                raise ValueError(f"Nieprawidłowa suma kontrolna: {archive_path}")


def export_profile(
    destination: Path,
    include_reports: bool = True,
    include_backups: bool = False,
    include_xtb: bool = True,
    include_logs: bool = False,
) -> dict[str, Any]:
    ensure_user_directories()
    destination = Path(destination).with_suffix(".inv")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    temporary.unlink(missing_ok=True)
    files = []

    try:
        with tempfile.TemporaryDirectory(prefix="inwestor_export_") as temp_dir:
            snapshot_path = Path(temp_dir) / "inwestor.db"
            with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
                if DB_PATH.exists():
                    _create_database_snapshot(DB_PATH, snapshot_path)
                    files.append(_archive_file_entry(
                        archive, snapshot_path, "profile/data/inwestor.db"
                    ))
                if USER_CONFIG_PATH.exists():
                    files.append(_archive_file_entry(
                        archive, USER_CONFIG_PATH, "profile/config/config.json"
                    ))
                if USER_SCANNER_PATH.exists():
                    files.append(_archive_file_entry(
                        archive,
                        USER_SCANNER_PATH,
                        "profile/data/scanner_universe.csv",
                    ))
                if include_reports:
                    files.extend(_archive_tree_entries(
                        archive, REPORTS_DIR, "profile/data/reports"
                    ))
                if include_backups:
                    files.extend(_archive_tree_entries(
                        archive, BACKUP_DIR, "profile/data/backup"
                    ))
                if include_xtb:
                    files.extend(_archive_tree_entries(
                        archive, XTB_DIR, "profile/data/xtb"
                    ))
                if include_logs:
                    files.extend(_archive_tree_entries(
                        archive, USER_STATE_DIR, "profile/state"
                    ))

                manifest = {
                    "format": "inwestor-profile",
                    "format_version": 1,
                    "app_version": VERSION,
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                    "profile_id": str(uuid.uuid4()),
                    "database_schema_version": (
                        _database_schema_version(snapshot_path)
                        if snapshot_path.exists() else 0
                    ),
                    "includes": {
                        "database": DB_PATH.exists(),
                        "config": USER_CONFIG_PATH.exists(),
                        "scanner_universe": USER_SCANNER_PATH.exists(),
                        "reports": include_reports,
                        "backups": include_backups,
                        "xtb": include_xtb,
                        "logs": include_logs,
                    },
                    "file_count": len(files),
                    "files": files,
                }
                archive.writestr(
                    PROFILE_MANIFEST,
                    json.dumps(manifest, ensure_ascii=False, indent=2),
                )

        _validate_created_profile(temporary)
        temporary.replace(destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    return {
        "path": str(destination),
        "size_bytes": destination.stat().st_size,
        "manifest": manifest,
    }

def _validated_archive_members(
    archive: zipfile.ZipFile,
) -> list[zipfile.ZipInfo]:
    members = archive.infolist()

    if len(members) > MAX_PROFILE_MEMBERS:
        raise ValueError(
            "Profil zawiera zbyt wiele plików."
        )

    total_size = sum(
        max(0, int(member.file_size))
        for member in members
    )

    if total_size > MAX_PROFILE_UNCOMPRESSED_BYTES:
        raise ValueError(
            "Profil jest zbyt duży po rozpakowaniu."
        )

    for member in members:
        name = str(member.filename or "")

        if (
            not name
            or "\\" in name
            or name.startswith("/")
        ):
            raise ValueError(
                f"Niebezpieczna ścieżka w profilu: {name!r}"
            )

        archive_path = PurePosixPath(name)

        if (
            archive_path.is_absolute()
            or ".." in archive_path.parts
            or any(
                part in {"", "."}
                for part in archive_path.parts
            )
            or (
                archive_path.parts
                and ":" in archive_path.parts[0]
            )
        ):
            raise ValueError(
                f"Niebezpieczna ścieżka w profilu: {name!r}"
            )

        mode = (
            int(member.external_attr) >> 16
        ) & 0o170000

        if mode == stat.S_IFLNK:
            raise ValueError(
                f"Profil zawiera link symboliczny: {name!r}"
            )

    return members


def _safe_extract_archive(
    archive: zipfile.ZipFile,
    destination: Path,
) -> None:
    destination.mkdir(
        parents=True,
        exist_ok=True,
    )
    root = destination.resolve()
    members = _validated_archive_members(archive)

    for member in members:
        relative = Path(
            *PurePosixPath(member.filename).parts
        )
        target = (root / relative).resolve()

        try:
            target.relative_to(root)
        except ValueError as exc:
            raise ValueError(
                "Niebezpieczna ścieżka w profilu: "
                f"{member.filename!r}"
            ) from exc

        if member.is_dir():
            target.mkdir(
                parents=True,
                exist_ok=True,
            )
            continue

        target.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with archive.open(member, "r") as source:
            with target.open("wb") as output:
                shutil.copyfileobj(source, output)


def inspect_profile(source: Path) -> dict[str, Any]:
    source = Path(source)

    if not source.is_file():
        raise FileNotFoundError(
            f"Nie znaleziono profilu: {source}"
        )
    if not zipfile.is_zipfile(source):
        raise ValueError(
            "To nie jest prawidłowe archiwum profilu."
        )

    with zipfile.ZipFile(source, "r") as archive:
        _validated_archive_members(archive)

        if PROFILE_MANIFEST not in archive.namelist():
            raise ValueError(
                "Profil nie zawiera manifest.json."
            )

        try:
            manifest = json.loads(
                archive.read(PROFILE_MANIFEST).decode("utf-8")
            )
        except Exception as exc:
            raise ValueError(
                "Nieprawidłowy manifest profilu."
            ) from exc

        if not isinstance(manifest, dict):
            raise ValueError("Nieprawidłowy manifest profilu.")
        if manifest.get("format") != "inwestor-profile":
            raise ValueError("Nieobsługiwany format profilu.")
        if manifest.get("format_version") not in SUPPORTED_PROFILE_FORMAT_VERSIONS:
            raise ValueError(
                "Nieobsługiwana wersja formatu profilu: "
                f"{manifest.get('format_version')!r}."
            )
        if not isinstance(manifest.get("includes"), dict):
            raise ValueError(
                "Manifest profilu nie zawiera prawidłowej sekcji includes."
            )

        return manifest



def _migrate_staged_database(
    database_path: Path,
    manifest: dict[str, Any],
) -> dict[str, Any]:
    analysis = analyze_profile_migration(manifest)

    if not analysis["compatible"]:
        raise ValueError(analysis["reason"])

    schema_before = _database_schema_version(database_path)

    if schema_before != analysis["source_schema_version"]:
        raise ValueError(
            "Wersja schematu bazy nie zgadza się "
            "z manifestem profilu."
        )

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        if analysis["migration_required"]:
            migrate(connection)

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if str(integrity).lower() != "ok":
            raise ValueError(
                "Baza po migracji nie przeszła "
                "kontroli integralności."
            )

        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if foreign_key_errors:
            raise ValueError(
                "Baza po migracji zawiera błędy "
                "kluczy obcych."
            )
    finally:
        connection.close()

    schema_after = _database_schema_version(database_path)

    if schema_after != TARGET_SCHEMA_VERSION:
        raise ValueError(
            "Migracja nie doprowadziła bazy "
            "do aktualnej wersji schematu."
        )

    return {
        **analysis,
        "schema_before": schema_before,
        "schema_after": schema_after,
        "integrity_check": "ok",
        "foreign_key_check": "ok",
        "executed": analysis["migration_required"],
    }


def _validate_live_database_connection(
    connection: sqlite3.Connection,
) -> None:
    integrity = connection.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    if str(integrity).lower() != "ok":
        raise ValueError(
            "Przywrócona baza nie przeszła kontroli integralności."
        )

    foreign_key_errors = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    if foreign_key_errors:
        raise ValueError(
            "Przywrócona baza zawiera błędy kluczy obcych."
        )

    row = connection.execute(
        "SELECT COALESCE(MAX(version), 0) "
        "FROM schema_migrations"
    ).fetchone()
    schema_version = int(row[0] or 0)

    if schema_version != TARGET_SCHEMA_VERSION:
        raise ValueError(
            "Przywrócona baza ma nieprawidłową wersję schematu."
        )


def _backup_into_open_database(
    source: Path,
    destination_connection: sqlite3.Connection,
) -> None:
    source_connection = sqlite3.connect(
        f"file:{source}?mode=ro",
        uri=True,
        timeout=30.0,
    )
    try:
        source_connection.backup(destination_connection)
        destination_connection.commit()
    finally:
        source_connection.close()


def _restore_live_database(
    staged: Path,
    destination: Path,
    rollback: Path,
) -> None:
    # Live restore uses SQLite Backup API instead of renaming DB_PATH.
    if not destination.exists():
        raise FileNotFoundError(
            "Aktywna baza nie istnieje dla live restore."
        )

    if rollback.exists():
        rollback.unlink()

    _create_database_snapshot(destination, rollback)

    connection = sqlite3.connect(
        destination,
        timeout=30.0,
        check_same_thread=False,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 30000")

    try:
        _backup_into_open_database(staged, connection)
        _validate_live_database_connection(connection)
    except Exception as restore_error:
        rollback_error = None

        try:
            _backup_into_open_database(rollback, connection)
            _validate_live_database_connection(connection)
        except Exception as exc:
            rollback_error = exc
        finally:
            connection.close()

        if rollback_error is not None:
            raise ValueError(
                "Restore aktywnej bazy SQLite nie powiódł się, "
                "a rollback bazy również zakończył się błędem: "
                f"{rollback_error}"
            ) from restore_error

        if isinstance(restore_error, ValueError):
            raise restore_error

        raise ValueError(
            "Restore aktywnej bazy SQLite nie powiódł się. "
            "Poprzednia baza została przywrócona."
        ) from restore_error

    connection.close()


def _prepare_staged_file(
    source: Path,
    destination: Path,
) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    staged = destination.with_name(destination.name + ".restore-new")
    staged.unlink(missing_ok=True)
    shutil.copy2(source, staged)
    return staged


def _prepare_staged_tree(
    source: Path,
    destination: Path,
) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    staged = destination.with_name(destination.name + ".restore-new")

    if staged.exists():
        shutil.rmtree(staged)

    if destination.exists():
        shutil.copytree(destination, staged)
    else:
        staged.mkdir(parents=True, exist_ok=True)

    _safe_copytree(source, staged)
    return staged


def _swap_staged_path(
    staged: Path,
    destination: Path,
    rollback: Path,
) -> None:
    if rollback.exists():
        if rollback.is_dir():
            shutil.rmtree(rollback)
        else:
            rollback.unlink()

    if destination.exists():
        destination.replace(rollback)

    try:
        staged.replace(destination)
    except Exception:
        if rollback.exists():
            rollback.replace(destination)
        raise


def _rollback_swapped_paths(
    swapped: list[tuple[Path, Path]],
) -> None:
    for destination, rollback in reversed(swapped):
        if destination.exists():
            if destination.is_dir():
                shutil.rmtree(destination)
            else:
                destination.unlink()

        if rollback.exists():
            rollback.replace(destination)


def _remove_restore_path(path: Path) -> None:
    if not path.exists():
        return
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def import_profile(
    source: Path,
    replace_database: bool = True,
    import_reports: bool = True,
    import_backups: bool = False,
    import_xtb: bool = True,
    create_preimport_backup: bool = True,
) -> dict[str, Any]:
    ensure_user_directories()
    source = Path(source)
    manifest = inspect_profile(source)
    _validate_created_profile(source)

    preimport_backup = None
    if create_preimport_backup and DB_PATH.exists():
        preimport_backup = _backup_current_profile()

    staged_paths: list[Path] = []
    rollback_paths: list[Path] = []
    swapped: list[tuple[Path, Path]] = []
    imported: list[str] = []
    migration_result = {
        "compatible": True,
        "migration_required": False,
        "direction": "not_applicable",
        "source_schema_version": None,
        "target_schema_version": TARGET_SCHEMA_VERSION,
        "steps": [],
        "reason": "Profil nie zawiera bazy danych.",
        "schema_before": None,
        "schema_after": None,
        "integrity_check": "not_applicable",
        "foreign_key_check": "not_applicable",
        "executed": False,
    }

    try:
        with tempfile.TemporaryDirectory(
            prefix="inwestor_profile_"
        ) as temp_dir:
            temp_root = Path(temp_dir)
            with zipfile.ZipFile(source, "r") as archive:
                _safe_extract_archive(archive, temp_root)

            profile_root = temp_root / "profile"
            source_db = profile_root / "data" / "inwestor.db"
            source_config = profile_root / "config" / "config.json"
            source_scanner = profile_root / "data" / "scanner_universe.csv"

            operations: list[tuple[str, Path, Path, bool]] = []

            if source_db.exists():
                if DB_PATH.exists() and not replace_database:
                    raise FileExistsError(
                        "Baza już istnieje, a opcja nadpisania jest wyłączona."
                    )
                operations.append(("database", source_db, DB_PATH, False))

            if source_config.exists():
                operations.append(("config", source_config, USER_CONFIG_PATH, False))

            if source_scanner.exists():
                operations.append(
                    ("scanner_universe", source_scanner, USER_SCANNER_PATH, False)
                )

            reports_source = profile_root / "data" / "reports"
            if import_reports and reports_source.exists():
                operations.append(("reports", reports_source, REPORTS_DIR, True))

            backups_source = profile_root / "data" / "backup"
            if import_backups and backups_source.exists():
                operations.append(("backups", backups_source, BACKUP_DIR, True))

            xtb_source = profile_root / "data" / "xtb"
            if import_xtb and xtb_source.exists():
                operations.append(("xtb", xtb_source, XTB_DIR, True))

            prepared = []
            for name, operation_source, destination, is_tree in operations:
                staged = (
                    _prepare_staged_tree(operation_source, destination)
                    if is_tree
                    else _prepare_staged_file(operation_source, destination)
                )
                rollback = destination.with_name(destination.name + ".restore-old")

                if name == "database":
                    migration_result = _migrate_staged_database(
                        staged,
                        manifest,
                    )

                staged_paths.append(staged)
                rollback_paths.append(rollback)
                prepared.append((name, staged, destination, rollback))

            database_item = None

            for name, staged, destination, rollback in prepared:
                if name == "database":
                    database_item = (
                        name,
                        staged,
                        destination,
                        rollback,
                    )
                    continue

                _swap_staged_path(
                    staged,
                    destination,
                    rollback,
                )
                swapped.append((destination, rollback))
                imported.append(name)

            if database_item is not None:
                name, staged, destination, rollback = database_item

                if destination.exists():
                    _restore_live_database(
                        staged,
                        destination,
                        rollback,
                    )
                else:
                    _swap_staged_path(
                        staged,
                        destination,
                        rollback,
                    )

                imported.append(name)

    except Exception:
        _rollback_swapped_paths(swapped)
        raise

    finally:
        for staged in staged_paths:
            _remove_restore_path(staged)

        for rollback in rollback_paths:
            _remove_restore_path(rollback)

    return {
        "source": str(source),
        "manifest": manifest,
        "imported": imported,
        "preimport_backup": str(preimport_backup) if preimport_backup else "",
        "transactional": True,
        "migration": migration_result,
    }

def profile_statistics() -> dict[str, Any]:
    ensure_user_directories()

    def folder_size(path: Path) -> int:
        if not path.exists():
            return 0
        return sum(
            item.stat().st_size
            for item in path.rglob("*")
            if item.is_file()
        )

    db_size = DB_PATH.stat().st_size if DB_PATH.exists() else 0
    report_count = sum(1 for path in REPORTS_DIR.rglob("*") if path.is_file())
    backup_count = sum(1 for path in BACKUP_DIR.rglob("*") if path.is_file())
    xtb_count = sum(1 for path in XTB_DIR.rglob("*") if path.is_file())

    return {
        "database_exists": DB_PATH.exists(),
        "database_size": db_size,
        "reports_size": folder_size(REPORTS_DIR),
        "backup_size": folder_size(BACKUP_DIR),
        "xtb_size": folder_size(XTB_DIR),
        "report_count": report_count,
        "backup_count": backup_count,
        "xtb_count": xtb_count,
        "total_size": (
            db_size
            + folder_size(REPORTS_DIR)
            + folder_size(BACKUP_DIR)
            + folder_size(XTB_DIR)
        ),
    }
