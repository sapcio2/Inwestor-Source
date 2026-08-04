from pathlib import Path
import unittest


class FrontendMarketBreadthContractTests(unittest.TestCase):
    def test_ai_advisor_renders_market_breadth(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        for token in (
            "renderBreadth",
            "market_breadth",
            "Szerokość rynku",
            "advancing_pct",
            "above_ma_pct",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
