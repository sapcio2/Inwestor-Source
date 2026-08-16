from pathlib import Path
import unittest
from unittest.mock import patch

from app.backend.routes.portfolio import (
    PortfolioSimulatorActionRequest,
    PortfolioSimulatorRunRequest,
    portfolio_simulator_run,
)


class _Identity:
    user = {"id": 17}


class _API:
    connection = object()


class WebPortfolioSimulatorFoundationRC1170aTests(unittest.TestCase):
    def test_route_passes_current_user_to_existing_engine(self):
        request = PortfolioSimulatorRunRequest(
            actions=[
                PortfolioSimulatorActionRequest(
                    ticker="PZU",
                    side="BUY",
                    quantity=5,
                    price=60,
                )
            ],
            starting_cash_pln=10000,
            max_position_pct=12,
        )
        expected = {"projected_total_pln": 12345.0}

        with patch(
            "app.backend.routes.portfolio.simulate_portfolio",
            return_value=expected,
        ) as mocked:
            result = portfolio_simulator_run(
                request=request,
                api=_API(),
                identity=_Identity(),
            )

        self.assertEqual(result, expected)
        args, kwargs = mocked.call_args
        self.assertIs(args[0], _API.connection)
        self.assertEqual(kwargs["user_id"], 17)
        self.assertEqual(kwargs["starting_cash_pln"], 10000.0)
        self.assertEqual(kwargs["max_position_pct"], 12.0)
        self.assertEqual(args[1][0]["ticker"], "PZU")

    def test_request_rejects_non_buy_sell_side(self):
        with self.assertRaises(Exception):
            PortfolioSimulatorActionRequest(
                ticker="PZU",
                side="HOLD",
                quantity=1,
            )

    def test_simulator_is_portfolio_subview_not_main_navigation(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")

        self.assertIn(
            'data-portfolio-subview="simulator">Symulator</button>',
            html,
        )
        self.assertIn('id="portfolio-simulator-panel"', html)
        self.assertNotIn(
            'data-view-target="portfolio-simulator-view"',
            html,
        )

    def test_simulator_is_lazy_loaded_and_does_not_touch_app_js(self):
        perf = Path(
            "app/frontend/portfolio_performance.js"
        ).read_text(encoding="utf-8")
        app = Path("app/frontend/app.js").read_text(encoding="utf-8")

        self.assertIn(
            'await import("./portfolio_simulator.js")',
            perf,
        )
        self.assertNotIn("portfolio_simulator.js", app)

    def test_frontend_contract_contains_core_controls_and_results(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        js = Path(
            "app/frontend/portfolio_simulator.js"
        ).read_text(encoding="utf-8")

        for marker in (
            'id="simulator-starting-cash"',
            'id="simulator-max-weight"',
            'id="simulator-actions-body"',
            'id="simulator-positions-body"',
            'id="simulator-stress-body"',
            'id="simulator-warnings"',
        ):
            self.assertIn(marker, html)

        self.assertIn(
            "/api/v1/portfolio/simulator/instruments",
            js,
        )
        self.assertIn(
            "/api/v1/portfolio/simulator/run",
            js,
        )
        self.assertIn("projected_total_pln", js)
        self.assertIn("cash_after_pln", js)
        self.assertIn("realized_pln", js)
        self.assertIn("top3_pct", js)
        self.assertIn("top5_pct", js)

    def test_foundation_does_not_expose_scenario_persistence(self):
        route = Path(
            "app/backend/routes/portfolio.py"
        ).read_text(encoding="utf-8")
        js = Path(
            "app/frontend/portfolio_simulator.js"
        ).read_text(encoding="utf-8")

        self.assertNotIn("save_scenario(", route)
        self.assertNotIn("/simulator/history", route)
        self.assertNotIn("/simulator/save", js)


if __name__ == "__main__":
    unittest.main()
