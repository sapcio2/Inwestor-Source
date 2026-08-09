from pathlib import Path
import unittest


class PortfolioAggregationContractRepairFix2aTests(unittest.TestCase):
    def test_exact_contract(self):
        text = Path("app/api/internal.py").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "raw_positions = valued_positions(api.connection)",
            text,
        )
        self.assertIn(
            "api.portfolio_service.get_positions()",
            text,
        )
        self.assertIn(
            "api.portfolio_summary()",
            text,
        )


if __name__ == "__main__":
    unittest.main()
