from types import SimpleNamespace
import unittest

from app.backend.ai_advisor import build_ai_advisor_response


class BackendAdvisorConfidenceTests(unittest.TestCase):
    def test_confidence_is_serialized(self):
        factor = SimpleNamespace(
            code="DECISION",
            label="Decision Engine",
            impact=30,
            direction="POSITIVE",
            detail="Test.",
        )
        snapshot = SimpleNamespace(
            generated_at="2026-08-05T18:00:00+00:00",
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
                advisor_confidence=SimpleNamespace(
                    score=82,
                    level="HIGH",
                    summary="Solidne podstawy.",
                    positive_factors=(factor,),
                    negative_factors=(),
                    components=(factor,),
                ),
            ),
        )

        data = build_ai_advisor_response(snapshot)

        self.assertEqual(data["advisor_confidence"]["score"], 82)
        self.assertEqual(
            data["advisor_confidence"]["positive_factors"][0]["code"],
            "DECISION",
        )


if __name__ == "__main__":
    unittest.main()
