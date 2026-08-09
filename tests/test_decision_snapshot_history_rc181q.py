import sqlite3
import unittest

from app.backend.decision_snapshot import build_decision_snapshot
from app.backend.decision_snapshot_history import (
    decision_snapshot_history,
    persist_and_compare_decision_snapshot,
)


class DecisionSnapshotHistoryRC181QTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")

    def tearDown(self):
        self.conn.close()

    def snapshot(self, confidence=70.0, quality="CONSISTENT"):
        return build_decision_snapshot(
            priority_action="WATCH",
            decision_confidence_score=confidence,
            evidence_quality="GOOD",
            valuation_alignment="SUPPORTIVE",
            final_quality_status=quality,
            monitoring_status="MONITOR",
            monitoring_urgency="NORMAL",
            decision_ready=True,
        )

    def test_first_snapshot_becomes_baseline(self):
        result = persist_and_compare_decision_snapshot(
            self.conn, market="gpw", ticker="abc", snapshot=self.snapshot()
        )
        self.assertEqual(result["decision_change_status"], "NO_BASELINE")
        self.assertTrue(result["decision_snapshot_persisted"])
        self.assertEqual(result["decision_snapshot_history_count"], 1)

    def test_identical_snapshot_is_not_duplicated(self):
        snap = self.snapshot()
        persist_and_compare_decision_snapshot(self.conn, market="GPW", ticker="ABC", snapshot=snap)
        result = persist_and_compare_decision_snapshot(self.conn, market="GPW", ticker="ABC", snapshot=snap)
        self.assertEqual(result["decision_change_status"], "UNCHANGED")
        self.assertFalse(result["decision_snapshot_persisted"])
        self.assertEqual(result["decision_snapshot_history_count"], 1)

    def test_changed_snapshot_is_persisted_and_compared(self):
        persist_and_compare_decision_snapshot(self.conn, market="GPW", ticker="ABC", snapshot=self.snapshot())
        result = persist_and_compare_decision_snapshot(
            self.conn, market="GPW", ticker="ABC", snapshot=self.snapshot(confidence=55.0, quality="CAUTION")
        )
        self.assertEqual(result["decision_change_status"], "CHANGED")
        self.assertTrue(result["decision_changed"])
        self.assertEqual(result["decision_snapshot_history_count"], 2)
        fields = {item["field"] for item in result["decision_changes"]}
        self.assertIn("decision_confidence_score", fields)
        self.assertIn("final_quality_status", fields)

    def test_history_is_scoped_per_instrument(self):
        persist_and_compare_decision_snapshot(self.conn, market="GPW", ticker="AAA", snapshot=self.snapshot())
        persist_and_compare_decision_snapshot(self.conn, market="GPW", ticker="BBB", snapshot=self.snapshot())
        self.assertEqual(len(decision_snapshot_history(self.conn, market="GPW", ticker="AAA")), 1)
        self.assertEqual(len(decision_snapshot_history(self.conn, market="GPW", ticker="BBB")), 1)


if __name__ == "__main__":
    unittest.main()
