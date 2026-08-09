from pathlib import Path
import unittest


class PortfolioAggregationTestContractAlignmentFix3Tests(unittest.TestCase):
    def test_no_conflicting_valued_positions_contracts_remain(self):
        files = [
            Path("tests/test_portfolio_aggregation_contract_rc181f.py"),
            Path("tests/test_portfolio_aggregation_real_api_contract_rc181f_fix1.py"),
        ]
        contents = "\n".join(
            path.read_text(encoding="utf-8")
            for path in files
        )
        self.assertNotIn(
            "list(valued_positions(connection))",
            contents,
        )
        self.assertIn(
            "valued_positions(api.connection)",
            contents,
        )


if __name__ == "__main__":
    unittest.main()
