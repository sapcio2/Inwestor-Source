from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DecisionRecheckOutcomeRC190GTests(unittest.TestCase):
    def test_recheck_outcome_compares_decision_score_confidence_and_fair_value(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn("function decisionRecheckOutcome(before, after)", text)
        self.assertIn("Decyzja: ${beforeAction} → ${afterAction}", text)
        self.assertIn("Score: ${beforeScore.toFixed(1)} → ${afterScore.toFixed(1)}", text)
        self.assertIn("Confidence: ${beforeConfidence.toFixed(1)} → ${afterConfidence.toFixed(1)}", text)
        self.assertIn("Fair Value Alignment: ${beforeAlignment} → ${afterAlignment}", text)
        self.assertIn("Fair Value: ${beforeFairValue.toFixed(2)} → ${afterFairValue.toFixed(2)}", text)

    def test_recheck_outcome_has_explicit_changed_and_unchanged_labels(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn('"DECYZJA ZMIENIONA PO ODŚWIEŻENIU"', text)
        self.assertIn('"DECYZJA BEZ ZMIAN PO ODŚWIEŻENIU"', text)

    def test_refresh_feedback_includes_recheck_outcome(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn("const outcome = decisionRecheckOutcome(before, after);", text)
        self.assertIn("${outcome.label}${outcomeDetails}", text)

    def test_recheck_does_not_trigger_trade_or_change_decision(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        start = text.index("function decisionRecheckOutcome")
        end = text.index("function decisionRefreshResultMessage", start)
        block = text[start:end]
        self.assertNotIn("createOrder", block)
        self.assertNotIn("executeOrder", block)
        self.assertNotIn("priority_action =", block)


if __name__ == "__main__":
    unittest.main()
