import sqlite3
import unittest
from pathlib import Path

from app.services.historical_decision_context import build_historical_decision_context

class HistoricalDecisionContextRC1170gTests(unittest.TestCase):
    def test_context_is_explicitly_informational_only_when_history_missing(self):
        conn = sqlite3.connect(":memory:")
        try:
            result = build_historical_decision_context(conn, market="GPW", ticker="PZU", horizon_months=12)
        finally:
            conn.close()
        self.assertTrue(result["informational_only"])
        self.assertFalse(result["affects_decision"])
        self.assertFalse(result["affects_confidence"])
        self.assertFalse(result["affects_evidence_quality"])

    def test_context_source_contains_no_decision_mutation_contract(self):
        source = Path("app/services/historical_decision_context.py").read_text(encoding="utf-8")
        self.assertIn('"affects_decision": False', source)
        self.assertIn('"affects_confidence": False', source)
        self.assertIn('"affects_evidence_quality": False', source)
        self.assertNotIn("calculate_decision_confidence(", source)

if __name__ == "__main__":
    unittest.main()
