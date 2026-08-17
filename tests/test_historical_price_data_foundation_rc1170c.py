import sqlite3
import unittest
from unittest.mock import patch

from app.services.historical_prices import (
    ensure_price_history_table,
    read_instrument_history,
    save_daily_history,
    sync_instrument_history,
)

class HistoricalPriceDataFoundationRC1170cTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("""CREATE TABLE market_intelligence_universe(
            market TEXT,ticker TEXT,name TEXT,currency TEXT,provider_ticker TEXT)""")
        self.conn.execute(
            "INSERT INTO market_intelligence_universe VALUES(?,?,?,?,?)",
            ("USA","NVDA","Nvidia","USD","NVDA"),
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_table_is_created_idempotently(self):
        ensure_price_history_table(self.conn)
        ensure_price_history_table(self.conn)
        row=self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name='instrument_price_history'"
        ).fetchone()
        self.assertEqual(row[0],"instrument_price_history")

    def test_save_is_idempotent(self):
        save_daily_history(
            self.conn,market="USA",ticker="NVDA",provider_ticker="NVDA",
            currency="USD",
            rows=[{"price_date":"2026-08-14","close_price":180.0},
                  {"price_date":"2026-08-15","close_price":181.0}],
        )
        save_daily_history(
            self.conn,market="USA",ticker="NVDA",provider_ticker="NVDA",
            currency="USD",
            rows=[{"price_date":"2026-08-15","close_price":182.0}],
        )
        self.assertEqual(
            self.conn.execute("SELECT COUNT(*) FROM instrument_price_history").fetchone()[0],2
        )
        self.assertEqual(
            self.conn.execute(
                "SELECT close_price FROM instrument_price_history "
                "WHERE ticker='NVDA' AND price_date='2026-08-15'"
            ).fetchone()[0],182.0
        )

    def test_sync_uses_provider_and_read_returns_ordered_rows(self):
        with patch(
            "app.services.historical_prices._fetch_yahoo_daily",
            return_value=[
                {"price_date":"2026-08-14","close_price":180.0},
                {"price_date":"2026-08-15","close_price":182.0},
            ],
        ) as fetch:
            result=sync_instrument_history(
                self.conn,ticker="NVDA",market="USA",period="5y"
            )
        fetch.assert_called_once_with("NVDA",period="5y")
        self.assertEqual(result["saved_count"],2)
        history=read_instrument_history(self.conn,ticker="NVDA",market="USA")
        self.assertEqual(history["count"],2)
        self.assertEqual(history["items"][0]["date"],"2026-08-14")
        self.assertEqual(history["items"][-1]["close"],182.0)

    def test_legacy_stooq_us_suffix_is_removed_for_yahoo(self):
        self.conn.execute(
            "UPDATE market_intelligence_universe "
            "SET provider_ticker='NVDA.US' "
            "WHERE market='USA' AND ticker='NVDA'"
        )
        self.conn.commit()
        with patch(
            "app.services.historical_prices._fetch_yahoo_daily",
            return_value=[],
        ) as fetch:
            sync_instrument_history(
                self.conn,
                ticker="NVDA",
                market="USA",
                period="5y",
            )
        fetch.assert_called_once_with("NVDA", period="5y")

    def test_gpw_provider_is_normalized_to_wa_for_yahoo(self):
        self.conn.execute(
            "INSERT INTO market_intelligence_universe VALUES(?,?,?,?,?)",
            ("GPW", "PZU", "PZU", "PLN", "PZU.PL"),
        )
        self.conn.commit()
        with patch(
            "app.services.historical_prices._fetch_yahoo_daily",
            return_value=[],
        ) as fetch:
            sync_instrument_history(
                self.conn,
                ticker="PZU",
                market="GPW",
                period="1y",
            )
        fetch.assert_called_once_with("PZU.WA", period="1y")

    def test_gpw_fallback_uses_wa_suffix(self):
        self.conn.execute(
            "INSERT INTO market_intelligence_universe VALUES(?,?,?,?,?)",
            ("GPW","PZU","PZU","PLN",""),
        )
        self.conn.commit()
        with patch(
            "app.services.historical_prices._fetch_yahoo_daily",return_value=[]
        ) as fetch:
            sync_instrument_history(
                self.conn,ticker="PZU",market="GPW",period="1y"
            )
        fetch.assert_called_once_with("PZU.WA",period="1y")

if __name__=="__main__":
    unittest.main()
