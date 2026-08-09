import sqlite3
import unittest

from app.api.internal import (
    _rc181e_trade_position_quantity,
)


class PortfolioPositionDetectionFix2Tests(unittest.TestCase):
    def test_aggregates_all_accounts(self):
        conn = sqlite3.connect(":memory:")
        conn.execute(
            """
            CREATE TABLE trades(
                side TEXT,
                ticker TEXT,
                quantity REAL,
                account_number TEXT,
                account_type TEXT
            )
            """
        )
        conn.executemany(
            "INSERT INTO trades VALUES(?,?,?,?,?)",
            [
                ("BUY", "OPM", 100, "A", "ZWYKŁY"),
                ("BUY", "OPM", 50, "B", "IKE"),
                ("SELL", "OPM", 20, "A", "ZWYKŁY"),
            ],
        )

        self.assertEqual(
            _rc181e_trade_position_quantity(
                conn,
                "OPM",
            ),
            130.0,
        )

    def test_closed_position_is_zero(self):
        conn = sqlite3.connect(":memory:")
        conn.execute(
            "CREATE TABLE trades("
            "side TEXT,ticker TEXT,quantity REAL)"
        )
        conn.executemany(
            "INSERT INTO trades VALUES(?,?,?)",
            [
                ("BUY", "OPM", 100),
                ("SELL", "OPM", 100),
            ],
        )

        self.assertEqual(
            _rc181e_trade_position_quantity(
                conn,
                "OPM",
            ),
            0.0,
        )


if __name__ == "__main__":
    unittest.main()
