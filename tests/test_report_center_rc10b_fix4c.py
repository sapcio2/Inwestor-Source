from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReportCenterRC10bFix4CTests(unittest.TestCase):
    def setUp(self):
        self.target = (ROOT / "tests/test_report_center_rc10b_fix4.py").read_text(encoding="utf-8")

    def test_scope_assertion_is_contract_based(self):
        self.assertIn('self.assertIn("[data-report-center-scope]", self.js)', self.target)
        self.assertIn('self.assertIn("button.dataset.reportCenterScope ===", self.js)', self.target)

    def test_time_assertion_is_contract_based(self):
        self.assertIn('self.assertIn("[data-report-center-filter]", self.js)', self.target)
        self.assertIn('self.assertIn("button.dataset.reportCenterFilter ===", self.js)', self.target)

    def test_brittle_multiline_assertion_removed(self):
        self.assertNotIn(
            'querySelectorAll(\\n        "[data-report-center-scope]"',
            self.target,
        )


if __name__ == "__main__":
    unittest.main()
