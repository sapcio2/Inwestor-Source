from pathlib import Path
import unittest


class FinancialHealthExplainabilityStructureRC170h4c3Tests(unittest.TestCase):
    def test_stage_is_backend_only(self):
        module = Path("app/backend/financial_health_explainability.py").read_text()
        self.assertIn(
            "from app.backend.financial_health_score import financial_health_score",
            module,
        )
        self.assertIn("def financial_health_explainability", module)
        self.assertIn("BANKRUPTCY_RISK", module)
        self.assertIn("EARNINGS_MANIPULATION_RISK", module)
        self.assertIn("NEGATIVE_CASH_FLOW", module)
        self.assertIn("HIGH_LEVERAGE", module)
        self.assertNotIn("FastAPI", module)
        self.assertNotIn("@router", module)


if __name__ == "__main__":
    unittest.main()
