import sqlite3
import unittest

from app.backend.decision_recheck_history import decision_recheck_history, record_decision_recheck


class DecisionRecheckHistoryRC190HTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")

    def tearDown(self):
        self.conn.close()

    def test_record_and_read_recheck(self):
        row = record_decision_recheck(
            self.conn, market="gpw", ticker="pzu", action_code="REFRESH_MARKET_DATA",
            action_label="Odśwież notowania", before={"priority_action": "WATCH", "score": 61.0},
            after={"priority_action": "TOP_PICK", "score": 70.0}, changed=True,
            changes=["Decyzja: WATCH → TOP_PICK", "Score: 61.0 → 70.0"],
        )
        self.assertTrue(row["changed"])
        rows = decision_recheck_history(self.conn, market="GPW", ticker="PZU")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["action_code"], "REFRESH_MARKET_DATA")
        self.assertEqual(rows[0]["before"]["priority_action"], "WATCH")
        self.assertEqual(rows[0]["after"]["priority_action"], "TOP_PICK")

    def test_history_is_scoped_and_newest_first(self):
        for score in (60.0, 62.0):
            record_decision_recheck(
                self.conn, market="GPW", ticker="AAA", action_code="REFRESH_FUNDAMENTALS",
                action_label="Fundamenty", before={"score": score - 1}, after={"score": score},
                changed=True, changes=[f"Score → {score}"],
            )
        record_decision_recheck(
            self.conn, market="GPW", ticker="BBB", action_code="REFRESH_MARKET_DATA",
            action_label="Kurs", before={}, after={}, changed=False, changes=[],
        )
        rows = decision_recheck_history(self.conn, market="GPW", ticker="AAA")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["after"]["score"], 62.0)
        self.assertEqual(rows[1]["after"]["score"], 60.0)
