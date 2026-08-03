from types import SimpleNamespace
import unittest

from app.intelligence.portfolio_ai_advisor import (
    PortfolioAIAdvisor,
)


def health(
    *,
    cash_pct=15.0,
    alerts=(),
    recommendations=(),
    risk_score=20,
    risk_level="LOW",
):
    return SimpleNamespace(
        cash_pct=cash_pct,
        alerts=alerts,
        recommendations=recommendations,
        risk_score=risk_score,
        risk_level=risk_level,
    )


def alert(code, severity, title, message, **kwargs):
    return SimpleNamespace(
        code=code,
        severity=severity,
        title=title,
        message=message,
        ticker=kwargs.get("ticker", ""),
        value=kwargs.get("value"),
        threshold=kwargs.get("threshold"),
    )


def health_recommendation(
    code,
    priority,
    title,
    action,
    reason,
    ticker="",
):
    return SimpleNamespace(
        code=code,
        priority=priority,
        title=title,
        action=action,
        reason=reason,
        ticker=ticker,
    )


def decision(
    ticker,
    *,
    recommendation="BUY",
    score=80,
    confidence=75,
    risk="LOW",
    buy_strength=82,
    margin=12.0,
    priority=1,
):
    return SimpleNamespace(
        ticker=ticker,
        recommendation=recommendation,
        score=score,
        confidence=confidence,
        risk=risk,
        buy_strength=buy_strength,
        margin_of_safety_pct=margin,
        priority=priority,
        explanation=f"Analiza {ticker}",
    )



def market(
    *,
    environment="SELECTIVE",
    phase="NEUTRAL",
    confidence=80,
    summary="Rynek wymaga selektywnego podejścia.",
    benchmark="WIG20_PROXY",
):
    return SimpleNamespace(
        buying_environment=environment,
        market_phase=phase,
        confidence=confidence,
        summary=summary,
        benchmark=benchmark,
    )

def plan(ticker, status="READY"):
    return SimpleNamespace(
        ticker=ticker,
        status=status,
    )


