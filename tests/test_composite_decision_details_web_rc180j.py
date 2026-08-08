import unittest
from pathlib import Path
class T(unittest.TestCase):
    def test_web(self):
        h=Path("app/frontend/index.html").read_text()
        a=Path("app/frontend/app.js").read_text()
        api=Path("app/frontend/api.js").read_text()
        q=Path("app/frontend/composite_action_queue.js").read_text()
        d=Path("app/frontend/composite_decision_details.js").read_text()
        self.assertIn("Decision Details",h)
        self.assertIn("getCompositeDecisionDetails",api)
        self.assertIn("loadCompositeDecisionDetails",a)
        self.assertIn("action-queue__row",q)
        self.assertIn("Mocne strony",d)
        self.assertIn("Co sprawdzić dalej",d)
