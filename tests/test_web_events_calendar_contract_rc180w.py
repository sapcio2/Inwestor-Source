
from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_api(self):
        t=Path("app/frontend/api.js").read_text(encoding="utf-8")
        self.assertIn('function getDashboardEvents()', t)
        self.assertIn('/api/v1/dashboard/events', t)

    def test_app(self):
        t=Path("app/frontend/app.js").read_text(encoding="utf-8")
        self.assertIn("dashboardEvents: []", t)
        self.assertIn("getDashboardEvents()", t)
        self.assertIn("eventDaysLabel", t)
        self.assertIn("renderSessionEvents", t)

    def test_html(self):
        t=Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn("Najbliższe wydarzenia inwestycyjne", t)
        self.assertIn('id="upcoming-investment-events"', t)
        self.assertIn("Zdarzenia techniczne", t)

    def test_backend_exists(self):
        t=Path("app/backend/routes/dashboard.py").read_text(encoding="utf-8")
        self.assertIn('@router.get("/events"', t)

if __name__=="__main__":
    unittest.main()
