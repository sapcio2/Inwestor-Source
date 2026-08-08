from pathlib import Path
import unittest


class CompositeRatingFix3aPlacementRC180eTests(unittest.TestCase):
    def test_card_is_inside_market_intelligence_and_before_long_content(self):
        html = Path("app/frontend/index.html").read_text()
        mi = html.index('id="market-intelligence-view"')
        card = html.index('id="composite-rating-card"')
        users = html.index('id="users-view"')
        self.assertLess(mi, card)
        self.assertLess(card, users)

        # It should be well before the final backend docs / lower dashboard area.
        api_docs = html.rfind("Dokumentacja backendu")
        self.assertLess(card, api_docs)

    def test_primary_card_class_is_applied(self):
        html = Path("app/frontend/index.html").read_text()
        self.assertIn("composite-rating-card--primary", html)


if __name__ == "__main__":
    unittest.main()
