import unittest
from pathlib import Path

class VotFix71CacheBustTests(unittest.TestCase):
    def test_report_center_dynamic_import_has_current_cache_bust(self):
        path = Path(__file__).resolve().parents[1] / "app/frontend/portfolio_performance.js"
        text = path.read_text(encoding="utf-8")
        self.assertIn(
            'const module = await import("./report_center.js?v=opmeahfix5");',
            text,
        )
        self.assertNotIn(
            'const module = await import("./report_center.js?v=votfix7");',
            text,
        )
        self.assertNotIn(
            'const module = await import("./report_center.js?v=rc15b2fix1");',
            text,
        )

if __name__ == "__main__":
    unittest.main()
