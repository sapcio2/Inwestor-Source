import sqlite3
import unittest

from app.backend.composite_rating_service import _latest_fair_value


class CompositeRatingServiceFairValueRC180cTests(unittest.TestCase):
    def test_latest_fair_value_reads_newest_proposal(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        c.executescript("""
        CREATE TABLE fair_value_proposals(
          id INTEGER PRIMARY KEY,
          market TEXT,
          ticker TEXT,
          proposed_fair_value REAL,
          current_price REAL,
          confidence_score REAL,
          status TEXT,
          created_at TEXT
        );
        INSERT INTO fair_value_proposals VALUES
          (1,'GPW','AAA',100,90,70,'PENDING','2026-01-01'),
          (2,'GPW','AAA',120,100,90,'APPROVED','2026-02-01');
        """)
        try:
            result = _latest_fair_value(c, market="GPW", ticker="AAA")
        finally:
            c.close()

        self.assertEqual(result["fair_value"], 120)
        self.assertEqual(result["market_price"], 100)
        self.assertEqual(result["confidence_pct"], 90)
        self.assertEqual(result["source"], "FAIR_VALUE_PROPOSAL")


if __name__ == "__main__":
    unittest.main()
