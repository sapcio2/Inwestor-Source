import unittest
from pathlib import Path

class OpmEahFix6ARegressionIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.metrics = (root / "tests/test_rc15b3_automatic_official_metrics.py").read_text(encoding="utf-8")
        cls.startup = (root / "tests/test_canonical_startup_s2.py").read_text(encoding="utf-8")

    def test_target_refresh_fixture_handles_formal_report_url(self):
        start = self.metrics.index("    def test_refresh_combines_article_and_table(self):")
        end = self.metrics.index("    def test_verified_value_not_overwritten_by_lower_priority(self):", start)
        block = self.metrics[start:end]
        self.assertIn('url == "https://example.invalid/formal"', block)
        self.assertIn("without cumulative H1 table", block)

    def test_startup_orchestration_isolates_first_admin(self):
        self.assertIn('"ensure_first_admin", return_value=True', self.startup)

if __name__ == "__main__":
    unittest.main()
