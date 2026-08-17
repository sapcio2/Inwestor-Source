from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SQLiteStartupConcurrencyContractRC1130cFix1Tests(unittest.TestCase):
    def test_schema_is_initialized_synchronously_before_scheduler_start(self):
        text = (ROOT / "app/backend/application.py").read_text(encoding="utf-8")
        self.assertIn("initialize_backend_schema()", text)
        self.assertLess(
            text.index("initialize_backend_schema()"),
            text.index("start_scheduled_automation()"),
        )

    def test_runtime_requests_do_not_repeat_init_schema(self):
        api = (ROOT / "app/api/internal.py").read_text(encoding="utf-8")
        application = (ROOT / "app/backend/application.py").read_text(encoding="utf-8")
        self.assertIn("initialize_schema: bool = True", api)
        self.assertIn("if initialize_schema:", api)
        self.assertIn("InwestorAPI(initialize_schema=False, initialize_ownership=False)", application)

    def test_startup_worker_has_no_init_schema(self):
        startup = (ROOT / "app/backend/startup_automation.py").read_text(encoding="utf-8")
        self.assertNotIn("init_schema(", startup)


if __name__ == "__main__":
    unittest.main()
