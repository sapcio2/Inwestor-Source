from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ReportCenterRC11bFix2Tests(unittest.TestCase):
    def test_normalize_preserves_financial_statement_payload(self):
        js = (ROOT / "app/frontend/report_center.js").read_text(encoding="utf-8")
        self.assertIn("financial_statement:", js)
        self.assertIn('typeof item.financial_statement === "object"', js)
        self.assertIn("has_financial_statement: Boolean(", js)
        self.assertIn("item.financial_statement,", js)

    def test_render_uses_preserved_statement(self):
        js = (ROOT / "app/frontend/report_center.js").read_text(encoding="utf-8")
        self.assertIn("const statement = item.financial_statement || null;", js)
        self.assertIn("renderFinancialStatement(statement)", js)
        self.assertIn("Wyniki finansowe w bazie", js)

    def test_fix1b_force_refresh_is_removed(self):
        js = (ROOT / "app/frontend/portfolio_performance.js").read_text(encoding="utf-8")
        self.assertNotIn("activate(true)", js)
        self.assertEqual(js.count("await this.reportCenterView.activate();"), 2)

    def test_no_predictions_added(self):
        js = (ROOT / "app/frontend/report_center.js").read_text(encoding="utf-8")
        self.assertNotIn("Przewidywany termin", js)
        self.assertNotIn("Szacowany termin", js)

if __name__ == "__main__":
    unittest.main()
