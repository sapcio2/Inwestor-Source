from pathlib import Path
import unittest

class Contract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = Path("app/backend/routes/watchlist.py").read_text(encoding="utf-8")
    def test_fallback_present(self):
        self.assertIn("def _fundamentals_sector_map", self.text)
        self.assertIn("def _sector_fallback", self.text)
    def test_existing_sector_priority(self):
        self.assertIn('current = str(item.get("sector") or "").strip()', self.text)
        self.assertIn("if current:", self.text)
    def test_filters_enriched(self):
        self.assertIn('sectors.update(_fundamentals_sector_map(api).values())', self.text)
    def test_no_watchlist_write(self):
        upper=self.text.upper()
        self.assertNotIn("UPDATE WATCHLIST SET SECTOR", upper)
