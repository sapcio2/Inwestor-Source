from pathlib import Path
import unittest
from app.backend.application import create_app


class WebHistoricalScenarioSimulatorRC1170dTests(unittest.TestCase):
    def test_openapi_exposes_scenario_analysis_without_persistence_route(self):
        paths = create_app().openapi()["paths"]
        path = "/api/v1/portfolio/simulator/scenario-analysis/{ticker}"
        self.assertIn(path, paths)
        self.assertIn("get", paths[path])
        self.assertTrue(paths[path]["get"].get("summary"))
        self.assertTrue(paths[path]["get"].get("description"))

    def test_frontend_exposes_historical_analysis_inside_existing_simulator(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        js = Path("app/frontend/portfolio_simulator.js").read_text(encoding="utf-8")
        for marker in (
            'id="simulator-historical-horizon"',
            'id="simulator-historical-run"',
            'id="simulator-historical-results"',
            "Historyczny scenariusz utrzymania pozycji",
            "Historia zamiast prognozy",
        ):
            self.assertIn(marker, html)
        for marker in (
            "runHistoricalScenario",
            "/api/v1/portfolio/simulator/scenario-analysis/",
            "scenario_values_native",
            "positive_windows_pct",
            "worst_max_drawdown_pct",
        ):
            self.assertIn(marker, js)

    def test_historical_analysis_does_not_replace_buy_sell_simulator(self):
        route = Path("app/backend/routes/portfolio.py").read_text(encoding="utf-8")
        js = Path("app/frontend/portfolio_simulator.js").read_text(encoding="utf-8")
        self.assertIn("/portfolio/simulator/run", route)
        self.assertIn("/api/v1/portfolio/simulator/run", js)
        self.assertIn("renderComparison(result)", js)
        self.assertNotIn("/simulator/save", js)

    def test_historical_view_has_named_state_colors(self):
        css = Path("app/frontend/styles.css").read_text(encoding="utf-8")
        for marker in (
            ".simulator-historical-status.is-ok",
            ".simulator-historical-status.is-warning",
            ".scenario-poor",
            ".scenario-typical",
            ".scenario-good",
        ):
            self.assertIn(marker, css)


if __name__ == "__main__":
    unittest.main()
