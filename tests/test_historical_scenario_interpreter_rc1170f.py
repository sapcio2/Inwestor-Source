import unittest

from app.services.historical_scenario_interpreter import (
    interpret_historical_scenario,
)


def scenario(
    *,
    ticker="TEST",
    median=20.0,
    p10=-10.0,
    positive=80.0,
    worst=-35.0,
    drawdown=-40.0,
):
    return {
        "status": "OK",
        "ticker": ticker,
        "horizon_months": 12,
        "return_stats": {
            "median_pct": median,
            "p10_pct": p10,
            "positive_windows_pct": positive,
            "worst_pct": worst,
        },
        "drawdown_stats": {
            "worst_max_drawdown_pct": drawdown,
        },
    }


class HistoricalScenarioInterpreterRC1170fTests(unittest.TestCase):
    def test_nvda_like_profile_is_very_high_potential_and_risk(self):
        result = interpret_historical_scenario(
            scenario(
                ticker="NVDA",
                median=61.85,
                p10=-26.26,
                positive=85.66,
                worst=-55.06,
                drawdown=-66.36,
            )
        )
        self.assertEqual(result["potential_level"], "VERY_HIGH")
        self.assertEqual(result["risk_level"], "VERY_HIGH")
        self.assertEqual(result["repeatability_level"], "HIGH")
        self.assertIsNone(result["decision_signal"])

    def test_pzu_like_profile_is_high_potential_and_high_risk(self):
        result = interpret_historical_scenario(
            scenario(
                ticker="PZU",
                median=21.51,
                p10=-10.29,
                positive=81.92,
                worst=-41.15,
                drawdown=-43.40,
            )
        )
        self.assertEqual(result["potential_level"], "HIGH")
        self.assertEqual(result["risk_level"], "HIGH")
        self.assertEqual(result["repeatability_level"], "HIGH")

    def test_dnp_like_profile_is_moderate_potential_and_high_risk(self):
        result = interpret_historical_scenario(
            scenario(
                ticker="DNP",
                median=6.23,
                p10=-24.54,
                positive=60.24,
                worst=-48.99,
                drawdown=-49.30,
            )
        )
        self.assertEqual(result["potential_level"], "MODERATE")
        self.assertEqual(result["risk_level"], "HIGH")
        self.assertEqual(result["repeatability_level"], "MODERATE")

    def test_insufficient_history_is_not_classified(self):
        result = interpret_historical_scenario(
            {"status": "INSUFFICIENT_HISTORY", "ticker": "NEW"}
        )
        self.assertEqual(result["status"], "INSUFFICIENT_HISTORY")
        self.assertEqual(result["potential_level"], "INSUFFICIENT")
        self.assertEqual(result["risk_level"], "INSUFFICIENT")

    def test_interpreter_is_not_a_buy_sell_engine(self):
        result = interpret_historical_scenario(scenario())
        self.assertIn("decision_signal", result)
        self.assertIsNone(result["decision_signal"])
        self.assertIn("nie jest rekomendacją", result["disclaimer"])


if __name__ == "__main__":
    unittest.main()
