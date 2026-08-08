from pathlib import Path
import unittest


class CompositeRatingFix3bWebRC180eTests(unittest.TestCase):
    def test_web_renders_actionable_missing_component_diagnostics(self):
        js = Path("app/frontend/composite_rating.js").read_text()
        for token in (
            "Dlaczego brakuje danych?",
            "data.diagnostics",
            "Co zrobić:",
            "item.action",
            "item.source",
            "Błędy techniczne źródeł",
        ):
            self.assertIn(token, js)


if __name__ == "__main__":
    unittest.main()
