from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_runtime_contract(self):
        api=Path("app/frontend/api.js").read_text()
        start=api.find("getCompositeRatingPriorities")
        fragment=api[start:start+900]
        self.assertIn("requestJson(",fragment)
        self.assertIn("/api/v1/market-intelligence/",fragment)

        internal=Path("app/api/internal.py").read_text()
        start=internal.find("def composite_rating_ranking")
        end=internal.find("\n    def ",start+10)
        fragment=internal[start:end if end>=0 else len(internal)]
        self.assertIn("self.connection",fragment)
