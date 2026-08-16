from __future__ import annotations
import re
import sqlite3
import unittest
from pathlib import Path


class MarketTickerFundamentalsFairValueRC1160aFix2BTests(unittest.TestCase):
    def test_fair_value_uses_market_quotes_before_legacy_quotes(self):
        text = Path("app/backend/fair_value.py").read_text(encoding="utf-8")
        self.assertIn("FROM market_quotes", text)
        self.assertIn("UPPER(market)=UPPER(?)", text)
        self.assertIn("(market, ticker)", text)

    def test_create_proposal_price_helper_call_is_market_aware(self):
        text = Path("app/backend/fair_value.py").read_text(encoding="utf-8")
        pos = text.index("def create_proposal")
        block = text[pos:]
        self.assertRegex(
            block,
            r"\w+\(\s*connection\s*,\s*market\s*,\s*ticker\s*\)",
        )

    def test_fundamentals_schema_has_composite_identity(self):
        joined = []
        for p in Path("app").rglob("*.py"):
            text = p.read_text(encoding="utf-8", errors="ignore")
            if "CREATE TABLE" in text and "fundamentals" in text:
                joined.append(text)
        normalized = re.sub(r"\s+", "", "\n".join(joined)).lower()
        self.assertIn("primarykey(market,ticker)", normalized)

    def test_save_fundamentals_update_is_market_scoped(self):
        found = None
        for p in Path("app").rglob("*.py"):
            text = p.read_text(encoding="utf-8", errors="ignore")
            if "def save_fundamentals" in text:
                found = text[text.index("def save_fundamentals"):]
                break
        self.assertIsNotNone(found)
        self.assertNotIn("WHERE ticker=:ticker", found)
        self.assertIn("market=:market", found)

    def test_real_database_accepts_two_pep_markets(self):
        db = Path.home() / ".local/share/inwestor/inwestor.db"
        if not db.exists():
            self.skipTest("Brak realnej bazy")
        conn = sqlite3.connect(db)
        try:
            info = conn.execute("PRAGMA table_info(fundamentals)").fetchall()
            pk = {r[1]: r[5] for r in info if r[5]}
            self.assertEqual(pk.get("market"), 1)
            self.assertEqual(pk.get("ticker"), 2)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
