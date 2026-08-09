import sqlite3
import unittest
from app.backend.composite_rating_service import _latest_fair_value

class T(unittest.TestCase):
    def test_effective_confidence_replaces_confidence_pct(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("""
            CREATE TABLE fair_value_proposals(
                id INTEGER PRIMARY KEY,
                market TEXT,
                ticker TEXT,
                proposed_fair_value REAL,
                current_price REAL,
                confidence_score INTEGER,
                status TEXT,
                models_json TEXT,
                fundamentals_updated_at TEXT,
                created_at TEXT
            )
        """)
        models = (
            '[{"model":"EARNINGS_MULTIPLE","fair_value":12.78},'
            '{"model":"BOOK_VALUE","fair_value":14.17},'
            '{"model":"EV_EBITDA","fair_value":10.09},'
            '{"model":"FCF_YIELD","fair_value":16.55},'
            '{"model":"DCF","fair_value":17.70},'
            '{"model":"COMPARABLES","fair_value":25.67}]'
        )
        conn.execute(
            "INSERT INTO fair_value_proposals VALUES(1,'GPW','OPM',16.39,6.15,95,'PENDING',?,?,?)",
            (models, "2026-08-09T10:14:44", "2026-08-09T08:14:46+00:00"),
        )
        result = _latest_fair_value(conn, market="GPW", ticker="OPM")
        self.assertEqual(result["raw_confidence_score"], 95)
        self.assertLess(result["confidence_pct"], 95)
        self.assertEqual(result["confidence_pct"], result["effective_confidence_score"])
        self.assertEqual(result["stability_status"], "UNSTABLE")
