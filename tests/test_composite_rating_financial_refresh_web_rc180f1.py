from pathlib import Path
import unittest


class CompositeRatingFinancialRefreshWebRC180f1Tests(unittest.TestCase):
    def test_partial_rating_offers_financial_data_refresh(self):
        js = Path("app/frontend/composite_rating.js").read_text()
        self.assertIn("Uzupełnij dane finansowe", js)
        self.assertIn('id="composite-rating-import-financials"', js)
        self.assertIn("Pobierz dane finansowe", js)

    def test_full_rating_does_not_need_refresh_action(self):
        js = Path("app/frontend/composite_rating.js").read_text()
        self.assertIn("${!guard.allowed ? `", js)


if __name__ == "__main__":
    unittest.main()
