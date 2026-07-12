#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "Uruchom najpierw ./install.sh"
  exit 1
fi

.venv/bin/python - <<'PY'
from pathlib import Path

from app.config import ensure_user_directories, DB_PATH
from app.services.profile_manager import (
    database_profile_state,
    detect_legacy_installations,
    migrate_from_legacy,
)

ensure_user_directories()
items = detect_legacy_installations()

if not items:
    print("Nie znaleziono Inwestora 2.0 ani 1.9.")
    raise SystemExit(1)

source = Path(items[0]["path"])
state = database_profile_state(DB_PATH)

print(f"Migracja z: {source}")
print(
    "Docelowa baza: "
    + (
        "nie istnieje"
        if not state["exists"]
        else (
            "pusta — zostanie zastąpiona automatycznie"
            if state["is_empty"]
            else f"zawiera {state['business_rows']} rekordów"
        )
    )
)

overwrite = False
if state["exists"] and not state["is_empty"]:
    answer = input(
        "Baza zawiera dane. Utworzyć backup i nadpisać? [t/N]: "
    ).strip().lower()
    overwrite = answer in {"t", "tak", "y", "yes"}
    if not overwrite:
        print("Migracja anulowana.")
        raise SystemExit(0)

result = migrate_from_legacy(
    source,
    copy_reports=True,
    copy_backups=True,
    copy_xtb=True,
    overwrite_database=overwrite,
    automatic_empty_overwrite=True,
    create_database_backup=True,
)

print("Przeniesiono:", ", ".join(result["migrated"]))
print(
    "Automatycznie zastąpiono pustą bazę:",
    "tak" if result["automatic_empty_overwrite"] else "nie",
)
print("Backup:", result["database_backup"] or "nie był potrzebny")
print("Gotowe.")
PY
