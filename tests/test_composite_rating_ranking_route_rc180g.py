from pathlib import Path
import unittest
class T(unittest.TestCase):
 def test_route(self):
  s=Path("app/backend/routes/market_intelligence.py").read_text(); self.assertIn("/composite-rating/ranking",s); self.assertIn("CompositeRatingRankingResponse",s); self.assertIn("market_intelligence_composite_rating_ranking",s)
