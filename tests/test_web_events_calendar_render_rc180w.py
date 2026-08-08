
from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_relative_labels(self):
        t=Path("app/frontend/app.js").read_text(encoding="utf-8")
        self.assertIn('return "DZISIAJ"', t)
        self.assertIn('return "JUTRO"', t)
        self.assertIn('return `za ${value} dni`', t)

    def test_fields(self):
        t=Path("app/frontend/app.js").read_text(encoding="utf-8")
        for f in ("ticker","company_name","event_type","event_date","days","urgency","in_portfolio"):
            self.assertIn("event."+f, t)

    def test_service_contract(self):
        t=Path("app/core/services/events_service.py").read_text(encoding="utf-8")
        for f in ("event_date: str","ticker: str","company_name: str","event_type: str","days: int","urgency: str","in_portfolio: bool"):
            self.assertIn(f,t)

if __name__=="__main__":
    unittest.main()
