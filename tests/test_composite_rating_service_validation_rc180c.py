import unittest

from app.backend.composite_rating_service import composite_rating_service


class CompositeRatingServiceValidationRC180cTests(unittest.TestCase):
    def test_market_and_ticker_are_required(self):
        with self.assertRaises(ValueError):
            composite_rating_service(object(), market="", ticker="PZU")
        with self.assertRaises(ValueError):
            composite_rating_service(object(), market="GPW", ticker="")


if __name__ == "__main__":
    unittest.main()
