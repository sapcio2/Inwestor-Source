import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")


class T(unittest.TestCase):
    def test_workflow_helpers_exist(self):
        self.assertIn("function dailyActionWorkflowFoundationState(value)", JS)
        self.assertIn("function dailyActionWorkflowFoundationMeta(value)", JS)
        self.assertIn('function renderDailyActionWorkflowFoundation(items = [], activeSymbol = "")', JS)

    def test_four_workflow_states_exist(self):
        for token in ("WATCHING", "WAIT_PRICE", "PLANNING", "SKIP"):
            self.assertIn(token, JS)

    def test_user_labels_exist(self):
        for token in ("OBSERWUJĘ", "CZEKAM NA CENĘ", "PLANUJĘ", "POMIJAM", "Plan działania"):
            self.assertIn(token, JS)

    def test_workflow_is_rendered(self):
        self.assertIn("${renderDailyActionWorkflowFoundation(items, activeSymbol)}", JS)

    def test_styles_exist(self):
        self.assertIn(".daily-action-workflow-foundation {", CSS)
        self.assertIn("[data-workflow-option=", CSS)


if __name__ == "__main__":
    unittest.main()
