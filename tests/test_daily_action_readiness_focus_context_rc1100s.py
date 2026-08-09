import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
APP=(R/"app/frontend/app.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_resolver(self):
        self.assertIn("function resolveDailyActionReadinessFocusTarget()", APP)
    def test_priority(self):
        for x in ('[data-gap-level="NONE"]','[data-gap-level="PARTIAL"]','[data-coverage-trust="LOW"]','[data-daily-action-readiness]'):
            self.assertIn(x, APP)
    def test_focus_uses_resolver(self):
        self.assertIn("const target = resolveDailyActionReadinessFocusTarget();", APP)
    def test_styles(self):
        self.assertIn('.daily-action-readiness-focus[data-gap-level="NONE"]', CSS)
        self.assertIn('.daily-action-readiness-focus[data-gap-level="PARTIAL"]', CSS)
        self.assertIn('.daily-action-readiness-focus[data-coverage-trust="LOW"]', CSS)
if __name__=="__main__":
    unittest.main()
