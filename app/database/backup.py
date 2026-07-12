
from datetime import datetime
import shutil
from app.config import DB_PATH, BACKUP_DIR

def backup_database():
    if not DB_PATH.exists():
        return
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    destination = BACKUP_DIR / f"inwestor_{stamp}.db"
    shutil.copy2(DB_PATH, destination)
    return destination
