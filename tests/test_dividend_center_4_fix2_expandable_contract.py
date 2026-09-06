from pathlib import Path
import unittest


class DividendCenter4Fix2ExpandableContract(unittest.TestCase):
    def test_frontend_has_expandable_company_history(self):
        text = Path("app/frontend/dividend_center.js").read_text(encoding="utf-8")
        self.assertIn("<details class=\"dividend-history-details\">", text)
        self.assertIn("Historia rok po roku", text)
        self.assertIn("marketHistory?.items", text)

    def test_ui_explains_click_to_expand(self):
        text = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn("Kliknij spółkę, aby rozwinąć historię rok po roku", text)

    def test_full_update_uses_small_history_window(self):
        text = Path("app/services/events_center.py").read_text(encoding="utf-8")
        self.assertIn("sync_gpw_dividend_history(connection, years=maintenance_years())", text)


if __name__ == "__main__":
    unittest.main()
