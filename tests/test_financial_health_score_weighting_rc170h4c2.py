import unittest
from unittest.mock import patch

from app.backend.financial_health_score import financial_health_score


class FinancialHealthScoreWeightingRC170h4c2Tests(unittest.TestCase):
    def test_complete_weighted_score(self):
        report = {
            "report_version": "FINANCIAL_HEALTH_REPORT_V1",
            "market": "GPW",
            "ticker": "AAA",
            "current_period_end": "2025-12-31",
            "previous_period_end": "2024-12-31",
            "aggregate_coverage_pct": 100.0,
            "total_models": 3,
            "error_models": 0,
            "warnings": [],
            "models": {
                "PIOTROSKI": {"status": "COMPLETE", "result": {"complete": True, "score": 9}},
                "ALTMAN": {"status": "COMPLETE", "result": {"complete": True, "zone": "GREY"}},
                "BENEISH": {"status": "COMPLETE", "result": {"complete": True, "risk": "LOW"}},
            },
        }
        with patch(
            "app.backend.financial_health_score.financial_health_report",
            return_value=report,
        ):
            result = financial_health_score(object(), market="GPW", ticker="AAA")

        expected = 100.0 * 0.40 + 55.0 * 0.30 + 100.0 * 0.30
        self.assertEqual(result["score"], round(expected, 1))
        self.assertEqual(result["available_weight"], 1.0)
        self.assertTrue(result["complete"])
        self.assertEqual(result["confidence_pct"], 100.0)
        self.assertEqual(result["rating"], "EXCELLENT")

    def test_missing_model_reweights_available_models_and_lowers_confidence(self):
        report = {
            "report_version": "FINANCIAL_HEALTH_REPORT_V1",
            "market": "GPW",
            "ticker": "AAA",
            "current_period_end": "2025-12-31",
            "previous_period_end": "2024-12-31",
            "aggregate_coverage_pct": 70.0,
            "total_models": 3,
            "error_models": 0,
            "warnings": ["missing beneish"],
            "models": {
                "PIOTROSKI": {"status": "COMPLETE", "result": {"complete": True, "score": 9}},
                "ALTMAN": {"status": "COMPLETE", "result": {"complete": True, "zone": "SAFE"}},
                "BENEISH": {"status": "INCOMPLETE", "result": {"complete": False, "risk": "INCOMPLETE"}},
            },
        }
        with patch(
            "app.backend.financial_health_score.financial_health_report",
            return_value=report,
        ):
            result = financial_health_score(object(), market="GPW", ticker="AAA")

        self.assertEqual(result["score"], 100.0)
        self.assertEqual(result["available_weight"], 0.7)
        self.assertFalse(result["complete"])
        self.assertEqual(result["confidence_pct"], 70.0)
        self.assertEqual(result["rating"], "EXCELLENT")
        self.assertFalse(result["components"]["BENEISH"]["available"])


if __name__ == "__main__":
    unittest.main()
