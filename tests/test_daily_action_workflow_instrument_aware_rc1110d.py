import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")


class T(unittest.TestCase):
    def test_v2_key(self):
        self.assertIn(
            'const DAILY_ACTION_WORKFLOW_BY_SYMBOL_STORAGE_KEY = "inwestor.dailyActionWorkflowStateBySymbol.v2";',
            D,
        )

    def test_symbol_helpers(self):
        self.assertIn("function dailyActionWorkflowSymbol(value)", D)
        self.assertIn("function dailyActionWorkflowStoredStateForSymbol(symbol)", D)

    def test_renderer_items(self):
        self.assertIn(
            'function renderDailyActionWorkflowFoundation(items = [], activeSymbol = "")',
            D,
        )

        start = D.index(
            'function renderDailyActionWorkflowFoundation(items = [], activeSymbol = "")'
        )
        end = D.index("function renderDailyActionRanking(", start)
        block = D[start:end]

        self.assertIn(
            "const normalizedActiveSymbol = dailyActionWorkflowSymbol(activeSymbol);",
            block,
        )
        self.assertIn("const activeItem = normalizedActiveSymbol", block)
        self.assertIn("activeItem ||", block)

    def test_persist_symbol(self):
        self.assertIn(
            "dailyActionWorkflowStoredStateForSymbol(symbol)",
            D,
        )
        self.assertIn(
            'data-workflow-symbol="${symbol}"',
            D,
        )


if __name__ == "__main__":
    unittest.main()
