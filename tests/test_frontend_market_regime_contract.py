from pathlib import Path
import unittest


class FrontendMarketRegimeContractTests(unittest.TestCase):
    def test_ai_advisor_renders_market_regime(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        for token in (
            "renderMarketRegime",
            "market_regime",
            "Reżim rynku",
            "recommended_exposure_pct",
            "position_size_pct",
            "cash_target_min_pct",
            "buy_policy",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
