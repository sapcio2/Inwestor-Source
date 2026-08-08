from pathlib import Path
import unittest

class CompositeRatingWebApiRC180eTests(unittest.TestCase):
    def test_frontend_api_uses_rc180d_endpoint(self):
        js=Path("app/frontend/api.js").read_text()
        self.assertIn("getCompositeRating",js)
        self.assertIn("/api/v1/market-intelligence/composite-rating/",js)

if __name__=="__main__": unittest.main()
