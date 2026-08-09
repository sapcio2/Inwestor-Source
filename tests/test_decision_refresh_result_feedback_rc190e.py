from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DecisionRefreshResultFeedbackRC190ETests(unittest.TestCase):
    def test_result_message_compares_freshness_and_trust(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn("function decisionRefreshResultMessage", text)
        self.assertIn("Freshness: ${beforeFreshness} → ${afterFreshness}", text)
        self.assertIn("Trust: ${beforeTrust} → ${afterTrust}", text)
        self.assertIn('"decyzja oparta na aktualnych danych"', text)
        self.assertIn('"decyzja nadal wymaga weryfikacji świeżości"', text)

    def test_success_feedback_survives_rerender(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn("async function reloadCompositeDecisionDetailsAfterRefresh", text)
        self.assertIn("renderCompositeDecisionDetails(root, data, history);", text)
        self.assertIn("nextStatus.textContent = decisionRefreshResultMessage", text)
        self.assertIn('nextStatus.dataset.state = "success";', text)
        self.assertIn("bindDecisionRefreshActions(root, data);", text)

    def test_running_state_prevents_double_execution(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn('if (root.dataset.refreshState === "running") return;', text)
        self.assertIn('root.dataset.refreshState = "running";', text)
        self.assertIn('root.setAttribute("aria-busy", "true");', text)
        self.assertIn('buttons.forEach((item) => { item.disabled = true; });', text)

    def test_failure_restores_actions(self):
        text = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn('root.dataset.refreshState = "error";', text)
        self.assertIn('root.setAttribute("aria-busy", "false");', text)
        self.assertIn('buttons.forEach((item) => { item.disabled = false; });', text)

    def test_action_state_has_visible_styles(self):
        text = (ROOT / "app/frontend/styles.css").read_text()
        self.assertIn('#composite-decision-details-result[aria-busy="true"]', text)
        self.assertIn('.decision-refresh-action-status[data-state="running"]', text)
        self.assertIn('.decision-refresh-action-status[data-state="success"]', text)
        self.assertIn('.decision-refresh-action-status[data-state="error"]', text)


if __name__ == "__main__":
    unittest.main()
