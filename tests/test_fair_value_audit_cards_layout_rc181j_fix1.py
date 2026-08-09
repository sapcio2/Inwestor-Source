from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_layout(self):
        css=Path("app/frontend/styles.css").read_text(encoding="utf-8")
        section=css[css.index("RC1.8.1j FIX1 layout cleanup"):]
        self.assertIn("grid-template-columns: repeat(3, minmax(0, 1fr));",section)
        self.assertIn("@media (max-width: 1180px)",section)
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr));",section)
        self.assertIn("@media (max-width: 760px)",section)
        self.assertIn("overflow-wrap: anywhere",section)
        self.assertIn("min-height: 154px",section)
