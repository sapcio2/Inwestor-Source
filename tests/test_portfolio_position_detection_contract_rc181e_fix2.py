from pathlib import Path
import unittest


class PortfolioPositionContractFix2Tests(unittest.TestCase):
    def test_contract(self):
        text = Path("app/api/internal.py").read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "def _rc181f_aggregate_portfolio_position(",
            text,
        )
        self.assertIn(
            "VALUED_POSITIONS_AGGREGATE",
            text,
        )
        self.assertIn(
            "raw_positions = valued_positions(api.connection)",
            text,
        )
        self.assertIn(
            "api.portfolio_service.get_positions()",
            text,
        )


if __name__ == "__main__":
    unittest.main()
