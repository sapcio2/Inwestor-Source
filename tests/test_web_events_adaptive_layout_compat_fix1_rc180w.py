
from pathlib import Path
import unittest

class AdaptiveEventsRiskLayoutCompatibilityTests(unittest.TestCase):
    def test_rc180w_event_loader_remains_present(self):
        js = Path("app/frontend/app.js").read_text(encoding="utf-8")
        self.assertIn("dashboardEvents: []", js)
        self.assertIn("getDashboardEvents()", js)
        self.assertIn("eventDaysLabel", js)

    def test_risk_flags_dom_contract_remains_present(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn('id="portfolio-health-ranking-body"', html)
        self.assertIn('id="portfolio-health-risk-flags"', html)

    def test_technical_events_remain_separate(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn('id="recent-events"', html)
        self.assertIn("Zdarzenia techniczne", html)

    def test_calendar_label_is_preserved(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn("Kalendarz portfela i watchlisty", html)

if __name__ == "__main__":
    unittest.main()
