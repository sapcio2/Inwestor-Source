from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "app" / "frontend"


class MarketDataWebTests(unittest.TestCase):
    def test_view_contains_refresh_scopes_and_status(self):
        html = (FRONTEND / "index.html").read_text(encoding="utf-8")
        for marker in (
            "RC1.5.0b",
            "market-data-view",
            'data-market-refresh="ALL"',
            'data-market-refresh="GPW"',
            'data-market-refresh="USA"',
            "market-data-status",
            "market-data-result",
        ):
            self.assertIn(marker, html)

    def test_frontend_integrates_market_data_module(self):
        app = (FRONTEND / "app.js").read_text(encoding="utf-8")
        api = (FRONTEND / "api.js").read_text(encoding="utf-8")
        module = (FRONTEND / "market_data.js").read_text(encoding="utf-8")
        self.assertIn('version: "RC1.6.0d.1"', app)
        self.assertIn("MarketDataView", app)
        self.assertIn("getMarketDataStatus", api)
        self.assertIn("refreshMarketData", api)
        self.assertIn("inwestor:market-data-updated", module)

    def test_responsive_styles_are_present(self):
        css = (FRONTEND / "styles.css").read_text(encoding="utf-8")
        self.assertIn("market-data-layout", css)
        self.assertIn("market-data-progress", css)
        self.assertIn("@keyframes market-data-spin", css)
