from pathlib import Path
import unittest


class PortfolioAwareEvidenceContractTests(unittest.TestCase):
    def test_reuses_existing_portfolio_sources(self):
        text = Path("app/api/internal.py").read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "def _rc181e_portfolio_context(",
            text,
        )
        self.assertIn(
            "api.portfolio_service.get_positions()",
            text,
        )
        self.assertIn(
            "api.portfolio_service.get_summary()",
            text,
        )
        self.assertIn(
            "PortfolioHealthEngine.CONCENTRATED_POSITION_PCT",
            text,
        )
        self.assertIn(
            "PortfolioHealthEngine.VERY_CONCENTRATED_POSITION_PCT",
            text,
        )

    def test_context_bridge_uses_portfolio_aware_builder(self):
        text = Path("app/api/internal.py").read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "portfolio_context = _rc181e_portfolio_context(",
            text,
        )


if __name__ == "__main__":
    unittest.main()
