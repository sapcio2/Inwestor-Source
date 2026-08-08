from pathlib import Path
import unittest


class CompositeRatingFinancialRefreshBindingRC180f1Tests(unittest.TestCase):
    def test_app_uses_existing_statement_import_api(self):
        app = Path("app/frontend/app.js").read_text()
        self.assertIn("bindCompositeRatingFinancialRefresh", app)
        self.assertIn("importFinancialStatementsOne(market, ticker)", app)
        self.assertIn("getCompositeRating(market, ticker)", app)
        self.assertIn("renderCompositeRating(root, refreshed)", app)

    def test_import_errors_are_visible_without_breaking_dashboard(self):
        app = Path("app/frontend/app.js").read_text()
        self.assertIn('imported?.status === "ERROR"', app)
        self.assertIn("setCompositeRatingImportMessage", app)
        self.assertIn("błąd dostawcy danych", app)


if __name__ == "__main__":
    unittest.main()
