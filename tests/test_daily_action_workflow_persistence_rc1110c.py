import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DETAILS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
APP = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")


class DailyActionWorkflowPersistenceRC1110cTests(unittest.TestCase):
    def test_storage_v1_contract_remains(self):
        self.assertIn(
            'DAILY_ACTION_WORKFLOW_STORAGE_KEY = "inwestor.dailyActionWorkflowState.v1"',
            DETAILS,
        )

    def test_read_helper_remains_defensive(self):
        self.assertIn("function dailyActionWorkflowStoredState()", DETAILS)
        self.assertIn(
            "window.localStorage?.getItem(DAILY_ACTION_WORKFLOW_STORAGE_KEY)",
            DETAILS,
        )
        start = DETAILS.index("function dailyActionWorkflowStoredState()")
        end = DETAILS.index("function dailyActionWorkflowFoundationState", start)
        block = DETAILS[start:end]
        self.assertIn("try {", block)
        self.assertIn('return "WATCHING";', block)

    def test_persistence_helper_supports_symbol_and_v1_fallback(self):
        self.assertIn(
            'function persistDailyActionWorkflowState(value, symbol = "")',
            APP,
        )
        self.assertIn(
            'window.localStorage?.setItem("inwestor.dailyActionWorkflowState.v1", normalized)',
            APP,
        )

    def test_renderer_restores_state_through_symbol_aware_contract(self):
        self.assertIn(
            "dailyActionWorkflowFoundationMeta(dailyActionWorkflowStoredStateForSymbol(symbol))",
            DETAILS,
        )
        self.assertIn("return dailyActionWorkflowStoredState();", DETAILS)

    def test_setter_persists_with_panel_symbol(self):
        self.assertIn(
            'persistDailyActionWorkflowState(normalized, panel.dataset.workflowSymbol || "");',
            APP,
        )

    def test_panel_persistence_marker_remains(self):
        self.assertIn("data-workflow-persisted", DETAILS)


if __name__ == "__main__":
    unittest.main()
