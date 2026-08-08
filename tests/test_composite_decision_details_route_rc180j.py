import unittest
from pathlib import Path
class T(unittest.TestCase):
    def test_route(self):
        s=Path("app/backend/routes/decision_center.py").read_text()
        self.assertIn('"/composite-actions/{market}/{ticker}"',s)
        self.assertIn("CompositeDecisionDetailsResponse",s)
        self.assertIn("api.composite_rating_decision_details(",s)
