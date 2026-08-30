from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = (ROOT / "app/backend/schemas.py").read_text(encoding="utf-8")


class HA6e2Fix2ContractTests(unittest.TestCase):
    def test_market_refresh_status_and_error_are_backward_compatible(self):
        start = SCHEMAS.index("class MarketDataRefreshResponse")
        end = SCHEMAS.index("class ScannerProfileResponse", start)
        block = SCHEMAS[start:end]
        self.assertIn('status: str = ""', block)
        self.assertIn('error: str = ""', block)


if __name__ == "__main__":
    unittest.main()
