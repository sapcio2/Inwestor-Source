import unittest

from app.backend.financial_health_score import _piotroski_score


class FinancialHealthPartialScoreActivationRC180f3Fix2Tests(unittest.TestCase):
    def test_partial_score_is_used_when_full_score_is_missing(self):
        result = _piotroski_score({
            "score": None,
            "partial_score": 4,
            "available_points": 6,
            "max_points": 9,
            "coverage_pct": 66.7,
            "complete": False,
        })
        self.assertAlmostEqual(result, 4 / 9 * 100.0)

    def test_full_score_still_has_priority(self):
        result = _piotroski_score({
            "score": 7,
            "partial_score": 4,
            "complete": True,
        })
        self.assertAlmostEqual(result, 7 / 9 * 100.0)

    def test_no_score_and_no_partial_score_remains_unavailable(self):
        self.assertIsNone(_piotroski_score({
            "score": None,
            "partial_score": None,
            "complete": False,
        }))


if __name__ == "__main__":
    unittest.main()
