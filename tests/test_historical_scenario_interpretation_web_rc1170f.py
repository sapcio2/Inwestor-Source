from pathlib import Path
import unittest

from app.backend.application import create_app


class HistoricalScenarioInterpretationWebRC1170fTests(unittest.TestCase):
    def test_route_imports_and_attaches_interpretation(self):
        source = Path("app/backend/routes/portfolio.py").read_text(encoding="utf-8")
        self.assertIn("interpret_historical_scenario", source)
        self.assertIn('result["interpretation"] =', source)

    def test_existing_scenario_endpoint_remains_canonical(self):
        paths = create_app(initialize_runtime=False).openapi()["paths"]
        path = "/api/v1/portfolio/simulator/scenario-analysis/{ticker}"
        self.assertIn(path, paths)
        self.assertIn("get", paths[path])

    def test_frontend_renders_interpretation_without_replacing_raw_statistics(self):
        js = Path("app/frontend/portfolio_simulator.js").read_text(encoding="utf-8")
        for marker in (
            "Interpretacja historii",
            "Potencjał historyczny",
            "Ryzyko historyczne",
            "Powtarzalność dodatnich okresów",
            "interpretation.summary",
            "Słaby scenariusz P10",
            "Dobry scenariusz P90",
        ):
            self.assertIn(marker, js)

    def test_styles_expose_named_risk_and_potential_states(self):
        css = Path("app/frontend/styles.css").read_text(encoding="utf-8")
        for marker in (
            'data-history-potential="VERY_HIGH"',
            'data-history-risk="VERY_HIGH"',
            'data-history-risk="HIGH"',
            ".simulator-history-classification",
        ):
            self.assertIn(marker, css)

    def test_no_buy_sell_signal_was_added_to_frontend(self):
        js = Path("app/frontend/portfolio_simulator.js").read_text(encoding="utf-8")
        self.assertNotIn("interpretation.decision_signal", js)


if __name__ == "__main__":
    unittest.main()
