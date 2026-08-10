import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
A = (ROOT / "app/frontend/app.js").read_text(encoding="utf-8")


class DailyActionTargetFlowRefreshHotfixTests(unittest.TestCase):
    def test_decision_record_preserves_market_and_current_price(self):
        block = D[
            D.index("function dailyActionRecordFromDecisionDetails(details)"):
            D.index("function registerDailyActionLiveDecision(details)")
        ]
        self.assertIn("const market = String(", block)
        self.assertIn("details?.current_price", block)
        self.assertIn("current_price: currentPrice", block)
        self.assertIn("market,", block)

    def test_normalization_preserves_market_and_current_price(self):
        block = D[
            D.index("function normalizeDailyActionRankingRecords(records)"):
            D.index("function buildDailyActionRankingFromDecisionRecords(records)")
        ]
        self.assertIn('const market = String(record?.market || "GPW")', block)
        self.assertIn("record?.current_price", block)
        self.assertIn("current_price: currentPrice", block)

    def test_workflow_panel_carries_market_and_current_price(self):
        self.assertIn('data-workflow-market="${market}"', D)
        self.assertIn(
            'data-workflow-current-price="${targetDistance.marketPrice ?? ""}"',
            D,
        )

    def test_save_refreshes_locally_without_full_reload(self):
        self.assertIn(
            "function refreshDailyActionWorkflowPlanIndicators(panel)",
            A,
        )
        start = A.index("function saveDailyActionWorkflowContext(sourceElement)")
        end = A.index("function setDailyActionWorkflowState", start)
        block = A[start:end]
        self.assertIn(
            "refreshDailyActionWorkflowPlanIndicators(panel);",
            block,
        )
        self.assertNotIn("loadCompositeDecisionDetails(", block)
        self.assertNotIn(
            "async function saveDailyActionWorkflowContext(sourceElement)",
            block,
        )

    def test_click_handler_uses_direct_local_save(self):
        self.assertIn(
            "saveDailyActionWorkflowContext(contextSaveButton);",
            A,
        )
        self.assertNotIn(
            "void saveDailyActionWorkflowContext(contextSaveButton);",
            A,
        )


if __name__ == "__main__":
    unittest.main()
