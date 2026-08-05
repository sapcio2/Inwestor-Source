from types import SimpleNamespace
import unittest

from app.backend.ai_advisor import build_ai_advisor_response


class BackendAdvisorExplainabilityTests(unittest.TestCase):
    def test_explainability_is_serialized(self):
        reason = SimpleNamespace(
            order=1,
            code="PORTFOLIO_HEALTH",
            title="Portfel ma bardzo dobrą kondycję (92/100)",
            detail="Ryzyko LOW.",
            impact=92,
            tone="POSITIVE",
        )
        snapshot = SimpleNamespace(
            generated_at="2026-08-05T20:00:00+00:00",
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
                advisor_explainability=SimpleNamespace(
                    headline="Dlaczego warto poczekać?",
                    primary_reason=reason.title,
                    positive_reasons=(reason,),
                    caution_reasons=(),
                ),
            ),
        )

        data = build_ai_advisor_response(snapshot)

        explanation = data["advisor_explainability"]
        self.assertEqual(
            explanation["positive_reasons"][0]["code"],
            "PORTFOLIO_HEALTH",
        )
        self.assertIn(
            "Portfel ma bardzo dobrą kondycję",
            explanation["primary_reason"],
        )


if __name__ == "__main__":
    unittest.main()
