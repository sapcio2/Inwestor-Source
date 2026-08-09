from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_css(self):
        c=Path('app/frontend/styles.css').read_text()
        self.assertIn('.action-queue__search',c)
