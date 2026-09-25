from pathlib import Path
import unittest

class OpmEahFix5BContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.fix4 = (root / "tests/test_opm_eah_fix4_presentation.py").read_text(encoding="utf-8")
        cls.portfolio = (root / "app/frontend/portfolio_performance.js").read_text(encoding="utf-8")

    def test_fix4_contract_requires_current_cache_bust(self):
        expected = 'const module = await import("./report_center.js?v=opmeahfix5");'
        self.assertIn(expected, self.fix4)
        self.assertIn(expected, self.portfolio)

    def test_fix4_contract_rejects_previous_cache_busts(self):
        self.assertIn('report_center.js?v=opmeahfix4', self.fix4)
        self.assertIn('report_center.js?v=votfix7', self.fix4)
        self.assertIn('assertNotIn', self.fix4)

if __name__ == "__main__":
    unittest.main()
