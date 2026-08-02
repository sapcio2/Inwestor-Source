from types import SimpleNamespace
import unittest

from app.intelligence.central_decision_engine import CentralDecisionEngine
from app.intelligence.rule_weight_engine import RuleWeightEngine


class FakeRule:
    def __init__(self, name, score):
        self.name = name
        self.score = score

    def evaluate(self):
        return SimpleNamespace(score=self.score, reasons=[], warnings=[])


class EmptyPortfolioService:
    def get_positions(self):
        return []


class CentralDecisionRuleWeightsTests(unittest.TestCase):
    def test_build_uses_weighted_rule_scores(self):
        engine = CentralDecisionEngine(
            portfolio_service_instance=EmptyPortfolioService(),
            rules=[
                FakeRule("Cash", -10),
                FakeRule("Risk", 5),
                FakeRule("Events", -20),
                FakeRule("Orders", -3),
                FakeRule("Decisions", -30),
            ],
            rule_weight_engine_instance=RuleWeightEngine(),
        )
        recommendation = engine.build(positions=[])
        self.assertEqual(recommendation.score, 24)
        self.assertEqual(
            [impact.weighted_score for impact in recommendation.rule_impacts],
            [-5, 4, -8, -2, -15],
        )

    def test_custom_weight_can_disable_rule(self):
        engine = CentralDecisionEngine(
            portfolio_service_instance=EmptyPortfolioService(),
            rules=[FakeRule("Events", -20)],
            rule_weight_engine_instance=RuleWeightEngine({"Events": 0.0}),
        )
        recommendation = engine.build(positions=[])
        self.assertEqual(recommendation.score, 50)
        self.assertEqual(recommendation.rule_impacts[0].weighted_score, 0)


if __name__ == "__main__":
    unittest.main()
