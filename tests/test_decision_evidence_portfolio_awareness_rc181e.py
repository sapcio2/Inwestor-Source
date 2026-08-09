from types import SimpleNamespace
import unittest

from app.api.internal import _rc181e_portfolio_context


class FakePortfolioService:
    def __init__(self, positions, summary):
        self.positions = positions
        self.summary = summary

    def get_positions(self):
        return list(self.positions)

    def get_summary(self):
        return self.summary


class FakeAPI:
    def __init__(self, positions, summary):
        self.portfolio_service = FakePortfolioService(
            positions,
            summary,
        )


class PortfolioAwareEvidenceTests(unittest.TestCase):
    def test_owned_position_below_limit_is_allowed(self):
        api = FakeAPI(
            [
                SimpleNamespace(
                    market="GPW",
                    ticker="DCR",
                    position_weight=8.0,
                )
            ],
            SimpleNamespace(
                available_cash=20000.0,
                portfolio_value=100000.0,
            ),
        )
        snapshot = SimpleNamespace(
            portfolio_health=SimpleNamespace(
                risk_level="MEDIUM",
                risk_score=37,
                cash_pct=16.7,
                largest_position_ticker="DCR",
                largest_position_pct=8.0,
                concentration_score=79,
            )
        )

        result = _rc181e_portfolio_context(
            api,
            snapshot,
            "GPW",
            "DCR",
        )

        self.assertEqual(result["portfolio_constraint"], "OK")
        self.assertEqual(result["portfolio_action"], "ALLOW")
        self.assertEqual(result["current_weight_pct"], 8.0)
        self.assertTrue(result["has_position"])
        self.assertEqual(result["available_cash"], 20000.0)
        self.assertEqual(result["portfolio_risk_level"], "MEDIUM")

    def test_owned_position_above_limit_is_overweight(self):
        api = FakeAPI(
            [
                SimpleNamespace(
                    market="GPW",
                    ticker="DCR",
                    position_weight=18.0,
                )
            ],
            SimpleNamespace(
                available_cash=10000.0,
                portfolio_value=100000.0,
            ),
        )

        result = _rc181e_portfolio_context(
            api,
            SimpleNamespace(portfolio_health=None),
            "GPW",
            "DCR",
        )

        self.assertEqual(
            result["portfolio_constraint"],
            "OVERWEIGHT",
        )
        self.assertEqual(result["portfolio_action"], "NO_ADD")

    def test_not_owned_is_not_artificially_blocked(self):
        api = FakeAPI(
            [],
            SimpleNamespace(
                available_cash=30000.0,
                portfolio_value=120000.0,
            ),
        )

        result = _rc181e_portfolio_context(
            api,
            SimpleNamespace(portfolio_health=None),
            "GPW",
            "DCR",
        )

        self.assertEqual(result["portfolio_constraint"], "OK")
        self.assertEqual(result["portfolio_action"], "ALLOW")
        self.assertFalse(result["has_position"])


if __name__ == "__main__":
    unittest.main()
