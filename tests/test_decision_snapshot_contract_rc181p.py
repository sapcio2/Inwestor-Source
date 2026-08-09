import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
class DecisionSnapshotContractRC181PTests(unittest.TestCase):
    def test_schema_exposes_snapshot_contract(self):
        text=(ROOT/'app/backend/schemas.py').read_text()
        for token in ('decision_snapshot_fingerprint','decision_change_status','decision_changes'):
            self.assertIn(token,text)
    def test_details_wires_snapshot_without_persistence_guess(self):
        text=(ROOT/'app/backend/composite_decision_details.py').read_text()
        self.assertIn('build_decision_snapshot',text)
        self.assertIn('compare_decision_snapshots(None, decision_snapshot)',text)
    def test_web_renders_snapshot_section(self):
        text=(ROOT/'app/frontend/composite_decision_details.js').read_text()
        self.assertIn('Decision Snapshot / zmiany',text)
        self.assertIn('data-decision-change-status',text)

if __name__ == '__main__': unittest.main()
