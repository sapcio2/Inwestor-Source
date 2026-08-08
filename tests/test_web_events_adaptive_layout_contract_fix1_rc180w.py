
from pathlib import Path
import unittest

class AdaptiveEventsRiskLayoutContractTests(unittest.TestCase):
    def test_calendar_is_inside_portfolio_health_left_column(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        layout = html.index('class="portfolio-health-layout"')
        calendar = html.index('id="upcoming-investment-events"')
        risk = html.index('id="portfolio-health-risk-flags"')
        self.assertLess(layout, calendar)
        self.assertLess(calendar, risk)

    def test_calendar_id_occurs_once(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertEqual(html.count('id="upcoming-investment-events"'), 1)

    def test_bottom_grid_no_longer_contains_calendar_card(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        lower = html.index('class="dashboard-grid lower-grid"')
        tail = html[lower:]
        self.assertNotIn("Najbliższe wydarzenia inwestycyjne", tail)
        self.assertIn("Zdarzenia techniczne", tail)

    def test_adaptive_scroll_css_exists(self):
        css = Path("app/frontend/styles.css").read_text(encoding="utf-8")
        self.assertIn("RC1.8.0w FIX1 Adaptive Events / Risk Flags Layout", css)
        self.assertIn(".portfolio-health-events-scroll", css)
        self.assertIn("overflow-y: auto", css)
        self.assertIn("flex: 1 1 0", css)

if __name__ == "__main__":
    unittest.main()
