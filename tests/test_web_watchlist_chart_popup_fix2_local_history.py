from pathlib import Path
import unittest

class WebWatchlistChartPopupFix2LocalHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def test_backend_has_user_scoped_local_history_endpoint(self):
        text = self.read("app/backend/routes/watchlist.py")
        self.assertIn('"/price-history/{market}/{ticker}"', text)
        self.assertIn('"watchlist_items"', text)
        self.assertIn("enabled_only=True", text)
        self.assertIn("instrument_price_history", text)
        self.assertIn("LOCAL_INSTRUMENT_PRICE_HISTORY", text)

    def test_aliases_gpw_and_usa_are_supported(self):
        text = self.read("app/backend/routes/watchlist.py")
        self.assertIn('value.endswith(".PL")', text)
        self.assertIn('value.endswith(".US")', text)

    def test_popup_periods_are_supported(self):
        text = self.read("app/backend/routes/watchlist.py")
        for token in ('"1t"', '"1m"', '"3m"', '"6m"', '"1r"', '"3r"', '"5r"', '"max"'):
            self.assertIn(token, text)

    def test_frontend_uses_local_history_endpoint(self):
        text = self.read("app/frontend/watchlist_chart_popup.js")
        self.assertIn("/api/v1/watchlist/price-history/", text)
        self.assertIn("const data = await loadWatchlistLocalHistory(", text)

    def test_no_fake_atr_support_resistance(self):
        text = Path("app/backend/routes/watchlist.py").read_text(encoding="utf-8")
        self.assertIn("complete_ohlc", text)
        self.assertIn(
            "from app.market.technical import add_indicators, summary as technical_summary",
            text,
        )
        self.assertIn('"atr": atr', text)
        self.assertIn('"supports": supports', text)
        self.assertIn('"resistances": resistances', text)
        self.assertIn('source": "LOCAL_INSTRUMENT_PRICE_HISTORY"', text)
        self.assertNotIn('source": "Yahoo Finance / yfinance"', text)
