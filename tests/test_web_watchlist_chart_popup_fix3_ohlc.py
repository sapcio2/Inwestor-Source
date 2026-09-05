from pathlib import Path
import sqlite3
import unittest

from app.services.historical_prices import ensure_price_history_table, save_daily_history


class WebWatchlistChartPopupFix3OhlcTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]

    def test_existing_schema_is_extended_without_dropping_rows(self):
        connection = sqlite3.connect(":memory:")
        connection.execute("""
            CREATE TABLE instrument_price_history (
                market TEXT NOT NULL,
                ticker TEXT NOT NULL,
                provider_ticker TEXT NOT NULL,
                price_date TEXT NOT NULL,
                close_price REAL NOT NULL,
                currency TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'YAHOO_FINANCE',
                updated_at TEXT NOT NULL,
                PRIMARY KEY (market, ticker, price_date)
            )
        """)
        connection.execute("""
            INSERT INTO instrument_price_history
            VALUES ('GPW','ACP','ACP.WA','2026-09-04',235.6,'PLN','YAHOO_FINANCE','x')
        """)
        ensure_price_history_table(connection)
        cols = {row[1] for row in connection.execute("PRAGMA table_info(instrument_price_history)")}
        self.assertTrue({"open_price","high_price","low_price"}.issubset(cols))
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM instrument_price_history").fetchone()[0], 1)

    def test_save_daily_history_persists_ohlc(self):
        connection = sqlite3.connect(":memory:")
        save_daily_history(
            connection,
            market="GPW", ticker="ACP", provider_ticker="ACP.WA", currency="PLN",
            rows=[{
                "price_date":"2026-09-04",
                "open_price":232.0, "high_price":238.0,
                "low_price":230.0, "close_price":235.6,
            }],
        )
        row = connection.execute("""
            SELECT open_price,high_price,low_price,close_price
            FROM instrument_price_history
        """).fetchone()
        self.assertEqual(tuple(round(float(x),2) for x in row), (232.0,238.0,230.0,235.6))

    def test_watchlist_uses_existing_technical_engine(self):
        text = (self.root/"app/backend/routes/watchlist.py").read_text(encoding="utf-8")
        self.assertIn("from app.market.technical import add_indicators, summary as technical_summary", text)
        self.assertIn('"atr": atr', text)
        self.assertIn('"supports": supports', text)
        self.assertIn('"resistances": resistances', text)

    def test_popup_stays_on_local_watchlist_endpoint(self):
        text = (self.root/"app/frontend/watchlist_chart_popup.js").read_text(encoding="utf-8")
        self.assertIn("/api/v1/watchlist/price-history/", text)


if __name__ == "__main__":
    unittest.main()
