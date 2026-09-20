from __future__ import annotations

import sqlite3
import unittest

from app.services.dividend_forecast import build_dividend_forecast


class HA12b1DividendYieldServiceTests(unittest.TestCase):
    def _db(self):
        con = sqlite3.connect(":memory:")
        con.row_factory = sqlite3.Row
        con.executescript(
            """
            CREATE TABLE calendar_events (
                id INTEGER PRIMARY KEY,
                ticker TEXT,
                company_name TEXT,
                event_date TEXT,
                payment_date TEXT,
                amount_per_share REAL,
                currency TEXT,
                status TEXT,
                source TEXT,
                event_type TEXT,
                notes TEXT
            );
            CREATE TABLE fundamentals (
                ticker TEXT PRIMARY KEY,
                dividend_yield REAL
            );
            """
        )
        return con

    def test_forecast_reuses_canonical_fundamentals_dividend_yield(self):
        con = self._db()
        con.execute("INSERT INTO fundamentals(ticker, dividend_yield) VALUES (?, ?)", ("PZU.PL", 6.75))
        con.execute(
            """INSERT INTO calendar_events
               (ticker, company_name, event_date, payment_date, amount_per_share,
                currency, status, source, event_type, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            ("PZU.PL", "PZU", "2026-10-01", "2026-10-20", 4.50,
             "PLN", "PLANOWANE", "BANKIER", "DYWIDENDA — PRAWO", ""),
        )
        payload = build_dividend_forecast(
            con,
            user_id=1,
            positions=[{"ticker":"PZU.PL", "market":"GPW", "shares":10,
                        "name":"PZU", "account_type":"IKE", "account_number":"1"}],
            today="2026-09-20",
        )
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["items"][0]["dividend_yield"], 6.75)
        self.assertEqual(payload["items"][0]["expected_gross"], 45.0)

    def test_forecast_does_not_invent_missing_dividend_yield(self):
        con = self._db()
        con.execute(
            """INSERT INTO calendar_events
               (ticker, company_name, event_date, payment_date, amount_per_share,
                currency, status, source, event_type, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            ("ABC.PL", "ABC", "2026-10-02", "2026-10-22", 1.25,
             "PLN", "PLANOWANE", "BANKIER", "DYWIDENDA — PRAWO", ""),
        )
        payload = build_dividend_forecast(con, user_id=1, positions=[], today="2026-09-20")
        self.assertIsNone(payload["items"][0]["dividend_yield"])


if __name__ == "__main__":
    unittest.main()
