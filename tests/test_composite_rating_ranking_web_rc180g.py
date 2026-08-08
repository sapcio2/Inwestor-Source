from pathlib import Path
import unittest
class T(unittest.TestCase):
 def test_web(self):
  h=Path("app/frontend/index.html").read_text(); j=Path("app/frontend/composite_rating_ranking.js").read_text(); a=Path("app/frontend/api.js").read_text(); app=Path("app/frontend/app.js").read_text()
  for s in ["Composite Rating — Ranking Universe","composite-ranking-refresh"]: self.assertIn(s,h)
  for s in ["Coverage","Confidence","Fin. Health"]: self.assertIn(s,j)
  self.assertIn("getCompositeRatingRanking",a); self.assertIn("loadCompositeRatingRanking",app)
