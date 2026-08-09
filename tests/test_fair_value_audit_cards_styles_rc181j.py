from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_styles(self):
        css=Path("app/frontend/styles.css").read_text(encoding="utf-8")
        for token in (".fv-audit-section",".fv-audit-grid",".fv-audit-card",".fv-audit-technical","white-space: normal"):
            self.assertIn(token,css)
