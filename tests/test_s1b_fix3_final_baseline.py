from pathlib import Path
import unittest


class S1bFix3FinalBaselineTests(unittest.TestCase):
    def test_historical_scenario_descriptor_is_restored(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn("5.0 RC1 · Historia zamiast prognozy", html)
        self.assertIn("Historyczny scenariusz utrzymania pozycji", html)

    def test_remaining_current_version_baselines_use_5_0_rc1(self):
        files = (
            "tests/test_fair_value_web_rc160d.py",
            "tests/test_financial_statements_web_rc170a.py",
            "tests/test_market_data_web.py",
            "tests/test_market_intelligence_web_rc160c.py",
            "tests/test_watchlist_web_advanced_rc160b.py",
            "tests/test_watchlist_web_foundation_rc160a.py",
        )
        for rel in files:
            text = Path(rel).read_text(encoding="utf-8")
            self.assertIn("5.0 RC1", text, rel)

    def test_active_product_identity_remains_unified(self):
        app = Path("app/frontend/app.js").read_text(encoding="utf-8")
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn('version: "5.0 RC1"', app)
        self.assertIn('<span id="frontend-version">5.0 RC1</span>', html)

    def test_legacy_compatibility_marker_remains(self):
        app = Path("app/frontend/app.js").read_text(encoding="utf-8")
        self.assertIn(
            'LEGACY_FRONTEND_VERSIONS = Object.freeze(["RC1.6.0d.1"])',
            app,
        )


if __name__ == "__main__":
    unittest.main()
