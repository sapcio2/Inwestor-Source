from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_fix_is_provider_boundary_only(self):
        fundamentals=Path("app/services/fundamentals.py").read_text()
        statements=Path("app/backend/financial_statement_provider.py").read_text()
        self.assertIn('if market == "USA"',fundamentals)
        self.assertIn('if market == "USA"',statements)
        self.assertNotIn("UPDATE market_intelligence_universe",fundamentals)
        self.assertNotIn("UPDATE market_intelligence_universe",statements)
