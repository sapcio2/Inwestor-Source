import unittest
from pathlib import Path
class T(unittest.TestCase):
 def test_route(self):
  s=Path("app/backend/routes/market_intelligence.py").read_text(); self.assertIn('"/composite-rating/priorities"',s); self.assertIn("api.composite_rating_priorities(",s)
