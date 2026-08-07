from pathlib import Path
import unittest


class FinancialHealthScoreStructureRC170h4c2Tests(unittest.TestCase):
    def test_backend_only_score_stage(self):
        module = Path("app/backend/financial_health_score.py").read_text()
        self.assertIn(
            "from app.backend.financial_health_report import financial_health_report",
            module,
        )
        self.assertIn('"PIOTROSKI": 0.40', module)
        self.assertIn('"ALTMAN": 0.30', module)
        self.assertIn('"BENEISH": 0.30', module)
        self.assertIn("def financial_health_score", module)
        self.assertNotIn("FastAPI", module)
        self.assertNotIn("@router", module)


if __name__ == "__main__":
    unittest.main()
