from pathlib import Path
import unittest


class FairValueWebTests(unittest.TestCase):
    def test_view_and_module(self):
        base = Path(__file__).resolve().parents[1] / "app/frontend"
        html = (base / "index.html").read_text()
        unified_js = (base / "market_intelligence.js").read_text()
        app = (base / "app.js").read_text()

        # Since RC1.6.0f Fair Value is intentionally rendered inside the
        # unified Market Intelligence view.  The old standalone table is no
        # longer a public UI contract.
        for token in (
            "RC1.6.0f",
            "market-intelligence-view",
            "mi-items-body",
            "mi-fv-missing",
            "mi-fv-all",
            "mi-details",
        ):
            self.assertIn(token, html)

        for token in (
            "MarketIntelligenceView",
            "createFairValue",
            "createBatch",
            "review",
            "showDetails",
            "fv-model-grid",
        ):
            self.assertIn(token, unified_js)

        self.assertIn("reviewFairValueProposal", app)
        self.assertIn("MarketIntelligenceView", app)


if __name__ == "__main__":
    unittest.main()
