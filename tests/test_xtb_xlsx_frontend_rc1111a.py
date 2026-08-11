import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "app/frontend/index.html").read_text(encoding="utf-8")
JS = (ROOT / "app/frontend/xtb_import.js").read_text(encoding="utf-8")

class XTBXLSXFrontendTests(unittest.TestCase):
    def test_file_input_accepts_xlsx(self):
        self.assertIn(".xlsx,.csv", HTML)
        self.assertIn("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", HTML)

    def test_ui_mentions_xlsx_and_csv(self):
        self.assertIn("raport XLSX lub CSV", HTML)
        self.assertIn("XLSX lub CSV", JS)

if __name__ == "__main__":
    unittest.main()
