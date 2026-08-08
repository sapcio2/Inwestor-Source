from pathlib import Path
import unittest

class CompositeRatingWebRC180eTests(unittest.TestCase):
    def test_web_ui_has_composite_rating_card_and_controls(self):
        html=Path("app/frontend/index.html").read_text()
        self.assertIn('id="composite-rating-card"',html)
        self.assertIn('id="composite-rating-market"',html)
        self.assertIn('id="composite-rating-ticker"',html)
        self.assertIn('id="composite-rating-result"',html)

    def test_app_loads_composite_rating_from_api(self):
        app=Path("app/frontend/app.js").read_text()
        self.assertIn("loadCompositeRating",app)
        self.assertIn("getCompositeRating",app)
        self.assertIn("renderCompositeRating",app)

if __name__=="__main__": unittest.main()
