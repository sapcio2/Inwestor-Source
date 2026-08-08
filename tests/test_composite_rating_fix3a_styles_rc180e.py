from pathlib import Path
import unittest


class CompositeRatingFix3aStylesRC180eTests(unittest.TestCase):
    def test_partial_and_complete_coverage_have_explicit_styles(self):
        css = Path("app/frontend/styles.css").read_text()
        self.assertIn(".composite-rating__coverage.is-partial", css)
        self.assertIn(".composite-rating__coverage.is-complete", css)
        self.assertIn(".composite-rating__diagnostics", css)
        self.assertIn(".composite-rating__component-meta", css)


if __name__ == "__main__":
    unittest.main()
