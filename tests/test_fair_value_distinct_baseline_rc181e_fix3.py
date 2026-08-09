import sqlite3
import unittest
from app.backend.composite_rating_service import _fair_value_stability_from_db_rc181e_fix2

class T(unittest.TestCase):
    def test_skips_duplicate_latest_proposal(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("""
            CREATE TABLE fair_value_proposals(
                id INTEGER PRIMARY KEY,
                market TEXT,
                ticker TEXT,
                proposed_fair_value REAL,
                confidence_score INTEGER,
                models_json TEXT,
                fundamentals_updated_at TEXT,
                created_at TEXT
            )
        """)
        new='[{"model":"A","fair_value":16},{"model":"B","fair_value":25}]'
        old='[{"model":"A","fair_value":12},{"model":"B","fair_value":18}]'
        conn.executemany("INSERT INTO fair_value_proposals VALUES(?,?,?,?,?,?,?,?)",[
            (1,"GPW","OPM",15.15,95,old,"2026-08-08","2026-08-08T14:32:34"),
            (2,"GPW","OPM",16.39,95,new,"2026-08-09","2026-08-09T08:14:34"),
            (3,"GPW","OPM",16.39,95,new,"2026-08-09","2026-08-09T08:14:46"),
        ])
        r=_fair_value_stability_from_db_rc181e_fix2(conn,"GPW","OPM")
        self.assertTrue(r["previous_distinct_found"])
        self.assertEqual(r["previous_fair_value"],15.15)
