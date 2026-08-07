from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "app" / "frontend"


class MarketIntelligenceRefactorCompatibilityRC160eTests(unittest.TestCase):
    def test_current_version_is_the_only_active_frontend_version(self):
        app = (FRONTEND / "app.js").read_text(encoding="utf-8")
        self.assertIn('version: "RC1.7.0a"', app)

    def test_unified_view_keeps_real_market_data_integration(self):
        app = (FRONTEND / "app.js").read_text(encoding="utf-8")
        self.assertIn("MarketDataView", app)
        self.assertIn("market-data-view", app)
        self.assertIn("inwestor:market-data-updated", app)

    def test_unified_view_exposes_full_fair_value_action_name(self):
        source = (FRONTEND / "market_intelligence.js").read_text(encoding="utf-8")
        self.assertIn("Wylicz Fair Value", source)
        self.assertIn("createBatch", source)
        self.assertIn("failed_count", source)
        self.assertIn("fv-model-grid", source)


if __name__ == "__main__":
    unittest.main()
