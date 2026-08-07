import unittest
from app.backend.schemas import PortfolioFinancialHealthResponse


class PortfolioFinancialHealthSchemaRC170h4c6Tests(unittest.TestCase):
    def test_schema_accepts_dashboard_contract(self):
        value=PortfolioFinancialHealthResponse.model_validate({
            "portfolio_value_pln":1000.0,
            "position_count":1,
            "scored_position_count":1,
            "unavailable_position_count":0,
            "weighted_average_score":82.0,
            "coverage_pct":100.0,
            "distribution":{"EXCELLENT":0,"GOOD":1,"WATCH":0,"RISK":0,"DISTRESS":0,"INCOMPLETE":0},
            "ranking":[{
                "market":"GPW","ticker":"AAA","name":"A","value_pln":1000.0,
                "portfolio_weight_pct":100.0,"score":82.0,"rating":"GOOD",
                "confidence_pct":100.0,"highest_severity":"INFO",
                "risk_flag_count":0,"summary":"OK",
            }],
            "top_risk_flags":[],
            "risk_flag_count":0,
            "unavailable":[],
        })
        self.assertEqual(value.weighted_average_score,82.0)
        self.assertEqual(value.ranking[0].rating,"GOOD")


if __name__=="__main__":
    unittest.main()
