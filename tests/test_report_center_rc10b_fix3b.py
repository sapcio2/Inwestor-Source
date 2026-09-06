from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReportCenterRC10bFix3BTests(unittest.TestCase):
    def setUp(self):
        self.service = (ROOT / "app/services/report_center.py").read_text(encoding="utf-8")
        self.js = (ROOT / "app/frontend/report_center.js").read_text(encoding="utf-8")
        self.css = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

    def test_backend_contract_present(self):
        self.assertIn("missing-report:", self.service)
        self.assertIn('"missing_date_count"', self.service)
        self.assertIn('"RAPORT — BRAK TERMINU"', self.service)
        self.assertIn('"missing_date": True', self.service)

    def test_frontend_keeps_missing_date_rows(self):
        self.assertIn("missing_date: Boolean(item.missing_date)", self.js)
        self.assertIn("item.event_date ||", self.js)
        self.assertIn("item.missing_date", self.js)

    def test_frontend_labels_missing_date(self):
        self.assertIn('return "Brak terminu";', self.js)
        self.assertIn('distance = "termin nieznany";', self.js)
        self.assertIn("report-center-urgency-missing", self.js)
        self.assertIn(".report-center-urgency-missing", self.css)


if __name__ == "__main__":
    unittest.main()
