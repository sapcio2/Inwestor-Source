from pathlib import Path
import unittest

class S1aFix2Tests(unittest.TestCase):
    def test_backend_current_version_expectations_are_rc1(self):
        for rel in ("tests/test_backend_application.py", "tests/test_backend_openapi.py"):
            text = Path(rel).read_text(encoding="utf-8")
            self.assertNotIn("5.0 RC0.6", text)

    def test_failed_frontend_contracts_expect_current_version(self):
        files = [
            "tests/test_comparable_web_rc170g.py",
            "tests/test_financial_health_web_rc170h4c5.py",
            "tests/test_financial_ratios_web_rc170d.py",
            "tests/test_financial_statements_import_web_rc170b.py",
            "tests/test_financial_statements_web_rc170a.py",
            "tests/test_frontend_portfolio_web_foundation.py",
            "tests/test_market_data_web.py",
            "tests/test_market_intelligence_refactor_compatibility_rc160e.py",
            "tests/test_market_intelligence_unified_stabilization_rc160e_fix1.py",
            "tests/test_market_intelligence_universe_web_rc160f.py",
        ]
        for rel in files:
            text = Path(rel).read_text(encoding="utf-8")
            self.assertIn('version: "5.0 RC1"', text, rel)

    def test_unified_stabilization_keeps_legacy_marker(self):
        text = Path(
            "tests/test_market_intelligence_unified_stabilization_rc160e_fix1.py"
        ).read_text(encoding="utf-8")
        self.assertIn('"RC1.6.0d.1"', text)
        self.assertIn('<span id="frontend-version">5.0 RC1</span>', text)

    def test_debian_default_appdir_expectation_is_inwestor_5(self):
        text = Path("tests/test_debian_package_build_cli.py").read_text(encoding="utf-8")
        self.assertIn("Inwestor_5.AppDir", text)

    def test_dcf_fix1_is_preserved(self):
        text = Path("tests/test_dcf_web_rc170f.py").read_text(encoding="utf-8")
        self.assertIn('version: "5.0 RC1"', text)

if __name__ == "__main__":
    unittest.main()
