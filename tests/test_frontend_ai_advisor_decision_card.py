from pathlib import Path
import unittest


class AIAdvisorDecisionCardContractTests(unittest.TestCase):
    def test_decision_card_is_present(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        for token in (
            "transactionDecisionModel",
            "renderTransactionDecision",
            "KUP TERAZ",
            "POCZEKAJ",
            "NIE KUPUJ",
            "Co zrobić teraz?",
            "Pokaż szczegóły",
        ):
            self.assertIn(token, source)

    def test_transaction_sizing_is_not_rendered_inside_health(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        health_start = source.index("  renderHealth(health) {")
        render_start = source.index("  render() {", health_start)
        health_source = source[health_start:render_start]

        self.assertNotIn("renderTransactionSizing", health_source)
        self.assertNotIn("transaction_sizing", health_source)

    def test_dedicated_stylesheet_is_loaded(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        self.assertIn("ensureDecisionCardStyles", source)
        self.assertIn("/static/ai_advisor_decision.css", source)


if __name__ == "__main__":
    unittest.main()
