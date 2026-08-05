from types import SimpleNamespace
import unittest

from app.backend.ai_advisor import build_ai_advisor_response


class BackendAdvisorConfidenceFlowRegressionTests(unittest.TestCase):
    def test_confidence_survives_complete_response_build(self):
        factor = SimpleNamespace(
            code="PORTFOLIO_HEALTH",
            label="Portfolio Health",
            impact=14,
            direction="POSITIVE",
            detail="Kondycja 92/100.",
        )
        confidence = SimpleNamespace(
            score=74,
            level="HIGH",
            summary="Decyzja ma solidne podstawy.",
            positive_factors=(factor,),
            negative_factors=(),
            components=(factor,),
        )
        snapshot = SimpleNamespace(
            generated_at="2026-08-05T19:30:00+00:00",
            portfolio_health=None,
            market_context=None,
            ai_advisor=SimpleNamespace(
                headline="Test",
                summary="Test",
                primary=None,
                opportunity=None,
                risk=None,
                recommendations=(),
                transaction_sizing=None,
                action_plan_steps=None,
                advisor_confidence=confidence,
            ),
        )

        data = build_ai_advisor_response(snapshot)

        self.assertIn("advisor_confidence", data)
        self.assertIsNotNone(data["advisor_confidence"])
        self.assertEqual(data["advisor_confidence"]["score"], 74)
        self.assertEqual(data["advisor_confidence"]["level"], "HIGH")
        self.assertEqual(
            data["advisor_confidence"]["positive_factors"][0]["code"],
            "PORTFOLIO_HEALTH",
        )

    def test_missing_confidence_is_explicit_null(self):
        snapshot = SimpleNamespace(
            generated_at="2026-08-05T19:30:00+00:00",
            portfolio_health=None,
            market_context=None,
            ai_advisor=SimpleNamespace(
                headline="Test",
                summary="Test",
                primary=None,
                opportunity=None,
                risk=None,
                recommendations=(),
                transaction_sizing=None,
                action_plan_steps=None,
                advisor_confidence=None,
            ),
        )

        data = build_ai_advisor_response(snapshot)

        self.assertIn("advisor_confidence", data)
        self.assertIsNone(data["advisor_confidence"])


if __name__ == "__main__":
    unittest.main()
