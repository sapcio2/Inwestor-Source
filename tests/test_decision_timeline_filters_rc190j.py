from pathlib import Path
import unittest


class DecisionTimelineFiltersRC190JTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = Path("app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
        cls.css = Path("app/frontend/styles.css").read_text(encoding="utf-8")

    def test_unified_timeline_exposes_four_user_filters(self):
        for marker in (
            'data-history-filter="ALL"',
            'data-history-filter="SNAPSHOT"',
            'data-history-filter="RECHECK"',
            'data-history-filter="SIGNIFICANT"',
        ):
            self.assertIn(marker, self.js)
        self.assertIn("Istotne zmiany", self.js)

    def test_filtering_is_local_and_hides_existing_entries(self):
        self.assertIn('root.querySelectorAll("[data-history-filter]")', self.js)
        self.assertIn('root.querySelectorAll("[data-history-kind]")', self.js)
        self.assertIn('entry.hidden = !show', self.js)
        self.assertIn('filter === "SIGNIFICANT" && significant', self.js)

    def test_significant_events_are_explicitly_marked(self):
        self.assertIn('data-history-significant=', self.js)
        self.assertIn('Boolean(item.changed', self.js)
        self.assertIn('Array.isArray(item.changes) && item.changes.length > 0', self.js)

    def test_styles_keep_filters_readable_and_responsive(self):
        self.assertIn('.decision-history-filters', self.css)
        self.assertIn('.decision-history-filter.is-active', self.css)
        self.assertIn('[data-history-significant="true"]', self.css)
        self.assertIn('@media (max-width: 860px)', self.css)


if __name__ == "__main__":
    unittest.main()
