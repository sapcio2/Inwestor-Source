import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DecisionHistoryTimelineConsolidationRC190ITests(unittest.TestCase):
    def setUp(self):
        self.web = (ROOT / "app/frontend/composite_decision_details.js").read_text()
        self.css = (ROOT / "app/frontend/styles.css").read_text()

    def test_snapshots_and_rechecks_are_merged_into_one_timeline(self):
        self.assertIn("function unifiedDecisionTimeline(history)", self.web)
        self.assertIn("history?.items", self.web)
        self.assertIn("history?.rechecks", self.web)
        self.assertIn('kind: "SNAPSHOT"', self.web)
        self.assertIn('kind: "RECHECK"', self.web)
        self.assertIn("decisionTimelineTimestamp(b.created_at) - decisionTimelineTimestamp(a.created_at)", self.web)

    def test_only_one_user_facing_history_section_remains(self):
        self.assertIn("Historia decyzji i rechecków", self.web)
        self.assertIn("data-unified-decision-history", self.web)
        self.assertNotIn("<h4>Decision History / Timeline</h4>", self.web)
        self.assertNotIn("<h4>Historia rechecków po odświeżeniu</h4>", self.web)

    def test_unified_entries_explain_event_type_and_outcome(self):
        self.assertIn('data-history-kind="RECHECK"', self.web)
        self.assertIn('data-history-kind="SNAPSHOT"', self.web)
        self.assertIn("Decyzja zmieniona po odświeżeniu", self.web)
        self.assertIn("Brak zmian względem poprzedniego snapshotu", self.web)

    def test_unified_timeline_has_dedicated_readable_styles(self):
        self.assertIn(".decision-history-timeline--unified", self.css)
        self.assertIn(".decision-history-entry__badge", self.css)
        self.assertIn(".decision-history-entry--recheck", self.css)
