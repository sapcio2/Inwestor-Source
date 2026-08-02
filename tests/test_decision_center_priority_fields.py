from types import SimpleNamespace
import unittest

from app.backend.decision_center import build_decision_center_response


class DecisionCenterPriorityFieldsTests(unittest.TestCase):
    def test_uses_current_daily_recommendation_focus_fields(self):
        snapshot = SimpleNamespace(
            recommendation=SimpleNamespace(
                level="HOLD",
                score=58,
                confidence=80,
                priority_type="BUY",
                focus_ticker="PZU",
                focus_reason="PZU ma najwyższą siłę zakupu: 85/100.",
                focus_action="Obserwuj PZU i przygotuj poziom wejścia.",
                reasons=[],
                warnings=[],
            ),
            ranking=SimpleNamespace(
                portfolio_score=58,
                priority=(
                    "Najlepszym kandydatem do obserwacji "
                    "pod zakup jest PZU."
                ),
                insights=[],
            ),
            decisions=[],
        )

        response = build_decision_center_response(snapshot)

        self.assertEqual(
            response["priority"],
            {
                "type": "BUY",
                "ticker": "PZU",
                "reason": "PZU ma najwyższą siłę zakupu: 85/100.",
                "warning": "",
                "action": "Obserwuj PZU i przygotuj poziom wejścia.",
                "confidence": 80,
            },
        )

    def test_keeps_text_ranking_priority_as_legacy_fallback(self):
        snapshot = SimpleNamespace(
            recommendation=SimpleNamespace(
                level="HOLD",
                score=50,
                confidence=0,
                reasons=[],
                warnings=[],
            ),
            ranking=SimpleNamespace(
                portfolio_score=50,
                priority="Obserwuj portfel.",
                insights=[],
            ),
            decisions=[],
        )

        response = build_decision_center_response(snapshot)

        self.assertEqual(response["priority"]["type"], "GENERAL")
        self.assertEqual(response["priority"]["ticker"], "")
        self.assertEqual(
            response["priority"]["reason"],
            "Obserwuj portfel.",
        )


if __name__ == "__main__":
    unittest.main()
