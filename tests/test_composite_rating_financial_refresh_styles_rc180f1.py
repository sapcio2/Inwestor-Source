from pathlib import Path
import unittest


class CompositeRatingFinancialRefreshStylesRC180f1Tests(unittest.TestCase):
    def test_refresh_controls_have_dark_theme_styles(self):
        css = Path("app/frontend/styles.css").read_text()
        self.assertIn(".composite-rating__data-actions", css)
        self.assertIn(".composite-rating__import-message", css)
        self.assertIn(".composite-rating__import-message.is-error", css)


if __name__ == "__main__":
    unittest.main()
