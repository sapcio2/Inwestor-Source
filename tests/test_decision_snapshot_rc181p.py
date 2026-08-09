import unittest
from app.backend.decision_snapshot import build_decision_snapshot, compare_decision_snapshots

class DecisionSnapshotRC181PTests(unittest.TestCase):
    def _snapshot(self, **overrides):
        data=dict(priority_action='WATCH', decision_confidence_score=72.4, evidence_quality='GOOD', valuation_alignment='SUPPORTS', final_quality_status='CONSISTENT', monitoring_status='MONITOR', monitoring_urgency='NORMAL', decision_ready=True)
        data.update(overrides)
        return build_decision_snapshot(**data)

    def test_snapshot_is_stable(self):
        self.assertEqual(self._snapshot()['decision_snapshot_fingerprint'], self._snapshot()['decision_snapshot_fingerprint'])

    def test_no_baseline_is_explicit(self):
        result=compare_decision_snapshots(None,self._snapshot())
        self.assertEqual(result['decision_change_status'],'NO_BASELINE')
        self.assertFalse(result['decision_changed'])

    def test_detects_confidence_and_quality_change(self):
        before=self._snapshot()
        after=self._snapshot(decision_confidence_score=54.0, final_quality_status='CAUTION')
        result=compare_decision_snapshots(before,after)
        self.assertEqual(result['decision_change_status'],'CHANGED')
        self.assertTrue(result['decision_changed'])
        self.assertEqual({x['field'] for x in result['decision_changes']},{'decision_confidence_score','final_quality_status'})

    def test_unchanged_snapshots(self):
        current=self._snapshot()
        result=compare_decision_snapshots(current,current)
        self.assertEqual(result['decision_change_status'],'UNCHANGED')
        self.assertEqual(result['decision_changes'],[])

if __name__ == '__main__': unittest.main()
