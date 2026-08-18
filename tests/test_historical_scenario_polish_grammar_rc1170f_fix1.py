import unittest

from app.services.historical_scenario_interpreter import interpret_historical_scenario


def scenario(risk_case):
    cases = {
        "VERY_HIGH": (-26.0, -55.0, -66.0),
        "HIGH": (-10.0, -41.0, -43.0),
        "MODERATE": (-16.0, -20.0, -30.0),
        "LOW": (-5.0, -10.0, -15.0),
    }
    p10, worst, drawdown = cases[risk_case]
    return {
        "status": "OK",
        "ticker": "TEST",
        "horizon_months": 12,
        "return_stats": {
            "median_pct": 20.0,
            "p10_pct": p10,
            "positive_windows_pct": 80.0,
            "worst_pct": worst,
        },
        "drawdown_stats": {"worst_max_drawdown_pct": drawdown},
    }


class HistoricalScenarioPolishGrammarRC1170fFix1Tests(unittest.TestCase):
    def test_very_high_risk_uses_neuter_polish_form(self):
        result = interpret_historical_scenario(scenario("VERY_HIGH"))
        self.assertIn("bardzo wysokie ryzyko", result["profile"])
        self.assertIn("bardzo wysokie ryzyko historyczne", result["headline"])
        self.assertNotIn("bardzo wysoki ryzyko", result["profile"])

    def test_high_risk_uses_neuter_polish_form(self):
        result = interpret_historical_scenario(scenario("HIGH"))
        self.assertIn("wysokie ryzyko", result["profile"])
        self.assertNotIn("wysoki ryzyko", result["profile"])

    def test_moderate_risk_uses_neuter_polish_form(self):
        result = interpret_historical_scenario(scenario("MODERATE"))
        self.assertIn("umiarkowane ryzyko", result["profile"])
        self.assertNotIn("umiarkowany ryzyko", result["profile"])

    def test_low_risk_uses_neuter_polish_form(self):
        result = interpret_historical_scenario(scenario("LOW"))
        self.assertIn("niskie ryzyko", result["profile"])
        self.assertNotIn("niski ryzyko", result["profile"])


if __name__ == "__main__":
    unittest.main()
