import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DecisionSnapshotHistoryContractRC181QTests(unittest.TestCase):
    def test_internal_api_persists_and_compares_snapshot(self):
        text = (ROOT / "app/api/internal.py").read_text()
        self.assertIn("persist_and_compare_decision_snapshot", text)
        self.assertIn("details.update(history)", text)

    def test_schema_exposes_history_metadata(self):
        text = (ROOT / "app/backend/schemas.py").read_text()
        self.assertIn("decision_snapshot_history_count", text)
        self.assertIn("decision_snapshot_baseline_at", text)

    def test_frontend_exposes_persisted_history(self):
        text = (ROOT / "app/frontend/composite_decision_details.js").read_text()
        self.assertIn("decision_snapshot_history_count", text)
        self.assertIn("Pierwszy snapshot zapisany jako baza porównawcza", text)


if __name__ == "__main__":
    unittest.main()
