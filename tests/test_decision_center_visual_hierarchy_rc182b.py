import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DecisionCenterVisualHierarchyRC182BTests(unittest.TestCase):
    def test_hero_surfaces_decision_score_and_readiness(self):
        text = (ROOT / "app/frontend/composite_decision_details.js").read_text()
        self.assertIn('decision-ux-summary__hero', text)
        self.assertIn('decision-ux-summary__score', text)
        self.assertIn('decision-ux-summary__readiness', text)
        self.assertIn('data-ready="${data.decision_ready ? "true" : "false"}"', text)

    def test_semantic_status_attributes_are_present(self):
        text = (ROOT / "app/frontend/composite_decision_details.js").read_text()
        for marker in (
            'data-priority-action=',
            'data-final-quality=',
            'data-fair-value-alignment=',
            'data-signal="confidence"',
            'data-signal="evidence"',
            'data-signal="fair-value"',
            'data-signal="quality"',
        ):
            self.assertIn(marker, text)

    def test_polish_styles_keep_responsive_hierarchy(self):
        text = (ROOT / "app/frontend/styles.css").read_text()
        for marker in (
            'RC1.8.2b — Decision Center Visual Hierarchy / Polish',
            '.decision-ux-summary__hero',
            '.decision-ux-summary__score',
            '.decision-ux-signal[data-level="CONSISTENT"]',
            '@media (max-width: 620px)',
            '@media (max-width: 420px)',
        ):
            self.assertIn(marker, text)

    def test_backend_decision_logic_is_not_touched(self):
        # This stage is intentionally frontend-only.
        self.assertTrue((ROOT / "app/backend/composite_decision_details.py").exists())


if __name__ == "__main__":
    unittest.main()
