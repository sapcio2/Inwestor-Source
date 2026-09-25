import unittest
from pathlib import Path

class OpmEahFix5CContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.vot_test = (root / "tests/test_vot_fix7_1_cache_bust.py").read_text(encoding="utf-8")
        cls.portfolio = (root / "app/frontend/portfolio_performance.js").read_text(encoding="utf-8")

    def test_vot_fix71_tracks_current_cache_bust(self):
        expected = 'const module = await import("./report_center.js?v=opmeahfix5");'
        self.assertIn(expected, self.vot_test)
        self.assertIn(expected, self.portfolio)

    def test_vot_fix71_rejects_legacy_cache_busts(self):
        self.assertIn('report_center.js?v=votfix7', self.vot_test)
        self.assertIn('report_center.js?v=rc15b2fix1', self.vot_test)
        self.assertGreaterEqual(self.vot_test.count("assertNotIn"), 2)

if __name__ == "__main__":
    unittest.main()
