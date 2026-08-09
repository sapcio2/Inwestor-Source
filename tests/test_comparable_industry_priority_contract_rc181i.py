from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_industry_sector_market_priority_exists(self):
        text = Path("app/backend/comparable_valuation.py").read_text(encoding="utf-8")
        self.assertIn("def _industry(", text)
        self.assertIn("def _peer_industry_map(", text)
        self.assertIn('peer_source = "INDUSTRY"', text)
        self.assertIn('peer_source = "SECTOR"', text)
        self.assertIn('peer_source = "MARKET"', text)
