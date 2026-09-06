import sqlite3
import unittest
from pathlib import Path
from app.services.historical_price_auto_sync import _history_state
from app.services.historical_prices import ensure_price_history_table

class WatchlistOhlcAutoSyncFix3PerformanceTests(unittest.TestCase):
    def test_history_state_uses_indexable_predicate(self):
        source = Path("app/services/historical_price_auto_sync.py").read_text()
        self.assertIn("WHERE market=? AND ticker=?", source)
        self.assertNotIn("WHERE UPPER(market)=? AND UPPER(ticker)=?", source)

    def test_history_state_keeps_ohlc_semantics(self):
        conn = sqlite3.connect(":memory:")
        try:
            ensure_price_history_table(conn)
            conn.execute(
                """INSERT INTO instrument_price_history(
                market,ticker,provider_ticker,price_date,
                open_price,high_price,low_price,close_price,
                currency,source,updated_at
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                ("GPW","PZU","PZU.WA","2026-09-04",
                 100.0,102.0,99.0,101.0,"PLN","YAHOO_FINANCE",
                 "2026-09-05T19:25:41+00:00"),
            )
            conn.commit()
            state = _history_state(conn, market="gpw", ticker="pzu")
            self.assertEqual(state["row_count"], 1)
            self.assertEqual(state["ohlc_row_count"], 1)
        finally:
            conn.close()

    def test_sqlite_query_plan_uses_search(self):
        conn = sqlite3.connect(":memory:")
        try:
            ensure_price_history_table(conn)
            plan = conn.execute(
                """EXPLAIN QUERY PLAN
                SELECT COUNT(*), MIN(price_date), MAX(price_date), MAX(updated_at)
                FROM instrument_price_history
                WHERE market=? AND ticker=?""",
                ("GPW","PZU"),
            ).fetchall()
            detail = " ".join(str(r[-1]) for r in plan).upper()
            self.assertIn("SEARCH", detail)
            self.assertIn("INSTRUMENT_PRICE_HISTORY", detail)
        finally:
            conn.close()

if __name__ == "__main__":
    unittest.main()
