from pathlib import Path
import unittest


class FinancialHealthFoundationStructureRC170h1Tests(unittest.TestCase):
    def test_foundation_does_not_modify_api_or_frontend_yet(self):
        module = Path("app/backend/financial_health.py").read_text()
        self.assertIn("MODEL_REQUIREMENTS", module)
        self.assertIn("financial_health_context", module)
        self.assertNotIn("piotroski_score", module.lower())
        self.assertNotIn("altman_score", module.lower())
        self.assertNotIn("beneish_score", module.lower())


if __name__ == "__main__":
    unittest.main()
