from types import SimpleNamespace
import unittest

from app.intelligence.portfolio_health_engine import (
    PortfolioHealthEngine,
)


def position(ticker, value):
    return SimpleNamespace(
        ticker=ticker,
        value_pln=value,
    )


class PortfolioHealthEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = PortfolioHealthEngine()

    def test_empty_portfolio_returns_zero_scores(self):
        result = self.engine.evaluate(
            positions=[],
            cash=0,
        )

        self.assertEqual(result.overall_score, 0)
        self.assertEqual(result.cash_score, 0)
        self.assertEqual(result.concentration_score, 0)
        self.assertEqual(result.portfolio_value, 0.0)
        self.assertEqual(result.position_count, 0)
        self.assertEqual(result.alerts, ())
        self.assertEqual(result.recommendations, ())

    def test_balanced_portfolio_has_high_health_score(self):
        result = self.engine.evaluate(
            positions=[
                position("AAA", 15000),
                position("BBB", 15000),
                position("CCC", 15000),
                position("DDD", 15000),
                position("EEE", 15000),
                position("FFF", 10000),
            ],
            cash=15000,
        )

        self.assertEqual(result.portfolio_value, 100000.0)
        self.assertEqual(result.positions_value, 85000.0)
        self.assertEqual(result.cash_pct, 15.0)
        self.assertEqual(result.cash_score, 100)
        self.assertGreaterEqual(
            result.concentration_score,
            80,
        )
        self.assertGreaterEqual(result.overall_score, 85)
        self.assertEqual(result.alerts, ())

    def test_low_cash_creates_alert_and_recommendation(self):
        result = self.engine.evaluate(
            positions=[
                position("AAA", 50000),
                position("BBB", 48000),
            ],
            cash=2000,
        )

        codes = {alert.code for alert in result.alerts}
        recommendations = {
            item.code
            for item in result.recommendations
        }

        self.assertIn("LOW_CASH", codes)
        self.assertIn(
            "BUILD_CASH_BUFFER",
            recommendations,
        )
        self.assertLess(result.cash_score, 70)

    def test_high_cash_creates_alert_and_recommendation(self):
        result = self.engine.evaluate(
            positions=[
                position("AAA", 20000),
                position("BBB", 20000),
            ],
            cash=60000,
        )

        codes = {alert.code for alert in result.alerts}
        recommendations = {
            item.code
            for item in result.recommendations
        }

        self.assertIn("HIGH_CASH", codes)
        self.assertIn(
            "DEPLOY_EXCESS_CASH",
            recommendations,
        )
        self.assertEqual(result.cash_pct, 60.0)

    def test_concentrated_position_is_detected(self):
        result = self.engine.evaluate(
            positions=[
                position("PKO", 60000),
                position("PZU", 15000),
                position("1AT", 10000),
                position("OPM", 5000),
            ],
            cash=10000,
        )

        alert = next(
            item
            for item in result.alerts
            if item.code == "CONCENTRATED_POSITION"
        )

        self.assertEqual(alert.ticker, "PKO")
        self.assertEqual(alert.severity, "HIGH")
        self.assertEqual(result.largest_position_ticker, "PKO")
        self.assertEqual(result.largest_position_pct, 60.0)
        self.assertLess(result.concentration_score, 30)

    def test_ignores_non_positive_positions_and_negative_cash(self):
        result = self.engine.evaluate(
            positions=[
                position("AAA", 10000),
                position("ZERO", 0),
                position("NEG", -500),
            ],
            cash=-1000,
        )

        self.assertEqual(result.position_count, 1)
        self.assertEqual(result.positions_value, 10000.0)
        self.assertEqual(result.cash, 0.0)
        self.assertEqual(result.portfolio_value, 10000.0)

    def test_accepts_dictionary_positions(self):
        result = self.engine.evaluate(
            positions=[
                {
                    "ticker": "AAA",
                    "value_pln": 8000,
                },
                {
                    "ticker": "BBB",
                    "market_value": 2000,
                },
            ],
            cash=2000,
        )

        self.assertEqual(result.position_count, 2)
        self.assertEqual(result.positions_value, 10000.0)
        self.assertEqual(result.portfolio_value, 12000.0)

    def test_recommendations_are_sorted_by_priority(self):
        result = self.engine.evaluate(
            positions=[
                position("AAA", 95000),
            ],
            cash=1000,
        )

        priorities = [
            item.priority
            for item in result.recommendations
        ]

        self.assertEqual(
            priorities,
            sorted(priorities, reverse=True),
        )


if __name__ == "__main__":
    unittest.main()
