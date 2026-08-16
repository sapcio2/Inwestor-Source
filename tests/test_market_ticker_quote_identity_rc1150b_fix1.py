from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

from app.market.quotes import ensure_market_quotes_table, refresh_all
from app.backend.market_data import list_market_quotes


class MarketTickerQuoteIdentityRC1150bFix1Tests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            """
            CREATE TABLE quotes(
                ticker TEXT PRIMARY KEY,
                provider_ticker TEXT NOT NULL DEFAULT '',
                quote_time TEXT NOT NULL DEFAULT '',
                price REAL NOT NULL DEFAULT 0,
                currency TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE instruments(
                ticker TEXT PRIMARY KEY,
                ticker_full TEXT NOT NULL DEFAULT '',
                name TEXT NOT NULL DEFAULT '',
                market TEXT NOT NULL DEFAULT '',
                currency TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE watchlist(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                name TEXT NOT NULL DEFAULT '',
                market TEXT NOT NULL DEFAULT '',
                currency TEXT NOT NULL DEFAULT '',
                enabled INTEGER NOT NULL DEFAULT 1
            );
            """
        )
        self.connection.executemany(
            """
            INSERT INTO watchlist(ticker,name,market,currency,enabled)
            VALUES(?,?,?,?,1)
            """,
            [
                ("PEP", "Polenergia", "GPW", "PLN"),
                ("PEP", "PepsiCo", "USA", "USD"),
            ],
        )
        self.connection.commit()

    def tearDown(self):
        self.connection.close()

    def test_canonical_table_uses_market_ticker_primary_key(self):
        ensure_market_quotes_table(self.connection)
        info = self.connection.execute(
            "PRAGMA table_info(market_quotes)"
        ).fetchall()
        pk = {
            row["name"]: int(row["pk"])
            for row in info
            if int(row["pk"])
        }
        self.assertEqual(pk, {"market": 1, "ticker": 2})

    def test_refresh_keeps_gpw_and_usa_pep_separate(self):
        prices = {
            "PEP.WA": 52.50,
            "PEP": 140.79,
            "PLN=X": 3.70,
            "EURPLN=X": 4.25,
        }

        def fake_price(symbol):
            return prices.get(symbol)

        with patch("app.market.quotes.latest_price", side_effect=fake_price), patch(
            "app.market.quotes.refresh_manual_valuation_snapshots",
            return_value={"created": 0},
        ):
            gpw = refresh_all(self.connection, market="GPW")
            usa = refresh_all(self.connection, market="USA")

        self.assertEqual(gpw["updated"], 1)
        self.assertEqual(usa["updated"], 1)

        rows = self.connection.execute(
            """
            SELECT market,ticker,price,currency,provider_ticker
            FROM market_quotes
            WHERE ticker='PEP'
            ORDER BY market
            """
        ).fetchall()

        self.assertEqual(len(rows), 2)
        self.assertEqual(
            [tuple(row) for row in rows],
            [
                ("GPW", "PEP", 52.5, "PLN", "PEP.WA"),
                ("USA", "PEP", 140.79, "USD", "PEP"),
            ],
        )

    def test_web_quotes_lists_both_pep_rows(self):
        ensure_market_quotes_table(self.connection)
        self.connection.executemany(
            """
            INSERT INTO market_quotes(
                market,ticker,provider_ticker,quote_time,price,currency,source
            ) VALUES(?,?,?,?,?,?,?)
            """,
            [
                ("GPW","PEP","PEP.WA","2026-08-16T14:00:00",52.5,"PLN","TEST"),
                ("USA","PEP","PEP","2026-08-16T14:30:00",140.79,"USD","TEST"),
            ],
        )
        result = list_market_quotes(self.connection)
        pep = [row for row in result["items"] if row["ticker"] == "PEP"]
        self.assertEqual(len(pep), 2)
        by_market = {row["market"]: row for row in pep}
        self.assertEqual(by_market["GPW"]["name"], "Polenergia")
        self.assertEqual(by_market["USA"]["name"], "PepsiCo")

    def test_market_intelligence_and_watchlist_code_are_market_scoped(self):
        mi = Path("app/backend/market_intelligence.py").read_text(encoding="utf-8")
        wl = Path("app/core/services/watchlist_service.py").read_text(encoding="utf-8")
        self.assertIn("FROM market_quotes", mi)
        self.assertIn("UPPER(market)=UPPER(?)", mi)
        self.assertIn("FROM market_quotes mq", wl)
        self.assertIn("UPPER(mq.market)=UPPER(w.market)", wl)
        self.assertIn("UPPER(mq.ticker)=UPPER(w.ticker)", wl)

    def test_legacy_quotes_is_preserved(self):
        source = Path("app/market/quotes.py").read_text(encoding="utf-8")
        self.assertIn("INSERT INTO market_quotes(", source)
        self.assertIn("INSERT INTO quotes(ticker,provider_ticker", source)
        self.assertIn("ON CONFLICT(market,ticker)", source)


if __name__ == "__main__":
    unittest.main()
