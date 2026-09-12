from pathlib import Path
import unittest


class RC15b3IntegrationContractTests(unittest.TestCase):
    def test_automation_hook(self):
        src = Path("app/services/automation.py").read_text(encoding="utf-8")
        self.assertIn("refresh_gpw_official_report_metrics", src)
        self.assertIn('result["official_report_metrics_update"]', src)

    def test_frontend_provenance(self):
        src = Path("app/frontend/report_center.js").read_text(encoding="utf-8")
        self.assertIn("overrideSourceLabel", src)
        self.assertIn("Bankier / PAP", src)
        self.assertIn("Bankier / Notoria", src)

    def test_old_duplicate_comparison_footer_removed(self):
        src = Path("app/frontend/report_center.js").read_text(encoding="utf-8")
        old = [
            line for line in src.splitlines()
            if "r/r:" in line and "k/k:" in line and "fmtDate" in line
        ]
        self.assertEqual(old, [])


if __name__ == "__main__":
    unittest.main()
