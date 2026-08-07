import unittest
from unittest.mock import patch

from app.backend.financial_health_explainability import financial_health_explainability


class FinancialHealthRiskFlagsRC170h4c3Tests(unittest.TestCase):
    def test_critical_and_operational_flags(self):
        score = {
            "market": "GPW",
            "ticker": "AAA",
            "score": 20.0,
            "rating": "DISTRESS",
            "confidence_pct": 45.0,
            "complete": False,
            "components": {
                "PIOTROSKI": {
                    "available": True,
                    "weight": 0.40,
                    "normalized_score": 11.1,
                    "weighted_contribution": 4.44,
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
                    "normalized_score": 15.0,
                    "weighted_contribution": 4.5,
                },
            },
            "source_report": {
                "status": "PARTIAL",
                "models": {
                    "PIOTROSKI": {
                        "result": {
                            "score": 1,
                            "criteria": [
                                {
                                    "code": "F1_ROA_POSITIVE",
                                    "passed": False,
                                    "value": -0.02,
                                },
                                {
                                    "code": "F2_CFO_POSITIVE",
                                    "passed": False,
                                    "value": -10,
                                },
                                {
                                    "code": "F5_LEVERAGE_DOWN",
                                    "passed": False,
                                    "value": 0.05,
                                },
                            ],
                        }
                    },
                    "ALTMAN": {
                        "result": {
                            "zone": "DISTRESS",
                            "z_score": 1.1,
                        }
                    },
                    "BENEISH": {
                        "result": {
                            "risk": "HIGH",
                            "m_score": -1.2,
                        }
                    },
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

        codes = {item["code"] for item in result["risk_flags"]}
        self.assertIn("BANKRUPTCY_RISK", codes)
        self.assertIn("EARNINGS_MANIPULATION_RISK", codes)
        self.assertIn("WEAK_FINANCIAL_QUALITY", codes)
        self.assertIn("NEGATIVE_CASH_FLOW", codes)
        self.assertIn("WEAK_PROFITABILITY", codes)
        self.assertIn("HIGH_LEVERAGE", codes)
        self.assertIn("LOW_DATA_CONFIDENCE", codes)
        self.assertIn("MISSING_FINANCIAL_DATA", codes)
        self.assertEqual(result["highest_severity"], "CRITICAL")

    def test_flags_are_unique_by_code(self):
        score = {
            "market": "GPW",
            "ticker": "AAA",
            "score": 10.0,
            "rating": "DISTRESS",
            "confidence_pct": 100.0,
            "complete": True,
            "components": {
                "PIOTROSKI": {
                    "available": True,
                    "weight": 0.40,
                    "normalized_score": 10.0,
                    "weighted_contribution": 4.0,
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
                    "normalized_score": 15.0,
                    "weighted_contribution": 4.5,
                },
            },
            "source_report": {
                "status": "COMPLETE",
                "models": {
                    "PIOTROSKI": {
                        "result": {
                            "score": 1,
                            "criteria": [
                                {"code": "F2_CFO_POSITIVE", "passed": False, "value": -1},
                                {"code": "F2_CFO_POSITIVE", "passed": False, "value": -2},
                            ],
                        }
                    },
                    "ALTMAN": {"result": {"zone": "DISTRESS", "z_score": 1.0}},
                    "BENEISH": {"result": {"risk": "HIGH", "m_score": -1.0}},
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

        codes = [item["code"] for item in result["risk_flags"]]
        self.assertEqual(len(codes), len(set(codes)))


if __name__ == "__main__":
    unittest.main()
