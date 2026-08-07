import unittest

from app.backend.financial_health_score import (
    _altman_score,
    _beneish_score,
    _piotroski_score,
    _rating,
)


class FinancialHealthScoreEngineRC170h4c2Tests(unittest.TestCase):
    def test_piotroski_normalization(self):
        self.assertEqual(_piotroski_score({"complete": True, "score": 9}), 100.0)
        self.assertAlmostEqual(_piotroski_score({"complete": True, "score": 6}), 66.6666666667)
        self.assertIsNone(_piotroski_score({"complete": False, "score": None}))

    def test_altman_normalization(self):
        self.assertEqual(_altman_score({"complete": True, "zone": "SAFE"}), 100.0)
        self.assertEqual(_altman_score({"complete": True, "zone": "GREY"}), 55.0)
        self.assertEqual(_altman_score({"complete": True, "zone": "DISTRESS"}), 15.0)
        self.assertIsNone(_altman_score({"complete": False, "zone": "SAFE"}))

    def test_beneish_normalization(self):
        self.assertEqual(_beneish_score({"complete": True, "risk": "LOW"}), 100.0)
        self.assertEqual(_beneish_score({"complete": True, "risk": "WATCH"}), 55.0)
        self.assertEqual(_beneish_score({"complete": True, "risk": "HIGH"}), 15.0)
        self.assertIsNone(_beneish_score({"complete": False, "risk": "LOW"}))

    def test_rating_boundaries(self):
        self.assertEqual(_rating(90), "EXCELLENT")
        self.assertEqual(_rating(75), "GOOD")
        self.assertEqual(_rating(55), "WATCH")
        self.assertEqual(_rating(35), "RISK")
        self.assertEqual(_rating(10), "DISTRESS")
        self.assertEqual(_rating(None), "INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
