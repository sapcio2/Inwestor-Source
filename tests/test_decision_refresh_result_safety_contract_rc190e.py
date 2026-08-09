from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DecisionRefreshResultSafetyContractRC190ETests(unittest.TestCase):
    def test_feedback_does_not_change_decision_or_trade(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        block = text.split("function decisionRefreshResultMessage", 1)[1].split("async function loadCompositeDecisionDetails", 1)[0]
        for forbidden in (
            "createOrder(", "executeOrder(", "placeOrder(", "submitOrder(",
            "priorityAction =", "finalDecision =", "decision =",
        ):
            self.assertNotIn(forbidden, block)

    def test_refresh_still_requires_explicit_click(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        block = text.split("function bindDecisionRefreshActions", 1)[1].split("async function loadCompositeDecisionDetails", 1)[0]
        self.assertIn('button.addEventListener("click", async () => {', block)
        self.assertNotIn("setInterval(", block)
        self.assertNotIn("setTimeout(", block)


if __name__ == "__main__":
    unittest.main()
