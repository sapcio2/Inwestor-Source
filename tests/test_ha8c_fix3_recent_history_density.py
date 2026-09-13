import sqlite3
import unittest
from datetime import date, timedelta

from app.backend.routes.home_assistant import _ha_history_read_local


class HA8cFix3RecentHistoryDensityTests(unittest.TestCase):
    def test_max_history_keeps_all_points_from_last_five_years(self):
        con = sqlite3.connect(":memory:")
        con.execute(
            "CREATE TABLE instrument_price_history ("
            "market TEXT NOT NULL, ticker TEXT NOT NULL, provider_ticker TEXT NOT NULL, "
            "price_date TEXT NOT NULL, close_price REAL NOT NULL, currency TEXT NOT NULL DEFAULT '', "
            "source TEXT NOT NULL DEFAULT 'YAHOO_FINANCE', updated_at TEXT NOT NULL)"
        )

        start = date(2017, 1, 1)
        rows = []
        for i in range(3500):
            day = start + timedelta(days=i)
            rows.append(
                ("GPW", "TST", "TST.WA", day.isoformat(), 10.0 + i / 1000,
                 "PLN", "YAHOO_FINANCE", day.isoformat())
            )

        con.executemany(
            "INSERT INTO instrument_price_history "
            "(market,ticker,provider_ticker,price_date,close_price,currency,source,updated_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            rows,
        )

        result = _ha_history_read_local(
            con, market="GPW", ticker="TST", period="max"
        )
        items = result["items"]
        self.assertEqual(2000, result["count"])

        latest = date.fromisoformat(items[-1]["date"])
        cutoff = latest - timedelta(days=5 * 366)

        source_recent = [
            r[3] for r in rows if date.fromisoformat(r[3]) >= cutoff
        ]
        returned_recent = [
            r["date"] for r in items
            if date.fromisoformat(r["date"]) >= cutoff
        ]

        self.assertEqual(source_recent, returned_recent)


if __name__ == "__main__":
    unittest.main()
