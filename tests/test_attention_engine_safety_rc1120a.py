from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
ENGINE = (ROOT / "app/backend/attention_engine.py").read_text(encoding="utf-8").lower()
ROUTE = (ROOT / "app/backend/routes/decision_center.py").read_text(encoding="utf-8")

class AttentionEngineSafetyRC1120aTests(unittest.TestCase):
    def test_no_trading_or_persistence_side_effects(self):
        for forbidden in ("insert into", "update ", "delete from", "place_order", "execute_order", "commit()", "event_bus.publish"):
            self.assertNotIn(forbidden, ENGINE)

    def test_route_does_not_force_refresh(self):
        start = ROUTE.index("def get_attention_brief(")
        end = ROUTE.index('@router.get(\n    "/composite-actions"', start)
        block = ROUTE[start:end]
        self.assertIn("dashboard_snapshot(", block)
        self.assertIn("force_refresh=False", block)
        self.assertIn('user_id=int(identity.user["id"])', block)
        self.assertNotIn("force_refresh=True", block)

    def test_automatic_trading_disabled(self):
        self.assertIn('"automatic_trading": false', ENGINE)

if __name__ == "__main__":
    unittest.main()
