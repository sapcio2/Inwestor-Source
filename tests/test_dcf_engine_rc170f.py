import unittest

from app.backend.dcf_valuation import DCFAssumptions, calculate_dcf


class DCFEngineRC170fTests(unittest.TestCase):
    def test_dcf_calculates_enterprise_equity_and_per_share_value(self):
        result = calculate_dcf(
            free_cash_flow=100.0,
            total_debt=200.0,
            cash=50.0,
            shares_outstanding=100.0,
            assumptions=DCFAssumptions(
                forecast_years=10,
                forecast_growth_pct=5.0,
                wacc_pct=10.0,
                terminal_growth_pct=2.5,
                margin_of_safety_pct=20.0,
            ),
        )
        self.assertEqual(len(result["forecast"]), 10)
        self.assertGreater(result["enterprise_value"], 0)
        self.assertAlmostEqual(result["net_debt"], 150.0)
        self.assertAlmostEqual(
            result["equity_value"],
            result["enterprise_value"] - 150.0,
        )
        self.assertIsNotNone(result["intrinsic_value_per_share"])
        self.assertAlmostEqual(
            result["margin_of_safety_value_per_share"],
            result["intrinsic_value_per_share"] * 0.8,
        )

    def test_invalid_wacc_terminal_relationship_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate_dcf(
                free_cash_flow=100,
                shares_outstanding=100,
                assumptions=DCFAssumptions(
                    forecast_growth_pct=5,
                    wacc_pct=2,
                    terminal_growth_pct=2.5,
                ),
            )

    def test_missing_shares_keeps_per_share_value_empty(self):
        result = calculate_dcf(
            free_cash_flow=100,
            shares_outstanding=None,
            assumptions=DCFAssumptions(forecast_growth_pct=5),
        )
        self.assertIsNone(result["intrinsic_value_per_share"])


if __name__ == "__main__":
    unittest.main()
