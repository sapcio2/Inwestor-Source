from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_known_browser_failures_are_guarded(self):
        api=Path("app/frontend/api.js").read_text()
        start=api.find("getCompositeRatingPriorities")
        fragment=api[start:start+900]
        self.assertNotIn("apiGet(",fragment)

        internal=Path("app/api/internal.py").read_text()
        self.assertIn("def market_intelligence_composite_rating_ranking(",internal)
