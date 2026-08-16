import unittest
from unittest.mock import patch

from app.backend.routes.portfolio import (
    PortfolioSimulatorRunRequest,
    portfolio_simulator_instruments,
    portfolio_simulator_run,
)
from app.services.portfolio_simulator import simulate


class _Identity:
    user = {"id": 17}


class _API:
    connection = object()

    def cash_reserve_setting(self, *, user_id=None):
        assert user_id == 17
        return {"min_cash_reserve_pct": 5.0}

    def portfolio_summary(self, *, user_id=None):
        assert user_id == 17
        return {
            "summary": {
                "position_count": 2,
                "value_pln": 90000.0,
                "available_cash_pln": 15000.0,
                "net_worth_pln": 105000.0,
            },
            "positions": [
                {
                    "ticker": "AAA",
                    "value_pln": 60000.0,
                    "position_weight_pct": 57.14,
                },
                {
                    "ticker": "BBB",
                    "value_pln": 30000.0,
                    "position_weight_pct": 28.57,
                },
            ],
        }


class PortfolioSimulatorBeforeAfterRC1170bTests(unittest.TestCase):
    def test_instruments_context_uses_private_current_user_portfolio(self):
        with patch(
            "app.backend.routes.portfolio.available_instruments",
            return_value=[{"ticker": "AAA"}],
        ):
            result = portfolio_simulator_instruments(
                api=_API(),
                identity=_Identity(),
            )

        self.assertEqual(result["context"]["available_cash_pln"], 15000.0)
        self.assertEqual(result["context"]["positions_value_pln"], 90000.0)
        self.assertEqual(result["context"]["position_count"], 2)
        self.assertEqual(result["context"]["largest_position_ticker"], "AAA")
        self.assertEqual(result["context"]["min_cash_reserve_pct"], 5.0)

    def test_run_defaults_to_current_users_available_cash(self):
        request = PortfolioSimulatorRunRequest(
            actions=[],
            starting_cash_pln=None,
            max_position_pct=12.0,
        )
        with patch(
            "app.backend.routes.portfolio.simulate_portfolio",
            return_value={"ok": True},
        ) as mocked:
            result = portfolio_simulator_run(
                request=request,
                api=_API(),
                identity=_Identity(),
            )

        self.assertTrue(result["ok"])
        self.assertIn("feasibility", result)
        self.assertEqual(
            result["feasibility"]["starting_cash_pln"],
            15000.0,
        )
        self.assertEqual(
            result["feasibility"]["reserve_pct"],
            5.0,
        )
        self.assertEqual(mocked.call_args.kwargs["starting_cash_pln"], 15000.0)
        self.assertEqual(mocked.call_args.kwargs["user_id"], 17)

    def test_explicit_hypothetical_cash_is_preserved(self):
        request = PortfolioSimulatorRunRequest(
            actions=[],
            starting_cash_pln=7000.0,
            max_position_pct=12.0,
        )
        with patch(
            "app.backend.routes.portfolio.simulate_portfolio",
            return_value={"ok": True},
        ) as mocked:
            portfolio_simulator_run(
                request=request,
                api=_API(),
                identity=_Identity(),
            )

        self.assertEqual(mocked.call_args.kwargs["starting_cash_pln"], 7000.0)

    def test_negative_cash_scenario_is_marked_infeasible(self):
        request = PortfolioSimulatorRunRequest(
            actions=[],
            starting_cash_pln=15332.52,
            max_position_pct=12.0,
        )
        simulated = {
            "initial_positions_value_pln": 149808.06,
            "cash_after_pln": -3091.41,
            "actions": [
                {
                    "ticker": "MSFT",
                    "side": "BUY",
                    "quantity": 10.0,
                    "amount_pln": 18423.93,
                }
            ],
            "comparison": {
                "before": {"total_pln": 165140.58},
            },
        }

        with patch(
            "app.backend.routes.portfolio.simulate_portfolio",
            return_value=simulated,
        ):
            result = portfolio_simulator_run(
                request=request,
                api=_API(),
                identity=_Identity(),
            )

        feasibility = result["feasibility"]
        self.assertEqual(feasibility["status"], "NEGATIVE_CASH")
        self.assertEqual(feasibility["required_reserve_pln"], 8257.03)
        self.assertEqual(feasibility["safe_buy_budget_pln"], 7075.49)
        self.assertEqual(feasibility["reserve_shortfall_pln"], 11348.44)
        self.assertEqual(feasibility["negative_cash_shortfall_pln"], 3091.41)
        self.assertEqual(feasibility["suggested_ticker"], "MSFT")
        self.assertEqual(feasibility["suggested_max_quantity"], 3)

    def test_scenario_can_be_cash_positive_but_still_break_reserve(self):
        request = PortfolioSimulatorRunRequest(
            actions=[],
            starting_cash_pln=15332.52,
            max_position_pct=12.0,
        )
        simulated = {
            "initial_positions_value_pln": 149808.06,
            "cash_after_pln": 5000.0,
            "actions": [
                {
                    "ticker": "AAA",
                    "side": "BUY",
                    "quantity": 1.0,
                    "amount_pln": 10332.52,
                }
            ],
            "comparison": {
                "before": {"total_pln": 165140.58},
            },
        }

        with patch(
            "app.backend.routes.portfolio.simulate_portfolio",
            return_value=simulated,
        ):
            result = portfolio_simulator_run(
                request=request,
                api=_API(),
                identity=_Identity(),
            )

        feasibility = result["feasibility"]
        self.assertEqual(feasibility["status"], "RESERVE_BREACH")
        self.assertEqual(feasibility["reserve_shortfall_pln"], 3257.03)

    def test_scenario_preserving_reserve_is_ok(self):
        request = PortfolioSimulatorRunRequest(
            actions=[],
            starting_cash_pln=15332.52,
            max_position_pct=12.0,
        )
        simulated = {
            "initial_positions_value_pln": 149808.06,
            "cash_after_pln": 9000.0,
            "actions": [
                {
                    "ticker": "AAA",
                    "side": "BUY",
                    "quantity": 1.0,
                    "amount_pln": 6332.52,
                }
            ],
            "comparison": {
                "before": {"total_pln": 165140.58},
            },
        }

        with patch(
            "app.backend.routes.portfolio.simulate_portfolio",
            return_value=simulated,
        ):
            result = portfolio_simulator_run(
                request=request,
                api=_API(),
                identity=_Identity(),
            )

        self.assertEqual(result["feasibility"]["status"], "OK")
        self.assertEqual(result["feasibility"]["reserve_shortfall_pln"], 0.0)

    def test_engine_exposes_before_after_delta_and_changed_positions(self):
        class Conn:
            def execute(self, sql):
                class Result:
                    def fetchall(self):
                        return []
                return Result()

        base = {
            "AAA": {
                "ticker": "AAA",
                "name": "Alpha",
                "market": "GPW",
                "currency": "PLN",
                "shares": 10.0,
                "cost_native": 1000.0,
                "value_pln": 1200.0,
                "gain_pln": 200.0,
                "price": 120.0,
                "fx": 1.0,
                "avg_price": 100.0,
            }
        }

        instruments = [
            {
                "ticker": "AAA",
                "name": "Alpha",
                "market": "GPW",
                "currency": "PLN",
            }
        ]

        with patch(
            "app.services.portfolio_simulator.current_portfolio",
            return_value=base,
        ), patch(
            "app.services.portfolio_simulator.available_instruments",
            return_value=instruments,
        ), patch(
            "app.services.portfolio_simulator._fx_rates",
            return_value={"PLN": 1.0, "USD": 0.0, "EUR": 0.0},
        ):
            result = simulate(
                Conn(),
                [{"ticker": "AAA", "side": "BUY", "quantity": 2, "price": 120}],
                starting_cash_pln=1000.0,
                max_position_pct=100.0,
                user_id=17,
            )

        self.assertEqual(result["comparison"]["before"]["cash_pln"], 1000.0)
        self.assertEqual(result["comparison"]["after"]["cash_pln"], 760.0)
        self.assertEqual(result["comparison"]["delta"]["cash_pln"], -240.0)
        self.assertEqual(result["comparison"]["before"]["position_count"], 1)
        self.assertEqual(result["comparison"]["after"]["position_count"], 1)

        self.assertEqual(len(result["changes"]), 1)
        change = result["changes"][0]
        self.assertEqual(change["ticker"], "AAA")
        self.assertEqual(change["before_shares"], 10.0)
        self.assertEqual(change["after_shares"], 12.0)
        self.assertEqual(change["shares_delta"], 2.0)


if __name__ == "__main__":
    unittest.main()
