import unittest
from pathlib import Path
class T(unittest.TestCase):
    def test_route(self):
        s=Path("app/backend/routes/decision_center.py").read_text()
        self.assertIn('"/composite-actions"',s)
        self.assertIn("CompositeActionQueueResponse",s)
        self.assertIn("api.composite_rating_action_queue(",s)
