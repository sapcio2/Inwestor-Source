from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_bulk_coverage_ui_and_api(self):
        html = Path("app/frontend/index.html").read_text()
        app = Path("app/frontend/app.js").read_text()
        api = Path("app/frontend/api.js").read_text()
        self.assertIn("Uzupełnij coverage", html)
        self.assertIn("composite-coverage-status", html)
        self.assertIn("fillCompositeFinancialCoverage", app)
        self.assertIn("maxBatches = 4", app)
        self.assertIn("importCompositeFinancialCoverage", api)
        self.assertIn("/financial-statements/import-coverage", api)