class PortfolioAIAdvisorTests(unittest.TestCase):
    def setUp(self):
        self.advisor = PortfolioAIAdvisor()

    def test_empty_input_returns_no_urgent_actions(self):
        result = self.advisor.build()

        self.assertIsNone(result.primary)
        self.assertIsNone(result.opportunity)
        self.assertIsNone(result.risk)
        self.assertEqual(result.recommendations, ())
        self.assertEqual(result.headline, "Brak pilnych działań")

    def test_critical_cash_blocks_best_buy_opportunity(self):
        result = self.advisor.build(
            portfolio_health=health(
                cash_pct=0.67,
                alerts=(
                    alert(
                        "LOW_CASH",
                        "HIGH",
                        "Niski poziom gotówki",
                        "Gotówka poniżej 5%.",
                    ),
                ),
            ),
            decision_items=(
                decision("PZU", score=88, confidence=90, margin=20),
            ),
            action_plan=plan("PZU", "READY"),
        )

        self.assertIsNotNone(result.opportunity)
        self.assertEqual(
            result.opportunity.source_code,
            "BLOCKED_OPPORTUNITY",
        )
        self.assertIn(
            "Krytycznie niski poziom",
            result.opportunity.blocking_issue,
        )
        self.assertEqual(result.opportunity.expected_impact, 0)

    def test_ready_high_quality_buy_becomes_opportunity(self):
        result = self.advisor.build(
            portfolio_health=health(cash_pct=15),
            decision_items=(
                decision(
                    "KGH",
                    score=92,
                    confidence=88,
                    margin=24,
                ),
            ),
            action_plan=plan("KGH", "READY"),
        )

        self.assertEqual(
            result.opportunity.affected_ticker,
            "KGH",
        )
        self.assertEqual(
            result.opportunity.source_code,
            "BEST_OPPORTUNITY",
        )
        self.assertGreaterEqual(result.opportunity.priority, 85)
        self.assertGreater(result.opportunity.expected_impact, 0)

    def test_blocked_action_plan_blocks_purchase(self):
        result = self.advisor.build(
            portfolio_health=health(cash_pct=12),
            decision_items=(decision("PZU", score=90),),
            action_plan=plan("PZU", "BLOCKED"),
        )

        self.assertEqual(
            result.opportunity.source_code,
            "BLOCKED_OPPORTUNITY",
        )
        self.assertIn(
            "zablokowany",
            result.opportunity.blocking_issue,
        )

    def test_selects_best_of_multiple_opportunities(self):
        result = self.advisor.build(
            portfolio_health=health(cash_pct=12),
            decision_items=(
                decision("AAA", score=78, confidence=70, margin=8),
                decision("BBB", score=91, confidence=85, margin=20),
                decision("CCC", score=84, confidence=90, margin=12),
            ),
        )

        self.assertEqual(
            result.opportunity.affected_ticker,
            "BBB",
        )

    def test_hold_and_sell_items_are_not_buy_opportunities(self):
        result = self.advisor.build(
            portfolio_health=health(cash_pct=15),
            decision_items=(
                decision("AAA", recommendation="HOLD"),
                decision("BBB", recommendation="SELL"),
            ),
        )

        self.assertIsNone(result.opportunity)

    def test_highest_severity_alert_becomes_largest_risk(self):
        result = self.advisor.build(
            portfolio_health=health(
                alerts=(
                    alert(
                        "MARKET_CONCENTRATION",
                        "MEDIUM",
                        "Koncentracja rynkowa",
                        "GPW stanowi 85%.",
                    ),
                    alert(
                        "LOW_CASH",
                        "HIGH",
                        "Niski poziom gotówki",
                        "Gotówka poniżej 5%.",
                    ),
                ),
            ),
        )

        self.assertEqual(result.risk.source_code, "LOW_CASH")
        self.assertEqual(result.risk.priority, 98)

    def test_health_recommendations_are_preserved(self):
        result = self.advisor.build(
            portfolio_health=health(
                recommendations=(
                    health_recommendation(
                        "BUILD_CASH_BUFFER",
                        90,
                        "Odbuduj bufor gotówkowy",
                        "Wstrzymaj nowe zakupy.",
                        "Gotówka jest zbyt niska.",
                    ),
                ),
            ),
        )

        item = next(
            recommendation
            for recommendation in result.recommendations
            if recommendation.source_code == "BUILD_CASH_BUFFER"
        )
        self.assertEqual(item.expected_impact, 8)
        self.assertEqual(item.priority, 90)

    def test_strategy_is_independent_from_largest_risk(self):
        result = self.advisor.build(
            portfolio_health=health(
                alerts=(
                    alert(
                        "LOW_CASH",
                        "HIGH",
                        "Niski poziom gotówki",
                        "Gotówka poniżej 5%.",
                    ),
                ),
                recommendations=(
                    health_recommendation(
                        "BUILD_CASH_BUFFER",
                        90,
                        "Odbuduj bufor gotówkowy",
                        "Wstrzymaj zakupy.",
                        "Gotówka jest zbyt niska.",
                    ),
                ),
            ),
            decision_items=(decision("PZU", score=90),),
        )

        self.assertEqual(result.primary.category, "STRATEGY")
        self.assertEqual(
            result.primary.source_code,
            "STRATEGY_BUILD_CASH_BUFFER",
        )
        self.assertIn(
            "Odbuduj bufor gotówkowy",
            result.primary.title,
        )
        self.assertEqual(result.risk.source_code, "LOW_CASH")
        self.assertNotEqual(result.primary.title, result.risk.title)

    def test_recommendations_are_sorted_by_priority(self):
        result = self.advisor.build(
            portfolio_health=health(
                recommendations=(
                    health_recommendation(
                        "DIVERSIFY_MARKETS",
                        65,
                        "Dywersyfikuj rynki",
                        "Dodaj drugi rynek.",
                        "Koncentracja na GPW.",
                    ),
                    health_recommendation(
                        "BUILD_CASH_BUFFER",
                        90,
                        "Odbuduj gotówkę",
                        "Wstrzymaj zakupy.",
                        "Niska gotówka.",
                    ),
                ),
            ),
        )

        priorities = [
            item.priority
            for item in result.recommendations
        ]
        self.assertEqual(
            priorities,
            sorted(priorities, reverse=True),
        )

    def test_missing_fair_value_does_not_remove_good_candidate(self):
        result = self.advisor.build(
            portfolio_health=health(cash_pct=15),
            decision_items=(
                decision(
                    "PZU",
                    score=88,
                    confidence=85,
                    margin=None,
                ),
            ),
        )

        self.assertEqual(
            result.opportunity.affected_ticker,
            "PZU",
        )

    def test_high_portfolio_risk_blocks_buy(self):
        result = self.advisor.build(
            portfolio_health=health(
                cash_pct=12,
                alerts=(
                    alert(
                        "HIGH_PORTFOLIO_RISK",
                        "HIGH",
                        "Wysokie ryzyko portfela",
                        "Ryzyko przekracza limit.",
                    ),
                ),
            ),
            decision_items=(decision("KGH", score=95),),
        )

        self.assertEqual(
            result.opportunity.source_code,
            "BLOCKED_OPPORTUNITY",
        )
        self.assertIn(
            "ryzyko portfela",
            result.opportunity.blocking_issue,
        )

    def test_dictionary_inputs_are_supported(self):
        result = self.advisor.build(
            portfolio_health={
                "cash_pct": 15,
                "alerts": [],
                "recommendations": [],
            },
            decision_items=[
                {
                    "ticker": "MSFT",
                    "recommendation": "BUY",
                    "score": 90,
                    "confidence": 85,
                    "risk": "LOW",
                    "buy_strength": 91,
                    "margin_of_safety_pct": 11,
                }
            ],
            action_plan={
                "ticker": "MSFT",
                "status": "READY",
            },
        )

        self.assertEqual(
            result.opportunity.affected_ticker,
            "MSFT",
        )


    def test_ready_opportunity_can_become_strategy_without_portfolio_actions(self):
        result = self.advisor.build(
            portfolio_health=health(cash_pct=15),
            decision_items=(
                decision(
                    "KGH",
                    score=92,
                    confidence=88,
                    margin=24,
                ),
            ),
            action_plan=plan("KGH", "READY"),
        )

        self.assertEqual(
            result.primary.source_code,
            "STRATEGY_FROM_OPPORTUNITY",
        )
        self.assertEqual(result.primary.category, "STRATEGY")
        self.assertEqual(result.primary.affected_ticker, "KGH")
        self.assertIsNot(result.primary, result.opportunity)

    def test_blocked_opportunity_does_not_replace_portfolio_strategy(self):
        result = self.advisor.build(
            portfolio_health=health(
                cash_pct=0.67,
                alerts=(
                    alert(
                        "LOW_CASH",
                        "HIGH",
                        "Niski poziom gotówki",
                        "Gotówka poniżej 5%.",
                    ),
                ),
                recommendations=(
                    health_recommendation(
                        "BUILD_CASH_BUFFER",
                        90,
                        "Odbuduj bufor gotówkowy",
                        "Wstrzymaj zakupy.",
                        "Gotówka jest zbyt niska.",
                    ),
                ),
            ),
            decision_items=(decision("OPM", score=84, confidence=100),),
            action_plan=plan("OPM", "READY"),
        )

        self.assertEqual(
            result.primary.source_code,
            "STRATEGY_BUILD_CASH_BUFFER",
        )
        self.assertEqual(
            result.opportunity.source_code,
            "BLOCKED_OPPORTUNITY",
        )
        self.assertEqual(result.risk.source_code, "LOW_CASH")
        self.assertNotEqual(result.primary.title, result.risk.title)
        self.assertIn("0.67%", result.summary)
        self.assertIn("OPM", result.summary)
        self.assertIn("odłożyć", result.summary)


    def test_stressed_market_blocks_ready_opportunity(self):
        result = self.advisor.build(
            portfolio_health=health(cash_pct=15),
            decision_items=(
                decision("KGH", score=92, confidence=88, margin=24),
            ),
            action_plan=plan("KGH", "READY"),
            market_context=market(
                environment="AVOID",
                phase="STRESSED",
                summary="Rynek jest napięty.",
            ),
        )

        self.assertEqual(
            result.opportunity.source_code,
            "BLOCKED_OPPORTUNITY",
        )
        self.assertIn(
            "Otoczenie rynkowe",
            result.opportunity.blocking_issue,
        )
        self.assertEqual(
            result.primary.source_code,
            "STRATEGY_MARKET_AVOID",
        )

    def test_defensive_market_reduces_opportunity_priority_and_impact(self):
        baseline = self.advisor.build(
            portfolio_health=health(cash_pct=15),
            decision_items=(
                decision("KGH", score=92, confidence=88, margin=24),
            ),
            action_plan=plan("KGH", "READY"),
        )
        defensive = self.advisor.build(
            portfolio_health=health(cash_pct=15),
            decision_items=(
                decision("KGH", score=92, confidence=88, margin=24),
            ),
            action_plan=plan("KGH", "READY"),
            market_context=market(
                environment="DEFENSIVE",
                phase="BEARISH",
            ),
        )

        self.assertLess(
            defensive.opportunity.priority,
            baseline.opportunity.priority,
        )
        self.assertLess(
            defensive.opportunity.expected_impact,
            baseline.opportunity.expected_impact,
        )
        self.assertIn(
            "mniejszą transzę",
            defensive.opportunity.action,
        )

    def test_favorable_market_strengthens_ready_opportunity(self):
        baseline = self.advisor.build(
            portfolio_health=health(cash_pct=15),
            decision_items=(
                decision("KGH", score=92, confidence=88, margin=24),
            ),
            action_plan=plan("KGH", "READY"),
        )
        favorable = self.advisor.build(
            portfolio_health=health(cash_pct=15),
            decision_items=(
                decision("KGH", score=92, confidence=88, margin=24),
            ),
            action_plan=plan("KGH", "READY"),
            market_context=market(
                environment="FAVORABLE",
                phase="BULLISH",
            ),
        )

        self.assertGreater(
            favorable.opportunity.priority,
            baseline.opportunity.priority,
        )
        self.assertGreater(
            favorable.opportunity.expected_impact,
            baseline.opportunity.expected_impact,
        )
        self.assertTrue(
            any(
                item.source_code == "MARKET_FAVORABLE"
                for item in favorable.recommendations
            )
        )

    def test_selective_market_adds_market_guidance(self):
        result = self.advisor.build(
            portfolio_health=health(cash_pct=15),
            decision_items=(decision("PZU", score=88),),
            market_context=market(),
        )

        market_item = next(
            item
            for item in result.recommendations
            if item.category == "MARKET"
        )
        self.assertEqual(
            market_item.source_code,
            "MARKET_SELECTIVE",
        )
        self.assertIn("Kupuj selektywnie", market_item.action)
        self.assertEqual(
            market_item.source_code,
            "MARKET_SELECTIVE",
        )


if __name__ == "__main__":
    unittest.main()
