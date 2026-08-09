import sqlite3
import unittest

from app.backend.decision_snapshot import build_decision_snapshot
from app.backend.decision_snapshot_history import persist_and_compare_decision_snapshot
from app.backend.decision_history_timeline import build_decision_history_timeline


class DecisionHistoryTimelineRC181RTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")

    def tearDown(self):
        self.conn.close()

    def snapshot(self, confidence=70.0, quality="CONSISTENT"):
        return build_decision_snapshot(
            priority_action="WATCH", decision_confidence_score=confidence,
            evidence_quality="GOOD", valuation_alignment="SUPPORTIVE",
            final_quality_status=quality, monitoring_status="MONITOR",
            monitoring_urgency="NORMAL", decision_ready=True,
        )

    def test_empty_timeline(self):
        result = build_decision_history_timeline(self.conn, market="GPW", ticker="ABC")
        self.assertFalse(result["has_history"])
        self.assertEqual(result["items"], [])

    def test_timeline_is_newest_first_and_contains_changes(self):
        persist_and_compare_decision_snapshot(self.conn, market="GPW", ticker="ABC", snapshot=self.snapshot())
        persist_and_compare_decision_snapshot(self.conn, market="GPW", ticker="ABC", snapshot=self.snapshot(55.0, "CAUTION"))
        result = build_decision_history_timeline(self.conn, market="gpw", ticker="abc")
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["items"][0]["decision_confidence_score"], 55.0)
        fields = {x["field"] for x in result["items"][0]["changes"]}
        self.assertIn("decision_confidence_score", fields)
        self.assertIn("final_quality_status", fields)
        self.assertEqual(result["items"][1]["change_status"], "NO_BASELINE")

    def test_limit_is_respected(self):
        for score in (70.0, 60.0, 50.0):
            persist_and_compare_decision_snapshot(self.conn, market="GPW", ticker="ABC", snapshot=self.snapshot(score))
        result = build_decision_history_timeline(self.conn, market="GPW", ticker="ABC", limit=2)
        self.assertEqual(result["count"], 2)
        self.assertEqual(len(result["items"]), 2)


if __name__ == "__main__":
    unittest.main()
