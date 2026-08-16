import unittest
from unittest.mock import patch

from app.backend.routes.portfolio import (
    PortfolioSimulatorRunRequest,
    _portfolio_simulator_cash_reserve_pct,
    portfolio_simulator_run,
)


class _Identity:
    user = {"id": 17}


class _LegacyAPI:
    connection = object()

    def portfolio_summary(self, *, user_id=None):
        assert user_id == 17
        return {
            "summary": {
                "available_cash_pln": 15000.0,
                "value_pln": 90000.0,
                "net_worth_pln": 105000.0,
            },
            "positions": [],
        }


class _CurrentAPI(_LegacyAPI):
    def cash_reserve_setting(self, *, user_id=None):
        assert user_id == 17
        return {"min_cash_reserve_pct": 5.0}


class PortfolioSimulatorLegacyAPICompatRC1170bFix4Tests(unittest.TestCase):
    def test_legacy_api_without_cash_reserve_setting_uses_zero(self):
        self.assertEqual(
            _portfolio_simulator_cash_reserve_pct(_LegacyAPI(), user_id=17),
            0.0,
        )

    def test_current_api_uses_private_reserve(self):
        self.assertEqual(
            _portfolio_simulator_cash_reserve_pct(_CurrentAPI(), user_id=17),
            5.0,
        )

    def test_legacy_route_still_runs_and_passes_user_to_engine(self):
        request = PortfolioSimulatorRunRequest(
            actions=[],
            starting_cash_pln=1000.0,
            max_position_pct=12.0,
        )
        simulated = {
            "initial_positions_value_pln": 90000.0,
            "cash_after_pln": 1000.0,
            "actions": [],
            "comparison": {"before": {"total_pln": 91000.0}},
        }

        with patch(
            "app.backend.routes.portfolio.simulate_portfolio",
            return_value=simulated,
        ) as mocked:
            result = portfolio_simulator_run(
                request=request,
                api=_LegacyAPI(),
                identity=_Identity(),
            )

        self.assertEqual(mocked.call_args.kwargs["user_id"], 17)
        self.assertEqual(result["feasibility"]["reserve_pct"], 0.0)
        self.assertEqual(result["feasibility"]["status"], "OK")


if __name__ == "__main__":
    unittest.main()
