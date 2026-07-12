from __future__ import annotations

from datetime import datetime
from pathlib import Path
import json
import shutil
import sqlite3
import tempfile
import zipfile
from typing import Any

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


PROFILE_MANIFEST = "manifest.json"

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
    export_profile(destination, include_reports=False, include_backups=False)
    return destination


def export_profile(
    destination: Path,
    include_reports: bool = True,
    include_backups: bool = False,
    include_xtb: bool = True,
    include_logs: bool = False,
) -> dict[str, Any]:
    ensure_user_directories()
    destination = destination.with_suffix(".inv")
    destination.parent.mkdir(parents=True, exist_ok=True)

    manifest = {
        "format": "inwestor-profile",
        "format_version": 1,
        "app_version": VERSION,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "includes": {
            "database": DB_PATH.exists(),
            "config": USER_CONFIG_PATH.exists(),
            "scanner_universe": USER_SCANNER_PATH.exists(),
            "reports": include_reports,
            "backups": include_backups,
            "xtb": include_xtb,
            "logs": include_logs,
        },
    }

    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            PROFILE_MANIFEST,
            json.dumps(manifest, ensure_ascii=False, indent=2),
        )

        if DB_PATH.exists():
            archive.write(DB_PATH, "profile/data/inwestor.db")
        if USER_CONFIG_PATH.exists():
            archive.write(USER_CONFIG_PATH, "profile/config/config.json")
        if USER_SCANNER_PATH.exists():
            archive.write(
                USER_SCANNER_PATH,
                "profile/data/scanner_universe.csv",
            )

        def add_tree(source: Path, prefix: str):
            if not source.exists():
                return
            for path in source.rglob("*"):
                if path.is_file():
                    archive.write(
                        path,
                        str(Path(prefix) / path.relative_to(source)),
                    )

        if include_reports:
            add_tree(REPORTS_DIR, "profile/data/reports")
        if include_backups:
            add_tree(BACKUP_DIR, "profile/data/backup")
        if include_xtb:
            add_tree(XTB_DIR, "profile/data/xtb")
        if include_logs:
            add_tree(USER_STATE_DIR, "profile/state")

    return {
        "path": str(destination),
        "size_bytes": destination.stat().st_size,
        "manifest": manifest,
    }


def inspect_profile(source: Path) -> dict[str, Any]:
    with zipfile.ZipFile(source, "r") as archive:
        if PROFILE_MANIFEST not in archive.namelist():
            raise ValueError("To nie jest prawidłowy profil Inwestora.")
        manifest = json.loads(
            archive.read(PROFILE_MANIFEST).decode("utf-8")
        )
        if manifest.get("format") != "inwestor-profile":
            raise ValueError("Nieobsługiwany format profilu.")
        return manifest


def import_profile(
    source: Path,
    replace_database: bool = True,
    import_reports: bool = True,
    import_backups: bool = False,
    import_xtb: bool = True,
    create_preimport_backup: bool = True,
) -> dict[str, Any]:
    ensure_user_directories()
    manifest = inspect_profile(source)

    preimport_backup = None
    if create_preimport_backup and DB_PATH.exists():
        preimport_backup = _backup_current_profile()

    with tempfile.TemporaryDirectory(prefix="inwestor_profile_") as temp_dir:
        temp_root = Path(temp_dir)
        with zipfile.ZipFile(source, "r") as archive:
            archive.extractall(temp_root)

        profile_root = temp_root / "profile"
        source_db = profile_root / "data" / "inwestor.db"
        source_config = profile_root / "config" / "config.json"
        source_scanner = profile_root / "data" / "scanner_universe.csv"

        imported = []

        if source_db.exists():
            if DB_PATH.exists() and not replace_database:
                raise FileExistsError(
                    "Baza już istnieje, a opcja nadpisania jest wyłączona."
                )
            shutil.copy2(source_db, DB_PATH)
            imported.append("database")

        if source_config.exists():
            shutil.copy2(source_config, USER_CONFIG_PATH)
            imported.append("config")

        if source_scanner.exists():
            shutil.copy2(source_scanner, USER_SCANNER_PATH)
            imported.append("scanner_universe")

        if import_reports:
            _safe_copytree(profile_root / "data" / "reports", REPORTS_DIR)
            imported.append("reports")

        if import_backups:
            _safe_copytree(profile_root / "data" / "backup", BACKUP_DIR)
            imported.append("backups")

        if import_xtb:
            _safe_copytree(profile_root / "data" / "xtb", XTB_DIR)
            imported.append("xtb")

    return {
        "source": str(source),
        "manifest": manifest,
        "imported": imported,
        "preimport_backup": str(preimport_backup) if preimport_backup else "",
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
