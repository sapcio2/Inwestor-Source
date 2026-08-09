import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
APP=(ROOT/"app/frontend/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_lifecycle_constants_exist(self):
        self.assertIn("DECISION_TREND_ACK_TTL_MS", APP)
        self.assertIn("DECISION_TREND_ACK_MAX_ITEMS", APP)
    def test_normalization_and_cleanup_helpers_exist(self):
        self.assertIn("function normalizeDecisionTrendAcknowledgement", APP)
        self.assertIn("function cleanupDecisionTrendAcknowledgements", APP)
    def test_legacy_string_format_is_supported(self):
        self.assertIn('typeof value === "string" && value', APP)
        self.assertIn("fingerprint: value", APP)
    def test_ttl_cleanup_exists(self):
        self.assertIn("age > DECISION_TREND_ACK_TTL_MS", APP)
    def test_max_item_limit_exists(self):
        self.assertIn("slice(0, DECISION_TREND_ACK_MAX_ITEMS)", APP)
    def test_acknowledgement_stores_metadata(self):
        self.assertIn("acknowledged_at: now", APP)
        self.assertIn("last_seen_at: now", APP)
    def test_seen_acknowledgement_updates_last_seen(self):
        self.assertIn("stored.last_seen_at = Date.now();", APP)
if __name__=="__main__": unittest.main()
