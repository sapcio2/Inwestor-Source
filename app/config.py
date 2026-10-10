from __future__ import annotations

from pathlib import Path
import json
import os
import sys

APP_NAME = "inwestor"
VERSION = "5.0 RC1"

PROGRAM_DIR = Path(__file__).resolve().parents[1]

XDG_DATA_HOME = Path(
    os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")
)
XDG_CONFIG_HOME = Path(
    os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")
)
XDG_STATE_HOME = Path(
    os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")
)

# Windows: prywatne dane użytkownika poza katalogiem programu.
# Linux: zachowujemy dotychczasowe katalogi XDG bez zmian.
def _windows_portable_root() -> Path | None:
    """Enable USB storage only for a frozen Windows executable with a marker."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return None
    exe_dir = Path(sys.executable).resolve().parent
    return exe_dir / "Data" if (exe_dir / "portable.mode").is_file() else None


if sys.platform == "win32":
    _portable_root = _windows_portable_root()
    _windows_local_app_data = Path(
        os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")
    )
    _windows_root = _portable_root if _portable_root is not None else _windows_local_app_data / "Inwestor"
    USER_DATA_DIR = _windows_root / "data"
    USER_CONFIG_DIR = _windows_root / "config"
    USER_STATE_DIR = _windows_root / "state"
else:
    USER_DATA_DIR = XDG_DATA_HOME / APP_NAME
    USER_CONFIG_DIR = XDG_CONFIG_HOME / APP_NAME
    USER_STATE_DIR = XDG_STATE_HOME / APP_NAME

DB_PATH = USER_DATA_DIR / "inwestor.db"
REPORTS_DIR = USER_DATA_DIR / "reports"
BACKUP_DIR = USER_DATA_DIR / "backup"
XTB_DIR = USER_DATA_DIR / "xtb"
EXPORTS_DIR = USER_DATA_DIR / "exports"
USER_SCANNER_PATH = USER_DATA_DIR / "scanner_universe.csv"

LOG_DIR = USER_STATE_DIR / "logs"
LOG_PATH = LOG_DIR / "inwestor.log"

DEFAULT_CONFIG_PATH = PROGRAM_DIR / "config.json"
USER_CONFIG_PATH = USER_CONFIG_DIR / "config.json"
CONFIG_PATH = USER_CONFIG_PATH

LEGACY_20_DIR = Path.home() / "Inwestor_2.0"
LEGACY_19_DIR = Path.home() / "Inwestor_1.9"


def ensure_user_directories() -> None:
    for directory in (
        USER_DATA_DIR,
        USER_CONFIG_DIR,
        USER_STATE_DIR,
        REPORTS_DIR,
        BACKUP_DIR,
        XTB_DIR,
        EXPORTS_DIR,
        LOG_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)

    if not USER_CONFIG_PATH.exists() and DEFAULT_CONFIG_PATH.exists():
        shutil_copy(DEFAULT_CONFIG_PATH, USER_CONFIG_PATH)

    default_scanner = PROGRAM_DIR / "data" / "scanner_universe.csv"
    if not USER_SCANNER_PATH.exists() and default_scanner.exists():
        shutil_copy(default_scanner, USER_SCANNER_PATH)


def shutil_copy(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(source.read_bytes())


def load_config() -> dict:
    ensure_user_directories()
    if not USER_CONFIG_PATH.exists():
        return {}
    try:
        return json.loads(USER_CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_config(data: dict) -> None:
    ensure_user_directories()
    USER_CONFIG_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
