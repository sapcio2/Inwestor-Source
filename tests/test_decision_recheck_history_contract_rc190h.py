import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DecisionRecheckHistoryContractRC190HTests(unittest.TestCase):
    def test_route_exposes_recheck_persistence(self):
        text = (ROOT / "app/backend/routes/decision_center.py").read_text()
        self.assertIn('/composite-actions/{market}/{ticker}/rechecks', text)
        self.assertIn('composite_action_recheck_record', text)

    def test_api_and_frontend_persist_recheck_before_history_reload(self):
        api = (ROOT / "app/frontend/api.js").read_text()
        app = (ROOT / "app/frontend/app.js").read_text()
        self.assertIn("recordCompositeDecisionRecheck", api)
        self.assertIn("await recordCompositeDecisionRecheck", app)
        self.assertIn("decisionRecheckPersistenceSnapshot", app)
        self.assertIn("const history = await getCompositeDecisionHistory", app)

    def test_timeline_exposes_and_renders_rechecks(self):
        backend = (ROOT / "app/backend/decision_history_timeline.py").read_text()
        schema = (ROOT / "app/backend/schemas.py").read_text()
        web = (ROOT / "app/frontend/composite_decision_details.js").read_text()
        self.assertIn('"rechecks": decision_recheck_history', backend)
        self.assertIn("rechecks: list[DecisionRecheckHistoryItemResponse]", schema)
        self.assertIn("Historia decyzji i rechecków", web)
        self.assertIn("data-unified-decision-history", web)
        self.assertIn("history?.rechecks", web)

    def test_recheck_record_does_not_execute_refresh_or_trade(self):
        text = (ROOT / "app/backend/decision_recheck_history.py").read_text()
        self.assertNotIn("order_create", text)
        self.assertNotIn("order_execute", text)
        self.assertNotIn("refreshMarketData", text)
