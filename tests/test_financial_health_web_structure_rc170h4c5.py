from pathlib import Path
import unittest


class FinancialHealthWebStructureRC170h4c5Tests(unittest.TestCase):
    def test_ui_is_inside_financial_statements_view(self):
        html=Path("app/frontend/index.html").read_text()
        view_start=html.index('id="financial-statements-view"')
        view_end=html.index('id="market-intelligence-view"')
        chunk=html[view_start:view_end]
        self.assertIn('id="financial-health-form"',chunk)
        self.assertIn("Comparable Valuation",chunk)
        self.assertIn("Discounted Cash Flow",chunk)

    def test_ui_module_escapes_backend_text(self):
        module=Path("app/frontend/financial_health.js").read_text()
        self.assertIn("escapeHtml",module)
        self.assertIn("replaceAll",module)


if __name__=="__main__":
    unittest.main()
