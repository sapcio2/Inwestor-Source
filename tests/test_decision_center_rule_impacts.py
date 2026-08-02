from types import SimpleNamespace
import unittest

from app.backend.decision_center import (
    build_decision_center_response,
)


class DecisionCenterRuleImpactsTests(unittest.TestCase):
    def test_normalizes_object_rule_impacts(self):
        snapshot = SimpleNamespace(
            recommendation=SimpleNamespace(
                level="HOLD",
                score=24,
                confidence=80,
                reasons=[],
                warnings=[],
                rule_impacts=(
                    SimpleNamespace(
                        rule_name="Events",
                        raw_score=-20,
                        weight=0.4,
                        weighted_score=-8,
                    ),
                ),
            ),
            ranking=SimpleNamespace(
                portfolio_score=58,
                priority="Obserwuj portfel.",
                insights=[],
            ),
            decisions=[],
        )

        response = build_decision_center_response(snapshot)

        self.assertEqual(
            response["recommendation"]["rule_impacts"],
            [
                {
                    "rule_name": "Events",
                    "raw_score": -20,
                    "weight": 0.4,
                    "weighted_score": -8,
                }
            ],
        )

    def test_missing_rule_impacts_returns_empty_list(self):
        snapshot = {
            "recommendation": {
                "level": "HOLD",
                "score": 50,
                "confidence": 50,
            },
            "ranking": {
                "portfolio_score": 50,
                "priority": "Obserwuj portfel.",
                "insights": [],
            },
        }

        response = build_decision_center_response(snapshot)

        self.assertEqual(
            response["recommendation"]["rule_impacts"],
            [],
        )


if __name__ == "__main__":
    unittest.main()
