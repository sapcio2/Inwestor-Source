import unittest
from unittest.mock import patch

from app.backend.financial_health_score import financial_health_score


class FinancialHealthPartialScoreIntegrationRC180f3Fix2Tests(unittest.TestCase):
    def test_realistic_pzu_partial_piotroski_produces_health_score(self):
        report = {
            "report_version": "FINANCIAL_HEALTH_REPORT_V1",
            "market": "GPW",
            "ticker": "PZU",
            "current_period_end": "2025-12-31",
            "previous_period_end": "2024-12-31",
            "aggregate_coverage_pct": 60.6,
            "complete": False,
            "warnings": [],
            "models": {
                "PIOTROSKI": {
                    "status": "INCOMPLETE",
                    "result": {
                        "score": None,
                        "partial_score": 4,
                        "available_points": 6,
                        "max_points": 9,
                        "coverage_pct": 66.7,
                        "complete": False,
                    },
                },
                "ALTMAN": {
                    "status": "INCOMPLETE",
                    "result": {
                        "z_score": None,
                        "zone": "INCOMPLETE",
                        "complete": False,
                    },
                },
                "BENEISH": {
                    "status": "INCOMPLETE",
                    "result": {
                        "m_score": None,
                        "risk": "INCOMPLETE",
                        "complete": False,
                    },
                },
            },
        }

        with patch(
            "app.backend.financial_health_score.financial_health_report",
            return_value=report,
        ):
            result = financial_health_score(object(), market="GPW", ticker="PZU")

        self.assertIsNotNone(result["score"])
        self.assertEqual(result["score"], round(4 / 9 * 100.0, 1))
        self.assertEqual(result["available_weight"], 0.4)
        self.assertFalse(result["complete"])
        self.assertEqual(result["confidence_pct"], 60.6)
        self.assertTrue(result["components"]["PIOTROSKI"]["available"])
        self.assertFalse(result["components"]["ALTMAN"]["available"])
        self.assertFalse(result["components"]["BENEISH"]["available"])


if __name__ == "__main__":
    unittest.main()
