import unittest

from app.core.services.portfolio_thresholds import (
    PortfolioThresholds,
)


class PortfolioThresholdsTests(unittest.TestCase):
    def test_risk_weight_thresholds(self):
        self.assertEqual(
            PortfolioThresholds.HIGH_RISK_WEIGHT,
            20.0,
        )
        self.assertEqual(
            PortfolioThresholds.MEDIUM_RISK_WEIGHT,
            12.0,
        )

    def test_portfolio_action_thresholds(self):
        self.assertEqual(
            PortfolioThresholds.WEAK_POSITION_SCORE,
            40,
        )
        self.assertEqual(
            PortfolioThresholds.STRONG_BUY_STRENGTH,
            70,
        )

    def test_recommendation_thresholds(self):
        self.assertEqual(
            PortfolioThresholds.BUY_RECOMMENDATION_SCORE,
            75,
        )
        self.assertEqual(
            PortfolioThresholds.WATCH_RECOMMENDATION_SCORE,
            55,
        )
        self.assertEqual(
            PortfolioThresholds.HOLD_RECOMMENDATION_SCORE,
            40,
        )

    def test_risk_adjustments(self):
        self.assertEqual(
            PortfolioThresholds.MEDIUM_RISK_ADJUSTMENT,
            10,
        )
        self.assertEqual(
            PortfolioThresholds.HIGH_RISK_ADJUSTMENT,
            25,
        )


if __name__ == "__main__":
    unittest.main()
