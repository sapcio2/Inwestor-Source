from pathlib import Path
import unittest


class CompositeRatingWebFix1ApiSyntaxRC180eTests(unittest.TestCase):
    def test_composite_rating_is_plain_api_function(self):
        source = Path("app/frontend/api.js").read_text()
        self.assertIn("function getCompositeRating(market, ticker)", source)
        self.assertIn("return requestJson(", source)
        self.assertIn("export { getCompositeRating,", source)

    def test_composite_rating_is_not_nested_inside_watchlist_update(self):
        source = Path("app/frontend/api.js").read_text()
        start = source.index("export async function updateWatchlistLevels")
        end = source.index("function getCompositeRating", start)
        fragment = source[start:end]
        self.assertTrue(fragment.rstrip().endswith("}"))
        self.assertNotIn("async getCompositeRating", fragment)
        self.assertNotIn("this.request(", source)


if __name__ == "__main__":
    unittest.main()
