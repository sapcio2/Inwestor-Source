import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class DecisionCenterUXConsolidationRC182ATests(unittest.TestCase):
    def test_executive_flow_is_visible_before_diagnostics(self):
        text=(ROOT/'app/frontend/composite_decision_details.js').read_text()
        for marker in ('DECYZJA','DLACZEGO','CO TERAZ','CO OBSERWOWAĆ','CO SIĘ ZMIENIŁO'):
            self.assertIn(marker,text)
        self.assertLess(text.index('decision-ux-summary'), text.index('decision-details__diagnostics'))

    def test_existing_decision_layers_remain_available(self):
        text=(ROOT/'app/frontend/composite_decision_details.js').read_text()
        for marker in ('decision_explanation_summary','decision_next_action','decision_monitoring_summary','Historia decyzji i rechecków','final_decision_quality_label'):
            self.assertIn(marker,text)

    def test_diagnostics_are_collapsible(self):
        text=(ROOT/'app/frontend/composite_decision_details.js').read_text()
        self.assertIn('<details class="decision-details__diagnostics">', text)
        self.assertIn('Pełna analiza i diagnostyka decyzji', text)

    def test_styles_support_responsive_executive_summary(self):
        text=(ROOT/'app/frontend/styles.css').read_text()
        self.assertIn('.decision-ux-summary__grid', text)
        self.assertIn('@media (max-width: 760px)', text)

if __name__ == '__main__': unittest.main()
