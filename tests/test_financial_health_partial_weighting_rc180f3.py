import unittest
from unittest.mock import patch
from app.backend.financial_health_score import financial_health_score

class FinancialHealthPartialWeightingRC180f3Tests(unittest.TestCase):
    def test_partial_piotroski_creates_score_but_not_complete_health(self):
        report = {
            "report_version":"FINANCIAL_HEALTH_REPORT_V1",
            "market":"GPW","ticker":"PZU",
            "current_period_end":"2025-12-31","previous_period_end":"2024-12-31",
            "aggregate_coverage_pct":55.0,
            "total_models":3,"error_models":0,"complete":False,"warnings":[],
            "models":{
                "PIOTROSKI":{"status":"INCOMPLETE","result":{"complete":False,"score":5,"coverage_pct":66.7}},
                "ALTMAN":{"status":"INCOMPLETE","result":{"complete":False,"zone":"INCOMPLETE"}},
                "BENEISH":{"status":"INCOMPLETE","result":{"complete":False,"risk":"INCOMPLETE"}},
            },
        }
        with patch("app.backend.financial_health_score.financial_health_report", return_value=report):
            result = financial_health_score(object(), market="GPW", ticker="PZU")

        self.assertEqual(result["score"], round(5/9*100.0,1))
        self.assertEqual(result["available_weight"], 0.4)
        self.assertFalse(result["complete"])
        self.assertEqual(result["confidence_pct"], 55.0)
        self.assertTrue(result["components"]["PIOTROSKI"]["available"])
        self.assertFalse(result["components"]["ALTMAN"]["available"])
        self.assertFalse(result["components"]["BENEISH"]["available"])

if __name__ == "__main__":
    unittest.main()
