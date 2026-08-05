from types import SimpleNamespace
import unittest

from app.backend.ai_advisor import build_ai_advisor_response


class BackendAdvisorActionPlanTests(unittest.TestCase):
    def test_action_plan_is_serialized(self):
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
                action_plan_steps=SimpleNamespace(
                    status="WATCH",
                    headline="Plan oczekiwania",
                    steps=(
                        SimpleNamespace(
                            order=1,
                            title="Wstrzymaj zakup",
                            detail="Poczekaj.",
                            status="PENDING",
                        ),
                    ),
                ),
            ),
        )

        data = build_ai_advisor_response(snapshot)

        self.assertEqual(
            data["action_plan_steps"]["headline"],
            "Plan oczekiwania",
        )
        self.assertEqual(
            data["action_plan_steps"]["steps"][0]["order"],
            1,
        )


if __name__ == "__main__":
    unittest.main()
