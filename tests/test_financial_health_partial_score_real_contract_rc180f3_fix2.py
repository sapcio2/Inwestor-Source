from pathlib import Path
import unittest


class FinancialHealthPartialScoreRealContractRC180f3Fix2Tests(unittest.TestCase):
    def test_partial_score_contract_is_supported_explicitly(self):
        source = Path("app/backend/financial_health_score.py").read_text()
        self.assertIn('model_result.get("partial_score")', source)
        self.assertIn('model_result.get("score")', source)
        self.assertIn('"complete": (', source)


if __name__ == "__main__":
    unittest.main()
