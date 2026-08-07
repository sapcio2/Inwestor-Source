import unittest
from unittest.mock import patch

from app.backend.portfolio_financial_health import portfolio_financial_health


class PortfolioFinancialHealthEngineRC170h4c6Tests(unittest.TestCase):
    def test_weighted_average_distribution_and_ranking(self):
        positions=[
            {"market":"GPW","ticker":"AAA","name":"A","value_pln":600.0},
            {"market":"GPW","ticker":"BBB","name":"B","value_pln":400.0},
        ]
        results={
            ("GPW","AAA"):{
                "score":90.0,"rating":"EXCELLENT","confidence_pct":100.0,
                "highest_severity":"INFO","risk_flag_count":0,"risk_flags":[],
                "summary":"A",
            },
            ("GPW","BBB"):{
                "score":50.0,"rating":"WATCH","confidence_pct":80.0,
                "highest_severity":"WARNING","risk_flag_count":1,
                "risk_flags":[{"code":"X","severity":"WARNING","title":"Watch","explanation":"e","source":"TEST"}],
                "summary":"B",
            },
        }
        with patch("app.backend.portfolio_financial_health._position_universe",return_value=positions), \
             patch("app.backend.portfolio_financial_health.financial_health_explainability",
                   side_effect=lambda _c,market,ticker: results[(market,ticker)]):
            result=portfolio_financial_health(object())

        self.assertEqual(result["weighted_average_score"],74.0)
        self.assertEqual(result["coverage_pct"],100.0)
        self.assertEqual(result["ranking"][0]["ticker"],"AAA")
        self.assertEqual(result["ranking"][1]["ticker"],"BBB")
        self.assertEqual(result["distribution"]["EXCELLENT"],1)
        self.assertEqual(result["distribution"]["WATCH"],1)
        self.assertEqual(result["risk_flag_count"],1)

    def test_missing_analysis_reduces_coverage_not_score_to_zero(self):
        positions=[
            {"market":"GPW","ticker":"AAA","name":"A","value_pln":800.0},
            {"market":"GPW","ticker":"BBB","name":"B","value_pln":200.0},
        ]
        def health(_c,market,ticker):
            if ticker=="BBB":
                raise ValueError("missing statements")
            return {
                "score":80.0,"rating":"GOOD","confidence_pct":100.0,
                "highest_severity":"INFO","risk_flag_count":0,
                "risk_flags":[],"summary":"OK",
            }
        with patch("app.backend.portfolio_financial_health._position_universe",return_value=positions), \
             patch("app.backend.portfolio_financial_health.financial_health_explainability",side_effect=health):
            result=portfolio_financial_health(object())

        self.assertEqual(result["weighted_average_score"],80.0)
        self.assertEqual(result["coverage_pct"],80.0)
        self.assertEqual(result["unavailable_position_count"],1)


if __name__=="__main__":
    unittest.main()
