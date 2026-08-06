from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class MarketIntelligenceWebTests(unittest.TestCase):
    def test_view_and_module(self):
        html = (ROOT / "app/frontend/index.html").read_text()
        js = (ROOT / "app/frontend/market_intelligence.js").read_text()
        app = (ROOT / "app/frontend/app.js").read_text()

        # RC1.6.0e supersedes the original RC1.6.0c foundation while keeping
        # its functionality in the unified Fundamentals + Fair Value view.
        for token in (
            "RC1.6.0e",
            "market-intelligence-view",
            "mi-refresh-all",
            "mi-items-body",
            "mi-fv-missing",
            "mi-fv-all",
        ):
            self.assertIn(token, html)

        self.assertIn("MarketIntelligenceView", js)
        self.assertIn("refreshAll", js)
        self.assertIn("createBatch", js)
        self.assertIn("market_intelligence.js", app)


if __name__ == "__main__":
    unittest.main()
