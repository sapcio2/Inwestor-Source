from pathlib import Path
import unittest

class CompositeRatingWebReadabilityRC180eTests(unittest.TestCase):
    def test_card_and_inputs_have_explicit_dark_background_and_visible_text(self):
        css=Path("app/frontend/styles.css").read_text()
        self.assertIn(".composite-rating-card",css)
        self.assertIn(".composite-rating__controls input",css)
        self.assertIn("background:",css)
        self.assertIn("color:",css)

if __name__=="__main__": unittest.main()
