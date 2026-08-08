import sqlite3
import unittest

from app.database.db import init_schema
from app.decision.capital_management import cash_reserve_pct, save_cash_reserve_pct


class CashReserveSettingsRC170h4c6Fix2Tests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        init_schema(self.connection)

    def tearDown(self):
        self.connection.close()

    def test_default_is_ten_percent(self):
        self.assertEqual(cash_reserve_pct(self.connection), 10.0)

    def test_setting_can_be_changed(self):
        value = save_cash_reserve_pct(self.connection, 17)
        self.assertEqual(value, 17.0)
        self.assertEqual(cash_reserve_pct(self.connection), 17.0)

    def test_invalid_setting_is_rejected(self):
        for value in (-1, 91):
            with self.assertRaises(ValueError):
                save_cash_reserve_pct(self.connection, value)


if __name__ == "__main__":
    unittest.main()
