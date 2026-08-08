from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_priorities_use_v1_path(self):
        source=Path("app/frontend/api.js").read_text()
        start=source.find("getCompositeRatingPriorities")
        self.assertGreaterEqual(start,0)
        fragment=source[start:start+900]
        self.assertIn("/api/v1/market-intelligence/composite-rating/priorities?",fragment)
        self.assertNotIn("/api/market-intelligence/composite-rating/priorities?",fragment)
