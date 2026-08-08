import unittest
from pathlib import Path
class T(unittest.TestCase):
    def test_web(self):
        h=Path("app/frontend/index.html").read_text()
        a=Path("app/frontend/app.js").read_text()
        api=Path("app/frontend/api.js").read_text()
        r=Path("app/frontend/composite_action_queue.js").read_text()
        self.assertIn("Co analizować teraz — Composite Action Queue",h)
        self.assertIn("getCompositeActionQueue",api)
        self.assertIn("loadCompositeActionQueue",a)
        self.assertIn("ANALIZUJ TERAZ",r)
        self.assertIn("Auto trading",r)
