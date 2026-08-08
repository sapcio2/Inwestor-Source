from pathlib import Path
import unittest


class DecisionConfidenceContractRC180VTests(unittest.TestCase):
    def test_engine_is_isolated(self):
        text = Path("app/backend/decision_confidence.py").read_text(encoding="utf-8")
        self.assertIn("def calculate_decision_confidence", text)
        self.assertNotIn("priority_action", text)
        self.assertNotIn("queue_action", text)

    def test_decision_details_uses_confidence_engine(self):
        text = Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertIn(
            "from app.backend.decision_confidence import calculate_decision_confidence",
            text,
        )
        self.assertIn("calculate_decision_confidence(", text)
        self.assertIn('"decision_confidence_score"', text)

    def test_conviction_engine_not_changed_into_confidence_engine(self):
        text = Path("app/backend/decision_conviction.py").read_text(encoding="utf-8")
        self.assertIn("def calculate_decision_conviction", text)
        self.assertNotIn("calculate_decision_confidence", text)

    def test_frontend_renders_separate_confidence(self):
        text = Path("app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
        self.assertIn("decision-details__confidence", text)
        self.assertIn("Decision Confidence", text)
        self.assertIn("Wiarygodność decyzji", text)

    def test_automatic_trading_remains_off(self):
        text = Path("app/backend/composite_decision_details.py").read_text(encoding="utf-8")
        self.assertIn('"automatic_trading": False', text)


if __name__ == "__main__":
    unittest.main()
