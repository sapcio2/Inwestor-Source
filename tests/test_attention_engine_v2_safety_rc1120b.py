from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
ENGINE = (ROOT / "app/backend/attention_engine.py").read_text(encoding="utf-8")

class AttentionEngineV2SafetyRC1120bTests(unittest.TestCase):
    def test_plain_analyze_now_branch_removed(self):
        start = ENGINE.index("def _composite_queue_items(queue):")
        end = ENGINE.index("def _decision_item_attention", start)
        block = ENGINE[start:end]
        self.assertNotIn('queue_action == "ANALYZE_NOW"', block)
        self.assertNotIn('queue_action not in {"ANALYZE_NOW", "REVIEW"}', block)
        self.assertIn('queue_action != "REVIEW"', block)

    def test_no_persistence_or_trading_added(self):
        lowered = ENGINE.lower()
        for forbidden in (
            "insert into","delete from","place_order","execute_order",
            "event_bus.publish","commit()",
        ):
            self.assertNotIn(forbidden, lowered)

    def test_automatic_trading_stays_disabled(self):
        self.assertIn('"automatic_trading": False', ENGINE)

if __name__ == "__main__":
    unittest.main()
