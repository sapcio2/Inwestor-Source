import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DecisionHistoryTimelineCompatContractRC190ITests(unittest.TestCase):
    def test_backend_contract_stays_unchanged(self):
        backend = (ROOT / "app/backend/decision_history_timeline.py").read_text()
        schema = (ROOT / "app/backend/schemas.py").read_text()
        self.assertIn('"items": items', backend)
        self.assertIn('"rechecks": decision_recheck_history', backend)
        self.assertIn("items: list[DecisionHistoryTimelineItemResponse]", schema)
        self.assertIn("rechecks: list[DecisionRecheckHistoryItemResponse]", schema)

    def test_consolidation_is_read_only_and_does_not_trigger_refresh_or_trade(self):
        web = (ROOT / "app/frontend/composite_decision_details.js").read_text()
        self.assertNotIn("refreshMarketData(", web)
        self.assertNotIn("order_create", web)
        self.assertNotIn("order_execute", web)
