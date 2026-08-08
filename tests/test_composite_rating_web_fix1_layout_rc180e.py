from pathlib import Path
import unittest


class CompositeRatingWebFix1LayoutRC180eTests(unittest.TestCase):
    def test_composite_card_is_inside_market_intelligence_view(self):
        html = Path("app/frontend/index.html").read_text()
        mi_start = html.index('id="market-intelligence-view"')
        card = html.index('id="composite-rating-card"')
        users = html.index('id="users-view"')
        self.assertLess(mi_start, card)
        self.assertLess(card, users)

    def test_composite_card_is_not_after_global_dashboard_footer_area(self):
        html = Path("app/frontend/index.html").read_text()
        card = html.index('id="composite-rating-card"')
        api_card = html.rfind('Dokumentacja backendu')
        self.assertLess(card, api_card)


if __name__ == "__main__":
    unittest.main()
