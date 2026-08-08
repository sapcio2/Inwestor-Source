import unittest
from app.backend.financial_health_score import _piotroski_score

class FinancialHealthPartialPiotroskiRC180f3Tests(unittest.TestCase):
    def test_partial_piotroski_score_is_usable(self):
        self.assertAlmostEqual(
            _piotroski_score({"complete": False, "score": 5, "coverage_pct": 66.7}),
            5 / 9 * 100.0,
        )

    def test_missing_partial_score_remains_unavailable(self):
        self.assertIsNone(
            _piotroski_score({"complete": False, "score": None, "coverage_pct": 66.7})
        )

if __name__ == "__main__":
    unittest.main()
