from pathlib import Path
import unittest

class DecisionEvidenceWebStylesTests(unittest.TestCase):
    def test_styles_are_isolated(self):
        text = Path("app/frontend/styles.css").read_text(encoding="utf-8")
        self.assertIn("/* RC1.8.1c — Decision Evidence Web View */", text)
        for selector in (".decision-evidence",".decision-evidence__context",".decision-evidence__grid",".decision-evidence__item--positive",".decision-evidence__item--negative",".decision-evidence__item--missing"):
            self.assertIn(selector, text)

if __name__ == "__main__":
    unittest.main()
