from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_backend(self):
        p=Path('app/backend/routes/decision_center.py').read_text()
        self.assertIn('"/composite-actions/{market}/{ticker}"',p)
        self.assertIn('le=100',p)
