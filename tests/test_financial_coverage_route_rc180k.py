from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_route_contract(self):
        source = Path("app/backend/routes/market_intelligence.py").read_text()
        self.assertIn('"/financial-statements/import-coverage"', source)
        self.assertIn("FinancialStatementCoverageBatchResponse", source)
        self.assertIn("api.financial_statements_import_coverage(", source)
        self.assertIn("min_annual_reports", source)
