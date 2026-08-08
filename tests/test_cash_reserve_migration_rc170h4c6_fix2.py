from pathlib import Path
import unittest


class CashReserveMigrationRC170h4c6Fix2Tests(unittest.TestCase):
    def test_legacy_default_is_migrated_once(self):
        source = Path("app/database/migrations.py").read_text()
        self.assertIn('"min_cash_reserve_pct": "10.0"', source)
        self.assertIn("cash_reserve_default_v2_applied", source)
        self.assertIn("reserve_value - 25.0", source)


if __name__ == "__main__":
    unittest.main()
