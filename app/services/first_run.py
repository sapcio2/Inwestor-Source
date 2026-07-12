from __future__ import annotations

from pathlib import Path
import json
from typing import Any

from app.config import USER_CONFIG_DIR, ensure_user_directories
from app.services.profile_manager import (
    DB_PATH,
    database_profile_state,
    detect_legacy_installations,
)

FIRST_RUN_STATE = USER_CONFIG_DIR / "first_run.json"


def load_first_run_state() -> dict[str, Any]:
    ensure_user_directories()
    if not FIRST_RUN_STATE.exists():
        return {
            "completed": False,
            "version": "",
            "choice": "",
        }
    try:
        return json.loads(FIRST_RUN_STATE.read_text(encoding="utf-8"))
    except Exception:
        return {
            "completed": False,
            "version": "",
            "choice": "",
        }


def save_first_run_state(
    completed: bool,
    version: str,
    choice: str,
) -> None:
    ensure_user_directories()
    FIRST_RUN_STATE.write_text(
        json.dumps(
            {
                "completed": completed,
                "version": version,
                "choice": choice,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def should_show_wizard() -> bool:
    state = load_first_run_state()
    if state.get("completed"):
        return False

    db_state = database_profile_state(DB_PATH)
    if not db_state["exists"]:
        return True

    return bool(db_state["is_empty"])


def discovery_summary() -> dict[str, Any]:
    return {
        "legacy": detect_legacy_installations(),
        "database": database_profile_state(DB_PATH),
        "state": load_first_run_state(),
    }
