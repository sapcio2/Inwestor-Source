from pathlib import Path
import unittest


class CompositeRatingWebFix2RC180eTests(unittest.TestCase):
    def test_imports_are_from_correct_modules(self):
        source = Path("app/frontend/app.js").read_text()
        self.assertIn(
            'import { renderCompositeRating, renderCompositeRatingError } from "./composite_rating.js";',
            source,
        )
        self.assertNotIn(
            'import { getCompositeRating, renderCompositeRating, renderCompositeRatingError } from "./composite_rating.js";',
            source,
        )
        self.assertIn(
            'import { getCompositeRating, getCashReserveSetting, saveCashReserveSetting,',
            source,
        )

    def test_bootstrap_and_composite_call_remain(self):
        source = Path("app/frontend/app.js").read_text()
        self.assertIn("bootstrap();", source)
        self.assertIn("realtime.connect();", source)
        self.assertIn("usersView", source)
        self.assertIn("await getCompositeRating(market, ticker)", source)


if __name__ == "__main__":
    unittest.main()
