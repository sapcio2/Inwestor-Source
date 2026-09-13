import inspect
import sqlite3
import unittest

from app.backend.routes.home_assistant import _ha_history_read_local


class HA8dHistorySqlOptimizationTests(unittest.TestCase):
    def _connection(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute(
            """
            CREATE TABLE instrument_price_history (
                market TEXT NOT NULL,
                ticker TEXT NOT NULL,
                provider_ticker TEXT NOT NULL,
                price_date TEXT NOT NULL,
                close_price REAL NOT NULL,
                currency TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'YAHOO_FINANCE',
                updated_at TEXT NOT NULL,
                open_price REAL,
                high_price REAL,
                low_price REAL,
                PRIMARY KEY (market, ticker, price_date)
            )
            """
        )
        return conn

    def test_helper_normalizes_input_without_upper_on_indexed_columns(self):
        source = inspect.getsource(_ha_history_read_local)
        self.assertIn("normalized_market", source)
        self.assertIn("normalized_ticker", source)
        self.assertIn("WHERE market=? AND ticker=?", source)
        self.assertNotIn("UPPER(market)=UPPER(?)", source)
        self.assertNotIn("UPPER(ticker)=UPPER(?)", source)

    def test_helper_is_case_insensitive_via_python_normalization(self):
        conn = self._connection()
        try:
            conn.execute(
                """
                INSERT INTO instrument_price_history
                (market, ticker, provider_ticker, price_date, close_price,
                 currency, source, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "GPW",
                    "PZU",
                    "PZU.WA",
                    "2026-09-11",
                    76.42,
                    "PLN",
                    "YAHOO_FINANCE",
                    "2026-09-11T18:00:00",
                ),
            )
            result = _ha_history_read_local(
                conn,
                market="gpw",
                ticker="pzu",
                period="max",
            )
            self.assertEqual(result["count_total"], 1)
            self.assertEqual(result["count"], 1)
            self.assertEqual(result["items"][0]["date"], "2026-09-11")
            self.assertAlmostEqual(result["items"][0]["close"], 76.42)
        finally:
            conn.close()

    def test_sql_shape_can_use_primary_key_index(self):
        conn = self._connection()
        try:
            plan = [
                tuple(row)
                for row in conn.execute(
                    """
                    EXPLAIN QUERY PLAN
                    SELECT price_date, close_price
                    FROM instrument_price_history
                    WHERE market=? AND ticker=?
                    ORDER BY price_date ASC
                    """,
                    ("GPW", "PZU"),
                )
            ]
            text = " ".join(str(row) for row in plan).upper()
            self.assertIn("SEARCH", text)
            self.assertNotIn("SCAN INSTRUMENT_PRICE_HISTORY", text)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
