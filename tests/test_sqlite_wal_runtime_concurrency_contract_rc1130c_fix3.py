from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SQLiteWALRuntimeConcurrencyContractRC1130cFix3Tests(unittest.TestCase):
    def test_connect_has_canonical_runtime_pragmas(self):
        text = (ROOT / "app/database/db.py").read_text(encoding="utf-8")
        self.assertIn("PRAGMA journal_mode = WAL", text)
        self.assertIn("PRAGMA busy_timeout = 5000", text)
        self.assertIn("PRAGMA synchronous = NORMAL", text)
        self.assertIn("PRAGMA foreign_keys = ON", text)

    def test_backup_uses_sqlite_backup_api_not_copy2(self):
        text = (ROOT / "app/database/backup.py").read_text(encoding="utf-8")
        self.assertIn(".backup(", text)
        self.assertNotIn("shutil.copy2", text)

    def test_rc1130c_runtime_fixes_remain_present(self):
        application = (ROOT / "app/backend/application.py").read_text(encoding="utf-8")
        api = (ROOT / "app/api/internal.py").read_text(encoding="utf-8")
        self.assertIn("initialize_backend_schema()", application)
        self.assertIn("InwestorAPI(initialize_schema=False, initialize_ownership=False)", application)
        self.assertIn("initialize_schema: bool = True", api)


if __name__ == "__main__":
    unittest.main()
