from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_priorities_use_request_json(self):
        source=Path("app/frontend/api.js").read_text()
        start=source.find("getCompositeRatingPriorities")
        self.assertGreaterEqual(start,0)
        fragment=source[start:start+900]
        self.assertIn("requestJson(",fragment)
        self.assertNotIn("apiGet(",fragment)
