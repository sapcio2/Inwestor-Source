from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_contract(self):
        q=Path("app/market/quotes.py").read_text(encoding="utf-8")
        a=Path("app/market/market_context_adapter.py").read_text(encoding="utf-8")
        self.assertIn("from app.data.watchlist_groups.wig20 import WIG20",q)
        self.assertIn("min_coverage_ratio=0.75",q)
        self.assertIn("breadth_loader:",a)
        self.assertIn('breadth.get("advances")',a)

if __name__ == "__main__":
    unittest.main()
