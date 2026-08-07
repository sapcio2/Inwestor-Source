from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FairValueUICompatibilityRC160fFix2Tests(unittest.TestCase):
    def test_unified_fair_value_contract_uses_current_release(self):
        html = (ROOT / "app/frontend/index.html").read_text()
        js = (ROOT / "app/frontend/market_intelligence.js").read_text()

        for token in (
            "RC1.7.0f",
            "market-intelligence-view",
            "mi-fv-missing",
            "mi-fv-all",
            "mi-items-body",
            "mi-details",
        ):
            self.assertIn(token, html)

        for token in (
            "Wylicz Fair Value",
            "createBatch",
            "failed_count",
            "fv-model-grid",
            "showDetails",
        ):
            self.assertIn(token, js)


if __name__ == "__main__":
    unittest.main()
