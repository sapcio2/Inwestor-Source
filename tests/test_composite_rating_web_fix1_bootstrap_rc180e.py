from pathlib import Path
import unittest


class CompositeRatingWebFix1BootstrapRC180eTests(unittest.TestCase):
    def test_app_imports_and_calls_exported_api_function(self):
        source = Path("app/frontend/app.js").read_text()
        self.assertIn("getCompositeRating", source)
        self.assertIn("await getCompositeRating(market, ticker)", source)
        self.assertNotIn("api.getCompositeRating", source)

    def test_existing_bootstrap_and_users_code_remain_present(self):
        source = Path("app/frontend/app.js").read_text()
        html = Path("app/frontend/index.html").read_text()
        self.assertIn("bootstrap();", source)
        self.assertIn("usersView", source)
        self.assertIn('id="users-tab"', html)
        self.assertIn('id="connection-status"', html)


if __name__ == "__main__":
    unittest.main()
