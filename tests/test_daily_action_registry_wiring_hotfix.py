import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")

class DailyActionRegistryWiringHotfixTests(unittest.TestCase):
    def test_composite_details_registers_data(self):
        self.assertIn(
            "export function renderCompositeDecisionDetails(root, data, history = null) {\n"
            "  registerDailyActionLiveDecision(data);",
            JS,
        )
        self.assertNotIn(
            "export function renderCompositeDecisionDetails(root, data, history = null) {\n"
            "  registerDailyActionLiveDecision(root);",
            JS,
        )

    def test_registry_contract_remains(self):
        self.assertIn("function registerDailyActionLiveDecision(details)", JS)
        self.assertIn("const record = dailyActionRecordFromDecisionDetails(details);", JS)
        self.assertIn("dailyActionLiveRegistry.set(record.symbol, record);", JS)

    def test_live_ranking_pipeline_remains(self):
        self.assertIn("function renderDailyActionLiveRanking(limit = 5)", JS)
        self.assertIn("dailyActionCombinedDecisionRecords()", JS)
        self.assertIn("renderDailyActionRankingFromDecisionRecords(", JS)

if __name__ == "__main__":
    unittest.main()
