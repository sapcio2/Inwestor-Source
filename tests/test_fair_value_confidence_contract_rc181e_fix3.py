from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_contract(self):
        t=Path("app/backend/composite_rating_service.py").read_text()
        self.assertIn('enriched["confidence_pct"] = effective', t)
        self.assertIn('"previous_distinct_found"', t)
