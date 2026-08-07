import unittest
from unittest.mock import patch

from app.backend.financial_health_explainability import financial_health_explainability


class FinancialHealthExplainabilityRC170h4c3Tests(unittest.TestCase):
    def test_drivers_and_summary(self):
        score = {
            "market": "GPW",
            "ticker": "AAA",
            "score": 82.0,
            "rating": "GOOD",
            "confidence_pct": 100.0,
            "complete": True,
            "components": {
                "PIOTROSKI": {
                    "available": True,
                    "weight": 0.40,
                    "normalized_score": 88.9,
                    "weighted_contribution": 35.56,
                },
                "ALTMAN": {
                    "available": True,
                    "weight": 0.30,
                    "normalized_score": 100.0,
                    "weighted_contribution": 30.0,
                },
                "BENEISH": {
                    "available": True,
                    "weight": 0.30,
                    "normalized_score": 55.0,
                    "weighted_contribution": 16.5,
                },
            },
            "source_report": {
                "status": "COMPLETE",
                "models": {
                    "PIOTROSKI": {"result": {"score": 8, "criteria": []}},
                    "ALTMAN": {"result": {"zone": "SAFE", "z_score": 4.0}},
                    "BENEISH": {"result": {"risk": "WATCH", "m_score": -2.0}},
                },
            },
        }

        with patch(
            "app.backend.financial_health_explainability.financial_health_score",
            return_value=score,
        ):
            result = financial_health_explainability(
                object(), market="GPW", ticker="AAA"
            )

        self.assertEqual(len(result["drivers"]), 3)
        self.assertEqual(result["strongest_driver"]["model"], "PIOTROSKI")
        self.assertEqual(result["weakest_driver"]["model"], "BENEISH")
        self.assertIn("82.0/100", result["summary"])
        self.assertEqual(result["highest_severity"], "WARNING")

    def test_positive_and_negative_driver_groups(self):
        score = {
            "market": "GPW",
            "ticker": "AAA",
            "score": 55.0,
            "rating": "WATCH",
            "confidence_pct": 100.0,
            "complete": True,
            "components": {
                "PIOTROSKI": {
                    "available": True,
                    "weight": 0.40,
                    "normalized_score": 88.0,
                    "weighted_contribution": 35.2,
                },
                "ALTMAN": {
                    "available": True,
                    "weight": 0.30,
                    "normalized_score": 15.0,
                    "weighted_contribution": 4.5,
                },
                "BENEISH": {
                    "available": True,
                    "weight": 0.30,
                    "normalized_score": 55.0,
                    "weighted_contribution": 16.5,
                },
            },
            "source_report": {
                "status": "COMPLETE",
                "models": {
                    "PIOTROSKI": {"result": {"score": 8, "criteria": []}},
                    "ALTMAN": {"result": {"zone": "DISTRESS", "z_score": 1.0}},
                    "BENEISH": {"result": {"risk": "WATCH", "m_score": -2.0}},
                },
            },
        }

        with patch(
            "app.backend.financial_health_explainability.financial_health_score",
            return_value=score,
        ):
            result = financial_health_explainability(
                object(), market="GPW", ticker="AAA"
            )

        self.assertEqual(
            [item["model"] for item in result["positive_drivers"]],
            ["PIOTROSKI"],
        )
        self.assertEqual(
            [item["model"] for item in result["negative_drivers"]],
            ["ALTMAN"],
        )


if __name__ == "__main__":
    unittest.main()
