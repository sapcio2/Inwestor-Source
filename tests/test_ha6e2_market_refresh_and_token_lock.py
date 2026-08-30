from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = (ROOT / "app/backend/schemas.py").read_text(encoding="utf-8")
INTERNAL = (ROOT / "app/api/internal.py").read_text(encoding="utf-8")


class HA6e2MarketRefreshAndTokenLockContractTests(unittest.TestCase):
    def test_market_refresh_response_accepts_status_and_error(self):
        start = SCHEMAS.index("class MarketDataRefreshResponse")
        end = SCHEMAS.index("class ScannerProfileResponse", start)
        block = SCHEMAS[start:end]
        self.assertIn("status:", block)
        self.assertIn("error:", block)

    def test_api_token_last_used_is_best_effort_on_sqlite_lock(self):
        start = INTERNAL.index("def auth_resolve_api_token")
        end = INTERNAL.index("def auth_logout", start)
        block = INTERNAL[start:end]
        self.assertIn("OperationalError", block)
        self.assertIn("database is locked", block)
        self.assertIn("rollback()", block)
        self.assertIn("last_used_at", block)


if __name__ == "__main__":
    unittest.main()
