from pathlib import Path
import sqlite3
import unittest

from app.backend.market_intelligence import list_fundamentals

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "app" / "frontend"


class UnifiedViewStabilizationTests(unittest.TestCase):
    def test_list_fundamentals_tolerates_missing_proposal_table(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row
        connection.executescript(
            """
            CREATE TABLE fundamentals (
                ticker TEXT, name TEXT, market TEXT, currency TEXT,
                provider_ticker TEXT, updated_at TEXT, source TEXT,
                fundamental_score INTEGER, fundamental_rating TEXT,
                pe REAL, pb REAL, ev_ebitda REAL, roe REAL,
                net_margin REAL, revenue_growth REAL, earnings_growth REAL,
                debt_to_equity REAL, free_cash_flow REAL,
                total_revenue REAL, net_income REAL
            );
            CREATE TABLE quotes (ticker TEXT, quote_time TEXT, price REAL);
            CREATE TABLE watchlist (market TEXT, ticker TEXT, fair_value REAL);
            INSERT INTO fundamentals(ticker,name,market,currency,source)
            VALUES ('AAA','Alpha','GPW','PLN','TEST');
            """
        )
        try:
            result = list_fundamentals(connection)
            self.assertEqual(result["total"], 1)
            self.assertEqual(result["items"][0]["fair_value_status"], "NONE")
            self.assertIsNone(result["items"][0]["proposed_fair_value"])
        finally:
            connection.close()

    def test_frontend_keeps_current_and_legacy_contracts(self):
        app = (FRONTEND / "app.js").read_text(encoding="utf-8")
        html = (FRONTEND / "index.html").read_text(encoding="utf-8")
        self.assertIn('version: "RC1.7.0b"', app)
        self.assertIn('"RC1.6.0d.1"', app)
        for token in ("RC1.7.0b", "RC1.6.0d.1", "fv-create-missing", "fv-create-all", "mi-fv-missing", "mi-fv-all"):
            self.assertIn(token, html)
        self.assertIn('<span id="frontend-version">RC1.7.0b</span>', html)


if __name__ == "__main__":
    unittest.main()
