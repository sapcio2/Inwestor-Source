from pathlib import Path
import unittest


class PortfolioAggregationContractRC181fTests(unittest.TestCase):
    def test_uses_canonical_valued_positions_source(self):
        text = Path("app/api/internal.py").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "raw_positions = valued_positions(api.connection)",
            text,
        )
        self.assertIn(
            '"VALUED_POSITIONS_AGGREGATE"',
            text,
        )

    def test_accounts_are_exposed(self):
        text = Path("app/api/internal.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('"account_count":', text)
        self.assertIn('"account_types":', text)
        self.assertIn('"accounts":', text)


if __name__ == "__main__":
    unittest.main()
