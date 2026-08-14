
from datetime import datetime
import sqlite3

from app.config import DB_PATH, BACKUP_DIR
from app.database.db import connect


def backup_database():
    if not DB_PATH.exists():
        return

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    destination = BACKUP_DIR / f"inwestor_{stamp}.db"

    source = connect()
    target = sqlite3.connect(destination)
    try:
        source.backup(target)
        target.commit()
    finally:
        target.close()
        source.close()

    return destination
