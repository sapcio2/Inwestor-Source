from pathlib import Path
import unittest


class FrontendAdvisorConfidenceVisibilityTests(unittest.TestCase):
    def setUp(self):
        self.source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

    def test_confidence_is_rendered_as_standalone_focus_card(self):
        focus_start = self.source.index("      focus.innerHTML = [")
        focus_end = self.source.index("      ].join", focus_start)
        focus_source = self.source[focus_start:focus_end]

        decision_index = focus_source.index("renderTransactionDecision")
        confidence_index = focus_source.index("renderAdvisorConfidence")
        strategy_index = focus_source.index("renderRecommendationCard")

        self.assertLess(decision_index, confidence_index)
        self.assertLess(confidence_index, strategy_index)

    def test_confidence_is_not_nested_in_transaction_card(self):
        transaction_start = self.source.index(
            "  renderTransactionDecision(sizing) {"
        )
        health_start = self.source.index(
            "  renderHealth(health) {",
            transaction_start,
        )
        transaction_source = self.source[
            transaction_start:health_start
        ]

        self.assertNotIn(
            "renderAdvisorConfidence",
            transaction_source,
        )

    def test_missing_confidence_has_visible_fallback(self):
        for token in (
            "BRAK DANYCH",
            "Raport nie zawiera jeszcze oceny pewności decyzji.",
            "ai-advisor-confidence-missing",
        ):
            self.assertIn(token, self.source)


if __name__ == "__main__":
    unittest.main()
