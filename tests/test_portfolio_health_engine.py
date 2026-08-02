from types import SimpleNamespace
import unittest

from app.intelligence.portfolio_health_engine import (
    PortfolioHealthEngine,
)


def position(
    ticker,
    value,
    *,
    sector="",
    market="GPW",
    currency="PLN",
):
    return SimpleNamespace(
        ticker=ticker,
        value_pln=value,
        sector=sector,
        market=market,
        currency=currency,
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
        self.assertEqual(result.diversification_score, 0)
        self.assertEqual(result.sector_score, 0)
        self.assertEqual(result.market_score, 0)
        self.assertEqual(result.currency_score, 0)
        self.assertEqual(result.risk_score, 0)
        self.assertEqual(result.risk_level, "LOW")
        self.assertEqual(result.position_risk_score, 0)
        self.assertEqual(result.sector_risk_score, 0)
        self.assertEqual(result.market_risk_score, 0)
        self.assertEqual(result.currency_risk_score, 0)
        self.assertEqual(result.cash_risk_score, 0)
        self.assertEqual(result.sector_data_coverage_pct, 0.0)
        self.assertEqual(result.portfolio_value, 0.0)
        self.assertEqual(result.position_count, 0)
        self.assertEqual(result.alerts, ())
        self.assertEqual(result.recommendations, ())

    def test_balanced_portfolio_has_high_health_score(self):
        result = self.engine.evaluate(
            positions=[
                position(
                    "AAA",
                    15000,
                    sector="Finanse",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "BBB",
                    15000,
                    sector="Technologia",
                    market="USA",
                    currency="USD",
                ),
                position(
                    "CCC",
                    15000,
                    sector="Przemysł",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "DDD",
                    15000,
                    sector="Zdrowie",
                    market="USA",
                    currency="USD",
                ),
                position(
                    "EEE",
                    15000,
                    sector="Energetyka",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "FFF",
                    10000,
                    sector="Konsumpcja",
                    market="XETRA",
                    currency="EUR",
                ),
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
        self.assertGreaterEqual(
            result.diversification_score,
            85,
        )
        self.assertEqual(result.sector_count, 6)
        self.assertEqual(
            result.sector_data_coverage_pct,
            85.0,
        )
        self.assertEqual(result.market_count, 3)
        self.assertEqual(result.currency_count, 3)
        self.assertGreaterEqual(result.overall_score, 85)
        self.assertEqual(result.risk_level, "LOW")
        self.assertLess(result.risk_score, 35)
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
        self.assertGreaterEqual(
            result.position_risk_score,
            80,
        )
        self.assertIn(
            result.risk_level,
            {"MEDIUM", "HIGH"},
        )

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


    def test_sector_concentration_creates_alert(self):
        result = self.engine.evaluate(
            positions=[
                position(
                    "PKO",
                    35000,
                    sector="Finanse",
                ),
                position(
                    "PZU",
                    25000,
                    sector="Finanse",
                ),
                position(
                    "KGH",
                    15000,
                    sector="Surowce",
                ),
                position(
                    "DNP",
                    15000,
                    sector="Handel",
                ),
            ],
            cash=10000,
        )

        codes = {alert.code for alert in result.alerts}
        recommendations = {
            item.code
            for item in result.recommendations
        }

        self.assertIn("SECTOR_CONCENTRATION", codes)
        self.assertIn("DIVERSIFY_SECTORS", recommendations)
        self.assertEqual(result.largest_sector, "FINANSE")
        self.assertEqual(result.largest_sector_pct, 60.0)
        self.assertLess(result.sector_score, 70)

    def test_market_and_currency_concentration_are_detected(self):
        result = self.engine.evaluate(
            positions=[
                position(
                    "AAA",
                    45000,
                    sector="Finanse",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "BBB",
                    45000,
                    sector="Technologia",
                    market="GPW",
                    currency="PLN",
                ),
            ],
            cash=10000,
        )

        codes = {alert.code for alert in result.alerts}

        self.assertIn("MARKET_CONCENTRATION", codes)
        self.assertIn("CURRENCY_CONCENTRATION", codes)
        self.assertEqual(result.largest_market, "GPW")
        self.assertEqual(result.largest_currency, "PLN")
        self.assertEqual(result.market_count, 1)
        self.assertEqual(result.currency_count, 1)

    def test_missing_sector_data_creates_quality_alert(self):
        result = self.engine.evaluate(
            positions=[
                position(
                    "AAA",
                    9000,
                    sector="",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "BBB",
                    1000,
                    sector="Technologia",
                    market="USA",
                    currency="USD",
                ),
            ],
            cash=2000,
        )

        alert_codes = {
            alert.code
            for alert in result.alerts
        }
        recommendation_codes = {
            item.code
            for item in result.recommendations
        }

        self.assertEqual(
            result.sector_data_coverage_pct,
            8.33,
        )
        self.assertIn(
            "SECTOR_DATA_MISSING",
            alert_codes,
        )
        self.assertNotIn(
            "SECTOR_CONCENTRATION",
            alert_codes,
        )
        self.assertIn(
            "COMPLETE_SECTOR_DATA",
            recommendation_codes,
        )
        self.assertEqual(result.sector_score, 50)
        self.assertEqual(result.sector_risk_score, 0)


    def test_high_portfolio_risk_creates_alert_and_recommendation(self):
        result = self.engine.evaluate(
            positions=[
                position(
                    "PKO",
                    80000,
                    sector="Finanse",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "PZU",
                    15000,
                    sector="Finanse",
                    market="GPW",
                    currency="PLN",
                ),
            ],
            cash=5000,
        )

        alert_codes = {
            alert.code
            for alert in result.alerts
        }
        recommendation_codes = {
            item.code
            for item in result.recommendations
        }

        self.assertEqual(result.risk_level, "HIGH")
        self.assertGreaterEqual(result.risk_score, 65)
        self.assertIn(
            "HIGH_PORTFOLIO_RISK",
            alert_codes,
        )
        self.assertIn(
            "REDUCE_PORTFOLIO_RISK",
            recommendation_codes,
        )

    def test_cash_risk_is_low_in_target_range(self):
        result = self.engine.evaluate(
            positions=[
                position(
                    "AAA",
                    45000,
                    sector="Finanse",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "BBB",
                    40000,
                    sector="Technologia",
                    market="USA",
                    currency="USD",
                ),
            ],
            cash=15000,
        )

        self.assertEqual(result.cash_pct, 15.0)
        self.assertEqual(result.cash_risk_score, 0)

    def test_cash_risk_rises_when_cash_is_too_low(self):
        result = self.engine.evaluate(
            positions=[
                position(
                    "AAA",
                    98000,
                    sector="Finanse",
                ),
            ],
            cash=2000,
        )

        self.assertGreater(
            result.cash_risk_score,
            70,
        )

    def test_risk_components_stay_in_range(self):
        result = self.engine.evaluate(
            positions=[
                position(
                    "AAA",
                    50000,
                    sector="Finanse",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "BBB",
                    30000,
                    sector="Technologia",
                    market="USA",
                    currency="USD",
                ),
            ],
            cash=20000,
        )

        for value in (
            result.risk_score,
            result.position_risk_score,
            result.sector_risk_score,
            result.market_risk_score,
            result.currency_risk_score,
            result.cash_risk_score,
        ):
            self.assertGreaterEqual(value, 0)
            self.assertLessEqual(value, 100)


    def test_medium_risk_does_not_create_high_risk_alert(self):
        result = self.engine.evaluate(
            positions=[
                position(
                    "PKO",
                    22380.0,
                    sector="Finanse",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "PZU",
                    18000.0,
                    sector="Ubezpieczenia",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "1AT",
                    16000.0,
                    sector="Nieruchomości",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "GPP",
                    15000.0,
                    sector="Usługi",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "OPM",
                    12000.0,
                    sector="Technologia",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "MSFT",
                    14000.0,
                    sector="Technologia",
                    market="USA",
                    currency="USD",
                ),
                position(
                    "NVDA",
                    13000.0,
                    sector="Technologia",
                    market="USA",
                    currency="USD",
                ),
                position(
                    "AAA",
                    7000.0,
                    sector="Przemysł",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "BBB",
                    6000.0,
                    sector="Konsumpcja",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "CCC",
                    5000.0,
                    sector="Energetyka",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "DDD",
                    4500.0,
                    sector="Zdrowie",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "EEE",
                    3500.0,
                    sector="Surowce",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "FFF",
                    3000.0,
                    sector="Media",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "GGG",
                    2500.0,
                    sector="Handel",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "HHH",
                    2019.38,
                    sector="Transport",
                    market="GPW",
                    currency="PLN",
                ),
            ],
            cash=961.87,
        )

        alert_codes = {
            alert.code
            for alert in result.alerts
        }

        self.assertIn(
            result.risk_level,
            {"LOW", "MEDIUM"},
        )
        self.assertLess(result.risk_score, 65)
        self.assertNotIn(
            "HIGH_PORTFOLIO_RISK",
            alert_codes,
        )


    def test_unassigned_sector_is_treated_as_missing_data(self):
        result = self.engine.evaluate(
            positions=[
                position(
                    "PKO",
                    60000,
                    sector="NIEPRZYPISANY",
                    market="GPW",
                    currency="PLN",
                ),
                position(
                    "PZU",
                    40000,
                    sector="nieprzypisany",
                    market="GPW",
                    currency="PLN",
                ),
            ],
            cash=1000,
        )

        alert_codes = {
            alert.code
            for alert in result.alerts
        }
        recommendation_codes = {
            item.code
            for item in result.recommendations
        }

        self.assertEqual(
            result.sector_data_coverage_pct,
            0.0,
        )
        self.assertEqual(result.sector_score, 50)
        self.assertEqual(result.sector_risk_score, 0)
        self.assertIn(
            "SECTOR_DATA_MISSING",
            alert_codes,
        )
        self.assertNotIn(
            "SECTOR_CONCENTRATION",
            alert_codes,
        )
        self.assertIn(
            "COMPLETE_SECTOR_DATA",
            recommendation_codes,
        )

    def test_placeholder_sector_labels_are_missing(self):
        for label in (
            "",
            "NIEZNANY",
            "NIEPRZYPISANY",
            "UNKNOWN",
            "UNASSIGNED",
            "N/A",
            "ND",
            "BRAK",
        ):
            with self.subTest(label=label):
                self.assertTrue(
                    self.engine._is_missing_group_label(label)
                )

        self.assertFalse(
            self.engine._is_missing_group_label("FINANSE")
        )


if __name__ == "__main__":
    unittest.main()
