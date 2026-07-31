from pathlib import Path
import unittest


class FundamentalsGuiMultiMarketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(
            "app/ui/fundamentals_tab.py"
        ).read_text(encoding="utf-8")

    def test_editor_accepts_market(self):
        self.assertIn(
            'def __init__(self, parent, connection, ticker, market=""):',
            self.source,
        )
        self.assertIn(
            'self.market = str(market or "").strip().upper()',
            self.source,
        )

    def test_selected_market_is_passed_to_editor(self):
        self.assertIn(
            'market = self.tree.item(selected[0], "values")[3]',
            self.source,
        )
        self.assertIn(
            "            ticker,\n"
            "            market,\n"
            "        )",
            self.source,
        )

    def test_scanner_lookup_uses_market_and_ticker(self):
        self.assertIn(
            "WHERE UPPER(ticker)=UPPER(?)",
            self.source,
        )
        self.assertIn(
            'AND (? = "" OR UPPER(market)=?)',
            self.source,
        )
        self.assertIn(
            "(self.ticker, self.market, self.market)",
            self.source,
        )

    def test_scanner_join_uses_market_and_ticker(self):
        self.assertIn(
            "ON UPPER(s.ticker)=UPPER(f.ticker)",
            self.source,
        )
        self.assertIn(
            "AND UPPER(s.market)=UPPER(f.market)",
            self.source,
        )
        self.assertNotIn(
            "LEFT JOIN scanner_results s ON s.ticker=f.ticker",
            self.source,
        )


if __name__ == "__main__":
    unittest.main()
