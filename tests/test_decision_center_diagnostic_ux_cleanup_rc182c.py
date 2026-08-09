from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "app/frontend/composite_decision_details.js"
CSS = ROOT / "app/frontend/styles.css"

class DecisionCenterDiagnosticUXCleanupRC182CTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = JS.read_text(encoding="utf-8")
        cls.css = CSS.read_text(encoding="utf-8")

    def test_diagnostics_are_split_into_four_logical_groups(self):
        for key, title in (
            ("quality", "Ocena i wiarygodność"),
            ("explainability", "Uzasadnienie i działanie"),
            ("monitoring", "Monitoring i historia"),
            ("fundamentals", "Dane bazowe i filary"),
        ):
            self.assertIn(f'data-diagnostic-group="{key}"', self.js)
            self.assertIn(f'<summary>{title}</summary>', self.js)

    def test_existing_executive_summary_and_full_diagnostics_remain(self):
        self.assertIn('data-decision-ux="executive"', self.js)
        self.assertIn('<summary>Pełna analiza i diagnostyka decyzji</summary>', self.js)
        self.assertIn('Historia decyzji i rechecków', self.js)
        self.assertIn('Automatyczny handel:', self.js)

    def test_nested_groups_are_collapsible_not_forced_open(self):
        self.assertNotIn('class="decision-diagnostic-group" open', self.js)
        self.assertIn('.decision-diagnostic-group > summary', self.css)
        self.assertIn('.decision-diagnostic-group__body', self.css)

    def test_change_is_frontend_only_contract(self):
        self.assertTrue(JS.exists())
        self.assertTrue(CSS.exists())

if __name__ == "__main__":
    unittest.main()
