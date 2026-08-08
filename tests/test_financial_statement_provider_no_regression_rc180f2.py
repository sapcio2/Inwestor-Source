from pathlib import Path
import unittest


class FinancialStatementProviderNoRegressionRC180f2Tests(unittest.TestCase):
    def test_only_symbol_mapping_policy_changes(self):
        source = Path("app/backend/financial_statement_provider.py").read_text()
        self.assertIn('override.endswith(".PL")', source)
        self.assertIn('return f"{base}.WA"', source)
        self.assertIn('return override', source)
        self.assertIn('YahooFinanceFinancialStatementProvider', source)
        self.assertIn('fundamentals-timeseries', source)


if __name__ == "__main__":
    unittest.main()
